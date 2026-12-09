import { api } from "../api/cliente";

export type TemaPreferencia = "claro" | "oscuro" | "sistema";
export type DensidadPreferencia = "comoda" | "compacta";

const CLAVE_TEMA = "inversor:tema";
const CLAVE_DENSIDAD = "inversor:densidad";
const CLAVE_TRAMA = "inversor:sin_solo_color";

function temaResuelto(tema: TemaPreferencia): "claro" | "oscuro" {
  if (tema === "claro" || tema === "oscuro") return tema;
  if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro";
  }
  return "claro";
}

export function leerPreferenciaLocal<T extends string>(clave: string, defecto: T): T {
  try {
    const val = window.localStorage.getItem(clave);
    return (val as T | null) ?? defecto;
  } catch {
    return defecto;
  }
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
} {
  const tema = leerPreferenciaLocal<TemaPreferencia>(CLAVE_TEMA, "sistema");
  const densidad = leerPreferenciaLocal<DensidadPreferencia>(CLAVE_DENSIDAD, "comoda");
  const sinSoloColor = leerPreferenciaLocal<string>(CLAVE_TRAMA, "0") === "1";
  aplicarTemaDom(tema);
  aplicarDensidadDom(densidad);
  return { tema, densidad, sinSoloColor };
}

export async function guardarPreferencia(
  clave: "tema" | "densidad" | "sin_solo_color",
  valor: string | boolean,
): Promise<void> {
  const mapLocal = {
    tema: CLAVE_TEMA,
    densidad: CLAVE_DENSIDAD,
    sin_solo_color: CLAVE_TRAMA,
  } as const;

  const serializado = typeof valor === "boolean" ? (valor ? "1" : "0") : valor;
  try {
    window.localStorage.setItem(mapLocal[clave], serializado);
  } catch {
    // Sin acceso a storage en entorno restringido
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
