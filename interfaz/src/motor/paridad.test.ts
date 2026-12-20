import { describe, expect, it } from "vitest";

import asignacionVecs from "./__vectores__/asignacion.json";
import comprasVecs from "./__vectores__/compras.json";
import comprasBrokersVecs from "./__vectores__/compras_brokers.json";
import costosVecs from "./__vectores__/costos.json";
import decisionPlazoVecs from "./__vectores__/decision_plazo.json";
import g25DerechosVecs from "./__vectores__/g25_derechos_supuestos.json";
import gananciaVecs from "./__vectores__/ganancia.json";
import planesVecs from "./__vectores__/planes.json";
import rebalanceoVecs from "./__vectores__/rebalanceo.json";
import riesgoVecs from "./__vectores__/riesgo.json";
import {
  agregarPesosPorClase,
  construirDetallado,
  compras,
  comprasConModo,
  comprasMultibroker,
  costoOperacion,
  cumple,
  elegir,
  evaluarContraInflacion,
  evaluarRiesgo,
  filasDesdePlan,
  gananciaEsperada,
  pesosDeCompra,
  type CatalogoCostos,
  type EscenariosMatriz,
  type FilaAsignacion,
  type ModoRebalanceo,
  type PlanParaFilas,
  type RealPlan,
} from "./index";

/**
 * El exportador escribe los vectores con `sort_keys`: el catálogo llega en orden alfabético y no en el que Python
 * lo usó para desempatar. Acá se le devuelve el orden del generador (`_generar_compras_brokers`).
 */
const ORDEN_CATALOGO_VECTORES = ["balanz", "sin_com", "barato", "incierto"];

function conOrdenDeCatalogo(cat: CatalogoCostos): CatalogoCostos {
  const brokers: NonNullable<CatalogoCostos["brokers"]> = {};
  for (const id of ORDEN_CATALOGO_VECTORES) {
    const b = cat.brokers?.[id];
    if (b) brokers[id] = b;
  }
  return { ...cat, brokers };
}

function sinClaves(o: Record<string, unknown>, claves: readonly string[]): Record<string, unknown> {
  return Object.fromEntries(Object.entries(o).filter(([k]) => !claves.includes(k)));
}

function cerca(act: unknown, exp: unknown, ref: string): void {
  if (typeof exp === "number" && typeof act === "number") {
    expect(Math.abs(act - exp), ref).toBeLessThanOrEqual(1e-9);
  } else {
    expect(act, ref).toEqual(exp);
  }
}

