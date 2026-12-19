/**
 * Espejo exacto de `inversor/dominio/cartera/decision_plazo.py` (`filas_desde_plan`) y de
 * `inversor/dominio/planes/decision.py` (`controles_de_riesgo`, `entrada_sin_plan`).
 *
 * Lo que compra «Decidir hoy» en las claves de plazo: el reparto del plan, repartido dentro de cada clase.
 * No usa `construirDetallado` (ni el filtro de tendencia ni la liquidez mínima restada a la letra).
 */

import type { AjusteAsignacion, RecorteDetalle, TipoRecorteDetalle } from "./asignacion";
import type { FilaAsignacion } from "./compras";
import { LIQUIDEZ } from "./compras";
import type { InfraccionPlan } from "./planes";
import { CLASES_RIESGO } from "./riesgo";

/** Las cinco claves reales de «Decidir hoy»: la asignación estratégica y los planes por plazo. */
export type HorizontePlan = "largo" | "moderado_3" | "moderado_6" | "alto_3" | "alto_6";

export const CLAVES_PLAZO: readonly HorizontePlan[] = [
  "moderado_3",
  "moderado_6",
  "alto_3",
  "alto_6",
];

export const MESES_POR_CLAVE: Record<HorizontePlan, 12 | 3 | 6> = {
  largo: 12,
  moderado_3: 3,
  moderado_6: 6,
  alto_3: 3,
  alto_6: 6,
};

export const MOTIVO_SIN_PLAN = "No hay planes generados para este plazo: generalos desde Planes.";

const TOL = 1e-9;
const TOLERANCIA_PISO = 1e-6;
const CLASES_REPARTIDAS = CLASES_RIESGO.filter((c) => c !== "liquidez");
const IDX_LIQUIDEZ = CLASES_RIESGO.indexOf("liquidez");
const TEMAS = ["tecnologia_ia", "energia"] as const;

const NOMBRES: Record<string, string> = {
  mercado_amplio: "Mercado amplio",
  tecnologia_ia: "Tecnología e IA",
  energia: "Energía",
  refugio: "Refugio",
  cripto: "Cripto",
  acciones_ar: "Acciones argentinas",
  bonos_usd: "Bonos en dólares",
  pesos: "Pesos",
  dolares: "Dólares sin invertir",
};

/** Lo mínimo que `filasDesdePlan` necesita de `ctx.planes[clave]`. */
export interface PlanParaFilas {
  clave: string;
  pesos_clase: readonly number[] | null;
  dentro_de_clase: Record<string, Record<string, number>>;
  justificado: boolean;
}

export interface LimitesPerfilPlazo {
  max_deuda_tesoro_ar: number;
  max_por_instrumento: number;
  max_por_tema: number;
  min_liquidez: number;
  banda_clase_pp: number;
  banda_instrumento_pp: number;
}

export interface ResultadoFilasDesdePlan {
  filas: FilaAsignacion[];
  recortes: string[];
  recortesDetalle: RecorteDetalle[];
}

/** Lo que vale para una clave de plazo sin plan en el paquete: liquidez y el motivo; nunca la estrategia. */
export function entradaSinPlan(clave: HorizontePlan): PlanParaFilas & {
  motivo: string;
  origen: "sin_datos";
} {
  return {
    clave,
    pesos_clase: [0, 0, 0, 0, 0, 0, 0, 0, 0, 100],
    dentro_de_clase: {},
    justificado: false,
    motivo: MOTIVO_SIN_PLAN,
    origen: "sin_datos",
  };
}

function detalle(
  tipo: TipoRecorteDetalle,
  objetivo: string,
  pedido: number,
  aplicado: number,
  limite: number | null,
  grupo = "",
): RecorteDetalle {
  return { tipo, objetivo, pedido_pp: pedido, aplicado_pp: aplicado, limite, grupo };
}

function fmt1(x: number): string {
  return x.toFixed(1);
}

function fmtConSigno1(x: number): string {
  return `${x >= 0 ? "+" : "-"}${Math.abs(x).toFixed(1)}`;
}

/** {ticker: q normalizado} de una clase, en orden de ticker (el orden fija la suma y el desempate). */
function partesDe(
  dentro: Record<string, Record<string, number>>,
  clase: string,
): [string, number][] {
  const crudo = Object.entries(dentro[clase] ?? {})
    .filter(([, q]) => Number(q) > 0)
    .map(([t, q]): [string, number] => [t, Number(q)])
    .sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  let total = 0;
  for (const [, q] of crudo) total += q;
  if (!(total > 0)) return [];
  if (Math.abs(total - 1) <= TOL) return crudo;
  return crudo.map(([t, q]): [string, number] => [t, q / total]);
}

interface Reparto {
  orden: string[];
  pesos: Map<string, number>;
  base: Map<string, number>;
  claseDe: Map<string, string>;
  q: Map<string, number>;
  motivos: Map<string, string>;
  recortes: string[];
  detalle: RecorteDetalle[];
}

