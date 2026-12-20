/**
 * De dónde sale el costo en «Decidir hoy» (G25): la tarifa del broker, de qué día es, si puede haber cambiado y qué
 * parte es un supuesto. Son solo textos: ninguno cambia un número. Nunca «s/d» en estas pantallas: es «Sin dato».
 */

export const TEXTOS_PROCEDENCIA = {
  tarifarioAl: (broker: string, fecha: string) => `Tarifario de ${broker} al ${fecha}`,
  tarifarioSinFecha: (broker: string) => `Tarifario de ${broker} (fecha sin dato)`,
  cargadoPorVos: "Cargado por vos",
  cargadoPorVosEl: (fecha: string) => `Cargado por vos el ${fecha}`,
  catalogoDe: (broker: string) => `Catálogo de comisiones de ${broker}`,
  variasFuentesDe: (broker: string) => `Varias fuentes (${broker})`,
  sinDato: "Sin dato",
  hacePuedeCambiar: (dias: number) =>
    `${dias === 1 ? "Hace 1 día" : `Hace ${dias} días`}: puede haber cambiado.`,
  hacePuedeCambiarCorto: (dias: number) =>
    `hace ${dias === 1 ? "1 día" : `${dias} días`}: puede haber cambiado`,
  estimado: "Estimado",
  orientativo: "orientativo",
  orientativoDetalle: (broker: string) =>
    `Los valores de ${broker} son orientativos: su página no aclara si incluyen IVA ni derechos.`,
  derechosSupuestos: (broker: string) =>
    `Derechos de ${broker}: supuesto declarado. BYMA no los publica y usamos los que informa ${broker}.`,
  derechosSupuestosCorto: (broker: string) => `derechos de ${broker}: supuesto declarado`,
  estimadoDerechos: (broker: string) => `Estimado: derechos de ${broker} supuestos`,
  primerTramo: "Tarifa del primer tramo; con más volumen podría ser menor.",
  retenida: (broker: string) =>
    `Hay una tarifa nueva de ${broker} sin confirmar: por ahora se usa la anterior.`,
  costosAl: (fecha: string) => `Costos al ${fecha}.`,
  podriaCostarMenos: (nombres: string, varios: boolean) =>
    `${nombres}: IVA o derechos sin confirmar; ${varios ? "podrían" : "podría"} costar menos.`,
};
