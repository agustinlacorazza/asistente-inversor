import { TEXTOS } from "../textos";

/** Una opción del selector: sin saber qué es (brokers, clases, lo que sea). */
export interface OpcionMultiSelector {
  id: string;
  /** Nombre completo: va en las filas de la lista. */
  etiqueta: string;
  /** Nombre corto: va en los chips del botón cerrado, en la ayuda y en la búsqueda. */
  etiquetaCorta?: string;
  /** Renglón secundario de la fila (por ejemplo, «Tarifa del 19 dic 2026»). */
  descripcion?: string;
  /** Chip a la derecha del nombre (por ejemplo, «Principal»). */
  insignia?: string;
}

export const TODOS = "todos" as const;
/** Lo que entra y lo que sale: `"todos"` o una lista de ids (nunca vacía hacia afuera). */
export type ValorMultiSelector = readonly string[] | typeof TODOS;
export type SalidaMultiSelector = string[] | typeof TODOS;

export interface TextosMultiSelector {
  todos: string;
  sinOpciones: string;
  motivoDeshabilitado: string;
  errorCarga: string;
  reintentar: string;
  buscar: string;
  popoverNombre: string;
  grupoNombre: string;
  principalNombre: (nombre: string) => string;
  disparadorNombre: (resumen: string) => string;
  resumenUno: (a: string) => string;
  resumenDos: (a: string, b: string) => string;
  resumenTres: (a: string, b: string, c: string) => string;
  resumenVarios: (a: string, b: string, resto: number) => string;
  elegidosLista: (nombres: string) => string;
  listo: string;
  elegidos: (n: number, total: number) => string;
  conteoFila: (n: number, total: number) => string;
  sinResultados: (texto: string) => string;
  limpiarBusqueda: string;
  resultados: (n: number) => string;
  anuncioCuenta: (n: number, total: number) => string;
  anuncioYaTodos: string;
  anuncioNingunoVacio: string;
}

export interface AyudaMultiSelector {
  todos: string;
  uno: string;
  varios: string;
}

const B = TEXTOS.decidir.brokers;
const M = TEXTOS.multiselector;

/** Textos de brokers (G24 §4): son los de por defecto del `MultiSelector`. */
export const TEXTOS_MULTISELECTOR_BROKERS: TextosMultiSelector = {
  todos: B.todos,
  sinOpciones: B.sinBrokers,
  motivoDeshabilitado: B.motivoDeshabilitado,
  errorCarga: B.errorCarga,
  reintentar: B.reintentar,
  buscar: B.buscar,
  popoverNombre: B.popoverNombre,
  grupoNombre: B.grupoNombre,
  principalNombre: B.principalNombre,
  disparadorNombre: B.disparadorNombre,
  resumenUno: B.resumenUno,
  resumenDos: B.resumenDos,
  resumenTres: B.resumenTres,
  resumenVarios: B.resumenVarios,
  elegidosLista: B.elegidosLista,
  listo: M.listo,
  elegidos: M.elegidos,
  conteoFila: M.conteoFila,
  sinResultados: M.sinResultados,
  limpiarBusqueda: M.limpiarBusqueda,
  resultados: M.resultados,
  anuncioCuenta: M.anuncioCuenta,
  anuncioYaTodos: M.anuncioYaTodos,
  anuncioNingunoVacio: M.anuncioNingunoVacio,
};

/** Ayuda de «Decidir hoy» bajo el botón (G24 §2.2). */
export const AYUDA_BROKERS_DECIDIR: AyudaMultiSelector = {
  todos: B.ayudaTodos,
  uno: B.ayudaUno,
  varios: B.ayudaVarios,
};

export interface SeleccionResuelta {
  /** Ids elegidos, sin repetidos y en el orden de las opciones. */
  ids: string[];
  /** Todas las opciones elegidas. */
  todos: boolean;
}

/**
 * `"todos"`, la lista vacía, una lista sin ningún id conocido o la lista completa equivalen a «todos».
 * Los ids que no están en las opciones se ignoran sin avisar.
 */
export function resolverSeleccion(
  valor: ValorMultiSelector,
  opciones: readonly OpcionMultiSelector[],
): SeleccionResuelta {
  const todas = opciones.map((o) => o.id);
  if (valor === TODOS) return { ids: todas, todos: true };
  const pedidos = new Set(valor);
  const ids = todas.filter((id) => pedidos.has(id));
  if (ids.length === 0 || ids.length === todas.length) return { ids: todas, todos: true };
  return { ids, todos: false };
}

export type ResultadoAlternar = { valor: SalidaMultiSelector; anuncio: "ningunoVacio" | null };

/** Tildar o destildar un id (reglas de §2.4). */
export function alternarId(
  actual: SeleccionResuelta,
  id: string,
  opciones: readonly OpcionMultiSelector[],
): ResultadoAlternar {
  const elegidos = new Set(actual.ids);
  if (elegidos.has(id)) {
    elegidos.delete(id);
    if (elegidos.size === 0) return { valor: TODOS, anuncio: "ningunoVacio" };
  } else {
    elegidos.add(id);
  }
  const ids = opciones.map((o) => o.id).filter((x) => elegidos.has(x));
  return { valor: ids.length === opciones.length ? TODOS : ids, anuncio: null };
}

export function nombreCorto(o: OpcionMultiSelector): string {
  return o.etiquetaCorta ?? o.etiqueta;
}

/** «a», «a y b», «a, b y c»: la lista que lee el lector de pantalla. */
export function unirNombres(nombres: readonly string[]): string {
  if (nombres.length <= 1) return nombres.join("");
  return `${nombres.slice(0, -1).join(", ")} y ${nombres[nombres.length - 1] ?? ""}`;
}

export interface ResumenSeleccion {
  /** Chips visibles del botón cerrado (vacío si son todos). */
  chips: string[];
  /** El «+N» (nunca «+1»: con 3 elegidos se ven los 3). */
  resto: number;
  /** Texto con que se lee la selección: «IOL, PPI y 2 más». */
  texto: string;
  /** Lista completa para la descripción accesible. */
  lista: string;
}

export function resumirSeleccion(
  sel: SeleccionResuelta,
  opciones: readonly OpcionMultiSelector[],
  t: TextosMultiSelector,
): ResumenSeleccion {
  const cortos = opciones.filter((o) => sel.ids.includes(o.id)).map(nombreCorto);
  const lista = unirNombres(cortos);
  if (sel.todos) return { chips: [], resto: 0, texto: t.todos, lista };
  const [a = "", b = "", c = ""] = cortos;
  if (cortos.length === 1) return { chips: [a], resto: 0, texto: t.resumenUno(a), lista };
  if (cortos.length === 2) return { chips: [a, b], resto: 0, texto: t.resumenDos(a, b), lista };
  if (cortos.length === 3) {
    return { chips: [a, b, c], resto: 0, texto: t.resumenTres(a, b, c), lista };
  }
  const resto = cortos.length - 2;
  return { chips: [a, b], resto, texto: t.resumenVarios(a, b, resto), lista };
}

/** Minúsculas y sin tildes, para buscar sin distinguir. */
export function normalizarTexto(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}

/** Filtra por nombre completo, nombre corto e id. Sin texto, devuelve todas. */
export function filtrarOpciones(
  opciones: readonly OpcionMultiSelector[],
  busqueda: string,
): OpcionMultiSelector[] {
  const q = normalizarTexto(busqueda);
  if (!q) return [...opciones];
  return opciones.filter((o) =>
    [o.etiqueta, o.etiquetaCorta ?? "", o.id].some((campo) => normalizarTexto(campo).includes(q)),
  );
}
