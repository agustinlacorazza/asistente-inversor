/**
 * Espejo de `inversor/dominio/planes/ganancia.py` (G24, sección D del diseño): la ganancia esperada del aporte, en pesos
 * y por encima de la inflación. Todo rendimiento es real. La cifra es del aporte y usa los pesos de lo que realmente se
 * compra (OG-1), no los pesos objetivo del plan.
 *
 * Redondeo: mitad al par; las fracciones entran con 8 decimales (`toFixed(8)`); ganancia, rango y equivalente nominal
 * se calculan siempre desde la fracción sin redondear (`aporte × fracción`) y salen en pesos enteros; un cero nunca
 * lleva signo.
 */

import { LIQUIDEZ, type FilaAsignacion } from "./compras";
import { Dec } from "./decimal";
import {
  divMitadPar,
  esFinito,
  fraccionAEntero8,
  pesosDeProducto,
  pesosNominales,
} from "./redondeo";
import type { ResultadoReal } from "./contraInflacion";
import { CLASES_RIESGO } from "./riesgo";

export type MotivoSdGanancia =
  | "sin_aporte"
  | "sin_plan"
  | "sin_inflacion_esperada"
  | "sin_escenarios"
  | "dato_no_finito"
  | "rebalanceo_con_ventas"
  | "sin_pesos_de_compra";

/** Textos de respaldo (los mismos que Python); la pantalla pone los suyos desde `textos/`. */
export const MOTIVOS_GANANCIA: Readonly<Record<MotivoSdGanancia, string>> = {
  sin_aporte: "Ingresá un aporte.",
  sin_plan: "No hay plan generado para este plazo.",
  sin_inflacion_esperada:
    "Sin inflación esperada para este plazo: no se puede medir contra la inflación.",
  sin_escenarios: "No hay escenarios en pesos reales para este plazo.",
  dato_no_finito: "El cálculo dio un valor que no se puede mostrar.",
  rebalanceo_con_ventas:
    "Con ventas, la ganancia del aporte no se puede separar de lo que se vende.",
  sin_pesos_de_compra: "No se pudo calcular qué se compra con este aporte.",
};

export interface GananciaSd {
  estado: "sd";
  motivo: MotivoSdGanancia;
  motivoTexto: string;
  aporteArs: string | null;
  plazoMeses: number | null;
}

export interface GananciaOk {
  estado: "ok";
  motivo: null;
  motivoTexto: null;
  /** El aporte con 2 decimales. */
  aporteArs: string;
  plazoMeses: number | null;
  /** Pesos enteros: `aporte × esperado`. */
  gananciaArs: number;
  /** «ganancia» solo si es positiva y el plan está justificado; si no, «resultado» (I-G7). */
  titulo: "ganancia" | "resultado";
  /** Según la ganancia ya redondeada. */
  comparacion: "por_encima" | "por_debajo" | "igual";
  /** Siempre neutral: sin verde ni rojo. */
  tono: "neutral";
  /** La fracción cruda. */
  esperado: number;
  rango: { p10Ars: number; p90Ars: number; estimado: boolean } | null;
  promedioFueraDeRango: boolean;
  nominal: { gananciaArs: number; p10Ars: number | null; p90Ars: number | null } | null;
  soloInflacionArs: number | null;
  inflacion: number | null;
  fuenteInflacion: string | null;
  supuesto: string | null;
  liquidez: { solaArs: number; repartoSumaArs: number } | null;
  fechaPaquete: string | null;
  justificado: boolean;
  baseDePesos: "compra";
}

export type GananciaEsperada = GananciaSd | GananciaOk;

/** `Dec` de un aporte; texto vacío o inválido es 0 (sin aporte). */
export function aporteADec(aporte: Dec | string | number | null | undefined): Dec {
  if (aporte === null || aporte === undefined) return Dec.CERO;
  if (typeof aporte === "string" && aporte.trim() === "") return Dec.CERO;
  try {
    return Dec.from(typeof aporte === "string" ? aporte.trim() : aporte);
  } catch {
    return Dec.CERO;
  }
}

/**
 * El reparto por clase (puntos porcentuales, orden de `CLASES_RIESGO`) de lo que **realmente se compra** (OG-1).
 * La liquidez es el residual: lo no invertido (sobrante por unidades, plata sin precio y costos) queda en liquidez.
 * Con ventas en la lista la cifra del aporte no se puede separar: `pesos` es `null` y viene el motivo.
 */
export function pesosDeCompra(
  items: readonly { ticker: string; monto: string; lado?: string | null }[],
  filas: readonly Pick<FilaAsignacion, "ticker" | "clase">[],
  aporte: Dec | string | number,
): { pesos: number[] | null; motivo: MotivoSdGanancia | null } {
  const aporteDec = aporteADec(aporte);
  if (aporteDec.lte(Dec.CERO)) return { pesos: null, motivo: "sin_aporte" };
  const claseDeTk = new Map<string, string>();
  for (const f of filas) claseDeTk.set(f.ticker, f.ticker === LIQUIDEZ ? "liquidez" : f.clase);
  const invertido = new Map<string, Dec>();
  for (const it of items) {
    const monto = Dec.from(it.monto).abs();
    if (monto.lte(Dec.CERO)) continue;
    if ((it.lado || "compra") === "venta") return { pesos: null, motivo: "rebalanceo_con_ventas" };
    if (it.ticker === LIQUIDEZ) continue;
    const clase = claseDeTk.get(it.ticker);
    if (clase === undefined) return { pesos: null, motivo: "sin_pesos_de_compra" };
    invertido.set(clase, (invertido.get(clase) ?? Dec.CERO).add(monto));
  }
  const pesos = new Map<string, Dec>();
  for (const [clase, monto] of invertido) {
    // monto / aporte × 100 a 6 decimales, mitad al par (exacto, sin pasar por un cociente redondeado).
    const n = divMitadPar(monto.raw * 100n * 10n ** 6n, aporteDec.raw);
    pesos.set(clase, Dec.fromRaw(n * 10n ** 6n));
  }
  pesos.delete("liquidez");
  let resto = Dec.CIEN;
  for (const p of pesos.values()) resto = resto.sub(p);
  if (resto.lt(Dec.CERO)) return { pesos: null, motivo: "sin_pesos_de_compra" };
  pesos.set("liquidez", resto);
  return {
    pesos: CLASES_RIESGO.map((c) => Number((pesos.get(c) ?? Dec.CERO).toFixed(6))),
    motivo: null,
  };
}

