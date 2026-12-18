/**
 * Punto de entrada unico del motor cliente en TypeScript (zero React, punto fijo Decimal).
 */

import {
  construirDetallado,
  type AjusteAsignacion,
  type BonoEntrada,
  type LetraEntrada,
  type PerfilAsignacion,
  type RecorteDetalle,
} from "./asignacion";
import { type FilaAsignacion, LIQUIDEZ } from "./compras";
import { type CatalogoCostos, type ComisionPropia } from "./costos";
import { huellaJson } from "./decimal";
import { cumple, type InfraccionPlan, type LimitesPlan, type PuntoFrontera } from "./planes";
import {
  comprasConModo,
  type ModoRebalanceo,
  type ResultadoComprasModo,
  type TenenciaRebalanceo,
} from "./rebalanceo";
import {
  CLASES_RIESGO,
  esperadoYCvar,
  type EscenariosMatriz,
  evaluarContraInflacion,
  evaluarRiesgo,
  type RealPlan,
  type ResultadoReal,
  type ResultadoRiesgo,
} from "./riesgo";

export type HorizontePlan = "largo" | "moderado" | "alto";

export interface PlanContexto {
  horizonte: HorizontePlan;
  tope: number;
  robustez: number;
  curvas: PuntoFrontera[];
  limites: LimitesPlan;
  escenarios: EscenariosMatriz | null;
  real?: RealPlan | null;
}

export interface ContextoDecision {
  huella: string;
  corrida_id: number | null;
  fecha: string | null;
  perfil: PerfilAsignacion;
  tendencias: Record<string, boolean> | null;
  bonos_disponibles: BonoEntrada[];
  letras_disponibles: LetraEntrada[];
  precios: Record<string, string | number | null>;
  lotes: Record<string, number>;
  series_vista?: Record<string, unknown>;
  planes: Partial<Record<HorizontePlan, PlanContexto>>;
  comisiones: {
    catalogo: CatalogoCostos;
    propias: ComisionPropia[];
  };
  tenencias_valuadas: {
    items: TenenciaRebalanceo[];
    total_ars?: string;
    por_clase?: Record<string, string>;
  };
}

export interface EntradaDecision {
  aporteArs: string | number;
  horizonte: HorizontePlan;
  modo: ModoRebalanceo;
  ajustes: AjusteAsignacion[];
  broker: string | null;
  planBroker: string;
  tenencias: TenenciaRebalanceo[];
  umbralRebalanceoPp?: number;
}

export interface ResultadoDecision {
  huellaEntrada: string;
  filas: FilaAsignacion[];
  pesosPorClase: number[];
  recortes: string[];
  recortesDetalle: RecorteDetalle[];
  infracciones: InfraccionPlan[];
  riesgo: ResultadoRiesgo | null;
  /** El mismo reparto medido contra la inflación (pesos reales). */
  contraInflacion: ResultadoReal | null;
  compras: ResultadoComprasModo;
}

export interface ImpactoPropuesta {
  esperadoPp: number | null;
  cvarPp: number | null;
  liquidezPp: number;
  infracciones: InfraccionPlan[];
}

export function agregarPesosPorClase(filas: readonly FilaAsignacion[]): number[] {
  const mapa: Record<string, number> = {};
  for (const f of filas) {
    const clase = f.ticker === LIQUIDEZ ? "liquidez" : f.clase;
    mapa[clase] = (mapa[clase] ?? 0) + f.peso;
  }
  return CLASES_RIESGO.map((c) => Math.round((mapa[c] ?? 0) * 100) / 100);
}

export function recalcular(ctx: ContextoDecision, entrada: EntradaDecision): ResultadoDecision {
  const asig = construirDetallado(ctx.perfil, ctx.bonos_disponibles, ctx.letras_disponibles, {
    tendencias: ctx.tendencias,
    ajustes: entrada.ajustes,
  });

  const weights = agregarPesosPorClase(asig.filas);
  const planCtx = ctx.planes[entrada.horizonte];
  const infracciones = planCtx ? cumple(weights, planCtx.limites) : [];
  const riesgo = planCtx?.escenarios ? evaluarRiesgo(planCtx.escenarios, weights) : null;
  const contraInflacion =
    planCtx?.escenarios && planCtx.real && riesgo
      ? evaluarContraInflacion(planCtx.escenarios, weights, planCtx.real, riesgo.esperado)
      : null;

  const comprasRes = comprasConModo(entrada.modo, asig.filas, entrada.aporteArs, ctx.precios, {
    lotes: ctx.lotes,
    tenencias: entrada.tenencias,
    broker: entrada.broker,
    plan: entrada.planBroker,
    catalogoCostos: ctx.comisiones.catalogo,
    comisionesPropias: ctx.comisiones.propias,
    umbralRebalanceoPp: entrada.umbralRebalanceoPp ?? ctx.perfil.limites.umbral_rebalanceo_pp ?? 5,
  });

  const huellaEntrada = huellaJson({
    huella_ctx: ctx.huella,
    aporte: String(entrada.aporteArs),
    horizonte: entrada.horizonte,
    modo: entrada.modo,
    broker: entrada.broker,
    planBroker: entrada.planBroker,
    ajustes: entrada.ajustes,
  });

  return {
    huellaEntrada,
    filas: asig.filas,
    pesosPorClase: weights,
    recortes: asig.recortes,
    recortesDetalle: asig.recortesDetalle,
    infracciones,
    riesgo,
    contraInflacion,
    compras: comprasRes,
  };
}

export function impactoPorPropuesta(
  ctx: ContextoDecision,
  entrada: EntradaDecision,
  ajustePropuesta: AjusteAsignacion,
): ImpactoPropuesta {
  const asigBase = construirDetallado(ctx.perfil, ctx.bonos_disponibles, ctx.letras_disponibles, {
    tendencias: ctx.tendencias,
    ajustes: entrada.ajustes,
  });
  const asigCon = construirDetallado(ctx.perfil, ctx.bonos_disponibles, ctx.letras_disponibles, {
    tendencias: ctx.tendencias,
    ajustes: [...entrada.ajustes, ajustePropuesta],
  });

  const wBase = agregarPesosPorClase(asigBase.filas);
  const wCon = agregarPesosPorClase(asigCon.filas);
  const idxLiq = CLASES_RIESGO.indexOf("liquidez");
  const liquidezPp = Math.round(((wCon[idxLiq] ?? 0) - (wBase[idxLiq] ?? 0)) * 100) / 100;

  const planCtx = ctx.planes[entrada.horizonte];
  const infracciones = planCtx ? cumple(wCon, planCtx.limites) : [];
  if (!planCtx?.escenarios) {
    return { esperadoPp: null, cvarPp: null, liquidezPp, infracciones };
  }

  const rBase = esperadoYCvar(planCtx.escenarios, wBase);
  const rCon = esperadoYCvar(planCtx.escenarios, wCon);
  return {
    esperadoPp: Math.round((rCon.esperado - rBase.esperado) * 10000) / 100,
    cvarPp: Math.round((rCon.cvar - rBase.cvar) * 10000) / 100,
    liquidezPp,
    infracciones,
  };
}

export * from "./asignacion";
export * from "./compras";
export * from "./costos";
export * from "./decimal";
export * from "./planes";
export {
  comprasConModo,
  type DesgloseCostoItemTS,
  type ItemOrdenTS,
  type ModoRebalanceo,
  type ResultadoComprasModo,
  type TenenciaRebalanceo,
} from "./rebalanceo";
export * from "./riesgo";
