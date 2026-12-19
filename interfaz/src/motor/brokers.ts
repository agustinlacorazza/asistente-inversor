/**
 * Espejo de `inversor/dominio/costos/comparar_brokers.py` (G24, B6): el costo de la misma lista de compras en cada
 * broker elegido y cuál conviene.
 *
 * - Todos los brokers se miden sobre **la misma lista de compras** (la armada sin costos de broker).
 * - El costo comparado es siempre el total: comisión + derechos + IVA, como lo publique cada broker.
 * - Basta una línea sin tarifa para que **todo** el broker sea «s/d»: un costo parcial nunca se compara.
 * - Gana el menor total entre los que tienen dato; un «s/d» no gana. Empate: el principal del perfil si está entre los
 *   empatados y, si no, el primero del catálogo (no depende del orden en que se tildaron los brokers).
 * - «Todos» (lista vacía) equivale a la lista completa del catálogo.
 */

import { LIQUIDEZ } from "./compras";
import {
  costoOperacion,
  MAPA_CLASE_COSTO,
  type CatalogoCostos,
  type ComisionPropia,
} from "./costos";
import { Dec } from "./decimal";
import { aporteADec } from "./ganancia";
import { porcentajeDe } from "./redondeo";
import {
  etiquetaFecha,
  ORIGEN_CATALOGO,
  ORIGEN_MIXTA,
  ORIGEN_PROPIA,
  ORIGEN_TARIFARIO,
  type FilaTarifa,
} from "./tarifas";

export const TODOS = "todos";

export type ModoBrokers =
  "ninguno" | "sin_operaciones" | "unico" | "conviene" | "entre_los_que_tienen_tarifa";

export type ProcedenciaCosto = "propia" | "tarifario" | "catalogo" | "mixta";

export interface Seleccion {
  /** Sin repetidos, ids conocidos y en el orden del catálogo. */
  ids: string[];
  todos: boolean;
  ignorados: string[];
  /** Se pidieron ids pero ninguno existe: se usó «todos» y la pantalla lo avisa. */
  sinReconocidos: boolean;
}

export interface ItemCosto {
  ticker: string;
  monto: string;
  lado?: string | null;
}

export interface LineaCosto {
  ticker: string;
  lado: string;
  clase: string;
  monto: string;
  comision: string;
  derechos: string;
  iva: string;
  total: string;
  minimoActuo: boolean;
  incierto: boolean;
}

export interface CostoPorBroker {
  broker: string;
  nombre: string;
  plan: string;
  /** `null` es «s/d»: nunca `0`. */
  totalArs: string | null;
  pctAporte: string | null;
  incierto: boolean;
  motivoSd: string | null;
  procedencia: ProcedenciaCosto | null;
  fechaTarifa: string | null;
  procedenciaTexto: string | null;
  soloComisionesArs: string | null;
  lineas: LineaCosto[];
  avisos: string[];
}

export type EstadoContraPrincipal =
  "no_aplica" | "no_elegido" | "sin_dato" | "es_el_elegido" | "mismo_costo" | "mas_caro";

export interface ContraPrincipal {
  principal: string | null;
  estado: EstadoContraPrincipal;
  diferenciaArs: string | null;
  diferenciaPp: string | null;
}

export interface ComparacionBrokers {
  brokers: string[];
  todos: boolean;
  ignorados: string[];
  sinReconocidos: boolean;
  /** En orden: menor total primero, los «s/d» al final. */
  costosPorBroker: CostoPorBroker[];
  brokerElegido: string | null;
  elegidoIncierto: boolean;
  empatados: string[];
  sinDato: string[];
  modo: ModoBrokers;
  contraPrincipal: ContraPrincipal;
  /** Siempre `false` (OG-6): el costo de la caución del reparto no entra en el total. */
  incluyeCaucion: boolean;
}

export interface OpcionesComparacion {
  principal: string | null;
  planes?: Readonly<Record<string, string>>;
  planDefecto?: string;
  catalogo: CatalogoCostos | null | undefined;
  propias?: readonly ComisionPropia[];
  tarifario?: readonly FilaTarifa[];
}

export function idsDelCatalogo(catalogo: CatalogoCostos | null | undefined): string[] {
  return Object.keys(catalogo?.brokers ?? {});
}

/**
 * `[]`, `null`, `"todos"` o la lista completa, en cualquier orden, dan lo mismo (y la misma huella). Un id que el
 * catálogo no tiene se ignora; si no queda ninguno, equivale a «todos» y se marca `sinReconocidos`.
 */
