export interface DescripcionMetrica {
  principal: string;
  globo: string;
}

export const METRICAS_TEXTO = {
  cvar95: (monto: string, pct: string, n: number, h: number): DescripcionMetrica => ({
    principal: `En un escenario muy malo (1 de cada 20), podrías perder hasta ${monto} (${pct})`,
    globo: `CVaR 95 %: promedio del peor 5 % de ${n} escenarios a ${h} meses`,
  }),
  var95: (pct: string): DescripcionMetrica => ({
    principal: `En 19 de cada 20 escenarios, no perderías más de ${pct}`,
    globo: "VaR 95 %: percentil 5 de los escenarios",
  }),
  p10p90: (p10: string, p90: string): DescripcionMetrica => ({
    principal: `En 8 de cada 10 escenarios, entre ${p10} y ${p90}`,
    globo: "Percentiles 10 y 90",
  }),
  tir: (tir: string): DescripcionMetrica => ({
    principal: `Rinde ${tir} anual en dólares si lo tenés hasta el final`,
    globo: "TIR: tasa que iguala precio y flujos",
  }),
  duracion: (dur: string): DescripcionMetrica => ({
    principal: `Sensibilidad a tasas: si la tasa sube 1 punto, el precio baja ~${dur} %`,
    globo: "Duración modificada",
  }),
  paridad: (paridad: string): DescripcionMetrica => ({
    principal: `Cotiza al ${paridad} % de su valor técnico`,
    globo: "Paridad = precio / valor técnico",
  }),
  spread: (spread: string): DescripcionMetrica => ({
    principal: `${spread} puntos sobre los bonos del Tesoro de EE. UU.`,
    globo: "Spread vs. curva UST",
  }),
  temTea: (tem: string, tea: string): DescripcionMetrica => ({
    principal: `${tem} por mes (${tea} por año)`,
    globo: "Tasa efectiva",
  }),
  tasaReal: (real: string, fuente: string, negativa = false): DescripcionMetrica => ({
    principal: negativa
      ? `Pierde contra la inflación esperada por ${real} por mes`
      : `Le gana a la inflación esperada por ${real} por mes`,
    globo: `Tasa real ex ante con inflación esperada ${fuente}`,
  }),
  riesgoPais: (pts: string): DescripcionMetrica => ({
    principal: `Riesgo país: ${pts} puntos`,
    globo: "EMBI Argentina, ArgentinaDatos",
  }),
} as const;
