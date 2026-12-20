import { useMiPlan, type MesMiPlan, type TarjetaMiPlanApi } from "../funciones/miPlan";
import { fechaCorta, mes as nombreMes, porcentaje, variacion } from "../formato";
import { TEXTOS } from "../textos";
import { etiquetaPlan } from "../textos/etiquetas";
import { Chip, Esqueleto, Tarjeta } from "../ui";
import { EsqueletoFranjaMiPlan, FranjaMiPlan } from "./FranjaMiPlan";

const T = TEXTOS.miPlan;

const TONO_ESTADO = {
  en_curso: "info",
  para_revisar: "cautela",
  terminado_gano: "positivo",
  terminado_no_gano: "negativo",
} as const;

function FilaMes({ m }: { m: MesMiPlan }) {
  return (
    <tr className="border-t border-borde">
      <td className="py-2 pr-4">{nombreMes(`${m.mes}-01`)}</td>
      <td className="py-2 pr-4 text-right tabular-nums">{variacion(m.r_pesos)}</td>
      <td className="py-2 pr-4 text-right tabular-nums">
        {porcentaje(m.inflacion)}{" "}
        {m.fuente_inflacion === "estimada" ? (
          <span title={T.estimadaAyuda}>
            <Chip tono="neutral">{T.estimada}</Chip>
          </span>
        ) : null}
      </td>
      <td className="py-2 text-right tabular-nums">{variacion(m.real)}</td>
    </tr>
  );
}

function CuerpoPlan({ t }: { t: TarjetaMiPlanApi }) {
  const terminado = t.estado === "terminado_gano" || t.estado === "terminado_no_gano";
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <h3 className="m-0 text-[length:var(--texto-cuerpo)] font-medium">{T.contraInflacion}</h3>
        <p className="m-0">
          {T.acumulado(fechaCorta(t.desde), variacion(t.acumulado_real))}{" "}
          {T.ganados(t.meses_ganados, t.meses_total)}
        </p>
      </div>
      <div className="flex flex-col gap-2">
        <h3 className="m-0 text-[length:var(--texto-cuerpo)] font-medium">{T.contraPrevisto}</h3>
        {t.esperado_a_la_fecha === null ? (
          <p className="m-0">{T.sinPrevisto}</p>
        ) : (
          <>
            <p className="m-0">
              {T.previsto(variacion(t.acumulado_real), variacion(t.esperado_a_la_fecha))}
            </p>
            {t.p10 !== null && t.p90 !== null ? (
              <p className="m-0 text-texto-2">
                {T.rangoPrevisto(variacion(t.p10), variacion(t.p90))}
              </p>
            ) : null}
          </>
        )}
      </div>
      {t.revisar.length > 0 ? (
        <div className="flex flex-col gap-2">
          <h3 className="m-0 text-[length:var(--texto-cuerpo)] font-medium">{T.revisar}</h3>
          <ul className="m-0 flex flex-col gap-2 pl-4">
            {t.revisar.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {terminado ? <p className="m-0 font-medium">{T.cierre}</p> : null}
      {t.meses.length > 0 ? (
        <table className="w-full text-[length:var(--texto-cuerpo-sm)]">
          <caption className="pb-2 text-left font-medium">{T.mesesTitulo}</caption>
          <thead>
            <tr className="text-texto-2">
              <th className="pb-2 pr-4 text-left font-medium">{T.columnas.mes}</th>
              <th className="pb-2 pr-4 text-right font-medium">{T.columnas.plan}</th>
              <th className="pb-2 pr-4 text-right font-medium">{T.columnas.inflacion}</th>
              <th className="pb-2 text-right font-medium">{T.columnas.real}</th>
            </tr>
          </thead>
          <tbody>
            {t.meses.map((m) => (
              <FilaMes key={m.mes} m={m} />
            ))}
          </tbody>
        </table>
      ) : null}
    </div>
  );
}

/** El plan que la persona sigue en cada plazo: cuánto le ganó a la inflación y cómo va contra lo previsto. */
export function TarjetaMiPlan({
  variante = "completa",
}: { variante?: "completa" | "franja" } = {}) {
  const consulta = useMiPlan();
  if (consulta.isLoading) {
    return variante === "franja" ? (
      <EsqueletoFranjaMiPlan />
    ) : (
      <Esqueleto className="h-32 w-full" />
    );
  }
  const tarjetas = consulta.data ?? [];
  if (consulta.isError || tarjetas.length === 0) return null;
  if (variante === "franja") return <FranjaMiPlan tarjetas={tarjetas} />;
  return (
    <div className="flex flex-col gap-4">
      {tarjetas.map((t) => (
        <Tarjeta
          key={t.plan_id}
          titulo={`${T.titulo} · ${etiquetaPlan(t.perfil)} ${t.horizonte} meses · ${T.desde(fechaCorta(t.desde))}`}
          accion={<Chip tono={TONO_ESTADO[t.estado]}>{T.estados[t.estado]}</Chip>}
        >
          <CuerpoPlan t={t} />
        </Tarjeta>
      ))}
    </div>
  );
}
