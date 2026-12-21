import type { Procedencia } from "../dominio/Cifra";
import { fuenteDeSerie } from "../formato/procedencia";

/**
 * De qué serie sale cada indicador del tablero. Es el espejo de `INDICADORES` en
 * `codigo/inversor/dominio/mercado/tablero.py`: la API no manda la serie, solo la clave.
 */
const SERIE_DE_INDICADOR: Readonly<Record<string, string>> = {
  inflacion: "bcra:inflacion_mensual",
  inflacion_anual: "bcra:inflacion_anual",
  rem: "bcra:rem_12m",
  ccl: "dolar:ccl",
  mep: "dolar:mep",
  oficial: "dolar:oficial",
  riesgo: "riesgo_pais",
  reservas: "bcra:reservas",
  badlar: "bcra:badlar",
  acciones: "px:ARGT",
  sp500: "px:SPY",
  nasdaq: "px:QQQ",
  chips: "px:SMH",
  ia: "px:BOTZ",
  wti: "px:CL=F",
  brent: "px:BZ=F",
  oro: "px:GLD",
  t10: "px:^TNX",
  t3m: "px:^IRX",
  dxy: "px:DX-Y.NYB",
  vix: "px:^VIX",
  emergentes: "px:EEM",
  brasil: "px:EWZ",
};

/** La procedencia de una fila del tablero: la fuente de su serie y la fecha de SU dato (sin fecha, ninguna). */
export function procedenciaDeIndicador(fila: { clave?: unknown; fecha?: unknown }): Procedencia {
  const serie = SERIE_DE_INDICADOR[String(fila.clave ?? "")];
  return {
    fuente: fuenteDeSerie(serie),
    referencia: serie ? `Serie ${serie}` : "Tablero",
    fecha_dato: typeof fila.fecha === "string" ? fila.fecha : null,
    obtenido: null,
    metodo: "directo",
  };
}
