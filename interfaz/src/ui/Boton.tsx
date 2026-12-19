import { cva, type VariantProps } from "class-variance-authority";
import { useId, type ButtonHTMLAttributes, type MouseEvent, type ReactNode, type Ref } from "react";
import { cn } from "./cn";
import { Globo } from "./Globo";
import { Icono, type NombreIcono } from "./Icono";

const variantesBoton = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-[var(--radio-md)] font-medium transition-[background-color,color,border-color,transform] duration-[var(--dur-rapida)] ease-out active:translate-y-[0.5px] cursor-pointer disabled:cursor-not-allowed disabled:border disabled:border-dashed disabled:border-borde-fuerte disabled:bg-transparent disabled:text-texto-3 disabled:hover:bg-transparent disabled:hover:text-texto-3 disabled:active:translate-y-0 aria-disabled:cursor-not-allowed aria-disabled:border aria-disabled:border-dashed aria-disabled:border-borde-fuerte aria-disabled:bg-transparent aria-disabled:text-texto-3 aria-disabled:hover:bg-transparent aria-disabled:hover:text-texto-3 aria-disabled:active:translate-y-0",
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
        sm: "h-7 min-h-7 px-3 text-[length:var(--texto-etiqueta)] leading-[16px]",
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
  /**
   * Deshabilita el botón explicando por qué: queda enfocable (`aria-disabled`), el clic no hace
   * nada y un globo (más el texto oculto en `aria-describedby`) muestra el motivo.
   */
  motivoDeshabilitado?: string;
  children: ReactNode;
}

export function Boton({
  ref,
  variante,
  tamano,
  icono,
  cargando = false,
  motivoDeshabilitado,
  disabled,
  className,
  children,
  type = "button",
  onClick,
  ...resto
}: PropiedadesBoton) {
  const idMotivo = useId();
  const iconSize = tamano === "sm" ? 14 : 16;
  const conMotivo = Boolean(motivoDeshabilitado) && !cargando && !disabled;
  const alHacerClic = (evento: MouseEvent<HTMLButtonElement>) => {
    if (conMotivo) {
      evento.preventDefault();
      return;
    }
    onClick?.(evento);
  };
  const boton = (
    <button
      ref={ref}
      type={type}
      disabled={disabled || cargando}
      aria-disabled={conMotivo ? true : undefined}
      aria-describedby={conMotivo ? idMotivo : undefined}
      aria-busy={cargando ? true : undefined}
      className={cn(
        variantesBoton({ variante, tamano }),
        cargando && "disabled:text-texto-2",
        className,
      )}
      onClick={alHacerClic}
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
  if (!conMotivo) return boton;
  return (
    <>
      <Globo contenido={motivoDeshabilitado ?? ""}>{boton}</Globo>
      <span id={idMotivo} className="sr-only">
        {motivoDeshabilitado}
      </span>
    </>
  );
}
