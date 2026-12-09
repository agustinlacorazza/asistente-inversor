import { Link } from "@tanstack/react-router";
import { fechaCorta } from "../formato";
import { cn } from "../ui";

export interface PropiedadesFrescuraDatos {
  fecha?: string | null;
  avisosCount?: number;
  tieneCopiaLocal?: boolean;
  className?: string;
}

export function FrescuraDatos({
  fecha,
  avisosCount = 0,
  tieneCopiaLocal = false,
  className,
}: PropiedadesFrescuraDatos) {
  const tono = avisosCount > 0 || tieneCopiaLocal ? "bg-cautela" : "bg-positivo";
  const texto = fecha ? `Datos del ${fechaCorta(fecha)}` : "Sin corrida reciente";

  return (
    <Link
      to="/sistema/$seccion"
      params={{ seccion: "fuentes" }}
      className={cn(
        "inline-flex min-h-8 items-center gap-2 rounded-[var(--radio-pill)] border border-borde bg-hundido px-2.5 py-1 text-xs text-texto-2 no-underline hover:border-borde-fuerte hover:text-texto",
        className,
      )}
    >
      <span aria-hidden="true" className={cn("h-2 w-2 rounded-full", tono)} />
      <span>{texto}</span>
      {avisosCount > 0 ? (
        <span className="font-semibold text-cautela">{`(${avisosCount} avisos)`}</span>
      ) : null}
    </Link>
  );
}
