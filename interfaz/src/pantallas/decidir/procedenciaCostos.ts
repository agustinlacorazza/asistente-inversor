/**
 * De dónde sale el costo de cada broker y qué hay que decir de él (G25): la tarifa que bajamos, de qué día es, si
 * puede haber cambiado, si es orientativa, si depende de derechos supuestos y si es del primer tramo por volumen.
 * Es lógica pura: la pantalla solo dibuja lo que sale de acá. Nada de esto cambia un número.
 */

import { fechaDiaMes, fechaNumerica, nombreCortoBroker } from "../../formato";
import { Dec, type ContextoDecision, type CostoPorBroker } from "../../motor";
import { TEXTOS } from "../../textos";
import { procedenciaCorta } from "./costosFormato";
import { diasEntre, hoyBuenosAires } from "./fechas";

export type Comisiones = ContextoDecision["comisiones"] | undefined;

const P = TEXTOS.decidir.procedencia;
const T = TEXTOS.decidir.metricas;
const B = TEXTOS.decidir.brokers;

/** Más de esta cantidad de días, una tarifa bajada «puede haber cambiado» (V5-128). */
export const DIAS_TARIFA_VIEJA = 30;
/** El broker cuyo tarifario publica los derechos de mercado que usamos como supuesto (V5-132). */
const BROKER_DE_DERECHOS = "iol";

export interface ProcedenciaCosto {
  /** «Tarifario de IOL al 19/12/2026», «Cargado por vos el 02/01/2026», «Catálogo de comisiones»… */
  fuente: string;
  /** Una línea corta para tarjetas y filas angostas: «tarifario de IOL · 19 dic · orientativo». */
  lineaCorta: string;
  /** Avisos de una línea cada uno, en este orden: antigüedad, orientativo, derechos supuestos, tramos, retenida. */
  notas: string[];
  estimado: boolean;
  /** Por qué el costo es estimado (el texto de la marca «Estimado»), o `null` si no lo es. */
  motivoEstimado: string | null;
  vieja: boolean;
  diasVieja: number | null;
  orientativo: boolean;
  derechosSupuestos: boolean;
  /** «derechos de IOL: supuesto declarado» (para filas angostas), o `null`. */
  derechosSupuestosCorto: string | null;
  primerTramo: boolean;
}

function anioDe(hoy: string): number {
  return Number(hoy.slice(0, 4));
}

function claseDeDerechos(clase: string): string {
  return clase === "dolar_mep" ? "bonos" : clase;
}

/** Si el costo usó derechos de mercado (o su IVA) que son un supuesto: hay derechos cobrados y el catálogo lo marca. */
function usaDerechosSupuestos(fila: CostoPorBroker, comisiones: Comisiones): boolean {
  const mercado = comisiones?.catalogo?.mercado;
  if (!mercado) return false;
  return fila.lineas.some((l) => {
    if (!(Number(l.derechos) > 0)) return false;
    if (mercado.derechos?.[claseDeDerechos(l.clase)]?.supuesto) return true;
    return Number(l.iva) > 0 && Boolean(mercado.iva_sobre_derechos?.supuesto);
  });
}

/** Si el tarifario trae tramos por volumen para alguna clase de la compra y nadie cargó la comisión a mano. */
function usaPrimerTramo(fila: CostoPorBroker, comisiones: Comisiones): boolean {
  const clases = new Set(fila.lineas.map((l) => l.clase));
  const propias = comisiones?.propias ?? [];
  return (comisiones?.tarifario ?? []).some(
    (f) =>
      f.broker === fila.broker &&
      f.plan === fila.plan &&
      f.campo === "comision_tramos" &&
      Array.isArray(f.valor) &&
      f.valor.length >= 2 &&
      clases.has(f.clase) &&
      !propias.some(
        (p) =>
          p.broker === f.broker &&
          p.plan === f.plan &&
          p.clase === f.clase &&
          p.valor != null &&
          (p.campo === "comision_pct" || p.campo === "comision_tramos"),
      ),
  );
}

function fuenteDe(fila: CostoPorBroker, nombre: string): string {
  const fecha = fila.fechaTarifa ? fechaNumerica(fila.fechaTarifa) : null;
  switch (fila.procedencia) {
    case "tarifario":
      return fecha ? P.tarifarioAl(nombre, fecha) : P.tarifarioSinFecha(nombre);
    case "propia":
      return fecha ? P.cargadoPorVosEl(fecha) : P.cargadoPorVos;
    case "catalogo":
      return P.catalogoDe(nombre);
    case "mixta":
      return P.variasFuentesDe(nombre);
    default:
      return P.sinDato;
  }
}

