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
  tamanoIcono = 16,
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
        "inline-flex h-7 w-7 min-h-7 min-w-7 items-center justify-center rounded-[var(--radio-md)] border border-transparent text-texto-2 transition-colors duration-[var(--dur-rapida)] hover:bg-hover hover:text-texto cursor-pointer disabled:cursor-not-allowed disabled:text-texto-3 disabled:hover:bg-transparent disabled:hover:text-texto-3",
        className,
      )}
      {...resto}
    >
      <Icono nombre={icono} size={tamanoIcono} />
    </button>
  );
}
