import type { ReactNode } from "react";
import { cn } from "./cn";

export interface PropiedadesEncabezadoPagina {
  titulo: string;
  meta?: ReactNode;
  controles?: ReactNode;
  acciones?: ReactNode;
  className?: string;
}

export function EncabezadoPagina({
  titulo,
  meta,
  controles,
  acciones,
  className,
}: PropiedadesEncabezadoPagina) {
  const tieneDerecha = Boolean(controles) || Boolean(acciones);

  return (
    <header
      className={cn(
        "mb-6 flex min-h-14 flex-col justify-between gap-3 lg:flex-row lg:items-center",
        className,
      )}
    >
      <div className="min-w-0">
        <h1 className="m-0 text-[length:var(--texto-titulo-pagina)] font-semibold leading-[28px] tracking-[-0.01em] text-texto">
          {titulo}
        </h1>
        {meta ? (
          <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
            {meta}
          </div>
        ) : null}
      </div>

      {tieneDerecha ? (
        <div className="flex flex-wrap items-center gap-3">
          {controles ? <div className="flex items-center gap-2">{controles}</div> : null}
          {controles && acciones ? (
            <span aria-hidden="true" className="hidden h-5 w-px bg-borde lg:inline-block" />
          ) : null}
          {acciones ? <div className="flex items-center gap-2">{acciones}</div> : null}
        </div>
      ) : null}
    </header>
  );
}
