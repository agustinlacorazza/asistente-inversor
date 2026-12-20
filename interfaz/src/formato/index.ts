const MENOS = "\u2212";

const MESES_CORTOS = [
  "ene",
  "feb",
  "mar",
  "abr",
  "may",
  "jun",
  "jul",
  "ago",
  "sep",
  "oct",
  "nov",
  "dic",
] as const;

const MESES_LARGOS = [
  "enero",
  "febrero",
  "marzo",
  "abril",
  "mayo",
  "junio",
  "julio",
  "agosto",
  "septiembre",
  "octubre",
  "noviembre",
  "diciembre",
] as const;

function aNumeroFinito(valor: number | null | undefined): number | null {
  if (valor === null || valor === undefined || !Number.isFinite(valor)) {
    return null;
  }
  return valor;
}

function formatearAbsEs(magnitud: number, decimales: number): string {
  const factor = 10 ** decimales;
  const redondeado = Math.round((magnitud + Number.EPSILON) * factor) / factor;
  const fijo = redondeado.toFixed(decimales);
  const [entero = "0", frac] = fijo.split(".");
  const enteroConMiles = entero.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return frac !== undefined ? `${enteroConMiles},${frac}` : enteroConMiles;
}

function parsearFechaIso(valor: string | Date): { anio: number; mes: number; dia: number } | null {
  if (valor instanceof Date) {
    if (Number.isNaN(valor.getTime())) return null;
    return { anio: valor.getFullYear(), mes: valor.getMonth() + 1, dia: valor.getDate() };
  }
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(valor.trim());
  if (!m) return null;
  return {
    anio: Number(m[1]),
    mes: Number(m[2]),
    dia: Number(m[3]),
  };
}

/**
 * El centinela interno de «no hay dato» que devuelven los formateadores (y que va al CSV). Nunca se muestra: la
 * pantalla lo cambia por `<SinDato />` (DS8).
 */
export const SIN_DATO_INTERNO = "s/d";

export function sinDato(valor: unknown): string {
  if (valor === null || valor === undefined || valor === "") return "s/d";
  return String(valor);
}

export function numero(valor: number | null | undefined, dec = 2): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const redondeado = Number(val.toFixed(dec));
  const efectivo = redondeado === 0 ? 0 : val;
  const prefijo = efectivo < 0 ? MENOS : "";
  return prefijo + formatearAbsEs(Math.abs(efectivo), dec);
}

export function pesos(valor: number | null | undefined): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const dec = Math.abs(val) >= 100 ? 0 : 2;
  const prefijo = val < 0 ? MENOS : "";
  return `${prefijo}$ ${formatearAbsEs(Math.abs(val), dec)}`;
}

/** Pesos enteros con signo explícito: «+$ 25.000», «−$ 12.000»; el cero (o lo que redondea a cero) es «$ 0». */
export function pesosConSigno(valor: number | null | undefined): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const entero = Math.round(Math.abs(val));
  if (entero === 0) return "$ 0";
  return `${val < 0 ? MENOS : "+"}$ ${formatearAbsEs(entero, 0)}`;
}

/**
 * Pesos en formato compacto (G24 §1.3): «$ 1,12 M», «$ 845 mil», «−$ 1,12 M». Debajo de 1.000 queda completo.
 * Con `signo` el positivo lleva «+». El cero y lo que redondea a cero es «$ 0».
 */
export function pesosCompacto(
  valor: number | null | undefined,
  opciones: { signo?: boolean } = {},
): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const n = Math.round(Math.abs(val));
  if (n === 0) return "$ 0";
  const prefijo = val < 0 ? MENOS : opciones.signo ? "+" : "";
  if (n < 1_000) return `${prefijo}$ ${formatearAbsEs(n, 0)}`;
  const millones = Math.round((n / 1_000_000) * 100) / 100;
  if (n >= 999_500) {
    // De 1.000 millones para arriba (o lo que redondea a eso) no se muestran decimales.
    const cuerpo =
      millones >= 1_000
        ? formatearAbsEs(Math.round(n / 1_000_000), 0)
        : formatearAbsEs(millones, 2);
    return `${prefijo}$ ${cuerpo} M`;
  }
  const miles = n / 1_000;
  const dec = Math.round(miles * 10) / 10 >= 100 ? 0 : 1;
  const redondeado = dec === 0 ? Math.round(miles) : Math.round(miles * 10) / 10;
  const cuerpo = Number.isInteger(redondeado)
    ? formatearAbsEs(redondeado, 0)
    : formatearAbsEs(redondeado, 1);
  return `${prefijo}$ ${cuerpo} mil`;
}

/** El mismo monto dicho en palabras para lectores de pantalla: «menos 1.124.444 pesos» (sin «$» ni «−»). */
export function pesosEnPalabras(
  valor: number | null | undefined,
  opciones: { signo?: boolean } = {},
): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "sin dato";
  const n = Math.round(Math.abs(val));
  if (n === 0) return "0 pesos";
  const prefijo = val < 0 ? "menos " : opciones.signo ? "más " : "";
  return `${prefijo}${formatearAbsEs(n, 0)} pesos`;
}

export function dolares(valor: number | null | undefined): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const dec = Math.abs(val) >= 100 ? 0 : 2;
  const prefijo = val < 0 ? MENOS : "";
  return `${prefijo}US$ ${formatearAbsEs(Math.abs(val), dec)}`;
}

