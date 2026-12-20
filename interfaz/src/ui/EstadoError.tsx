import type { ReactNode } from "react";
import { ErrorApi } from "../api/errores";
import { TEXTOS } from "../textos";
import { Boton } from "./Boton";
import { cn } from "./cn";
import { Icono } from "./Icono";

export interface PropiedadesEstadoError {
  error: unknown;
  /** Reemplaza el título del error (por ejemplo, «No pudimos cargar las fuentes.»). */
  titulo?: string;
  alReintentar?: () => void;
  acciones?: ReactNode;
  /** Dentro de una `Tarjeta`: sin borde, sin fondo y sin radio; el ícono ✕ y el texto bastan. */
  incrustada?: boolean;
}

export function EstadoError({
  error,
  titulo: tituloPropio,
  alReintentar,
  acciones,
  incrustada = false,
}: PropiedadesEstadoError) {
  const titulo =
    tituloPropio ??
    (error instanceof ErrorApi ? error.titulo : "No pudimos cargar esta información");
  const detalle =
    error instanceof Error ? error.message : "Ocurrió un problema al consultar el servidor local.";

  const esInterno = error instanceof ErrorApi && error.codigo === "interno";

  return (
    <div
      role="alert"
      className={cn(
        "flex flex-col items-start gap-3",
        incrustada
          ? ""
          : "rounded-[var(--radio-lg)] border border-negativo-borde bg-negativo-fondo p-4",
      )}
    >
      <div className="flex items-start gap-3">
        <Icono nombre="CircleX" size={16} className="mt-1 shrink-0 text-negativo" />
        <div>
          <h2 className="m-0 text-[length:var(--texto-cuerpo)] leading-[20px] font-semibold text-texto">
            {titulo}
          </h2>
          <p className="m-0 mt-1 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
            {detalle}
          </p>
          {esInterno && !acciones ? (
            <p className="m-0 mt-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
              Podés abrir Sistema → Registros para ver el detalle técnico.
            </p>
          ) : null}
        </div>
      </div>
      {alReintentar || acciones ? (
        <div className="flex flex-wrap items-center gap-2">
          {alReintentar ? (
            <Boton variante="secundario" tamano="sm" icono="RefreshCw" onClick={alReintentar}>
              {TEXTOS.estados.reintentar}
            </Boton>
          ) : null}
          {acciones}
        </div>
      ) : null}
    </div>
  );
}