/** Todo lo que hay que decir del costo de un broker. `hoy` se inyecta en las pruebas. */
export function procedenciaDelCosto(
  fila: CostoPorBroker,
  nombre: string,
  comisiones: Comisiones,
  hoy: string = hoyBuenosAires(),
): ProcedenciaCosto {
  const estado = comisiones?.tarifario_estado?.[fila.broker];
  const usaTarifario = fila.procedencia === "tarifario" || fila.procedencia === "mixta";

  // La edad sale de la fecha del tarifario; si no la tenemos, de lo que informó el servidor al armar el contexto.
  const fechaTarifario =
    estado?.fecha_lectura ?? (fila.procedencia === "tarifario" ? fila.fechaTarifa : null);
  const dias = usaTarifario
    ? (diasEntre(fechaTarifario, hoy) ?? estado?.antiguedad_dias ?? null)
    : null;
  const vieja = dias !== null && dias > DIAS_TARIFA_VIEJA;
  const orientativo = usaTarifario && Boolean(estado?.orientativo);
  const derechosSupuestos = usaDerechosSupuestos(fila, comisiones);
  const primerTramo = usaTarifario && usaPrimerTramo(fila, comisiones);
  const nombreDerechos = nombreCortoBroker(
    BROKER_DE_DERECHOS,
    comisiones?.catalogo?.brokers?.[BROKER_DE_DERECHOS]?.nombre,
  );

  const notas: string[] = [];
  if (vieja && dias !== null) notas.push(P.hacePuedeCambiar(dias));
  if (orientativo) notas.push(P.orientativoDetalle(nombre));
  if (derechosSupuestos) notas.push(P.derechosSupuestos(nombreDerechos));
  if (primerTramo) notas.push(P.primerTramo);
  if (usaTarifario && estado?.retenida) notas.push(P.retenida(nombre));

  // Un solo calificativo en la línea corta, el más importante (G27 §2.1): la edad de la tarifa, si es orientativa o
  // si usa derechos supuestos. El resto va en las notas del detalle.
  const calificativo =
    vieja && dias !== null
      ? T.haceDias(dias)
      : orientativo
        ? T.orientativo
        : derechosSupuestos
          ? T.supuesto
          : null;
  const corta = procedenciaCorta(fila, nombre, anioDe(hoy), calificativo);

  const motivoEstimado = !fila.incierto
    ? null
    : derechosSupuestos
      ? P.estimadoDerechos(nombreDerechos)
      : B.tabla.estimado;
  return {
    fuente: fuenteDe(fila, nombre),
    lineaCorta: corta,
    notas,
    estimado: fila.incierto,
    motivoEstimado,
    vieja,
    diasVieja: vieja ? dias : null,
    orientativo,
    derechosSupuestos,
    derechosSupuestosCorto: derechosSupuestos ? P.derechosSupuestosCorto(nombreDerechos) : null,
    primerTramo,
  };
}

/** «Costos al 19 dic.»: de qué día es la tarifa más vieja que entra en el costo; `null` si no tiene fecha. */
export function textoCostosAl(fila: CostoPorBroker, hoy: string = hoyBuenosAires()): string | null {
  if (!fila.fechaTarifa || fila.totalArs === null) return null;
  return P.costosAl(fechaDiaMes(fila.fechaTarifa, anioDe(hoy)));
}

/**
 * N1: los brokers con costo estimado que no ganaron pero cuyo costo solo de comisiones es menor que el total del
 * elegido: si resultara que incluyen el IVA o los derechos, podrían costar menos. Es un aviso, no cambia al elegido.
 */
export function inciertosQuePodrianGanar(
  filas: readonly CostoPorBroker[],
  elegido: string | null,
): CostoPorBroker[] {
  const total = elegido ? filas.find((f) => f.broker === elegido)?.totalArs : null;
  if (!elegido || total === null || total === undefined) return [];
  const tope = Dec.from(total);
  return filas.filter(
    (f) =>
      f.broker !== elegido &&
      f.incierto &&
      f.soloComisionesArs !== null &&
      Dec.from(f.soloComisionesArs).lt(tope),
  );
}
