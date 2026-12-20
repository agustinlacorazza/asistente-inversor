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
