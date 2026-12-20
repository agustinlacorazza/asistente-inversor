/**
 * Los términos técnicos, en un solo lugar (DS12). La pantalla dice la cosa en lenguaje llano y el término técnico va
 * en el globo de ayuda (`TerminoGlosario`) o en la ayuda de la métrica: «Término técnico: CVaR 95 %».
 *
 * Este archivo es la lista blanca de `pruebas/reglas/jerga.test.ts`: es el único lugar de `src/textos/` donde
 * pueden aparecer estas palabras como literales.
 */
export const TERMINO_TECNICO = {
  cvar95: "CVaR 95 %",
  var95: "VaR 95 %",
  percentiles1090: "Percentiles 10 y 90",
  percentiles2575: "Percentiles 25 y 75",
  mediana: "Percentil 50 (mediana)",
  duracionModificada: "Duración modificada",
  spreadUst: "Spread vs. curva UST",
  tasaRealExAnte: "Tasa real ex ante",
  tir: "TIR",
} as const;

/** Arma «Término técnico: X» para el final de un globo de ayuda. */
export function conTerminoTecnico(explicacion: string, termino: string): string {
  return `${explicacion} Término técnico: ${termino}.`;
}
