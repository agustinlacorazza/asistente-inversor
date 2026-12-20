/** Textos de los gráficos (DS10 y DS12): leyendas en lenguaje llano y lecturas del cursor. */
export const TEXTOS_GRAFICOS = {
  abanico: {
    leyendaMediana: "Escenario del medio",
    leyendaCentral: "La mitad de los escenarios cae acá",
    leyendaAmplia: "8 de cada 10 escenarios caen acá",
    columnaMalo: "Escenario malo",
    columnaBueno: "Escenario bueno",
    columnaMedio: "Escenario del medio",
    lectura: (periodo: string, medio: string, malo: string, bueno: string) =>
      `${periodo}: escenario del medio ${medio}; 8 de cada 10 escenarios entre ${malo} y ${bueno}`,
  },
  dispersion: {
    lectura: (nombre: string, x: string, y: string, ejeX: string, ejeY: string) =>
      `${nombre}: ${ejeX} ${x}; ${ejeY} ${y}`,
  },
  vacio: "Todavía no hay suficientes puntos para dibujar este gráfico.",
  vacioTitulo: "Todavía no hay datos para este gráfico",
} as const;
