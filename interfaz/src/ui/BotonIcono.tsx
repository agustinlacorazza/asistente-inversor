import type { ButtonHTMLAttributes } from "react";
import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

export interface PropiedadesBotonIcono extends Omit<
  ButtonHTMLAttributes<HTMLButtonElement>,
  "aria-label" | "children"
> {
  icono: NombreIcono;
  etiqueta: string;
  tamanoIcono?: number;
}

export function BotonIcono({
  icono,
  etiqueta,
  tamanoIcono = 18,
  className,
  type = "button",
  ...resto
}: PropiedadesBotonIcono) {
  return (
    <button
      type={type}
      aria-label={etiqueta}
      title={etiqueta}
      className={cn(
        "inline-flex h-8 w-8 min-h-8 min-w-8 items-center justify-center rounded-[var(--radio-md)] border border-transparent text-texto-2 transition-colors hover:bg-elevado hover:text-texto cursor-pointer disabled:pointer-events-none disabled:opacity-50",
        className,
      )}
      {...resto}
    >
      <Icono nombre={icono} size={tamanoIcono} />
    </button>
  );
}
