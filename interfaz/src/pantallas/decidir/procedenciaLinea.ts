import { lineaProcedencia } from "../../formato/procedencia";
import { TEXTOS } from "../../textos";

const T = TEXTOS.decidir.metricas;

/** La línea de las tarjetas que son un cálculo del motor local: sin fecha (la del informe está en el encabezado). */
export const PROCEDENCIA_CALCULO = lineaProcedencia({ fuente: T.procedenciaCalculo });

/** La línea de una tarjeta cuyo dato falta: el motivo va en el texto de la tarjeta, no acá. */
export const PROCEDENCIA_SIN_DATO = lineaProcedencia({ fuente: T.procedenciaSinDato });
