/**
 * Qué avisos del Economista (G23 O6 a O13) corresponden a lo que hay en pantalla. Es lógica pura: la pantalla solo
 * los dibuja. Ningún aviso cambia un número.
 */

import { fechaCorta } from "../../formato";
import { CLASES_RIESGO, type PlanContexto, type ResultadoDecision } from "../../motor";
import { diasEntre } from "./fechas";

/** Más de esta cantidad de días, el paquete de planes se considera viejo (O11). */
export const DIAS_PAQUETE_VIEJO = 7;
/** A 3 meses, con tanta liquidez como esta (en %), se explica por qué (O8, punto 4). */
export const LIQUIDEZ_ALTA_PP = 30;

export interface EventoVencimiento {
  ticker: string;
  fecha: string;
  texto: string;
}

export interface AvisosResultado {
  dolares: boolean;
  /** Hay letras o bonos CER en la compra: «no garantizado» y sus vencimientos. */
  noGarantizado: boolean;
  vencimientos: EventoVencimiento[];
  /** Días del paquete cuando pasan el umbral. */
  paqueteViejoDias: number | null;
  liquidezAltaTresMeses: boolean;
  /** La chance de perderle a la inflación y el máximo del perfil, cuando la primera lo pasa (G29). */
  chanceSobreMaximo: { chance: number; maximo: number } | null;
  /** Meses en los que se repartió el costo, cuando son más que el plazo del plan (G29). */
  costoRepartidoMeses: number | null;
  infracciones: string[];
}

const INDICE_LIQUIDEZ = CLASES_RIESGO.indexOf("liquidez");

export function calcularAvisos(
  resultado: ResultadoDecision | null,
  plan: PlanContexto | undefined,
  plazoMeses: number,
  hoy: string,
): AvisosResultado {
  const vacio: AvisosResultado = {
    dolares: false,
    noGarantizado: false,
    vencimientos: [],
    paqueteViejoDias: null,
    liquidezAltaTresMeses: false,
    chanceSobreMaximo: null,
    costoRepartidoMeses: null,
    infracciones: [],
  };
  if (!plan) return vacio;

  const dias = diasEntre(plan.procedencia?.fecha_paquete, hoy);
  const paqueteViejoDias = dias !== null && dias > DIAS_PAQUETE_VIEJO ? dias : null;
  if (!resultado) return { ...vacio, dolares: plan.mundo === "dolares", paqueteViejoDias };

  const comprados = new Set(
    resultado.compras.compras.filter((c) => Number(c.monto || 0) > 0).map((c) => c.ticker),
  );
  const tickersPesos = resultado.filas
    .filter((f) => f.clase === "pesos" && comprados.has(f.ticker))
    .map((f) => f.ticker);
  const vencimientos = tickersPesos.flatMap((ticker) =>
    (plan.calendario?.[ticker] ?? []).map((e) => ({ ticker, fecha: e.fecha, texto: e.texto })),
  );
  vencimientos.sort((a, b) => a.fecha.localeCompare(b.fecha) || a.ticker.localeCompare(b.ticker));

  const liquidezPp = resultado.pesosPorClase[INDICE_LIQUIDEZ] ?? 0;
  const chance = resultado.contraInflacion?.probPerder;
  const maximo = plan.prob_max;
  const pasaElMaximo =
    plan.justificado !== false &&
    chance !== undefined &&
    maximo !== undefined &&
    maximo !== null &&
    chance > maximo + 1e-9;
  const tenencia = plan.tenencia_costo_meses;
  return {
    chanceSobreMaximo: pasaElMaximo ? { chance, maximo } : null,
    costoRepartidoMeses: tenencia && plazoMeses < tenencia ? tenencia : null,
    dolares: plan.mundo === "dolares",
    noGarantizado: tickersPesos.length > 0,
    vencimientos,
    paqueteViejoDias,
    liquidezAltaTresMeses: plazoMeses === 3 && liquidezPp >= LIQUIDEZ_ALTA_PP,
    infracciones: resultado.infracciones.map((i) => i.texto),
  };
}

export function textoVencimiento(e: EventoVencimiento): string {
  return `${fechaCorta(e.fecha)}: ${e.texto}`;
}
