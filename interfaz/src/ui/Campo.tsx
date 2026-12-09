import { useId, type InputHTMLAttributes } from "react";
import { cn } from "./cn";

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
    <div className="flex flex-col gap-1">
      <label htmlFor={inputId} className="text-xs font-medium text-texto-2">
        {etiqueta}
      </label>
      <input
        id={inputId}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        className={cn(
          "h-9 w-full rounded-[var(--radio-md)] border bg-superficie px-3 text-sm text-texto placeholder:text-texto-3 transition-colors",
          error ? "border-negativo" : "border-borde focus:border-acento",
          className,
        )}
        {...resto}
      />
      {ayuda && !error ? (
        <p id={descripcionId} className="m-0 text-xs text-texto-3">
          {ayuda}
        </p>
      ) : null}
      {error ? (
        <p id={errorId} role="alert" className="m-0 text-xs text-negativo">
          {error}
        </p>
      ) : null}
    </div>
  );
}
