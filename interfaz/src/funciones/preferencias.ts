import { api, extraerDatos } from "../api/cliente";

export type TemaPreferencia = "claro" | "oscuro" | "sistema";
export type DensidadPreferencia = "comoda" | "compacta";
export type MonedaVista = "ARS" | "USD" | "ARS_REAL";

export type ClavePreferencia =
  | "tema"
  | "densidad"
  | "sin_solo_color"
  | "moneda_vista"
  | "objetivo_vista"
  | "aporte_inteligente"
  | "modo_rebalanceo"
  | "broker_vista";

const CLAVE_TEMA = "inversor:tema";
const CLAVE_DENSIDAD = "inversor:densidad";
const CLAVE_TRAMA = "inversor:sin_solo_color";
const CLAVE_MONEDA = "inversor:moneda_vista";

function temaResuelto(tema: TemaPreferencia): "claro" | "oscuro" {
  if (tema === "claro" || tema === "oscuro") return tema;
  if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro";
  }
  return "oscuro";
}

export function leerPreferenciaLocal<T extends string>(clave: string, defecto: T): T {
  try {
    const val = window.localStorage.getItem(clave);
    return (val as T | null) ?? defecto;
  } catch {
    return defecto;
  }
}

export function leerMonedaVistaInicial(): MonedaVista {
  const cruda = leerPreferenciaLocal<string>(CLAVE_MONEDA, "ARS");
  return cruda === "USD" || cruda === "ARS_REAL" ? cruda : "ARS";
}

export function aplicarTemaDom(tema: TemaPreferencia): void {
  const resuelto = temaResuelto(tema);
  document.documentElement.setAttribute("data-tema", resuelto);
}

export function aplicarDensidadDom(densidad: DensidadPreferencia): void {
  document.documentElement.setAttribute("data-densidad", densidad);
}

export function aplicarPreferenciasIniciales(): {
  tema: TemaPreferencia;
  densidad: DensidadPreferencia;
  sinSoloColor: boolean;
  monedaVista: MonedaVista;
} {
  // B §3.1: oscuro por defecto cuando no hay preferencia guardada
  const tema = leerPreferenciaLocal<TemaPreferencia>(CLAVE_TEMA, "oscuro");
  const densidad = leerPreferenciaLocal<DensidadPreferencia>(CLAVE_DENSIDAD, "comoda");
  const sinSoloColor = leerPreferenciaLocal<string>(CLAVE_TRAMA, "0") === "1";
  const monedaVista = leerMonedaVistaInicial();
  aplicarTemaDom(tema);
  aplicarDensidadDom(densidad);
  return { tema, densidad, sinSoloColor, monedaVista };
}

const TEMAS_VALIDOS: readonly string[] = ["claro", "oscuro", "sistema"];
const DENSIDADES_VALIDAS: readonly string[] = ["comoda", "compacta"];

function hayLocal(clave: string): boolean {
  try {
    return window.localStorage.getItem(clave) !== null;
  } catch {
    return true; // sin acceso a storage no hay nada que completar
  }
}

function guardarLocal(clave: string, valor: string): void {
  try {
    window.localStorage.setItem(clave, valor);
  } catch {
    // Sin acceso a storage en entorno restringido
  }
}

/**
 * D4 (G26 §6.2): si el navegador no tiene guardado el tema, la densidad o «No usar solo el color» (instalación
 * nueva, otro perfil, datos borrados) pero el servidor sí, se aplica y se guarda lo del servidor. Lo que ya está en el
 * navegador manda y no se pisa. Si el navegador lo tiene todo, no pregunta. Nunca falla: sin servidor, nada cambia.
 * Devuelve `true` si aplicó algo.
 */
export async function sincronizarPreferenciasDelServidor(): Promise<boolean> {
  if (hayLocal(CLAVE_TEMA) && hayLocal(CLAVE_DENSIDAD) && hayLocal(CLAVE_TRAMA)) return false;
  let guardadas: Record<string, unknown>;
  try {
    const datos = extraerDatos(await api.GET("/api/v1/preferencias"));
    guardadas = datos.preferencias ?? {};
  } catch {
    return false;
  }
  let aplico = false;
  const tema = guardadas.tema;
  if (!hayLocal(CLAVE_TEMA) && typeof tema === "string" && TEMAS_VALIDOS.includes(tema)) {
    guardarLocal(CLAVE_TEMA, tema);
    aplicarTemaDom(tema as TemaPreferencia);
    aplico = true;
  }
  const densidad = guardadas.densidad;
  if (
    !hayLocal(CLAVE_DENSIDAD) &&
    typeof densidad === "string" &&
    DENSIDADES_VALIDAS.includes(densidad)
  ) {
    guardarLocal(CLAVE_DENSIDAD, densidad);
    aplicarDensidadDom(densidad as DensidadPreferencia);
    aplico = true;
  }
  const tramas = guardadas.sin_solo_color;
  if (!hayLocal(CLAVE_TRAMA) && typeof tramas === "boolean") {
    guardarLocal(CLAVE_TRAMA, tramas ? "1" : "0");
    aplico = true;
  }
  return aplico;
}

export async function guardarPreferencia(
  clave: ClavePreferencia,
  valor: string | boolean,
): Promise<void> {
  const mapLocal: Partial<Record<ClavePreferencia, string>> = {
    tema: CLAVE_TEMA,
    densidad: CLAVE_DENSIDAD,
    sin_solo_color: CLAVE_TRAMA,
    moneda_vista: CLAVE_MONEDA,
  };

  const claveLocal = mapLocal[clave];
  if (claveLocal) {
    const serializado = typeof valor === "boolean" ? (valor ? "1" : "0") : valor;
    try {
      window.localStorage.setItem(claveLocal, serializado);
    } catch {
      // Sin acceso a storage en entorno restringido
    }
  }

  if (clave === "tema") aplicarTemaDom(valor as TemaPreferencia);
  if (clave === "densidad") aplicarDensidadDom(valor as DensidadPreferencia);

  try {
    await api.PUT("/api/v1/preferencias/{preferencia}", {
      params: { path: { preferencia: clave } },
      body: { valor },
    });
  } catch {
    // El backend puede no tener sesión aún durante pruebas unitarias
  }
}
