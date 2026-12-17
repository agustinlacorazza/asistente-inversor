import { api } from "../api/cliente";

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
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "oscuro";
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
