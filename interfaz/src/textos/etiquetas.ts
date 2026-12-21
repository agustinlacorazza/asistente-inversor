export const ETIQUETA_CLASE = {
  mercado_amplio: "Mercado amplio",
  tecnologia_ia: "Tecnología e IA",
  energia: "Energía",
  refugio: "Refugio (oro)",
  cripto: "Cripto",
  acciones_ar: "Acciones argentinas",
  bonos_usd: "Bonos en dólares",
  pesos: "Pesos",
  dolares: "Dólares sin invertir",
  liquidez: "Liquidez",
} as const satisfies Record<string, string>;

/**
 * Descripción larga de una clase, para el globo de ayuda (DS9). El nombre corto es siempre `ETIQUETA_CLASE`: una
 * clase nunca tiene dos nombres cortos. Solo las clases que necesitan aclaración tienen descripción.
 */
export const DESCRIPCION_CLASE = {
  pesos: "Letras y bonos CER en pesos",
  liquidez: "Liquidez en pesos",
  refugio: "Oro y otros activos de refugio",
  dolares: "Dólares que quedan sin invertir",
} as const satisfies Partial<Record<keyof typeof ETIQUETA_CLASE, string>>;

/** La descripción larga de la clase para el globo; si no tiene, repite el nombre corto. */
export function descripcionClase(clave: string): string {
  if (Object.prototype.hasOwnProperty.call(DESCRIPCION_CLASE, clave)) {
    return DESCRIPCION_CLASE[clave as keyof typeof DESCRIPCION_CLASE];
  }
  return etiquetaClase(clave);
}

/** Qué le pasa a una clase de activo según el estudio económico (`ETIQUETA_EFECTO`) y por qué canal llega. */
export const ETIQUETA_EFECTO = {
  favorece: "Favorece",
  neutral: "Neutral",
  perjudica: "Perjudica",
  incierto: "Incierto",
} as const satisfies Record<string, string>;

export const ETIQUETA_CANAL = {
  tasas: "Tasas",
  tipo_de_cambio: "Tipo de cambio",
  expectativas: "Expectativas",
  fiscal: "Fiscal",
  externo: "Externo",
  precios_relativos: "Precios relativos",
  actividad: "Actividad",
} as const satisfies Record<string, string>;

export const ETIQUETA_VEROSIMILITUD = {
  mas_probable: "Más probable",
  posible: "Posible",
  poco_probable: "Poco probable",
} as const satisfies Record<string, string>;

function buscar(dic: Readonly<Record<string, string>>, clave: string): string {
  return Object.prototype.hasOwnProperty.call(dic, clave) ? (dic[clave] as string) : clave;
}

/** Un valor desconocido se deja tal cual: nunca se inventa una traducción. */
export const etiquetaEfecto = (clave: string): string => buscar(ETIQUETA_EFECTO, clave);
export const etiquetaCanal = (clave: string): string => buscar(ETIQUETA_CANAL, clave);
export const etiquetaVerosimilitud = (clave: string): string =>
  buscar(ETIQUETA_VEROSIMILITUD, clave);

/** Los planes de riesgo de la cartera (`largo`, `moderado`, `alto`) y el plan de comisiones de un broker (`estandar`). */
export const ETIQUETA_PLAN = {
  largo: "Largo plazo",
  moderado: "Moderado",
  alto: "Más riesgo",
  estandar: "Estándar",
} as const satisfies Record<string, string>;

/**
 * El nombre de un plan para mostrar. Un id que todavía no está en el diccionario no se muestra crudo: se cambia
 * `_` por espacio y se pone la primera en mayúscula («plan_trader» → «Plan trader»).
 */
export function etiquetaPlan(clave: string): string {
  if (Object.prototype.hasOwnProperty.call(ETIQUETA_PLAN, clave)) {
    return ETIQUETA_PLAN[clave as keyof typeof ETIQUETA_PLAN];
  }
  const legible = clave.replace(/_/g, " ").trim();
  if (!legible) return "Otro plan";
  return legible.charAt(0).toUpperCase() + legible.slice(1);
}

