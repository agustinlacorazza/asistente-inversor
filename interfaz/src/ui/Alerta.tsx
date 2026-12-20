import { cva, type VariantProps } from "class-variance-authority";
import type { ReactNode } from "react";
import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

const variantesAlerta = cva(
  "flex items-start gap-3 rounded-[var(--radio-lg)] border px-4 py-3 text-[length:var(--texto-cuerpo-sm)] leading-[20px]",
  {
    variants: {
      variante: {
        info: "border-info-borde bg-info-fondo text-texto",
        cautela: "border-cautela-borde bg-cautela-fondo text-texto",
        peligro: "border-negativo-borde bg-negativo-fondo text-texto",
        exito: "border-positivo-borde bg-positivo-fondo text-texto",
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
  /**
   * Cómo se anuncia. Por defecto, `alert` para cautela y peligro, `status` para el resto. `ninguno`: un aviso que se
   * lee en el orden de la página y no interrumpe (los de resultados que ya estaban cuando se cargó la pantalla).
   */
  rol?: "alert" | "status" | "ninguno";
  /** Atributos `data-*` del aviso (por ejemplo, `data-testid`). */
  datos?: Readonly<Record<`data-${string}`, string>>;
}

export function Alerta({
  variante = "info",
  titulo,
  children,
  accion,
  className,
  rol,
  datos,
}: PropiedadesAlerta) {
  const cfg = ICONO_ALERTA[variante ?? "info"];
  const porDefecto = variante === "peligro" || variante === "cautela" ? "alert" : "status";
  const rolFinal = rol ?? porDefecto;
  return (
    <div
      {...datos}
      role={rolFinal === "ninguno" ? undefined : rolFinal}
      className={cn(variantesAlerta({ variante }), className)}
    >
      <Icono nombre={cfg.nombre} size={16} className={cn("mt-1 shrink-0", cfg.color)} />
      <div className="min-w-0 flex-1">
        {titulo ? <p className="m-0 font-semibold text-texto">{titulo}</p> : null}
        <div className="text-texto-2">{children}</div>
      </div>
      {accion ? <div className="shrink-0">{accion}</div> : null}
    </div>
  );
}
