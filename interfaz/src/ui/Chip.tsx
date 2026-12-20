import { cva } from "class-variance-authority";
import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { cn } from "./cn";
import { Globo } from "./Globo";
import { Icono, type NombreIcono } from "./Icono";

const variantesChip = cva(
  "inline-flex h-5 min-w-0 max-w-full items-center gap-1 whitespace-nowrap rounded-[var(--radio-sm)] border px-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium",
  {
    variants: {
      tono: {
        positivo: "border-positivo-borde bg-positivo-fondo text-positivo",
        cautela: "border-cautela-borde bg-cautela-fondo text-cautela",
        negativo: "border-negativo-borde bg-negativo-fondo text-negativo",
        info: "border-info-borde bg-info-fondo text-info",
        neutral: "border-neutral-borde bg-neutral-fondo text-neutral",
      },
    },
    defaultVariants: {
      tono: "neutral",
    },
  },
);

export type TonoChip = "positivo" | "cautela" | "negativo" | "info" | "neutral";
export type TonoEstadoChip = "positivo" | "cautela" | "negativo";

const ICONO_POR_TONO: Record<TonoChip, NombreIcono> = {
  positivo: "CircleCheck",
  cautela: "TriangleAlert",
  negativo: "CircleX",
  info: "Info",
  neutral: "CircleMinus",
};

const PUNTO_POR_TONO: Record<TonoChip, string> = {
  positivo: "bg-positivo",
  cautela: "bg-cautela",
  negativo: "bg-negativo",
  info: "bg-info",
  neutral: "bg-neutral",
};

interface PropiedadesChipBase {
  children?: ReactNode;
  conPunto?: boolean;
  puntoPulsante?: boolean;
  /**
   * Texto solo para el lector de pantalla, antepuesto al visible («Correcto: », «Atención: », «Error: »). Se pasa
   * solo cuando lo visible no deja claro el estado (por ejemplo, un número); si no, no hay prefijo.
   */
  lector?: string;
  className?: string;
}

/** Los tonos de estado (✓ ⚠ ✕) siempre llevan ícono: el color no informa solo. `conIcono` no se acepta. */
interface PropiedadesChipEstado extends PropiedadesChipBase {
  tono: TonoEstadoChip;
  conIcono?: never;
}

/** Información y neutral: el ícono es opcional y por defecto no va. */
interface PropiedadesChipLibre extends PropiedadesChipBase {
  tono?: "info" | "neutral";
  conIcono?: boolean;
}

export type PropiedadesChip = PropiedadesChipEstado | PropiedadesChipLibre;

/**
 * Mide si el texto quedó cortado con puntos suspensivos. En jsdom (ancho 0) nunca se corta, así que ahí no hay
 * globo; en el navegador el texto completo aparece en un `Globo` al pasar el mouse.
 */
function useTextoCortado(): { ref: React.RefObject<HTMLSpanElement | null>; cortado: boolean } {
  const ref = useRef<HTMLSpanElement | null>(null);
  const [cortado, setCortado] = useState(false);
  useLayoutEffect(() => {
    const nodo = ref.current;
    if (!nodo) return;
    const medir = () => setCortado(nodo.scrollWidth > nodo.clientWidth + 1);
    medir();
    if (typeof ResizeObserver !== "function") return;
    const observador = new ResizeObserver(medir);
    observador.observe(nodo);
    return () => observador.disconnect();
  }, []);
  return { ref, cortado };
}

function textoPlano(hijos: ReactNode): string | null {
  if (typeof hijos === "string" || typeof hijos === "number") return String(hijos);
  return null;
}

/** Una etiqueta de solo lectura: no se enfoca, no se clica y no tiene hover. Si hace algo, es un `Boton`. */
export function Chip({
  tono = "neutral",
  conIcono = false,
  conPunto = false,
  puntoPulsante = false,
  lector,
  children,
  className,
}: PropiedadesChip) {
  const clave: TonoChip = tono ?? "neutral";
  const esEstado = clave === "positivo" || clave === "cautela" || clave === "negativo";
  const conIconoEfectivo = esEstado || conIcono;
  const { ref, cortado } = useTextoCortado();
  const completo = textoPlano(children);

  const chip = (
    <span data-chip={clave} className={cn(variantesChip({ tono: clave }), className)}>
      {conPunto ? (
        <span
          aria-hidden="true"
          className={cn(
            "h-1.5 w-1.5 shrink-0 rounded-[var(--radio-pill)]",
            PUNTO_POR_TONO[clave],
            puntoPulsante ? "anim-pulso-estado" : "",
          )}
        />
      ) : null}
      {conIconoEfectivo ? (
        <Icono nombre={ICONO_POR_TONO[clave]} size={12} className="shrink-0" />
      ) : null}
      {lector ? <span className="sr-only">{lector}</span> : null}
      <span ref={ref} className="truncate">
        {children}
      </span>
    </span>
  );

  return (
    <Globo contenido={completo ?? ""} activo={cortado && completo !== null}>
      {chip}
    </Globo>
  );
}
