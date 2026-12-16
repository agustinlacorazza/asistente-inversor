import { cva, type VariantProps } from "class-variance-authority";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

const variantesBoton = cva(
  "inline-flex items-center justify-center gap-2 rounded-[var(--radio-md)] font-medium tracking-tight transition-colors cursor-pointer disabled:pointer-events-none disabled:opacity-50 min-h-8",
  {
    variants: {
      variante: {
        primario:
          "bg-primario-fondo text-primario-texto shadow-[var(--sombra-1)] hover:bg-primario-hover",
        secundario:
          "border border-borde bg-superficie text-texto hover:bg-elevado hover:border-borde-fuerte",
        fantasma: "bg-transparent text-texto-2 hover:bg-elevado hover:text-texto",
        peligro: "border border-negativo-borde bg-negativo-fondo text-negativo hover:opacity-90",
      },
      tamano: {
        md: "h-9 px-3.5 text-sm",
        sm: "h-8 px-2.5 text-xs",
      },
    },
    defaultVariants: {
      variante: "secundario",
      tamano: "md",
    },
  },
);

export interface PropiedadesBoton
  extends ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof variantesBoton> {
  icono?: NombreIcono;
  cargando?: boolean;
  children: ReactNode;
}

export function Boton({
  variante,
  tamano,
  icono,
  cargando = false,
  disabled,
  className,
  children,
  type = "button",
  ...resto
}: PropiedadesBoton) {
  return (
    <button
      type={type}
      disabled={disabled || cargando}
      className={cn(variantesBoton({ variante, tamano }), className)}
      {...resto}
    >
      {cargando ? (
        <Icono nombre="LoaderCircle" size={16} className="animate-spin" />
      ) : icono ? (
        <Icono nombre={icono} size={16} />
      ) : null}
      <span>{children}</span>
    </button>
  );
}
