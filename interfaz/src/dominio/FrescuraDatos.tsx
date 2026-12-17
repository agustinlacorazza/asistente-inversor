import { Link } from "@tanstack/react-router";
import { fechaCorta } from "../formato";
import { TEXTOS } from "../textos";
import { cn } from "../ui";

export interface PropiedadesFrescuraDatos {
  fecha?: string | null;
  avisosCount?: number;
  tieneCopiaLocal?: boolean;
  alAbrirAvisos?: () => void;
  className?: string;
}

export function FrescuraDatos({
  fecha,
  avisosCount = 0,
  tieneCopiaLocal = false,
  alAbrirAvisos,
  className,
}: PropiedadesFrescuraDatos) {
  const tieneAlerta = avisosCount > 0 || tieneCopiaLocal;
  const texto = fecha
    ? `${TEXTOS.cabecera.datosDel} ${fechaCorta(fecha)}`
    : TEXTOS.cabecera.sinCorrida;
  const sufijoAviso =
    avisosCount > 0
      ? `${avisosCount} ${avisosCount === 1 ? TEXTOS.cabecera.avisoLabel : TEXTOS.cabecera.avisosLabel}`
      : null;

  const contenido = (
    <>
      <span>{texto}</span>
      {sufijoAviso ? (
        <>
          <span aria-hidden="true" className="text-texto-3">
            ·
          </span>
          <span
            aria-hidden="true"
            className={cn(
              "inline-block h-1.5 w-1.5 rounded-full",
              tieneAlerta ? "bg-cautela" : "bg-positivo",
            )}
          />
          <span className="font-medium text-cautela">{sufijoAviso}</span>
        </>
      ) : null}
    </>
  );

  const clases = cn(
    "inline-flex h-6 shrink-0 items-center gap-1.5 rounded-[var(--radio-sm)] border border-neutral-borde bg-neutral-fondo px-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2 transition-colors duration-[var(--dur-rapida)] hover:border-borde-fuerte hover:text-texto cursor-pointer",
    className,
  );

  if (alAbrirAvisos) {
    return (
      <button type="button" onClick={alAbrirAvisos} className={clases}>
        {contenido}
      </button>
    );
  }

  return (
    <Link
      to="/sistema/$seccion"
      params={{ seccion: "fuentes" }}
      className={cn(clases, "no-underline")}
    >
      {contenido}
    </Link>
  );
}
