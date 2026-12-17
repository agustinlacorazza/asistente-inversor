import { cva, type VariantProps } from "class-variance-authority";
import type { ButtonHTMLAttributes, ReactNode, Ref } from "react";
import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

const variantesBoton = cva(
  "inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-[var(--radio-md)] font-medium transition-[background-color,color,border-color,transform] duration-[var(--dur-rapida)] ease-out active:translate-y-[0.5px] cursor-pointer disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variante: {
        primario: "bg-primario-fondo text-primario-texto hover:bg-primario-hover",
        secundario: "border border-borde-fuerte bg-superficie text-texto hover:bg-elevado",
        fantasma: "bg-transparent text-texto-2 hover:bg-elevado hover:text-texto",
        peligro:
          "border border-negativo-borde bg-transparent text-negativo hover:bg-negativo-fondo",
        enlace: "bg-transparent px-0 text-acento underline-offset-[3px] hover:underline",
      },
      tamano: {
        sm: "h-7 min-h-7 px-2.5 text-[length:var(--texto-etiqueta)] leading-[16px]",
        md: "h-8 min-h-8 px-3 text-[length:var(--texto-cuerpo-sm)] leading-[20px]",
        lg: "h-9 min-h-9 px-4 text-[length:var(--texto-cuerpo)] leading-[20px]",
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
  ref?: Ref<HTMLButtonElement>;
  icono?: NombreIcono;
  cargando?: boolean;
  children: ReactNode;
}

export function Boton({
  ref,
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
  const iconSize = tamano === "sm" ? 14 : 16;
  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || cargando}
      aria-busy={cargando ? true : undefined}
      className={cn(variantesBoton({ variante, tamano }), className)}
      {...resto}
    >
      {cargando ? (
        <Icono nombre="LoaderCircle" size={14} className="shrink-0 animate-spin" />
      ) : icono ? (
        <Icono nombre={icono} size={iconSize} className="shrink-0" />
      ) : null}
      <span>{children}</span>
    </button>
  );
}
