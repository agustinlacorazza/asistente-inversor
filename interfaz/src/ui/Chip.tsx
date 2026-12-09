import { cva, type VariantProps } from "class-variance-authority";
import type { ReactNode } from "react";
import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

const variantesChip = cva(
  "inline-flex items-center gap-1 rounded-[var(--radio-pill)] border px-2 py-0.5 text-xs font-medium",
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

export interface PropiedadesChip extends VariantProps<typeof variantesChip> {
  children: ReactNode;
  conIcono?: boolean;
  className?: string;
}

export function Chip({ tono = "neutral", conIcono = false, children, className }: PropiedadesChip) {
  const nombreIcono = ICONO_POR_TONO[tono ?? "neutral"];
  return (
    <span className={cn(variantesChip({ tono }), className)}>
      {conIcono ? <Icono nombre={nombreIcono} size={13} /> : null}
      <span>{children}</span>
    </span>
  );
}
