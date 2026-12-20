import { useCallback, useMemo, useState, type KeyboardEvent, type MouseEvent } from "react";

/**
 * Cursor de los gráficos (DS10): un solo elemento enfocable por gráfico; `←` `→` (o `↑` `↓` en barras) mueven el
 * cursor entre puntos, `Home` y `End` van a los extremos, `Esc` lo oculta y el puntero lo sigue. La lectura es texto
 * (`texto`, para un `role="status"`): el color nunca es lo único que dice dónde está el cursor.
 */
export interface PuntoCursor {
  /** Identifica al punto (estable entre renders). */
  clave: string;
  /** La lectura completa del punto: «Mar 2026: Plan +1,2%; Inflación +0,9%». */
  etiqueta: string;
  /** Posición del punto sobre el eje del cursor, en unidades del `viewBox`. */
  x: number;
}

export interface OpcionesCursor {
  puntos: readonly PuntoCursor[];
  /** Largo del `viewBox` sobre el eje del cursor (ancho para `eje: "x"`, alto para `eje: "y"`). */
  largoVista: number;
  /** Nombre accesible del gráfico. */
  nombre: string;
  descripcionId?: string;
  /** Eje sobre el que se mueve el cursor: `x` (columnas, series en el tiempo) o `y` (barras horizontales). */
  eje?: "x" | "y";
  /**
   * Para gráficos donde el punto más cercano no se decide por un solo eje (dispersión): recibe la posición del puntero
   * en unidades del `viewBox` y devuelve el índice.
   */
  cercano?: (x: number, y: number) => number | null;
  /** Ancho y alto del `viewBox` (solo hacen falta con `cercano`). */
  anchoVista?: number;
  altoVista?: number;
  /** Deja el cursor puesto en un punto desde el principio (solo el muestrario: así la captura lo muestra). */
  cursorInicial?: number;
}

export interface CursorGrafico {
  indice: number | null;
  punto: PuntoCursor | null;
  /** La lectura del punto activo, o `""` si no hay cursor. */
  texto: string;
  /** Va en el `<svg>`: lo hace enfocable, con nombre, y le conecta el puntero y el teclado. */
  propsDelElemento: {
    role: "img";
    tabIndex: 0;
    "aria-label": string;
    "aria-describedby"?: string;
    onMouseMove: (e: MouseEvent<SVGSVGElement>) => void;
    onMouseLeave: () => void;
    onKeyDown: (e: KeyboardEvent<SVGSVGElement>) => void;
    onBlur: () => void;
  };
}

export function useCursorGrafico({
  puntos,
  largoVista,
  nombre,
  descripcionId,
  eje = "x",
  cercano,
  anchoVista,
  altoVista,
  cursorInicial,
}: OpcionesCursor): CursorGrafico {
  const [indice, setIndice] = useState<number | null>(cursorInicial ?? null);
  const n = puntos.length;
  const indiceValido = indice !== null && indice >= 0 && indice < n ? indice : null;

  const alMover = useCallback(
    (e: MouseEvent<SVGSVGElement>) => {
      if (n === 0) return;
      const caja = e.currentTarget.getBoundingClientRect();
      if (caja.width <= 0 || caja.height <= 0) return;
      if (cercano) {
        const vx = ((e.clientX - caja.left) / caja.width) * (anchoVista ?? largoVista);
        const vy = ((e.clientY - caja.top) / caja.height) * (altoVista ?? largoVista);
        const k = cercano(vx, vy);
        if (k !== null) setIndice(k);
        return;
      }
      const pos =
        eje === "x"
          ? ((e.clientX - caja.left) / caja.width) * largoVista
          : ((e.clientY - caja.top) / caja.height) * largoVista;
      let mejor = 0;
      let distMejor = Number.POSITIVE_INFINITY;
      puntos.forEach((p, k) => {
        const d = Math.abs(p.x - pos);
        if (d < distMejor) {
          distMejor = d;
          mejor = k;
        }
      });
      setIndice(mejor);
    },
    [altoVista, anchoVista, cercano, eje, largoVista, n, puntos],
  );

  const alTeclear = useCallback(
    (e: KeyboardEvent<SVGSVGElement>) => {
      if (n === 0) return;
      const adelante = eje === "x" ? "ArrowRight" : "ArrowDown";
      const atras = eje === "x" ? "ArrowLeft" : "ArrowUp";
      // Las flechas del otro eje también sirven (en barras, ← → recorren igual que ↑ ↓).
      const esAdelante = e.key === adelante || e.key === "ArrowRight" || e.key === "ArrowDown";
      const esAtras = e.key === atras || e.key === "ArrowLeft" || e.key === "ArrowUp";
      if (esAdelante) {
        e.preventDefault();
        setIndice((prev) => (prev === null ? 0 : Math.min(n - 1, prev + 1)));
      } else if (esAtras) {
        e.preventDefault();
        setIndice((prev) => (prev === null ? n - 1 : Math.max(0, prev - 1)));
      } else if (e.key === "Home") {
        e.preventDefault();
        setIndice(0);
      } else if (e.key === "End") {
        e.preventDefault();
        setIndice(n - 1);
      } else if (e.key === "Escape") {
        setIndice(null);
      }
    },
    [eje, n],
  );

  const punto = indiceValido !== null ? (puntos[indiceValido] ?? null) : null;

  return useMemo(
    () => ({
      indice: indiceValido,
      punto,
      texto: punto?.etiqueta ?? "",
      propsDelElemento: {
        role: "img" as const,
        tabIndex: 0 as const,
        "aria-label": nombre,
        "aria-describedby": descripcionId,
        onMouseMove: alMover,
        onMouseLeave: () => setIndice(null),
        onKeyDown: alTeclear,
        onBlur: () => setIndice(null),
      },
    }),
    [alMover, alTeclear, descripcionId, indiceValido, nombre, punto],
  );
}
