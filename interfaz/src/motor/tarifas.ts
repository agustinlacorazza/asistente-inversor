/**
 * Espejo de `inversor/dominio/costos/tarifas.py` (G24, B5): precedencia de tarifas por campo y tramos por volumen.
 * Orden, de mayor a menor: `propia` (la cargó la persona), `tarifario` (el último bajado y validado, lo entrega G25) y
 * `catalogo` (`comisiones.json`). Es por campo y un valor `null` no pisa a nada.
 */

import { Dec } from "./decimal";

export const ORIGEN_PROPIA = "propia";
export const ORIGEN_TARIFARIO = "tarifario";
export const ORIGEN_CATALOGO = "catalogo";
export const ORIGEN_MIXTA = "mixta";

export type OrigenTarifa = "propia" | "tarifario" | "catalogo";

export const CAMPO_TRAMOS = "comision_tramos";
export const AVISO_TRAMOS_SIN_DESDE = "tramos_sin_desde";
export const AVISO_TRAMOS_NO_DECRECIENTES = "tramos_no_decrecientes";

/** Una fila de comisión cargada por la persona o bajada de un tarifario (`valor` es una lista en `comision_tramos`). */
export interface FilaTarifa {
  broker: string;
  plan: string;
  clase: string;
  campo: string;
  valor: unknown;
  /** Fecha de lectura (tarifario). */
  fecha?: string | null;
  /** Fecha desde la que rige lo que cargó la persona. */
  desde?: string | null;
}

/** Qué pasa con la tarifa bajada de un broker (`ctx.comisiones.tarifario_estado`, G25): de cuándo es y si hay avisos. */
export interface ResumenTarifarioBroker {
  estado: "usada" | "vieja" | "vencida" | "sin_lectura" | "no_legible";
  fecha_lectura: string | null;
  antiguedad_dias: number | null;
  vigente_desde: string | null;
  /** Bull: los valores son orientativos (no aclara si incluyen IVA ni derechos). */
  orientativo: boolean;
  procedencia: string | null;
  /** Hay una lectura nueva retenida que espera confirmación: mientras tanto se usa la anterior. */
  retenida: boolean;
  avisos: string[];
}

export interface CapaTarifa {
  origen: OrigenTarifa;
  filas: readonly FilaTarifa[];
}

export interface OrigenCampo {
  origen: OrigenTarifa;
  fecha: string | null;
  tramo: boolean;
}

export interface TramoElegido {
  comisionPct: Dec | null;
  aviso: string | null;
}

/** Las capas en orden de precedencia (propias primero). `comisiones.json` es la base, no una capa. */
export function capas(
  propias: readonly FilaTarifa[] = [],
  tarifario: readonly FilaTarifa[] = [],
): CapaTarifa[] {
  return [
    { origen: ORIGEN_PROPIA, filas: propias },
    { origen: ORIGEN_TARIFARIO, filas: tarifario },
  ];
}

function aDecimalSeguro(valor: unknown): Dec | null {
  if (valor === null || valor === undefined || typeof valor === "boolean") return null;
  if (valor instanceof Dec) return valor;
  try {
    return Dec.from(String(valor));
  } catch {
    return null;
  }
}

function esMapa(x: unknown): x is Record<string, unknown> {
  return typeof x === "object" && x !== null && !Array.isArray(x);
}

/**
 * El tramo con el `desde` más chico, sin importar el orden en que llegaron (conservador para un aporte chico).
 * Con varios tramos y alguno sin `desde` no se sabe cuál es el de menor volumen: sin dato, no se adivina.
 * Si el de menor volumen es más barato que uno de mayor volumen se usa igual y se avisa.
 */
