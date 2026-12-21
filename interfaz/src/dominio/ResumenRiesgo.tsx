import type { ReactNode } from "react";
import { dolares, pesos, porcentaje } from "../formato";
import { Chip, Icono, SinDato } from "../ui";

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

/** Una de las tres columnas: sin caja propia, separadas de las vecinas por un divisor. */
function Columna({ etiqueta, children }: { etiqueta: string; children: ReactNode }) {
  return (
    <div className="min-w-0 sm:border-l sm:border-borde sm:pl-4 sm:first:border-l-0 sm:first:pl-0">
      <p className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2">
        {etiqueta}
      </p>
      {children}
    </div>
  );
}

const CLASE_CIFRA = "tabular-nums m-0 mt-1 text-kpi font-semibold tracking-tight text-texto";
const CLASE_APOYO =
  "tabular-nums m-0 mt-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2";

/**
 * Rendimiento, pérdida en los peores casos y liquidez. Las cifras van en `--texto`: el sentido lo dan el signo y el
 * ícono, nunca el color (un verde o un rojo grandes no llegan a 7:1).
 */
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
    <div className="grid gap-4 sm:grid-cols-3">
      <Columna etiqueta="Rendimiento esperado">
        {rendimientoPct === null ? (
          <p className={CLASE_CIFRA}>
            <SinDato tamano="cifra" />
          </p>
        ) : (
          <p className={`${CLASE_CIFRA} inline-flex items-center gap-1`}>
            {rendimientoPct > 0 ? (
              <Icono nombre="ArrowUpRight" size={20} className="shrink-0 text-texto-2" />
            ) : rendimientoPct < 0 ? (
              <Icono nombre="ArrowDownRight" size={20} className="shrink-0 text-texto-2" />
            ) : null}
            {porcentaje(rendimientoPct, 1)}
          </p>
        )}
        <p className={CLASE_APOYO}>
          {rendimientoUsd !== null ? dolares(rendimientoUsd) : <SinDato />}
          {p10Pct !== null && p90Pct !== null
            ? ` · rango ${porcentaje(p10Pct, 1)} a ${porcentaje(p90Pct, 1)}`
            : ""}
        </p>
        {coberturaHistorica ? (
          <div className="mt-2">
            <Chip tono="info">{coberturaHistorica}</Chip>
          </div>
        ) : null}
      </Columna>

      <Columna etiqueta="Pérdida promedio en los escenarios más malos">
        <p className={CLASE_CIFRA}>
          {cvarArs !== null ? pesos(cvarArs) : <SinDato tamano="cifra" />}
        </p>
        <p className={CLASE_APOYO}>
          {cvarUsd !== null ? (
            `${dolares(cvarUsd)} en promedio en el 5% de los escenarios más malos`
          ) : (
            <SinDato />
          )}
        </p>
      </Columna>

      <Columna etiqueta="Liquidez y reserva">
        <p className={CLASE_CIFRA}>
          {liquidezPct !== null ? porcentaje(liquidezPct, 0) : <SinDato tamano="cifra" />}
        </p>
        <p className={CLASE_APOYO}>
          {liquidezUsd !== null ? `${dolares(liquidezUsd)} disponibles` : "Colchón de la cartera"}
        </p>
      </Columna>
    </div>
  );
}
