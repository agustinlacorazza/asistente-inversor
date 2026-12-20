import { cva, type VariantProps } from "class-variance-authority";
import { useId, type ButtonHTMLAttributes, type MouseEvent, type ReactNode, type Ref } from "react";
import { cn } from "./cn";
import { Globo } from "./Globo";
import { Icono, type NombreIcono } from "./Icono";

/** Lo que comparten todos los botones deshabilitados: el cursor y que no «baje» al apretarlo. */
const DESHABILITADO_COMUN =
  "disabled:cursor-not-allowed disabled:active:translate-y-0 aria-disabled:cursor-not-allowed aria-disabled:active:translate-y-0";

/** Primario, secundario y peligro: borde punteado y sin relleno (nunca azul, nunca opacidad). */
const DESHABILITADO_CAJA =
  "disabled:border disabled:border-dashed disabled:border-borde-fuerte disabled:bg-transparent disabled:text-texto-3 disabled:hover:bg-transparent disabled:hover:text-texto-3 aria-disabled:border aria-disabled:border-dashed aria-disabled:border-borde-fuerte aria-disabled:bg-transparent aria-disabled:text-texto-3 aria-disabled:hover:bg-transparent aria-disabled:hover:text-texto-3";

/** Fantasma y enlace no tienen borde cuando están activos: deshabilitados tampoco (R2). */
const DESHABILITADO_SIN_CAJA =
  "disabled:bg-transparent disabled:text-texto-3 disabled:hover:bg-transparent disabled:hover:text-texto-3 disabled:hover:no-underline aria-disabled:bg-transparent aria-disabled:text-texto-3 aria-disabled:hover:bg-transparent aria-disabled:hover:text-texto-3 aria-disabled:hover:no-underline";

const variantesBoton = cva(
  `inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-[var(--radio-md)] font-medium transition-[background-color,color,border-color,transform] duration-[var(--dur-rapida)] ease-out active:translate-y-[0.5px] cursor-pointer ${DESHABILITADO_COMUN}`,
  {
    variants: {
      variante: {
        primario: `bg-primario-fondo text-primario-texto hover:bg-primario-hover data-[forzar-estado=hover]:bg-primario-hover ${DESHABILITADO_CAJA}`,
        secundario: `border border-borde-fuerte bg-superficie text-texto hover:bg-hover data-[forzar-estado=hover]:bg-hover ${DESHABILITADO_CAJA}`,
        fantasma: `bg-transparent text-texto-2 hover:bg-hover hover:text-texto data-[forzar-estado=hover]:bg-hover data-[forzar-estado=hover]:text-texto ${DESHABILITADO_SIN_CAJA}`,
        peligro: `border border-negativo-borde bg-transparent text-negativo hover:bg-negativo-fondo data-[forzar-estado=hover]:bg-negativo-fondo ${DESHABILITADO_CAJA}`,
        enlace: `bg-transparent px-0 text-acento underline-offset-[3px] hover:underline data-[forzar-estado=hover]:underline ${DESHABILITADO_SIN_CAJA}`,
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
  /**
   * Muestra el giro y bloquea el clic, pero el botón NO se deshabilita: usa `aria-disabled` + `aria-busy` para no
   * perder el foco del teclado (R1).
   */
  cargando?: boolean;
  /**
   * Deshabilita el botón explicando por qué: queda enfocable (`aria-disabled`), el clic no hace
   * nada y un globo (más el texto oculto en `aria-describedby`) muestra el motivo.
   */
  motivoDeshabilitado?: string;
  /**
   * Repite el motivo como texto visible debajo del botón (R5): en pantallas táctiles no hay globo y en un
   * formulario la persona necesita saber qué le falta. Solo tiene efecto con `motivoDeshabilitado`.
   */
  motivoVisible?: boolean;
  children: ReactNode;
}

export function Boton({
  ref,
  variante,
  tamano,
  icono,
  cargando = false,
  motivoDeshabilitado,
  motivoVisible = false,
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
  const bloqueado = conMotivo || cargando;
  const alHacerClic = (evento: MouseEvent<HTMLButtonElement>) => {
    if (bloqueado) {
      evento.preventDefault();
      return;
    }
    onClick?.(evento);
  };
  const boton = (
    <button
      ref={ref}
      type={type}
      disabled={disabled}
      aria-disabled={bloqueado ? true : undefined}
      aria-describedby={conMotivo ? idMotivo : undefined}
      aria-busy={cargando ? true : undefined}
      className={cn(
        variantesBoton({ variante, tamano }),
        cargando && "aria-disabled:text-texto-2",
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
  const globo = <Globo contenido={motivoDeshabilitado ?? ""}>{boton}</Globo>;
  if (!motivoVisible) {
    return (
      <>
        {globo}
        <span id={idMotivo} className="sr-only">
          {motivoDeshabilitado}
        </span>
      </>
    );
  }
  return (
    <span className="inline-flex flex-col items-start gap-1">
      {globo}
      <span
        id={idMotivo}
        className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3"
      >
        {motivoDeshabilitado}
      </span>
    </span>
  );
}
