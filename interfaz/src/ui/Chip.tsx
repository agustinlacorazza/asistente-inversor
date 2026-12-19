import { cva, type VariantProps } from "class-variance-authority";
import type { ReactNode } from "react";
import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

const variantesChip = cva(
  "inline-flex h-5 min-w-0 max-w-full items-center gap-2 whitespace-nowrap rounded-[var(--radio-sm)] border px-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium",
  {
    variants: {
      tono: {
        positivo: "border-positivo-borde bg-positivo-fondo text-positivo",
        cautela: "border-cautela-borde bg-cautela-fondo text-cautela",
        negativo: "border-negativo-borde bg-negativo-fondo text-negativo",
        info: "border-info-borde bg-info-fondo text-info",
        neutral: "border-neutral-borde bg-neutral-fondo text-neutral",
      },
    },
    defaultVariants: {
      tono: "neutral",
    },
  },
);

const ICONO_POR_TONO: Record<
  NonNullable<VariantProps<typeof variantesChip>["tono"]>,
  NombreIcono
> = {
  positivo: "CircleCheck",
  cautela: "TriangleAlert",
  negativo: "OctagonAlert",
  info: "Info",
  neutral: "CircleMinus",
};

const PUNTO_POR_TONO: Record<NonNullable<VariantProps<typeof variantesChip>["tono"]>, string> = {
  positivo: "bg-positivo",
  cautela: "bg-cautela",
  negativo: "bg-negativo",
  info: "bg-info",
  neutral: "bg-neutral",
};

export interface PropiedadesChip extends VariantProps<typeof variantesChip> {
  children?: ReactNode;
  conIcono?: boolean;
  conPunto?: boolean;
  puntoPulsante?: boolean;
  className?: string;
  /**
   * Dibuja el texto con CSS (`::after`) en lugar de ponerlo en el DOM. Es para chips que resumen algo que el
   * nombre accesible del control ya dice con otras palabras (por ejemplo, los brokers del `MultiSelector`): así
   * el texto visible no se compara letra por letra con el nombre (WCAG 2.5.3). No usar con texto que sea el único
   * lugar donde se lee algo.
   */
  textoEnCss?: string;
}

export function Chip({
  tono = "neutral",
  conIcono = false,
  conPunto = false,
  puntoPulsante = false,
  children,
  className,
  textoEnCss,
}: PropiedadesChip) {
  const clave = tono ?? "neutral";
  const nombreIcono = ICONO_POR_TONO[clave];
  return (
    <span className={cn(variantesChip({ tono }), className)}>
      {conPunto ? (
        <span
          aria-hidden="true"
          className={cn(
            "h-1.5 w-1.5 shrink-0 rounded-[var(--radio-pill)]",
            PUNTO_POR_TONO[clave],
            puntoPulsante ? "anim-pulso-estado" : "",
          )}
        />
      ) : null}
      {conIcono ? <Icono nombre={nombreIcono} size={12} /> : null}
      {textoEnCss !== undefined ? (
        <span data-texto={textoEnCss} className="truncate after:content-[attr(data-texto)]" />
      ) : (
        <span className="truncate">{children}</span>
      )}
    </span>
  );
}
