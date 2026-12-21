import { conTerminoTecnico, TERMINO_TECNICO } from "./glosario";

export interface DescripcionMetrica {
  principal: string;
  globo: string;
}

/**
 * Cada métrica dice la cosa en lenguaje llano, con moneda y plazo cuando corresponde. El término técnico queda en el
 * globo de ayuda (DS12), nunca como título.
 */
export const METRICAS_TEXTO = {
  cvar95: (monto: string, pct: string, n: number, h: number): DescripcionMetrica => ({
    principal: `En un escenario muy malo (1 de cada 20), en promedio perderías ${monto} (${pct})`,
    globo: conTerminoTecnico(
      `Es el promedio de los peores escenarios (el 5% más malo) de ${n} simulados a ${h} meses.`,
      TERMINO_TECNICO.cvar95,
    ),
  }),
  var95: (pct: string): DescripcionMetrica => ({
    principal: `En 19 de cada 20 escenarios, no perderías más de ${pct}`,
    globo: conTerminoTecnico(
      "Es la pérdida que no se supera en 19 de cada 20 escenarios simulados.",
      TERMINO_TECNICO.var95,
    ),
  }),
  p10p90: (p10: string, p90: string): DescripcionMetrica => ({
    principal: `En 8 de cada 10 escenarios, entre ${p10} y ${p90}`,
    globo: conTerminoTecnico(
      "Es el rango donde cae el resultado en 8 de cada 10 escenarios simulados.",
      TERMINO_TECNICO.percentiles1090,
    ),
  }),
  tir: (tir: string): DescripcionMetrica => ({
    principal: `Rinde ${tir} anual en dólares si lo tenés hasta el final`,
    globo: conTerminoTecnico(
      "Es la tasa que iguala el precio de hoy con todos los pagos futuros.",
      TERMINO_TECNICO.tir,
    ),
  }),
  duracion: (dur: string): DescripcionMetrica => ({
    principal: `Sensibilidad a la tasa: si la tasa sube 1 punto, el precio baja ~${dur} %`,
    globo: conTerminoTecnico(
      "Cuánto se mueve el precio del bono cuando cambia la tasa.",
      TERMINO_TECNICO.duracionModificada,
    ),
  }),
  paridad: (paridad: string): DescripcionMetrica => ({
    principal: `Cotiza al ${paridad} % de su valor técnico`,
    globo: "Paridad: el precio dividido por el valor técnico (capital más intereses devengados).",
  }),
  spread: (spread: string): DescripcionMetrica => ({
    principal: `${spread} puntos de diferencia con los bonos de EE. UU.`,
    globo: conTerminoTecnico(
      "Cuánto más rinde este bono que un bono del Tesoro de EE. UU. de plazo parecido.",
      TERMINO_TECNICO.spreadUst,
    ),
  }),
  temTea: (tem: string, tea: string): DescripcionMetrica => ({
    principal: `${tem} por mes (${tea} por año)`,
    globo: "La tasa efectiva incluye los intereses sobre intereses.",
  }),
  tasaReal: (real: string, fuente: string, negativa = false): DescripcionMetrica => ({
    principal: negativa
      ? `Pierde contra la inflación esperada por ${real} por mes`
      : `Le gana a la inflación esperada por ${real} por mes`,
    globo: conTerminoTecnico(
      `Es la tasa real esperada, con la inflación esperada según ${fuente}.`,
      TERMINO_TECNICO.tasaRealExAnte,
    ),
  }),
  riesgoPais: (pts: string): DescripcionMetrica => ({
    principal: `Riesgo país: ${pts} puntos`,
    globo:
      "Mide cuánto más rinde la deuda argentina que la de EE. UU. (EMBI Argentina, ArgentinaDatos).",
  }),
} as const;
