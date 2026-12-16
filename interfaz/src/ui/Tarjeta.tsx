import type { ReactNode } from "react";
import { cn } from "./cn";

export interface PropiedadesTarjeta {
  titulo?: ReactNode;
  subtitulo?: ReactNode;
  accion?: ReactNode;
  pie?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Tarjeta({
  titulo,
  subtitulo,
  accion,
  pie,
  children,
  className,
}: PropiedadesTarjeta) {
  const tieneCabecera = Boolean(titulo || subtitulo || accion);
  return (
    <section
      className={cn(
        "rounded-[var(--radio-lg)] border border-borde bg-superficie p-[var(--esp-tarjeta)] shadow-[var(--sombra-1)] transition-colors",
        className,
      )}
    >
      {tieneCabecera ? (
        <header className="mb-3.5 flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            {titulo ? (
              <h2 className="m-0 text-[15px] font-semibold tracking-tight text-texto">{titulo}</h2>
            ) : null}
            {subtitulo ? <p className="m-0 mt-0.5 text-xs text-texto-2">{subtitulo}</p> : null}
          </div>
          {accion ? <div className="shrink-0">{accion}</div> : null}
        </header>
      ) : null}
      <div>{children}</div>
      {pie ? (
        <footer className="mt-3 border-t border-borde pt-2.5 text-xs text-texto-3">{pie}</footer>
      ) : null}
    </section>
  );
}
