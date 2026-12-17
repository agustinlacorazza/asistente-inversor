import { dolares, pesos, porcentaje } from "../formato";
import { Chip } from "../ui";

export interface PropiedadesResumenRiesgo {
  rendimientoPct?: number | null;
  rendimientoUsd?: number | null;
  p10Pct?: number | null;
  p90Pct?: number | null;
  cvarArs?: number | null;
  cvarUsd?: number | null;
  liquidezPct?: number | null;
  liquidezUsd?: number | null;
  coberturaHistorica?: string | null;
}

export function ResumenRiesgo({
  rendimientoPct = null,
  rendimientoUsd = null,
  p10Pct = null,
  p90Pct = null,
  cvarArs = null,
  cvarUsd = null,
  liquidezPct = null,
  liquidezUsd = null,
  coberturaHistorica = null,
}: PropiedadesResumenRiesgo) {
  const colorRendimiento =
    rendimientoPct === null
      ? "text-texto"
      : rendimientoPct > 0
        ? "text-positivo"
        : rendimientoPct < 0
          ? "text-negativo"
          : "text-texto";

  return (
    <div className="grid gap-3 sm:grid-cols-3">
      <div className="rounded-[var(--radio-md)] border border-borde bg-hundido/70 px-4 py-3.5">
        <p className="m-0 text-xs font-medium text-texto-2">Rendimiento esperado</p>
        <p
          className={`tabular-nums m-0 mt-1 text-2xl font-semibold tracking-tight ${colorRendimiento}`}
        >
          {porcentaje(rendimientoPct, 1)}
        </p>
        <p className="tabular-nums m-0 mt-0.5 text-xs text-texto-3">
          {rendimientoUsd !== null ? dolares(rendimientoUsd) : "Sin dato"}
          {p10Pct !== null && p90Pct !== null
            ? ` · rango ${porcentaje(p10Pct, 1)} a ${porcentaje(p90Pct, 1)}`
            : ""}
        </p>
        {coberturaHistorica ? (
          <div className="mt-2">
            <Chip tono="info">{coberturaHistorica}</Chip>
          </div>
        ) : null}
      </div>

      <div className="rounded-[var(--radio-md)] border border-borde bg-hundido/70 px-4 py-3.5">
        <p className="m-0 text-xs font-medium text-texto-2">Pérdida en los peores casos</p>
        <p className="tabular-nums m-0 mt-1 text-2xl font-semibold tracking-tight text-negativo">
          {cvarArs !== null ? pesos(cvarArs) : "Sin dato"}
        </p>
        <p className="tabular-nums m-0 mt-0.5 text-xs text-texto-3">
          {cvarUsd !== null ? `${dolares(cvarUsd)} (CVaR 95%)` : "CVaR 95%"}
        </p>
      </div>

      <div className="rounded-[var(--radio-md)] border border-borde bg-hundido/70 px-4 py-3.5">
        <p className="m-0 text-xs font-medium text-texto-2">Liquidez y reserva</p>
        <p className="tabular-nums m-0 mt-1 text-2xl font-semibold tracking-tight text-texto">
          {porcentaje(liquidezPct, 0)}
        </p>
        <p className="tabular-nums m-0 mt-0.5 text-xs text-texto-3">
          {liquidezUsd !== null ? `${dolares(liquidezUsd)} disponibles` : "Colchón de la cartera"}
        </p>
      </div>
    </div>
  );
}
