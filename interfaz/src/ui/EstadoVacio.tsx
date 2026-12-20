import type { ReactNode } from "react";
import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

export interface PropiedadesEstadoVacio {
  icono?: NombreIcono;
  titulo: string;
  descripcion: string;
  accion?: ReactNode;
  /** Dentro de una `Tarjeta` o `Tabla`: sin borde, sin fondo y sin radio (no hay caja dentro de una caja). */
  incrustada?: boolean;
}

export function EstadoVacio({
  icono = "Archive",
  titulo,
  descripcion,
  accion,
  incrustada = false,
}: PropiedadesEstadoVacio) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center text-center",
        incrustada
          ? "px-6 py-8"
          : "rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie px-6 py-10",
      )}
    >
      <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-[var(--radio-pill)] bg-hundido text-texto-2">
        <Icono nombre={icono} size={20} />
      </div>
      <h2 className="m-0 text-[length:var(--texto-cuerpo)] leading-[20px] font-semibold text-texto">
        {titulo}
      </h2>
      <p className="m-0 mt-1 max-w-[48ch] text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
        {descripcion}
      </p>
      {accion ? <div className="mt-4">{accion}</div> : null}
    </div>
  );
}
