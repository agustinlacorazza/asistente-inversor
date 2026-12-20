import { fechaNumerica, SIN_DATO_INTERNO } from "../../../formato";
import { TEXTOS } from "../../../textos";
import type { PropiedadesChip } from "../../../ui";
import type { ResultadoLecturaTarifa, TarifarioBroker } from "./tipos";

const T = TEXTOS.tarifas;

type Tono = NonNullable<PropiedadesChip["tono"]>;

/** El chip de cada estado: siempre ícono + texto (el tono solo refuerza). ✓ usada, ⚠ vieja, ✕ no legible, — sin lectura. */
export function chipDeEstado(estado: TarifarioBroker["estado"]): { tono: Tono; texto: string } {
  switch (estado) {
    case "usada":
      return { tono: "positivo", texto: T.estados.usada };
    case "vieja":
      return { tono: "cautela", texto: T.estados.vieja };
    case "vencida":
      return { tono: "negativo", texto: T.estados.vencida };
    case "no_legible":
      return { tono: "negativo", texto: T.estados.no_legible };
    default:
      return { tono: "neutral", texto: T.estados.sin_lectura };
  }
}

/** Fecha `dd/mm/aaaa` o «Sin dato»: nunca «s/d» en estas pantallas. */
export function fechaODeSinDato(iso: string | null | undefined): string {
  const f = fechaNumerica(iso ?? null);
  return f === SIN_DATO_INTERNO ? T.sinDato : f;
}

/** El motivo de «no legible» sin jerga: si la API trae términos técnicos, se usa la frase en llano del broker. */
export function motivoLegible(b: TarifarioBroker): string {
  const crudo = b.motivo_no_legible ?? "";
  if (!crudo) return T.sinMotivo;
  return T.jergaDeMotivo.test(crudo) ? (T.motivosNoLegible[b.broker] ?? T.sinMotivo) : crudo;
}

/** Las líneas de detalle de un broker, en orden: tarifa, vigencia, antigüedad y orientativo, o «Sin dato» con el motivo. */
export function lineasDeBroker(b: TarifarioBroker): string[] {
  if (b.estado === "no_legible") {
    return [`${T.sinDato}: ${motivoLegible(b)}`, T.cargarVos];
  }
  if (b.estado === "vencida") {
    return [`${T.sinDato}: ${b.motivo ?? T.sinLectura}`];
  }
  if (b.estado === "sin_lectura" || !b.tarifa) {
    return [b.motivo ? `${b.motivo.charAt(0).toUpperCase()}${b.motivo.slice(1)}.` : T.sinLectura];
  }
  const t = b.tarifa;
  const base = T.lecturaDe(fechaODeSinDato(t.fecha_lectura));
  const lineas = [
    t.vigente_desde ? `${base} · ${T.vigenteDesde(fechaODeSinDato(t.vigente_desde))}` : base,
  ];
  if (b.estado === "vieja" && t.antiguedad_dias) lineas.push(T.hacePuedeCambiar(t.antiguedad_dias));
  if (t.orientativo) lineas.push(T.orientativo);
  return lineas;
}

/** La línea con el último intento cuando falló (la tarifa que se usa es una anterior). */
export function lineaUltimoIntento(b: TarifarioBroker): string | null {
  const u = b.ultima_lectura;
  if (!u || u.estado === "ok") return null;
  return T.ultimoIntento(fechaODeSinDato(u.fecha_lectura), u.motivo ?? null);
}

/** Qué pasó con un broker al actualizar, en una línea. */
export function lineaDeResultado(r: ResultadoLecturaTarifa): string {
  if (r.lectura === "ok") {
    const texto = r.se_usa
      ? T.resultadoOk
      : r.validacion.startsWith("retenida")
        ? T.resultadoRetenida
        : T.resultadoNoSeUsa;
    return T.resultadoLinea(r.nombre, texto);
  }
  const causa =
    r.mensaje?.replace(/[.\s]+$/, "") || (r.lectura === "error" ? T.fallo : T.noPudimosLeer);
  return T.resultadoLinea(r.nombre, T.resultadoSigueLaAnterior(causa));
}