function armarReparto(plan: PlanParaFilas, w: readonly number[]): Reparto {
  const dentro = plan.dentro_de_clase ?? {};
  const r: Reparto = {
    orden: [],
    pesos: new Map(),
    base: new Map(),
    claseDe: new Map(),
    q: new Map(),
    motivos: new Map(),
    recortes: [],
    detalle: [],
  };
  CLASES_RIESGO.forEach((clase, k) => {
    if (clase === "liquidez") return;
    const wk = w[k] ?? 0;
    const partes = partesDe(dentro, clase);
    if (wk > 0 && partes.length === 0) {
      r.recortes.push(
        `${NOMBRES[clase] ?? clase} ${fmt1(wk)}% no tiene instrumento disponible: ese peso queda en liquidez.`,
      );
      r.detalle.push(detalle("sin_instrumento", clase, wk, 0, null));
    }
    for (const [t, q] of partes) {
      r.orden.push(t);
      r.claseDe.set(t, clase);
      r.q.set(t, q);
      const peso = wk > 0 ? wk * q : 0;
      r.pesos.set(t, peso);
      r.base.set(t, peso);
      r.motivos.set(t, `Peso del plan ${plan.clave}`);
    }
  });
  return r;
}

function tickersDe(r: Reparto, clase: string): string[] {
  return r.orden.filter((t) => r.claseDe.get(t) === clase);
}

function suma(r: Reparto, clases: readonly string[]): number {
  let total = 0;
  for (const t of r.orden) {
    if (clases.includes(r.claseDe.get(t) ?? "")) total += r.pesos.get(t) ?? 0;
  }
  return total;
}

function escalar(r: Reparto, clases: readonly string[], factor: number): void {
  for (const t of r.orden) {
    if (clases.includes(r.claseDe.get(t) ?? "")) r.pesos.set(t, (r.pesos.get(t) ?? 0) * factor);
  }
}

function aplicarAjustes(
  r: Reparto,
  ajustes: readonly AjusteAsignacion[],
  limites: LimitesPerfilPlazo,
  justificado: boolean,
): void {
  const clasesConInstrumento = new Set(r.orden.map((t) => r.claseDe.get(t)));
  const cambiado = new Map<string, number>();
  for (const a of ajustes) {
    const objetivo = a.objetivo;
    const delta = Number(a.delta_pp);
    const grupo = String(a.grupo ?? "");
    const esPesos =
      (r.pesos.has(objetivo) && r.claseDe.get(objetivo) === "pesos") || objetivo === "pesos";
    if (!justificado && !esPesos) {
      r.recortes.push(`Se ignoró un ajuste sobre '${objetivo}': el plan no está justificado hoy.`);
      r.detalle.push(detalle("plan_no_justificado", objetivo, delta, 0, null, grupo));
      continue;
    }
    let banda: number;
    let tipo: TipoRecorteDetalle;
    if (r.pesos.has(objetivo)) {
      banda = limites.banda_instrumento_pp;
      tipo = "banda_instrumento";
    } else if (clasesConInstrumento.has(objetivo)) {
      banda = limites.banda_clase_pp;
      tipo = "banda_clase";
    } else {
      r.recortes.push(`Se ignoró un ajuste sobre '${objetivo}': no está en la cartera.`);
      r.detalle.push(detalle("fuera_de_cartera", objetivo, delta, 0, null, grupo));
      continue;
    }
    const previo = cambiado.get(objetivo) ?? 0;
    const aplicado = Math.max(-banda, Math.min(banda, previo + delta)) - previo;
    if (Math.abs(aplicado - delta) > TOL) {
      r.recortes.push(
        `Ajuste de ${objetivo} recortado de ${fmtConSigno1(delta)} a ${fmtConSigno1(aplicado)} puntos (banda ±${banda}).`,
      );
      r.detalle.push(detalle(tipo, objetivo, delta, aplicado, banda, grupo));
    }
    cambiado.set(objetivo, previo + aplicado);
    const motivo = a.motivo || "Ajuste táctico";
    if (r.pesos.has(objetivo)) {
      r.pesos.set(objetivo, Math.max(0, (r.pesos.get(objetivo) ?? 0) + aplicado));
      r.motivos.set(objetivo, motivo);
    } else {
      for (const t of tickersDe(r, objetivo)) {
        r.pesos.set(t, Math.max(0, (r.pesos.get(t) ?? 0) + aplicado * (r.q.get(t) ?? 0)));
        r.motivos.set(t, motivo);
      }
    }
  }
}

