import { useId, type InputHTMLAttributes } from "react";
import { cn } from "./cn";
import { Icono } from "./Icono";

export interface PropiedadesCampo extends InputHTMLAttributes<HTMLInputElement> {
  etiqueta: string;
  ayuda?: string;
  error?: string;
}

export function Campo({ etiqueta, ayuda, error, id, className, ...resto }: PropiedadesCampo) {
  const idGenerado = useId();
  const inputId = id ?? idGenerado;
  const descripcionId = ayuda ? `${inputId}-ayuda` : undefined;
  const errorId = error ? `${inputId}-error` : undefined;
  const describedBy = [descripcionId, errorId].filter(Boolean).join(" ") || undefined;

  return (
    <div className="flex flex-col gap-1.5">
      <label
        htmlFor={inputId}
        className="text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2"
      >
        {etiqueta}
      </label>
      <input
        id={inputId}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        className={cn(
          "h-8 w-full rounded-[var(--radio-md)] border bg-hundido px-2.5 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto placeholder:text-texto-3 transition-colors duration-[var(--dur-rapida)]",
          error
            ? "border-negativo"
            : "border-borde-fuerte hover:border-texto-3 focus:border-acento",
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
