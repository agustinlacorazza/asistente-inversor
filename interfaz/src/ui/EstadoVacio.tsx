import type { ReactNode } from "react";
import { Icono, type NombreIcono } from "./Icono";

export interface PropiedadesEstadoVacio {
  icono?: NombreIcono;
  titulo: string;
  descripcion: string;
  accion?: ReactNode;
}

export function EstadoVacio({
  icono = "Archive",
  titulo,
  descripcion,
  accion,
}: PropiedadesEstadoVacio) {
  return (
    <div className="flex flex-col items-center justify-center rounded-[var(--radio-lg)] border border-dashed border-borde bg-hundido/60 px-6 py-10 text-center">
      <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-full border border-borde bg-superficie text-texto-2">
        <Icono nombre={icono} size={20} />
      </div>
      <h2 className="m-0 text-sm font-semibold text-texto">{titulo}</h2>
      <p className="m-0 mt-1 max-w-md text-xs text-texto-2">{descripcion}</p>
      {accion ? <div className="mt-4">{accion}</div> : null}
    </div>
  );
}