function aplicarLimites(r: Reparto, limites: LimitesPerfilPlazo): void {
  const topeInst = limites.max_por_instrumento;
  for (const t of r.orden) {
    const peso = r.pesos.get(t) ?? 0;
    if (peso > topeInst + TOL) {
      r.recortes.push(`${t} limitado al ${topeInst}% por instrumento.`);
      r.detalle.push(detalle("max_por_instrumento", t, peso, topeInst, topeInst));
      r.pesos.set(t, topeInst);
    }
  }
  for (const tema of TEMAS) {
    const total = suma(r, [tema]);
    if (total > limites.max_por_tema + TOL) {
      r.recortes.push(`${NOMBRES[tema] ?? tema} limitado al ${limites.max_por_tema}% por tema.`);
      r.detalle.push(
        detalle("max_por_tema", tema, total, limites.max_por_tema, limites.max_por_tema),
      );
      escalar(r, [tema], limites.max_por_tema / total);
    }
  }
  const tesoro = suma(r, ["bonos_usd", "pesos"]);
  const topeTesoro = limites.max_deuda_tesoro_ar;
  if (tesoro > topeTesoro + TOL) {
    const exceso = tesoro - topeTesoro;
    const enPesos = suma(r, ["pesos"]);
    r.recortes.push(
      `La deuda del Tesoro argentino no puede superar ${topeTesoro}%: se recortó de ${fmt1(tesoro)}% a ${topeTesoro}%.`,
    );
    r.detalle.push(detalle("max_deuda_tesoro", "bonos_usd+pesos", tesoro, topeTesoro, topeTesoro));
    const recortePesos = Math.min(exceso, enPesos);
    if (recortePesos > 0) escalar(r, ["pesos"], (enPesos - recortePesos) / enPesos);
    if (exceso - recortePesos > TOL) {
      const enBonos = suma(r, ["bonos_usd"]);
      escalar(r, ["bonos_usd"], (enBonos - (exceso - recortePesos)) / enBonos);
    }
  }
}

/**
 * Filas de compra de una clave de plazo, con el mismo formato que `construirDetallado`.
 * Sin `pesos_clase` (sin plan o sin caución) no se propone nada: 100 % liquidez.
 */
export function filasDesdePlan(
  plan: PlanParaFilas,
  perfil: { limites: LimitesPerfilPlazo },
  ajustes: readonly AjusteAsignacion[] = [],
): ResultadoFilasDesdePlan {
  const limites = perfil.limites;
  const w =
    Array.isArray(plan.pesos_clase) && plan.pesos_clase.length === CLASES_RIESGO.length
      ? plan.pesos_clase.map(Number)
      : [0, 0, 0, 0, 0, 0, 0, 0, 0, 100];
  const r = armarReparto(plan, w);
  aplicarAjustes(r, ajustes, limites, Boolean(plan.justificado));
  aplicarLimites(r, limites);

  let resto = 100 - suma(r, CLASES_REPARTIDAS);
  const minimo = limites.min_liquidez;
  if (resto < minimo - TOL) {
    escalar(r, CLASES_REPARTIDAS, (100 - minimo) / (100 - resto));
    r.recortes.push(`Se redujo todo proporcionalmente para dejar ${minimo}% líquido.`);
    resto = minimo;
  }
  const filas: FilaAsignacion[] = [];
  for (const clase of CLASES_REPARTIDAS) {
    for (const t of tickersDe(r, clase)) {
      const peso = r.pesos.get(t) ?? 0;
      if (peso > 0) {
        filas.push({
          ticker: t,
          clase,
          peso,
          estrategico: r.base.get(t) ?? 0,
          motivo: r.motivos.get(t) ?? "",
        });
      }
    }
  }
  filas.push({
    ticker: LIQUIDEZ,
    clase: "pesos",
    peso: Math.max(0, resto),
    estrategico: w[IDX_LIQUIDEZ] ?? 0,
    motivo: "Caución o fondo money market: lo que el plan deja líquido",
  });
  return { filas, recortes: r.recortes, recortesDetalle: r.detalle };
}

/**
 * Controles de piso y de riesgo aceptado de un reparto ya ajustado (la IA puede subir renta variable dentro de su
 * banda). Solo para un plan de plazo justificado: el refugio y `largo` no tienen un tope contra el cual medir.
 */
export function controlesDeRiesgo(
  plan: {
    clave?: string;
    justificado?: boolean;
    piso?: number | null;
    tope?: number | null;
  },
  esperado: number,
  cvar: number,
): InfraccionPlan[] {
  const salida: InfraccionPlan[] = [];
  if (plan.clave === "largo" || !plan.justificado) return salida;
  const piso = plan.piso ?? null;
  const tope = plan.tope ?? null;
  if (piso !== null && esperado < piso - TOLERANCIA_PISO) {
    salida.push({
      clave: "piso",
      valor: esperado,
      limite: piso,
      texto:
        "Con estos ajustes el reparto espera menos que la inflación o que quedarte en liquidez.",
    });
  }
  if (tope !== null && cvar > tope + TOL) {
    salida.push({
      clave: "cvar",
      valor: cvar,
      limite: tope,
      texto: "Con estos ajustes la pérdida en el peor 5 % supera el riesgo aceptado del plan.",
    });
  }
  return salida;
}
