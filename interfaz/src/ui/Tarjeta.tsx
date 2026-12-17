import type { ReactNode } from "react";
import { cn } from "./cn";

export interface PropiedadesTarjeta {
  titulo?: ReactNode;
  subtitulo?: ReactNode;
  accion?: ReactNode;
  pie?: ReactNode;
  compacta?: boolean;
  children: ReactNode;
  className?: string;
}

export function Tarjeta({
  titulo,
  subtitulo,
  accion,
  pie,
  compacta = false,
  children,
  className,
}: PropiedadesTarjeta) {
  const tieneCabecera = Boolean(titulo || subtitulo || accion);
  return (
    <section
      className={cn(
        "rounded-[var(--radio-lg)] border border-borde bg-superficie transition-colors duration-[var(--dur-rapida)]",
        compacta ? "p-4" : "p-[var(--esp-tarjeta)]",
        className,
      )}
    >
      {tieneCabecera ? (
        <header className="mb-4 flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            {titulo ? (
              <h2 className="m-0 text-[length:var(--texto-titulo-seccion)] font-semibold leading-[22px] tracking-[-0.005em] text-texto">
                {titulo}
              </h2>
            ) : null}
            {subtitulo ? (
              <p className="m-0 mt-0.5 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                {subtitulo}
              </p>
            ) : null}
          </div>
          {accion ? <div className="shrink-0">{accion}</div> : null}
        </header>
      ) : null}
      <div>{children}</div>
      {pie ? (
        <footer className="mt-3 border-t border-borde pt-3 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
          {pie}
        </footer>
      ) : null}
    </section>
  );
}
