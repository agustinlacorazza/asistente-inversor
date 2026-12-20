import type { HTMLAttributes } from "react";
import { cn } from "./cn";

/**
 * Bloque «hundido»: un fondo más hundido que la superficie, sin borde, para contenido de otra naturaleza (un
 * registro, un código, una cita, una vista previa). Nunca va dentro de otro `Hundido` ni lleva borde propio.
 */
export function Hundido({ className, ...resto }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      data-superficie="hundido"
      className={cn("rounded-[var(--radio-md)] bg-hundido p-3", className)}
      {...resto}
    />
  );
}
