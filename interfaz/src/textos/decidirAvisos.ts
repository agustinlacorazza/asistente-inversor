/**
 * Avisos de «Decidir hoy» que salen de la revisión del Economista (G23 O6 a O13): lo que impide que el resultado
 * se lea de más. Son solo texto: no cambian ningún número.
 */

import { porcentaje } from "../formato";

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

  liquidezTresMesesRiesgo:
    "A 3 meses queda mucha plata en liquidez: en tan poco tiempo hay pocas cosas que rindan más que la caución sin pasarse del riesgo de tu perfil.",

  /** G29: ningún reparto llega a la chance máxima del perfil. */
  chanceMaximaTitulo: "Más chance de perderle a la inflación que la de tu perfil",
  chanceMaxima: (chance: number, maximo: number) =>
    `Con este reparto, la chance de quedar debajo de la inflación es ${porcentaje(chance, 0)} y el máximo de tu perfil es ${porcentaje(maximo, 0)}. Si no aplicaste ajustes, es porque ningún reparto dentro del riesgo aceptado llega a ese máximo: se prioriza perder lo menos posible en un escenario muy malo.`,

  /** G29: el costo de comprar y vender repartido en el plazo de tenencia. */
  costoRepartidoTitulo: "Cómo se cuenta el costo de comprar y vender",
  costoRepartido: (meses: number) =>
    `Se reparte en ${meses} meses, el tiempo que dijiste mantener lo que comprás. Si vendés al terminar el plazo del plan, te queda menos que lo esperado y en un escenario malo perdés más.`,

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
