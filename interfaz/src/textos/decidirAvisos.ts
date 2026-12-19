/**
 * Avisos de «Decidir hoy» que salen de la revisión del Economista (G23 O6 a O13): lo que impide que el resultado
 * se lea de más. Son solo texto: no cambian ningún número.
 */

export const TEXTOS_AVISOS_DECIDIR = {
  /** O7: los escenarios del plan están en dólares. */
  dolaresTitulo: "Estimado, sin inflación histórica",
  dolaresCuerpo:
    "Los escenarios de este plan están en dólares y los pasamos a pesos con la inflación esperada. Tomá el resultado y su rango como una estimación.",

  /** O8: letras y bonos CER. */
  noGarantizadoTitulo: "Letras y bonos CER: rendimiento no garantizado",
  noGarantizadoCuerpo:
    "Lo que rinden las letras y los bonos CER hasta el vencimiento es una estimación, no un rendimiento garantizado: depende de la inflación y de las tasas.",
  alVencer: "Al vencer, pasalo a caución hasta el fin del plan.",
  vencimiento: (fecha: string, texto: string) => `${fecha}: ${texto}`,

  /** O11: paquete de planes viejo. */
  paqueteViejoTitulo: "Los planes pueden estar desactualizados",
  paqueteViejo: (dias: number) => `Los planes se generaron hace ${dias} días; regeneralos.`,
  paqueteViejoAccion: "Generar informe",

  /** O8 (4): por qué hay tanta liquidez a 3 meses. */
  liquidezTresMeses:
    "A 3 meses queda mucha plata en liquidez: operar cuesta alrededor de 1,2% entre comprar y vender, y en tan poco tiempo casi nada rinde lo suficiente para compensarlo mejor que la caución.",

  /** O6: el reparto se pasa de un límite (piso, riesgo aceptado, clase). */
  infraccionTitulo: "Este reparto se pasa de un límite del plan",
  infraccionAyuda: "Revisá las propuestas aplicadas: con esos ajustes el plan deja de cumplir.",

  /** O10: comprar y vender a 3 o 6 meses. */
  ventaCostoTitulo: "Comprar y vender cuesta",
  ventaCostoCuerpo:
    "A 3 o 6 meses, vender para rebalancear cuesta alrededor de 1,2% entre comprar y vender (estimado) y no cuenta los impuestos.",
  ventaCostoConfirmarTitulo: "¿Comprar y vender a este plazo?",
  ventaCostoConfirmarBoton: "Sí, comprar y vender",
};