export function normalizarSeleccion(
  pedido: readonly string[] | string | null | undefined,
  idsCatalogo: readonly string[],
): Seleccion {
  const catalogo = [...new Set(idsCatalogo)];
  const lista: string[] =
    pedido === null || pedido === undefined
      ? []
      : typeof pedido === "string"
        ? [pedido]
        : pedido.map(String);
  if (lista.length === 0 || lista.includes(TODOS)) {
    return { ids: catalogo, todos: true, ignorados: [], sinReconocidos: false };
  }
  const conocidos = new Set(catalogo);
  const ignorados = [...new Set(lista.filter((x) => !conocidos.has(x)))];
  const elegidos = new Set(lista.filter((x) => conocidos.has(x)));
  if (elegidos.size === 0) return { ids: catalogo, todos: true, ignorados, sinReconocidos: true };
  const ordenados = catalogo.filter((b) => elegidos.has(b));
  return {
    ids: ordenados,
    todos: ordenados.length === catalogo.length,
    ignorados,
    sinReconocidos: false,
  };
}

function textoProcedencia(
  origen: ProcedenciaCosto | null,
  nombre: string,
  fecha: string | null,
): string | null {
  if (origen === null) return null;
  if (origen === ORIGEN_PROPIA) return fecha ? `Cargada por vos el ${fecha}` : "Cargada por vos";
  if (origen === ORIGEN_TARIFARIO) {
    return fecha ? `Tarifario de ${nombre} al ${etiquetaFecha(fecha)}` : `Tarifario de ${nombre}`;
  }
  if (origen === ORIGEN_CATALOGO) return `Catálogo de comisiones de ${nombre}`;
  return `Varias fuentes (${nombre})`;
}

/** Costo total de `items` (la lista de compras) en un broker, con procedencia, fecha e incertidumbre. */
export function costoDeBroker(
  items: readonly ItemCosto[],
  claseCostoDeTk: Readonly<Record<string, string>>,
  aporte: Dec,
  broker: string,
  plan: string,
  catalogo: CatalogoCostos,
  propias: readonly ComisionPropia[] = [],
  tarifario: readonly FilaTarifa[] = [],
): CostoPorBroker {
  const nombre = catalogo.brokers?.[broker]?.nombre || broker;
  const lineas: LineaCosto[] = [];
  let total = Dec.CERO;
  let soloComisiones = Dec.CERO;
  let incierto = false;
  let motivo: string | null = null;
  const origenes = new Set<ProcedenciaCosto>();
  const fechas: string[] = [];
  const avisos: string[] = [];
  for (const it of items) {
    const monto = Dec.from(it.monto).abs();
    if (it.ticker === LIQUIDEZ || monto.lte(Dec.CERO)) continue;
    const lado = it.lado || "compra";
    const d = costoOperacion(
      monto,
      broker,
      plan,
      claseCostoDeTk[it.ticker] ?? "cedear",
      lado,
      catalogo,
      propias,
      undefined,
      undefined,
      tarifario,
    );
    if (d.totalArs === null) {
      motivo = motivo || d.motivoSd || `${broker}: sin tarifa.`;
      continue;
    }
    const clase = claseCostoDeTk[it.ticker] ?? "cedear";
    lineas.push({
      ticker: it.ticker,
      lado,
      clase,
      monto: monto.toFixed(2),
      comision: d.comisionArs ?? "0.00",
      derechos: d.derechosArs ?? "0.00",
      iva: d.ivaArs ?? "0.00",
      total: d.totalArs,
      minimoActuo: d.minimoActuo,
      incierto: d.incierto,
    });
    total = total.add(d.totalArs);
    soloComisiones = soloComisiones.add(d.comisionArs ?? "0");
    incierto = incierto || d.incierto;
    origenes.add(d.comisionOrigen);
    if (d.comisionFecha !== null) fechas.push(d.comisionFecha);
    for (const a of d.avisos) if (!avisos.includes(a)) avisos.push(a);
  }

  const base = { broker, nombre, plan };
  if (motivo !== null) {
    return {
      ...base,
      totalArs: null,
      pctAporte: null,
      incierto: false,
      motivoSd: motivo,
      procedencia: null,
      fechaTarifa: null,
      procedenciaTexto: null,
      soloComisionesArs: null,
      lineas: [],
      avisos: [],
    };
  }
  const procedencia: ProcedenciaCosto | null =
    origenes.size === 0 ? null : origenes.size === 1 ? ([...origenes][0] ?? null) : ORIGEN_MIXTA;
  // La más vieja: es la que manda sobre cuánto confiar en la tarifa.
  const fecha = fechas.length > 0 ? ([...fechas].sort()[0] ?? null) : null;
  const totalQ = total.roundHalfEven(2);
  return {
    ...base,
    totalArs: totalQ.toFixed(2),
    pctAporte: porcentajeDe(totalQ, aporte, 2),
    incierto,
    motivoSd: null,
    procedencia,
    fechaTarifa: fecha,
    procedenciaTexto: textoProcedencia(procedencia, nombre, fecha),
    soloComisionesArs: soloComisiones.roundHalfEven(2).toFixed(2),
    lineas,
    avisos,
  };
}