function sd(
  motivo: MotivoSdGanancia,
  aporteArs: string | null,
  plazoMeses: number | null,
): GananciaSd {
  return { estado: "sd", motivo, motivoTexto: MOTIVOS_GANANCIA[motivo], aporteArs, plazoMeses };
}

/** Ausente (`null`) es «s/d» de ese dato; presente pero `NaN` o infinito es un cálculo roto. */
function presenteNoFinito(v: number | null | undefined): boolean {
  return v !== null && v !== undefined && !esFinito(v);
}

export interface OpcionesGanancia {
  plazoMeses: number | null;
  justificado?: boolean;
  /** El motivo cuando `contra` es `null` por otra cosa que la falta de escenarios (por ejemplo, ventas). */
  motivoSd?: MotivoSdGanancia | null;
  fechaPaquete?: string | null;
}

/**
 * La tarjeta «Ganancia esperada»: titular, rango del 80 %, equivalente nominal y lo que suma sobre la liquidez.
 * `contra` es `evaluarContraInflacion` con los pesos **de la compra**; `null` si no se pudo.
 */
export function gananciaEsperada(
  aporte: Dec | string | number | null | undefined,
  contra: ResultadoReal | null,
  opciones: OpcionesGanancia,
): GananciaEsperada {
  const { plazoMeses, justificado = true, motivoSd = null, fechaPaquete = null } = opciones;
  const A = aporteADec(aporte);
  if (A.lte(Dec.CERO)) return sd("sin_aporte", null, plazoMeses);
  const textoAporte = A.toFixed(2);
  if (contra === null) {
    return sd(
      motivoSd ?? (plazoMeses === null ? "sin_plan" : "sin_escenarios"),
      textoAporte,
      plazoMeses,
    );
  }
  const { inflacion, p10, p90, liquidez } = contra;
  if (
    !esFinito(contra.esperado) ||
    [inflacion, p10, p90, liquidez].some((v) => presenteNoFinito(v))
  ) {
    return sd("dato_no_finito", textoAporte, plazoMeses);
  }
  if (!esFinito(inflacion) && !contra.enPesosReales) {
    return sd("sin_inflacion_esperada", textoAporte, plazoMeses);
  }

  const e8 = fraccionAEntero8(contra.esperado);
  const gananciaArs = pesosDeProducto(A, e8);
  const i8 = esFinito(inflacion) ? fraccionAEntero8(inflacion) : null;
  const rangoOk = esFinito(p10) && esFinito(p90);
  const d10 = rangoOk ? fraccionAEntero8(p10) : null;
  const d90 = rangoOk ? fraccionAEntero8(p90) : null;
  const l8 = esFinito(liquidez) ? fraccionAEntero8(liquidez) : null;
  const nominal = (x8: bigint): number | null => (i8 === null ? null : pesosNominales(A, x8, i8));

  return {
    estado: "ok",
    motivo: null,
    motivoTexto: null,
    aporteArs: textoAporte,
    plazoMeses,
    gananciaArs,
    titulo: gananciaArs > 0 && justificado ? "ganancia" : "resultado",
    comparacion: gananciaArs > 0 ? "por_encima" : gananciaArs < 0 ? "por_debajo" : "igual",
    tono: "neutral",
    esperado: contra.esperado,
    rango:
      d10 !== null && d90 !== null
        ? {
            p10Ars: pesosDeProducto(A, d10),
            p90Ars: pesosDeProducto(A, d90),
            estimado: Boolean(contra.rangoEstimado),
          }
        : null,
    promedioFueraDeRango: Boolean(
      rangoOk && (contra.esperado < (p10 as number) || contra.esperado > (p90 as number)),
    ),
    nominal:
      i8 !== null
        ? {
            gananciaArs: nominal(e8) as number,
            p10Ars: d10 !== null ? nominal(d10) : null,
            p90Ars: d90 !== null ? nominal(d90) : null,
          }
        : null,
    soloInflacionArs: i8 !== null ? pesosDeProducto(A, i8) : null,
    inflacion: esFinito(inflacion) ? inflacion : null,
    fuenteInflacion: contra.fuente ?? null,
    supuesto: contra.supuesto ?? null,
    liquidez:
      l8 !== null
        ? { solaArs: pesosDeProducto(A, l8), repartoSumaArs: pesosDeProducto(A, e8 - l8) }
        : null,
    fechaPaquete,
    justificado: Boolean(justificado),
    baseDePesos: "compra",
  };
}
