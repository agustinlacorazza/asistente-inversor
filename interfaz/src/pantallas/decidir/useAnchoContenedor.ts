import { useLayoutEffect, useState } from "react";

/**
 * El ancho útil del elemento (el contenido de la pantalla, no la ventana) o `null` si todavía no se pudo medir
 * (la primera pintada, o un entorno sin medidas). Quien lo use trata `null` como «ancho suficiente». Devuelve una
 * referencia de función: sirve aunque el elemento aparezca después de la primera pintada (tras cargar los datos).
 */
export function useAnchoContenedor<T extends HTMLElement>(): [
  (nodo: T | null) => void,
  number | null,
] {
  const [nodo, setNodo] = useState<T | null>(null);
  const [ancho, setAncho] = useState<number | null>(null);

  useLayoutEffect(() => {
    if (!nodo) return undefined;
    const medir = () => {
      const w = nodo.clientWidth;
      setAncho(w > 0 ? w : null);
    };
    medir();
    if (typeof ResizeObserver === "undefined") return undefined;
    const observador = new ResizeObserver(medir);
    observador.observe(nodo);
    return () => observador.disconnect();
  }, [nodo]);

  return [setNodo, ancho];
}

/** Los tres modos de la pantalla según el ancho del contenido (G27 §1.2). */
export type ModoZonas = "resumen" | "linea" | "acoplado";

export const ANCHO_LINEA = 900;
export const ANCHO_ACOPLADO = 960;

export function modoDeAncho(ancho: number | null): ModoZonas {
  if (ancho === null || ancho >= ANCHO_ACOPLADO) return "acoplado";
  return ancho >= ANCHO_LINEA ? "linea" : "resumen";
}
