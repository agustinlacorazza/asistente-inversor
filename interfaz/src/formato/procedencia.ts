import { fechaDiaMes } from "./index";

/**
 * La línea de procedencia de una tarjeta de métrica (G27 E9): `<fuente>[ · <fecha corta>][ · <calificativo>]`.
 * Es la única función que arma esa cadena: ninguna pantalla la escribe a mano.
 *
 * - `fuente`: sigla o nombre propio como se escribe («BCRA», «ArgentinaDatos», «Yahoo Finance»); lo demás, en
 *   minúscula inicial («cálculo propio», «tarifario de IOL», «cargado por vos»).
 * - `fecha`: la fecha del DATO (no la de descarga), corta: «18 dic», y con año si es de otro año («18 dic 2025»).
 *   Un cálculo propio no lleva fecha: es la del informe, que ya está en el encabezado de la página.
 * - `calificativo`: como máximo uno («hace 37 días», «orientativo», «supuesto»).
 */

export interface EntradaLineaProcedencia {
  fuente: string;
  /** Fecha del dato (`AAAA-MM-DD`). Sin fecha, la línea no la lleva. */
  fecha?: string | null;
  calificativo?: string | null;
  /** Si el dato debería tener fecha y no la trae, se dice («fecha sin dato»). */
  avisarSinFecha?: boolean;
}

/** Primeras palabras comunes que se escriben en minúscula en la línea (no son siglas ni nombres propios). */
const PALABRAS_COMUNES = /^(Tarifario|Cálculo|Calculo|Cargado|Cargada)\b/;

/** Las fuentes que no llevan fecha: la fecha del dato ya está en el encabezado de la página o no existe. */
const SIN_FECHA = new Set(["cálculo propio", "cargado por vos", "sin dato"]);

export const FUENTE_CALCULO_PROPIO = "cálculo propio";
export const FUENTE_SIN_DATO = "sin dato";
/** Hay dato, pero no se puede saber de qué fuente salió: antes eso que inventar una. */
export const FUENTE_NO_IDENTIFICADA = "fuente sin dato";
/** Un dato que debería tener fecha (un tarifario) y no la trae. */
export const FECHA_SIN_DATO = "fecha sin dato";
export const PREFIJO_LECTOR_FUENTE = "Fuente: ";

/** Minúscula inicial solo para las palabras comunes; las siglas y los nombres propios se respetan. */
export function fuenteConCapitalizacion(fuente: string): string {
  const limpia = fuente.trim().replace(/\s+/g, " ");
  if (!limpia) return FUENTE_SIN_DATO;
  return PALABRAS_COMUNES.test(limpia) ? limpia.charAt(0).toLowerCase() + limpia.slice(1) : limpia;
}

export function lineaProcedencia(
  { fuente, fecha, calificativo, avisarSinFecha }: EntradaLineaProcedencia,
  anioReferencia?: number,
): string {
  const nombre = fuenteConCapitalizacion(fuente);
  const partes = [nombre];
  if (fecha && !SIN_FECHA.has(nombre)) {
    const corta = fechaDiaMes(fecha, anioReferencia);
    if (corta !== "s/d") partes.push(corta);
  } else if (avisarSinFecha) {
    partes.push(FECHA_SIN_DATO);
  }
  const extra = calificativo?.trim();
  if (extra && nombre !== FUENTE_SIN_DATO) partes.push(extra);
  return partes.join(" · ");
}

/**
 * La expresión que toda línea de procedencia tiene que cumplir (G27 §2.4). Sirve para las pruebas de unidad y
 * para el e2e: una tarjeta cuya línea no la cumple es un error de pantalla.
 */
export const EXPRESION_LINEA_PROCEDENCIA =
  /^((cálculo propio|cargado por vos|sin dato|fuente sin dato|tarifario de [\p{L}\d .&-]+|[A-ZÁÉÍÓÚÑ][\p{L}\d .&/-]*)( · \d{1,2} [a-z]{3}( \d{4})?)?|tarifario de [\p{L}\d .&-]+ · fecha sin dato)( · (hace \d+ días|orientativo|supuesto))?$/u;

/** Los ids internos que la API devuelve como `fuente` y el nombre con que se muestran. */
const NOMBRES_DE_FUENTE: Readonly<Record<string, string>> = {
  motor_local: FUENTE_CALCULO_PROPIO,
  calculo_propio: FUENTE_CALCULO_PROPIO,
  usuario: "cargado por vos",
  [FUENTE_NO_IDENTIFICADA]: FUENTE_NO_IDENTIFICADA,
};

/**
 * La fuente de una serie guardada (`codigo/inversor/adaptadores/fuentes/ingesta.py`). Las de dólar («dolar:…») las
 * cargan dos fuentes (ArgentinaDatos la historia, DolarApi el día) y la API no dice cuál dio el último punto.
 */
export function fuenteDeSerie(serie: string | null | undefined): string {
  if (serie?.startsWith("px:")) return "Yahoo Finance";
  if (serie?.startsWith("bcra:")) return "BCRA";
  if (serie === "riesgo_pais") return "ArgentinaDatos";
  return FUENTE_NO_IDENTIFICADA;
}

/** `base_local` y similares no son una fuente: la fuente real va en la referencia («ArgentinaDatos · riesgo país»). */
const FUENTES_GENERICAS = new Set(["base_local", "copia_local", "base"]);

/**
 * El nombre con que se muestra la fuente de un dato que viaja con su `Procedencia`. Sin un nombre legible, el
 * texto de la API (humanizado) o «sin dato»: nunca un identificador interno en snake_case.
 */
export function nombreDeFuente(
  procedencia: { fuente: string; referencia?: string | null; metodo?: string } | null | undefined,
): string {
  if (!procedencia) return FUENTE_SIN_DATO;
  const clave = procedencia.fuente.trim().toLowerCase();
  const conocido = NOMBRES_DE_FUENTE[clave];
  if (conocido) return conocido;
  if (procedencia.metodo === "calculado") return FUENTE_CALCULO_PROPIO;
  // Un id de serie («dolar:ccl») tampoco es una fuente: se traduce a la fuente de la serie, si se conoce.
  if (clave.includes(":") || clave === "riesgo_pais")
    return fuenteDeSerie(procedencia.fuente.trim());
  if (FUENTES_GENERICAS.has(clave)) {
    const primero = (procedencia.referencia ?? "").split(" · ")[0]?.trim() ?? "";
    if (primero) return primero;
  }
  const humana = procedencia.fuente.replace(/[_:]/g, " ").trim();
  if (!humana) return FUENTE_SIN_DATO;
  return humana.charAt(0).toUpperCase() + humana.slice(1);
}

/** La línea de una tarjeta a partir del objeto `Procedencia` del dato. */
export function lineaDeProcedencia(
  procedencia:
    | {
        fuente: string;
        referencia?: string | null;
        metodo?: string;
        fecha_dato?: string | null;
      }
    | null
    | undefined,
  anioReferencia?: number,
): string {
  if (!procedencia) return FUENTE_SIN_DATO;
  return lineaProcedencia(
    { fuente: nombreDeFuente(procedencia), fecha: procedencia.fecha_dato },
    anioReferencia,
  );
}
