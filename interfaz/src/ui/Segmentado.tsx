import type { KeyboardEvent } from "react";
import { cn } from "./cn";

export interface OpcionSegmentado<T extends string> {
  valor: T;
  etiqueta: string;
}

export interface PropiedadesSegmentado<T extends string> {
  etiqueta: string;
  valor: T;
  opciones: readonly OpcionSegmentado<T>[];
  alCambiar: (valor: T) => void;
  tamano?: "sm" | "md";
  className?: string;
}

export function Segmentado<T extends string>({
  etiqueta,
  valor,
  opciones,
  alCambiar,
  tamano = "md",
  className,
}: PropiedadesSegmentado<T>) {
  const manejarTecla = (e: KeyboardEvent<HTMLButtonElement>, indice: number) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    const delta = e.key === "ArrowRight" ? 1 : -1;
    const siguiente = opciones[(indice + delta + opciones.length) % opciones.length];
    if (siguiente) alCambiar(siguiente.valor);
  };

  return (
    <div
      role="radiogroup"
      aria-label={etiqueta}
      className={cn(
        "inline-flex items-center rounded-[var(--radio-md)] border border-borde bg-hundido p-0.5",
        tamano === "sm" ? "h-7" : "h-8",
        className,
      )}
    >
      {opciones.map((op, indice) => {
        const activo = op.valor === valor;
        return (
          <button
            key={op.valor}
            type="button"
            role="radio"
            aria-checked={activo}
            onClick={() => alCambiar(op.valor)}
            onKeyDown={(e) => manejarTecla(e, indice)}
            className={cn(
              "inline-flex items-center rounded-[var(--radio-sm)] px-2.5 text-[length:var(--texto-etiqueta)] leading-[16px] transition-colors duration-[var(--dur-rapida)] cursor-pointer whitespace-nowrap",
              tamano === "sm" ? "h-6" : "h-7",
              activo
                ? "border border-borde-fuerte bg-elevado font-medium text-texto"
                : "border border-transparent text-texto-2 hover:text-texto",
            )}
          >
            {op.etiqueta}
          </button>
        );
      })}
    </div>
  );
}
