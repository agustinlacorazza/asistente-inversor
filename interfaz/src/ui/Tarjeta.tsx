import type { ReactNode } from "react";
import { cn } from "./cn";

export interface PropiedadesTarjeta {
  titulo?: ReactNode;
  subtitulo?: ReactNode;
  accion?: ReactNode;
  pie?: ReactNode;
  /** Padding de 16 (12 en densidad compacta) en lugar del de 20 (16). */
  compacta?: boolean;
  /**
   * Nivel del encabezado: `2` (por defecto) o `3` cuando la tarjeta está dentro de una sección que ya tiene su `h2`,
   * para no romper el orden de encabezados.
   */
  nivelTitulo?: 2 | 3;
  /** Marca la sección como ocupada (`aria-busy`) mientras sus esqueletos incrustados se muestran. */
  cargando?: boolean;
  children: ReactNode;
  className?: string;
}

/**
 * Una sola superficie. Adentro se separa con espacio, divisores o un `Hundido`, nunca con otra caja con borde y
 * fondo. No es clicable ni tiene hover: si lleva a algún lado, lleva un enlace explícito.
 */
export function Tarjeta({
  titulo,
  subtitulo,
  accion,
  pie,
  compacta = false,
  nivelTitulo = 2,
  cargando = false,
  children,
  className,
}: PropiedadesTarjeta) {
  const tieneCabecera = Boolean(titulo || subtitulo || accion);
  const Titulo = nivelTitulo === 3 ? "h3" : "h2";
  return (
    <section
      aria-busy={cargando ? true : undefined}
      className={cn(
        "rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie",
        compacta ? "p-[var(--esp-tarjeta-metrica)]" : "p-[var(--esp-tarjeta)]",
        className,
      )}
    >
      {tieneCabecera ? (
        <header className="mb-4 flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            {titulo ? (
              <Titulo className="m-0 text-[length:var(--texto-titulo-seccion)] font-semibold leading-6 tracking-[-0.005em] text-texto">
                {titulo}
              </Titulo>
            ) : null}
            {subtitulo ? (
              <p className="m-0 mt-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                {subtitulo}
              </p>
            ) : null}
          </div>
          {accion ? <div className="shrink-0">{accion}</div> : null}
        </header>
      ) : null}
      <div>{children}</div>
      {pie ? (
        <footer className="mt-4 border-t border-borde pt-3 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
          {pie}
        </footer>
      ) : null}
    </section>
  );
}
