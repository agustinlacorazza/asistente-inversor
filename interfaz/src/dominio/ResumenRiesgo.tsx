import { dolares, pesos, porcentaje } from "../formato";
import { Chip, Tarjeta } from "../ui";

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
  return (
    <div className="grid gap-3 sm:grid-cols-3">
      <Tarjeta>
        <p className="m-0 text-xs font-medium text-texto-2">Rendimiento esperado</p>
        <p className="tabular-nums m-0 mt-1 text-lg font-semibold text-texto">
          {porcentaje(rendimientoPct, 1)}
        </p>
        <p className="tabular-nums m-0 text-xs text-texto-3">
          {rendimientoUsd !== null ? dolares(rendimientoUsd) : "s/d"}
          {p10Pct !== null && p90Pct !== null
            ? ` · rango ${porcentaje(p10Pct, 1)} a ${porcentaje(p90Pct, 1)}`
            : ""}
        </p>
        {coberturaHistorica ? (
          <div className="mt-1.5">
            <Chip tono="info">{coberturaHistorica}</Chip>
          </div>
        ) : null}
      </Tarjeta>

      <Tarjeta>
        <p className="m-0 text-xs font-medium text-texto-2">Pérdida en los peores casos</p>
        <p className="tabular-nums m-0 mt-1 text-lg font-semibold text-negativo">
          {cvarArs !== null ? pesos(cvarArs) : "s/d"}
        </p>
        <p className="tabular-nums m-0 text-xs text-texto-3">
          {cvarUsd !== null ? `${dolares(cvarUsd)} (CVaR 95%)` : "CVaR 95%"}
        </p>
      </Tarjeta>

      <Tarjeta>
        <p className="m-0 text-xs font-medium text-texto-2">Liquidez y reserva</p>
        <p className="tabular-nums m-0 mt-1 text-lg font-semibold text-texto">
          {porcentaje(liquidezPct, 0)}
        </p>
        <p className="tabular-nums m-0 text-xs text-texto-3">
          {liquidezUsd !== null ? `${dolares(liquidezUsd)} disponibles` : "Colchón de la cartera"}
        </p>
      </Tarjeta>
    </div>
  );
}