export function tramoMenorVolumen(tramos: readonly unknown[] | null | undefined): TramoElegido {
  const validos = (tramos ?? []).filter(esMapa);
  if (validos.length === 0) return { comisionPct: null, aviso: AVISO_TRAMOS_SIN_DESDE };
  const desdes = validos.map((t) => aDecimalSeguro(t.desde));
  if (validos.length > 1 && desdes.some((d) => d === null)) {
    return { comisionPct: null, aviso: AVISO_TRAMOS_SIN_DESDE };
  }
  const ordenados = validos
    .map((tramo, i) => ({ tramo, desde: desdes[i] ?? Dec.CERO, i }))
    .sort((a, b) => a.desde.cmp(b.desde) || a.i - b.i);
  const primero = aDecimalSeguro(ordenados[0]?.tramo.comision_pct);
  if (primero === null) return { comisionPct: null, aviso: null };
  let aviso: string | null = null;
  let anterior = primero;
  for (const { tramo } of ordenados.slice(1)) {
    const pct = aDecimalSeguro(tramo.comision_pct);
    if (pct !== null) {
      if (pct.gt(anterior)) aviso = AVISO_TRAMOS_NO_DECRECIENTES;
      anterior = pct;
    }
  }
  return { comisionPct: primero, aviso };
}

function fechaDe(fila: FilaTarifa): string | null {
  const crudo = fila.fecha || fila.desde;
  return crudo ? String(crudo) : null;
}

/**
 * Combina `base` (`comisiones.json`) con las capas, por campo. Devuelve el arancel y el origen de cada campo.
 * Las capas vienen de mayor a menor precedencia; dentro de una capa la última fila de un campo gana. Un valor `null`
 * no pisa. Un campo `comision_tramos` fija `comision_pct` con el tramo de menor volumen; si no se puede, deja
 * `comision_pct` en `null` y el motivo en `tramos_aviso`.
 */
export function resolverArancel(
  base: Readonly<Record<string, unknown>>,
  capasTarifa: readonly CapaTarifa[],
  broker: string,
  plan: string,
  clase: string,
): { arancel: Record<string, unknown>; origen: Record<string, OrigenCampo> } {
  const arancel: Record<string, unknown> = { ...base };
  const origen: Record<string, OrigenCampo> = {};
  for (const k of Object.keys(arancel))
    origen[k] = { origen: ORIGEN_CATALOGO, fecha: null, tramo: false };
  const tramosBase = base[CAMPO_TRAMOS];
  if (
    Array.isArray(tramosBase) &&
    tramosBase.length > 0 &&
    (arancel.comision_pct ?? null) === null
  ) {
    const elegido = tramoMenorVolumen(tramosBase);
    arancel.comision_pct = elegido.comisionPct;
    arancel.tramos_aviso = elegido.aviso;
    origen.comision_pct = { origen: ORIGEN_CATALOGO, fecha: null, tramo: true };
  }
  for (const capa of [...capasTarifa].reverse()) {
    for (const fila of capa.filas) {
      if (fila.broker !== broker || fila.plan !== plan || fila.clase !== clase) continue;
      const valor = fila.valor;
      if (valor === null || valor === undefined) continue;
      const fecha = fechaDe(fila);
      if (fila.campo === CAMPO_TRAMOS) {
        const elegido = tramoMenorVolumen(Array.isArray(valor) ? valor : []);
        arancel.comision_pct = elegido.comisionPct;
        arancel.tramos_aviso = elegido.aviso;
        origen.comision_pct = { origen: capa.origen, fecha, tramo: true };
        continue;
      }
      arancel[fila.campo] = valor;
      origen[fila.campo] = { origen: capa.origen, fecha, tramo: false };
    }
  }
  return { arancel, origen };
}

/** `2026-12-19` → `19/12/2026`; algo que no es una fecha ISO se devuelve tal cual. */
export function etiquetaFecha(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const f = fechaIso(iso);
  if (f === null) return String(iso);
  const [a, m, d] = f.split("-");
  return `${d}/${m}/${a}`;
}

/** Los primeros 10 caracteres como fecha ISO válida (`aaaa-mm-dd`), o `null`. */
export function fechaIso(texto: string | null | undefined): string | null {
  if (!texto) return null;
  const t = String(texto).slice(0, 10);
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(t);
  if (!m) return null;
  const f = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])));
  const ok =
    f.getUTCFullYear() === Number(m[1]) &&
    f.getUTCMonth() === Number(m[2]) - 1 &&
    f.getUTCDate() === Number(m[3]);
  return ok ? t : null;
}
