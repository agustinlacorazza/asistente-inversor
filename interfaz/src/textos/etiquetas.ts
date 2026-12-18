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

export const ETIQUETA_PLAN = {
  largo: "Largo plazo",
  moderado: "Moderado",
  alto: "Más riesgo",
} as const satisfies Record<string, string>;

export function etiquetaPlan(clave: string): string {
  return Object.prototype.hasOwnProperty.call(ETIQUETA_PLAN, clave)
    ? ETIQUETA_PLAN[clave as keyof typeof ETIQUETA_PLAN]
    : "Otro plan";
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