describe("Paridad exacta Python <-> TypeScript (4.500 vectores)", () => {
  it("asignacion: 500/500 coinciden en filas, recortes y recortesDetalle", () => {
    expect(asignacionVecs).toHaveLength(500);
    for (const [i, vec] of asignacionVecs.entries()) {
      const { entrada, salida } = vec;
      const res = construirDetallado(entrada.perfil, entrada.bonos, entrada.letras, {
        tendencias: entrada.tendencias,
        ajustes: entrada.ajustes,
      });
      expect(res.filas, `asignacion[${i}].filas.length`).toHaveLength(salida.filas.length);
      for (const [j, exp] of salida.filas.entries()) {
        const act = res.filas[j];
        expect(act).toBeDefined();
        if (!act) continue;
        expect(act.ticker, `asignacion[${i}].filas[${j}].ticker`).toEqual(exp.ticker);
        expect(act.clase, `asignacion[${i}].filas[${j}].clase`).toEqual(exp.clase);
        expect(act.motivo, `asignacion[${i}].filas[${j}].motivo`).toEqual(exp.motivo);
        expect(act.peso, `asignacion[${i}].filas[${j}].peso`).toBeCloseTo(exp.peso, 10);
        expect(act.estrategico ?? 0, `asignacion[${i}].filas[${j}].estrategico`).toBeCloseTo(
          exp.estrategico,
          10,
        );
      }
      expect(res.recortes, `asignacion[${i}].recortes`).toEqual(salida.recortes);
      expect(res.recortesDetalle, `asignacion[${i}].recortesDetalle`).toEqual(
        salida.recortesDetalle,
      );
    }
  });

  it("compras: 500/500 coinciden al centavo", () => {
    expect(comprasVecs).toHaveLength(500);
    for (const [i, vec] of comprasVecs.entries()) {
      const { entrada, salida } = vec;
      const res = compras(entrada.filas, entrada.aporte, entrada.precios, entrada.lotes);
      expect(res.compras, `compras[${i}].compras`).toEqual(salida.compras);
      expect(res.sinAsignar, `compras[${i}].sinAsignar`).toEqual(salida.sinAsignar);
    }
  });

  it("rebalanceo y costos por modo: 500/500 coinciden al centavo", () => {
    expect(rebalanceoVecs).toHaveLength(500);
    for (const [i, vec] of rebalanceoVecs.entries()) {
      const { entrada, salida } = vec;
      const res = comprasConModo(
        entrada.modo as ModoRebalanceo,
        entrada.filas,
        entrada.aporte,
        entrada.precios,
        {
          lotes: entrada.lotes,
          tenencias: entrada.tenencias,
          broker: entrada.broker,
          plan: entrada.plan,
          catalogoCostos: entrada.catalogoCostos,
          umbralRebalanceoPp: entrada.umbralRebalanceoPp,
        },
      );
      expect(res.compras, `rebalanceo[${i}].compras`).toEqual(salida.compras);
      expect(res.liquidez, `rebalanceo[${i}].liquidez`).toEqual(salida.liquidez);
      expect(res.sinAsignar, `rebalanceo[${i}].sinAsignar`).toEqual(salida.sinAsignar);
      expect(res.costoTotal, `rebalanceo[${i}].costoTotal`).toEqual(salida.costoTotal);
      expect(res.avisos, `rebalanceo[${i}].avisos`).toEqual(salida.avisos);
    }
  });

  it("costos: 500/500 coinciden en comision, derechos, iva y total", () => {
    expect(costosVecs).toHaveLength(500);
    for (const [i, vec] of costosVecs.entries()) {
      const { entrada, salida } = vec;
      const res = costoOperacion(
        entrada.montoArs,
        entrada.broker,
        entrada.plan,
        entrada.clase,
        entrada.lado,
        entrada.catalogo,
        entrada.comisionesPropias,
      );
      expect(res.totalArs, `costos[${i}].totalArs`).toEqual(salida.totalArs);
      expect(res.comisionArs, `costos[${i}].comisionArs`).toEqual(salida.comisionArs);
      expect(res.derechosArs, `costos[${i}].derechosArs`).toEqual(salida.derechosArs);
      expect(res.ivaArs, `costos[${i}].ivaArs`).toEqual(salida.ivaArs);
      expect(res.minimoActuo, `costos[${i}].minimoActuo`).toEqual(salida.minimoActuo);
      expect(res.incierto, `costos[${i}].incierto`).toEqual(salida.incierto);
    }
  });

  it("costos con derechos supuestos (G25): 12/12 coinciden y el supuesto marca el costo como incierto", () => {
    expect(g25DerechosVecs).toHaveLength(12);
    for (const [i, vec] of g25DerechosVecs.entries()) {
      const { entrada, salida } = vec;
      const res = costoOperacion(
        entrada.montoArs,
        entrada.broker,
        entrada.plan,
        entrada.clase,
        entrada.lado,
        entrada.catalogo as unknown as CatalogoCostos,
        entrada.comisionesPropias,
      );
      expect(res.totalArs, `g25[${i}].totalArs`).toEqual(salida.totalArs);
      expect(res.comisionArs, `g25[${i}].comisionArs`).toEqual(salida.comisionArs);
      expect(res.derechosArs, `g25[${i}].derechosArs`).toEqual(salida.derechosArs);
      expect(res.ivaArs, `g25[${i}].ivaArs`).toEqual(salida.ivaArs);
      expect(res.minimoActuo, `g25[${i}].minimoActuo`).toEqual(salida.minimoActuo);
      expect(res.incierto, `g25[${i}].incierto`).toEqual(salida.incierto);
    }
  });

  it("riesgo: 500/500 coinciden dentro de 1e-9 en metricas y contribuciones", () => {
    expect(riesgoVecs).toHaveLength(500);
    for (const [i, vec] of riesgoVecs.entries()) {
      const { entrada, salida } = vec;
      const res = evaluarRiesgo(entrada.escenarios, entrada.w, entrada.nivel);
      expect(Math.abs(res.esperado - salida.esperado), `riesgo[${i}].esperado`).toBeLessThanOrEqual(
        1e-9,
      );
      expect(Math.abs(res.var - salida.var), `riesgo[${i}].var`).toBeLessThanOrEqual(1e-9);
      expect(Math.abs(res.cvar - salida.cvar), `riesgo[${i}].cvar`).toBeLessThanOrEqual(1e-9);
      expect(Math.abs(res.p10 - salida.p10), `riesgo[${i}].p10`).toBeLessThanOrEqual(1e-9);
      expect(Math.abs(res.p50 - salida.p50), `riesgo[${i}].p50`).toBeLessThanOrEqual(1e-9);
      expect(Math.abs(res.p90 - salida.p90), `riesgo[${i}].p90`).toBeLessThanOrEqual(1e-9);
      expect(
        Math.abs(res.probPerdida - salida.probPerdida),
        `riesgo[${i}].probPerdida`,
      ).toBeLessThanOrEqual(1e-9);
      const contribsSalida = salida.contribuciones as Record<string, number | undefined>;
      expect(Object.keys(res.contribuciones).sort()).toEqual(Object.keys(contribsSalida).sort());
      for (const [k, expVal] of Object.entries(contribsSalida)) {
        const actVal = res.contribuciones[k] ?? 0;
        if (expVal !== undefined) {
          expect(Math.abs(actVal - expVal), `riesgo[${i}].contrib.${k}`).toBeLessThanOrEqual(1e-9);
        }
      }
    }
  });

  it("planes: 500/500 coinciden en elegir y cumple", () => {
    expect(planesVecs).toHaveLength(500);
    for (const [i, vec] of planesVecs.entries()) {
      const { entrada, salida } = vec;
      const eleg = elegir(
        entrada.curva,
        entrada.tope,
        entrada.robustez,
        entrada.probMax ?? null,
        entrada.piso ?? null,
      );
      expect(eleg, `planes[${i}].elegido`).toEqual(salida.elegido);
      const infrac = cumple(entrada.wCumple, entrada.limites);
      expect(infrac, `planes[${i}].infracciones`).toEqual(salida.infracciones);
    }
  });

  it("decision por plazo: 500/500 coinciden en filas, recortesDetalle y pesos por clase", () => {
    expect(decisionPlazoVecs).toHaveLength(500);
    for (const [i, vec] of decisionPlazoVecs.entries()) {
      const { entrada, salida } = vec;
      const res = filasDesdePlan(
        entrada.plan as PlanParaFilas,
        { limites: entrada.limites },
        entrada.ajustes,
      );
      expect(res.filas, `decision_plazo[${i}].filas.length`).toHaveLength(salida.filas.length);
      for (const [j, exp] of salida.filas.entries()) {
        const act = res.filas[j];
        expect(act).toBeDefined();
        if (!act) continue;
        expect(act.ticker, `decision_plazo[${i}].filas[${j}].ticker`).toEqual(exp.ticker);
        expect(act.clase, `decision_plazo[${i}].filas[${j}].clase`).toEqual(exp.clase);
        expect(act.motivo, `decision_plazo[${i}].filas[${j}].motivo`).toEqual(exp.motivo);
        expect(
          Math.abs(act.peso - exp.peso),
          `decision_plazo[${i}].filas[${j}].peso`,
        ).toBeLessThanOrEqual(1e-9);
        expect(
          Math.abs((act.estrategico ?? 0) - exp.estrategico),
          `decision_plazo[${i}].filas[${j}].estrategico`,
        ).toBeLessThanOrEqual(1e-9);
      }
      // Los textos son informativos: la paridad se mide en la cantidad y en los datos estructurados.
      expect(res.recortes, `decision_plazo[${i}].recortes.length`).toHaveLength(
        salida.recortes.length,
      );
      expect(res.recortesDetalle, `decision_plazo[${i}].recortesDetalle.length`).toHaveLength(
        salida.recortesDetalle.length,
      );
      for (const [j, exp] of salida.recortesDetalle.entries()) {
        const act = res.recortesDetalle[j];
        expect(act).toBeDefined();
        if (!act) continue;
        const ref = `decision_plazo[${i}].recortesDetalle[${j}]`;
        expect(act.tipo, `${ref}.tipo`).toEqual(exp.tipo);
        expect(act.objetivo, `${ref}.objetivo`).toEqual(exp.objetivo);
        expect(act.grupo, `${ref}.grupo`).toEqual(exp.grupo);
        expect(Math.abs(act.pedido_pp - exp.pedido_pp), `${ref}.pedido_pp`).toBeLessThanOrEqual(
          1e-9,
        );
        expect(
          Math.abs(act.aplicado_pp - exp.aplicado_pp),
          `${ref}.aplicado_pp`,
        ).toBeLessThanOrEqual(1e-9);
        if (exp.limite === null) expect(act.limite, `${ref}.limite`).toBeNull();
        else
          expect(Math.abs((act.limite ?? NaN) - exp.limite), `${ref}.limite`).toBeLessThanOrEqual(
            1e-9,
          );
      }
      // Empates exactos de redondeo: Python redondea la mitad al par y JS hacia arriba (contrato, 0,011).
      const pesosClase = agregarPesosPorClase(res.filas);
      for (const [k, exp] of salida.pesosPorClase.entries()) {
        expect(
          Math.abs((pesosClase[k] ?? NaN) - exp),
          `decision_plazo[${i}].pesosPorClase[${k}]`,
        ).toBeLessThanOrEqual(0.011);
      }
    }
  });
  it("ganancia esperada: 500/500 coinciden (contraInflacion y tarjeta, pesos enteros exactos)", () => {
    expect(gananciaVecs).toHaveLength(500);
    for (const [i, vec] of gananciaVecs.entries()) {
      const { entrada, salida } = vec;
      const contra = evaluarContraInflacion(
        entrada.escenarios as unknown as EscenariosMatriz,
        entrada.w,
        entrada.real as unknown as RealPlan,
        null,
        entrada.fuente,
      );
      for (const [k, exp] of Object.entries(salida.contraInflacion)) {
        cerca((contra as unknown as Record<string, unknown>)[k], exp, `ganancia[${i}].contra.${k}`);
      }
      const g = gananciaEsperada(entrada.aporte, contra, {
        plazoMeses: entrada.plazoMeses,
        justificado: entrada.justificado,
      });
      const act = g as unknown as Record<string, unknown>;
      const exp = salida.ganancia as unknown as Record<string, unknown>;
      // Las dos fracciones crudas se comparan a 1e-9 (coma flotante); el resto, exacto.
      const CRUDAS = ["esperado", "inflacion"];
      for (const k of CRUDAS) cerca(act[k], exp[k], `ganancia[${i}].${k}`);
      expect(sinClaves(act, CRUDAS), `ganancia[${i}]`).toEqual(sinClaves(exp, CRUDAS));
    }
  });

  it("varios brokers: 500/500 coinciden en lista única, costos por broker, elegido y pesos de compra", () => {
    expect(comprasBrokersVecs).toHaveLength(500);
    for (const [i, vec] of comprasBrokersVecs.entries()) {
      const { entrada, salida } = vec;
      const catalogo = conOrdenDeCatalogo(entrada.catalogoCostos as unknown as CatalogoCostos);
      const res = comprasMultibroker(
        entrada.modo as ModoRebalanceo,
        entrada.filas as unknown as FilaAsignacion[],
        entrada.aporte,
        entrada.precios,
        {
          brokers: entrada.brokers,
          principal: entrada.principal,
          planes: entrada.planes,
          planDefecto: entrada.planDefecto,
          catalogoCostos: catalogo,
          comisionesPropias: entrada.comisionesPropias,
          tarifario: entrada.tarifario,
          lotes: entrada.lotes,
          tenencias: entrada.tenencias,
          umbralRebalanceoPp: entrada.umbralRebalanceoPp,
        },
      );
      const { pesosDeCompra: pesosExp, motivoPesosDeCompra: motivoExp, ...esperado } = salida;
      expect(res, `compras_brokers[${i}]`).toEqual(esperado);
      const pesos = pesosDeCompra(
        res.compras.compras,
        entrada.filas as unknown as FilaAsignacion[],
        entrada.aporte,
      );
      expect(pesos.pesos, `compras_brokers[${i}].pesosDeCompra`).toEqual(pesosExp);
      expect(pesos.motivo, `compras_brokers[${i}].motivoPesosDeCompra`).toEqual(motivoExp);
    }
  });
});