function comparar(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

function contraPrincipalDe(
  ordenados: readonly CostoPorBroker[],
  elegido: string | null,
  principal: string | null,
  aporte: Dec,
): ContraPrincipal {
  const vacio: ContraPrincipal = {
    principal,
    estado: "no_aplica",
    diferenciaArs: null,
    diferenciaPp: null,
  };
  if (!principal) return vacio;
  const fila = ordenados.find((c) => c.broker === principal);
  if (fila === undefined) return { ...vacio, estado: "no_elegido" };
  if (fila.totalArs === null) return { ...vacio, estado: "sin_dato" };
  if (elegido === null) return vacio;
  if (elegido === principal) {
    return { ...vacio, estado: "es_el_elegido", diferenciaArs: "0.00", diferenciaPp: "0.00" };
  }
  const mejor = ordenados.find((c) => c.broker === elegido);
  const dif = Dec.from(fila.totalArs).sub(Dec.from(mejor?.totalArs ?? "0"));
  // Empató con el elegido (el principal habría ganado el desempate): no hay diferencia que mostrar.
  if (dif.raw === 0n) {
    return { ...vacio, estado: "mismo_costo", diferenciaArs: "0.00", diferenciaPp: "0.00" };
  }
  return {
    ...vacio,
    estado: "mas_caro",
    diferenciaArs: dif.toFixed(2),
    diferenciaPp: porcentajeDe(dif, aporte, 2),
  };
}

/**
 * El costo de la lista `items` en cada broker de `seleccion`, el que conviene y cómo contarlo. `items` es la lista
 * de compras base (sin costos de broker); `claseCostoDeTk` mapea ticker a clase de costo.
 */
export function compararBrokers(
  items: readonly ItemCosto[],
  claseCostoDeTk: Readonly<Record<string, string>>,
  aporte: Dec | string | number,
  seleccion: Seleccion,
  opciones: OpcionesComparacion,
): ComparacionBrokers {
  const {
    principal,
    planes = {},
    planDefecto = "estandar",
    propias = [],
    tarifario = [],
  } = opciones;
  const catalogo = opciones.catalogo ?? {};
  const aporteDec = aporteADec(aporte).max(Dec.CERO);
  const ordenCatalogo = new Map(idsDelCatalogo(catalogo).map((b, i) => [b, i]));
  const sinCatalogo = ordenCatalogo.size;
  const hayOperaciones = items.some(
    (it) => it.ticker !== LIQUIDEZ && Dec.from(it.monto).abs().gt(Dec.CERO),
  );
  const filas = seleccion.ids.map((b) =>
    costoDeBroker(
      items,
      claseCostoDeTk,
      aporteDec,
      b,
      planes[b] || planDefecto,
      catalogo,
      propias,
      tarifario,
    ),
  );
  filas.sort(
    (a, b) =>
      Number(a.totalArs === null) - Number(b.totalArs === null) ||
      (a.totalArs !== null && b.totalArs !== null
        ? Dec.from(a.totalArs).cmp(Dec.from(b.totalArs))
        : 0) ||
      Number(a.broker !== principal) - Number(b.broker !== principal) ||
      (ordenCatalogo.get(a.broker) ?? sinCatalogo) - (ordenCatalogo.get(b.broker) ?? sinCatalogo) ||
      comparar(a.broker, b.broker),
  );
  const conDato = filas.filter((c) => c.totalArs !== null);
  const sinDato = filas.filter((c) => c.totalArs === null).map((c) => c.broker);

  let elegido: string | null = null;
  let empatados: string[] = [];
  let incierto = false;
  const primero = conDato[0];
  if (primero !== undefined && primero.totalArs !== null && hayOperaciones) {
    elegido = primero.broker;
    const minimo = Dec.from(primero.totalArs);
    empatados = conDato.filter((c) => Dec.from(c.totalArs ?? "0").eq(minimo)).map((c) => c.broker);
    incierto = primero.incierto;
  }

  let modo: ModoBrokers;
  if (!hayOperaciones) modo = "sin_operaciones";
  else if (conDato.length === 0) modo = "ninguno";
  else if (seleccion.ids.length === 1) modo = "unico";
  else if (conDato.length === 1)
    modo = "entre_los_que_tienen_tarifa"; // no hay con qué comparar: no se afirma «conviene»
  else modo = "conviene";

  return {
    brokers: [...seleccion.ids],
    todos: seleccion.todos,
    ignorados: [...seleccion.ignorados],
    sinReconocidos: seleccion.sinReconocidos,
    costosPorBroker: filas,
    brokerElegido: elegido,
    elegidoIncierto: incierto,
    empatados,
    sinDato,
    modo,
    contraPrincipal: contraPrincipalDe(filas, elegido, principal, aporteDec),
    incluyeCaucion: false,
  };
}

/** De ticker a clase de costo para las filas de una compra (lo que no está mapeado cuesta como `cedear`). */
export function claseCostoPorTicker(
  filas: readonly { ticker: string; clase?: string | null }[],
): Record<string, string> {
  const mapa: Record<string, string> = {};
  for (const f of filas) mapa[f.ticker] = MAPA_CLASE_COSTO[f.clase || "mercado_amplio"] ?? "cedear";
  return mapa;
}