/** La clase de costo del motor (`cedear`, `acciones_ar`…) en plural, para frases como «la comisión de CEDEARs». */
export const ETIQUETA_CLASE_COSTO_PLURAL = {
  cedear: "CEDEARs",
  acciones_ar: "acciones",
  bonos: "bonos",
  letras: "letras",
  dolar_mep: "dólar MEP",
  fci: "fondos comunes",
  caucion: "cauciones",
} as const satisfies Record<string, string>;

export function etiquetaClaseCostoPlural(clave: string): string {
  if (Object.prototype.hasOwnProperty.call(ETIQUETA_CLASE_COSTO_PLURAL, clave)) {
    return ETIQUETA_CLASE_COSTO_PLURAL[clave as keyof typeof ETIQUETA_CLASE_COSTO_PLURAL];
  }
  return clave.replace(/_/g, " ");
}

export const ETIQUETA_INSTRUMENTO_TIPO = {
  bono_usd: "Bono en dólares",
  bono_cer: "Bono CER",
  bono_tamar: "Bono TAMAR",
  bono_dual: "Bono dual",
  bono_dl: "Dollar linked",
  on: "Obligación negociable",
  bopreal: "BOPREAL",
  letra: "Letra",
  cedear: "CEDEAR",
  accion_ar: "Acción argentina",
  fci: "Fondo común",
} as const satisfies Record<string, string>;

const esDesarrollo =
  Boolean((import.meta as { env?: { DEV?: boolean } }).env?.DEV) ||
  (typeof process !== "undefined" && process.env?.NODE_ENV !== "production");

export function etiquetaClase(clave: string): string {
  if (Object.prototype.hasOwnProperty.call(ETIQUETA_CLASE, clave)) {
    return ETIQUETA_CLASE[clave as keyof typeof ETIQUETA_CLASE];
  }
  if (esDesarrollo) {
    console.warn(`[etiquetas] Falta traducción para clase '${clave}'.`);
  }
  return "Otra clase";
}

export function etiquetaTipoInstrumento(clave: string): string {
  if (Object.prototype.hasOwnProperty.call(ETIQUETA_INSTRUMENTO_TIPO, clave)) {
    return ETIQUETA_INSTRUMENTO_TIPO[clave as keyof typeof ETIQUETA_INSTRUMENTO_TIPO];
  }
  if (esDesarrollo) {
    console.warn(`[etiquetas] Falta traducción para tipo '${clave}'.`);
  }
  return "Otro instrumento";
}

/** Las tareas que se le piden a la IA, con su nombre en castellano (los ids técnicos nunca se muestran). */
export const ETIQUETA_TAREA_IA = {
  analista_argentina: "Análisis de Argentina",
  analista_mundo: "Análisis del mundo",
  analista_acciones: "Análisis de acciones",
  analista_renta_fija: "Análisis de renta fija",
  estratega: "Estrategia",
  consultor: "Consultas",
  revisor_riesgo: "Revisión de riesgos",
  redactor: "Redacción del informe",
  verificador: "Verificación de cifras",
  explicar_planes: "Explicación de los planes",
  reparar_salida: "Reparación de respuestas",
  resumen_corto: "Resumen corto",
  prueba: "Prueba de conexión",
  lector_noticias: "Lectura de noticias",
  pensador: "Razonamiento",
  critico_tesis: "Crítica de las tesis",
  economista_modulo: "Estudio económico: cada módulo",
  economista_jefe: "Estudio económico: síntesis",
  comite_estudio: "Estudio económico: comité",
} as const;

export function etiquetaTareaIA(clave: string): string {
  if (Object.prototype.hasOwnProperty.call(ETIQUETA_TAREA_IA, clave)) {
    return ETIQUETA_TAREA_IA[clave as keyof typeof ETIQUETA_TAREA_IA];
  }
  if (esDesarrollo) {
    console.warn(`[etiquetas] Falta traducción para la tarea '${clave}'.`);
  }
  return "Otra tarea";
}

/** El tablero muestra el precio del ETF, no el índice: el rótulo lo dice. */
export const ETIQUETA_ETF_INDICE = {
  sp500: "S&P 500 (ETF SPY, US$)",
  nasdaq: "Nasdaq 100 (ETF QQQ, US$)",
} as const;

export const etiquetaIndicador = (clave: unknown, nombre: string): string =>
  (ETIQUETA_ETF_INDICE as Record<string, string>)[String(clave)] ?? nombre;