export function porcentaje(valor: number | null | undefined, dec = 1): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const porc = 100 * val;
  const redondeado = Number(porc.toFixed(dec));
  const efectivo = redondeado === 0 ? 0 : porc;
  const prefijo = efectivo < 0 ? MENOS : "";
  return `${prefijo}${formatearAbsEs(Math.abs(efectivo), dec)}%`;
}

export function variacion(valor: number | null | undefined, dec = 1): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const porc = 100 * val;
  const redondeado = Number(porc.toFixed(dec));
  const efectivo = redondeado === 0 ? 0 : porc;
  const prefijo = efectivo > 0 ? "+" : efectivo < 0 ? MENOS : "";
  return `${prefijo}${formatearAbsEs(Math.abs(efectivo), dec)}%`;
}

/**
 * El porcentaje dicho en palabras para lectores de pantalla (G24 A4): «más 2,5 por ciento», «menos 0,8 por ciento»;
 * sin «%» ni «−». Con `signo`, el positivo lleva «más».
 */
export function porcentajeEnPalabras(
  valor: number | null | undefined,
  opciones: { dec?: number; signo?: boolean } = {},
): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "sin dato";
  const dec = opciones.dec ?? 1;
  const porc = 100 * val;
  const redondeado = Number(porc.toFixed(dec));
  const efectivo = redondeado === 0 ? 0 : porc;
  const prefijo = efectivo < 0 ? "menos " : opciones.signo && efectivo > 0 ? "más " : "";
  return `${prefijo}${formatearAbsEs(Math.abs(efectivo), dec)} por ciento`;
}

export function pp(valor: number | null | undefined): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const dec = Math.abs(val - Math.round(val)) < 1e-9 ? 0 : 1;
  const redondeado = Number(val.toFixed(dec));
  const efectivo = redondeado === 0 ? 0 : val;
  const prefijo = efectivo > 0 ? "+" : efectivo < 0 ? MENOS : "";
  return `${prefijo}${formatearAbsEs(Math.abs(efectivo), dec)} pp`;
}

export function grande(valor: number | null | undefined): string {
  const val = aNumeroFinito(valor);
  if (val === null) return "s/d";
  const prefijo = val < 0 ? MENOS : "";
  const mag = Math.abs(val);
  if (mag >= 1_000_000) {
    const esc = mag / 1_000_000;
    const dec = Math.abs(esc - Math.round(esc)) < 1e-9 ? 0 : 1;
    return `${prefijo}${formatearAbsEs(esc, dec)} M`;
  }
  if (mag >= 1_000) {
    const esc = mag / 1_000;
    const dec = Math.abs(esc - Math.round(esc)) < 1e-9 ? 0 : 1;
    return `${prefijo}${formatearAbsEs(esc, dec)} mil`;
  }
  return numero(val, 0);
}

export function fechaCorta(valor: string | Date | null | undefined): string {
  if (valor === null || valor === undefined) return "s/d";
  const p = parsearFechaIso(valor);
  if (!p) return "s/d";
  const nombreMes = MESES_CORTOS[p.mes - 1];
  if (!nombreMes) return "s/d";
  return `${p.dia} ${nombreMes} ${p.anio}`;
}

/** «18 dic»; con año solo si es de otro año que el de referencia (por defecto, el año actual): «18 dic 2025». */
export function fechaDiaMes(
  valor: string | Date | null | undefined,
  anioReferencia: number = new Date().getFullYear(),
): string {
  if (valor === null || valor === undefined) return "s/d";
  const p = parsearFechaIso(valor);
  if (!p) return "s/d";
  const nombreMes = MESES_CORTOS[p.mes - 1];
  if (!nombreMes) return "s/d";
  return p.anio === anioReferencia ? `${p.dia} ${nombreMes}` : `${p.dia} ${nombreMes} ${p.anio}`;
}

export function fechaNumerica(valor: string | Date | null | undefined): string {
  if (valor === null || valor === undefined) return "s/d";
  const p = parsearFechaIso(valor);
  if (!p) return "s/d";
  return `${String(p.dia).padStart(2, "0")}/${String(p.mes).padStart(2, "0")}/${String(p.anio).padStart(4, "0")}`;
}

export function mes(valor: string | Date | null | undefined): string {
  if (valor === null || valor === undefined) return "s/d";
  const p = parsearFechaIso(valor);
  if (!p) return "s/d";
  const nombreMes = MESES_LARGOS[p.mes - 1];
  if (!nombreMes) return "s/d";
  return `${nombreMes} de ${p.anio}`;
}

export function parsearMontoArs(texto: string): number | null {
  const limpio = texto.replace(/[$US\s\u2212-]/g, "").trim();
  if (!limpio) return null;
  const negativo = /[\u2212-]/.test(texto);
  let normalizado = limpio;
  if (normalizado.includes(",")) {
    normalizado = normalizado.replace(/\./g, "").replace(",", ".");
  } else {
    const puntos = (normalizado.match(/\./g) ?? []).length;
    if (puntos > 1 || (puntos === 1 && /\.\d{3}$/.test(normalizado))) {
      normalizado = normalizado.replace(/\./g, "");
    }
  }
  const num = Number(normalizado);
  if (!Number.isFinite(num)) return null;
  return negativo ? -num : num;
}

export { nombreCortoBroker } from "./brokers";
