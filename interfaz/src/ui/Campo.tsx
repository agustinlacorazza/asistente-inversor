import { useId, type InputHTMLAttributes } from "react";
import { cn } from "./cn";
import { Icono } from "./Icono";

export interface PropiedadesCampo extends InputHTMLAttributes<HTMLInputElement> {
  etiqueta: string;
  ayuda?: string;
  error?: string;
  /** La etiqueta sigue siendo el nombre accesible, pero no se ve (un campo suelto dentro de una celda de tabla). */
  ocultarEtiqueta?: boolean;
}

export function Campo({
  etiqueta,
  ayuda,
  error,
  ocultarEtiqueta = false,
  id,
  className,
  ...resto
}: PropiedadesCampo) {
  const idGenerado = useId();
  const inputId = id ?? idGenerado;
  const descripcionId = ayuda ? `${inputId}-ayuda` : undefined;
  const errorId = error ? `${inputId}-error` : undefined;
  const describedBy = [descripcionId, errorId].filter(Boolean).join(" ") || undefined;

  return (
    <div className="flex flex-col gap-2">
      <label
        htmlFor={inputId}
        className={
          ocultarEtiqueta
            ? "sr-only"
            : "text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2"
        }
      >
        {etiqueta}
      </label>
      <input
        id={inputId}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        className={cn(
          "h-8 w-full rounded-[var(--radio-md)] border bg-hundido px-3 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto placeholder:text-texto-3 transition-colors duration-[var(--dur-rapida)]",
          error ? "border-negativo" : "border-borde-campo hover:border-texto-3 focus:border-acento",
          className,
        )}
        {...resto}
      />
      {ayuda && !error ? (
        <p
          id={descripcionId}
          className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3"
        >
          {ayuda}
        </p>
      ) : null}
      {error ? (
        <p
          id={errorId}
          role="alert"
          className="m-0 inline-flex items-center gap-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-negativo"
        >
          <Icono nombre="CircleAlert" size={12} className="shrink-0" />
          <span>{error}</span>
        </p>
      ) : null}
    </div>
  );
}
