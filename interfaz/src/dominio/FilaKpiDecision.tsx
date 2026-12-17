import { porcentaje } from "../formato";
import type { ResultadoRiesgo } from "../motor";
import { TEXTOS } from "../textos";
import { type Procedencia } from "./Cifra";
import { KpiCard } from "./KpiCard";

export function FilaKpiDecision({
  riesgo,
  aporteArs,
  liquidezArs,
  liquidezPct,
  costoTotalArs,
  broker,
  fechaDato,
  recalculadoSeq,
}: {
  riesgo: ResultadoRiesgo | null;
  aporteArs: number;
  liquidezArs: number;
  liquidezPct: number;
  costoTotalArs: number | null;
  broker: string | null;
  fechaDato: string | null;
  recalculadoSeq: number;
}) {
  const procBase = (ref: string): Procedencia => ({
    fuente: "motor_local",
    referencia: ref,
    fecha_dato: fechaDato,
    obtenido: null,
    metodo: "calculado",
  });

  const cvarPesos = riesgo ? Math.round(-Math.abs(riesgo.cvar) * aporteArs) : null;
  const ctxRinde = riesgo
    ? `Entre ${porcentaje(riesgo.p10, 1)} y ${porcentaje(riesgo.p90, 1)} en 8 de cada 10 escenarios`
    : "Calculado con el reparto por reglas";

  const ctxCosto = broker
    ? costoTotalArs !== null
      ? `Comisión + derechos + IVA de ${broker}`
      : `Cargá la comisión de ${broker} en Mi cartera`
    : "Elegí un broker para estimarlo";

  return (
    <div>
      <div role="status" aria-live="polite" className="sr-only">
        {recalculadoSeq > 0 ? TEXTOS.decidir.recalculoAnuncio : ""}
      </div>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          etiqueta={TEXTOS.decidir.kpiRinde}
          valor={riesgo ? riesgo.esperado : null}
          formato="porcentaje"
          decimales={1}
          procedencia={procBase("escenarios.esperado")}
          contexto={ctxRinde}
        />
        <KpiCard
          etiqueta={TEXTOS.decidir.kpiPeorCaso}
          valor={cvarPesos}
          formato="pesos"
          decimales={0}
          procedencia={procBase("escenarios.cvar95")}
          contexto="1 de cada 20 escenarios podría bajar hasta esto"
        />
        <KpiCard
          etiqueta={TEXTOS.decidir.kpiCosto}
          valor={broker ? costoTotalArs : 0}
          formato="pesos"
          decimales={0}
          procedencia={procBase("costos.broker")}
          contexto={ctxCosto}
        />
        <KpiCard
          etiqueta={TEXTOS.decidir.kpiLiquidez}
          valor={liquidezArs}
          formato="pesos"
          decimales={0}
          procedencia={procBase("cartera.liquidez")}
          contexto={`${porcentaje(liquidezPct / 100, 1)} del aporte · reserva del perfil`}
        />
      </div>
    </div>
  );
}
