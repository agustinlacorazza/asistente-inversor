import { useId, type ReactNode } from "react";
import { cn } from "./cn";
import { Globo } from "./Globo";
import { Icono } from "./Icono";

export interface PropiedadesSinDato {
  /** `etiqueta` (12/16, tablas y filas), `cuerpo` (14/20) o `cifra` (24/32: sin ícono, para no competir con una cifra vecina). */
  tamano?: "etiqueta" | "cuerpo" | "cifra";
  /** Por qué falta el dato: va en un globo y en `aria-describedby`. En tarjetas conviene repetirlo en texto visible. */
  motivo?: string;
  className?: string;
}

const CLASE_TAMANO = {
  etiqueta: "text-etiqueta",
  cuerpo: "text-cuerpo",
  cifra: "text-kpi",
} as const;

/**
 * El «Sin dato» del sistema: una sola forma, siempre texto en `--texto-2` con peso 400 y la tipografía del texto (aunque la columna sea monoespaciada), sin fondo ni borde. Nunca
 * en negrita, nunca en color de estado: la falta de un dato no es una alarma.
 */
/**
 * Una celda con un valor que puede faltar: el formateador si hay un número, `SinDato` si no. Así la pantalla nunca
 * muestra el «s/d» crudo del formateador (G26 §5.2).
 */
export function conDato(
  valor: number | null | undefined,
  formatear: (valor: number) => string,
): ReactNode {
  return valor === null || valor === undefined || !Number.isFinite(valor) ? (
    <SinDato />
  ) : (
    formatear(valor)
  );
}

export function SinDato({ tamano = "etiqueta", motivo, className }: PropiedadesSinDato) {
  const idMotivo = useId();
  const cuerpo = (
    <span
      aria-describedby={motivo ? idMotivo : undefined}
      className={cn(
        "inline-flex items-center gap-1 whitespace-nowrap font-sans font-normal text-texto-2",
        CLASE_TAMANO[tamano],
        className,
      )}
    >
      {tamano === "cifra" ? null : <Icono nombre="Minus" size={tamano === "cuerpo" ? 14 : 12} />}
      Sin dato
    </span>
  );
  if (!motivo) return cuerpo;
  return (
    <>
      <Globo contenido={motivo}>{cuerpo}</Globo>
      <span id={idMotivo} className="sr-only">
        {motivo}
      </span>
    </>
  );
}
