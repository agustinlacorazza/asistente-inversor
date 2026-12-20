/**
 * Fechas de la pantalla de fuentes. Todo se calcula en la zona de Buenos Aires
 * (`America/Argentina/Buenos_Aires`), nunca con la hora del navegador.
 */

import { TEXTOS } from "../../../textos";

const ZONA = "America/Argentina/Buenos_Aires";
const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];

const formateador = new Intl.DateTimeFormat("en-GB", {
  timeZone: ZONA,
  year: "numeric",
  month: "numeric",
  day: "numeric",
  hour: "numeric",
  minute: "numeric",
  hourCycle: "h23",
});

interface PartesBA {
  anio: number;
  mes: number;
  dia: number;
  hora: number;
  minuto: number;
}

export function partesBA(valor: string | Date): PartesBA | null {
  const fecha = valor instanceof Date ? valor : new Date(valor);
  if (Number.isNaN(fecha.getTime())) return null;
  const partes: Record<string, number> = {};
  for (const p of formateador.formatToParts(fecha)) {
    if (p.type !== "literal") partes[p.type] = Number(p.value);
  }
  return {
    anio: partes.year ?? 0,
    mes: partes.month ?? 1,
    dia: partes.day ?? 1,
    hora: partes.hour ?? 0,
    minuto: partes.minute ?? 0,
  };
}

/** Número de día (sin horas) para comparar «hoy» y «ayer» en hora de Buenos Aires. */
function numeroDeDia(p: PartesBA): number {
  return Math.round(Date.UTC(p.anio, p.mes - 1, p.dia) / 86_400_000);
}

/** «hoy», «ayer» o la cantidad de días de diferencia (negativa si es futuro). */
export function diasDeDiferencia(valor: string | Date, ahora: Date): number | null {
  const a = partesBA(valor);
  const b = partesBA(ahora);
  if (!a || !b) return null;
  return numeroDeDia(b) - numeroDeDia(a);
}

/** «17 dic»; con año si es de otro año que `ahora`: «17 dic 2025». */
export function fechaCortaBA(valor: string | Date, ahora: Date): string {
  const p = partesBA(valor);
  const ref = partesBA(ahora);
  if (!p || !ref) return TEXTOS.estados.sinDato;
  const base = `${p.dia} ${MESES[p.mes - 1] ?? ""}`;
  return p.anio === ref.anio ? base : `${base} ${p.anio}`;
}

/** «19 dic, 14:32». */
export function fechaHoraBA(valor: string | Date, ahora: Date): string {
  const p = partesBA(valor);
  if (!p) return TEXTOS.estados.sinDato;
  const hh = String(p.hora).padStart(2, "0");
  const mm = String(p.minuto).padStart(2, "0");
  return `${fechaCortaBA(valor, ahora)}, ${hh}:${mm}`;
}
