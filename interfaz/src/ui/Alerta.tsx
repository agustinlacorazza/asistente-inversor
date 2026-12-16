import { cva, type VariantProps } from "class-variance-authority";
import type { ReactNode } from "react";
import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

const variantesAlerta = cva(
  "flex items-start gap-3 rounded-[var(--radio-md)] border border-borde border-l-2 bg-superficie px-3.5 py-3 text-sm shadow-[var(--sombra-1)]",
  {
    variants: {
      variante: {
        info: "border-l-info bg-info-fondo/25 text-texto",
        cautela: "border-l-cautela bg-cautela-fondo/25 text-texto",
        peligro: "border-l-negativo bg-negativo-fondo/25 text-texto",
        exito: "border-l-positivo bg-positivo-fondo/25 text-texto",
      },
    },
    defaultVariants: {
      variante: "info",
    },
  },
);

const ICONO_ALERTA: Record<
  NonNullable<VariantProps<typeof variantesAlerta>["variante"]>,
  { nombre: NombreIcono; color: string }
> = {
  info: { nombre: "Info", color: "text-info" },
  cautela: { nombre: "TriangleAlert", color: "text-cautela" },
  peligro: { nombre: "OctagonAlert", color: "text-negativo" },
  exito: { nombre: "CircleCheck", color: "text-positivo" },
};

export interface PropiedadesAlerta extends VariantProps<typeof variantesAlerta> {
  titulo?: string;
  children: ReactNode;
  accion?: ReactNode;
  className?: string;
}

export function Alerta({
  variante = "info",
  titulo,
  children,
  accion,
  className,
}: PropiedadesAlerta) {
  const cfg = ICONO_ALERTA[variante ?? "info"];
  return (
    <div
      role={variante === "peligro" || variante === "cautela" ? "alert" : "status"}
      className={cn(variantesAlerta({ variante }), className)}
    >
      <Icono nombre={cfg.nombre} size={18} className={cn("mt-0.5 shrink-0", cfg.color)} />
      <div className="min-w-0 flex-1">
        {titulo ? <p className="m-0 font-semibold text-texto">{titulo}</p> : null}
        <div className="text-texto-2">{children}</div>
      </div>
      {accion ? <div className="shrink-0">{accion}</div> : null}
    </div>
  );
}
