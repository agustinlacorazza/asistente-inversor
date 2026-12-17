import type { components } from "../api/esquema";
import { TEXTOS } from "../textos";
import { Chip, Icono, Tarjeta } from "../ui";

export type EtapaLineaTiempoApi = components["schemas"]["EtapaLineaTiempoAPI"];
export type LineaTiempoIAApi = components["schemas"]["LineaTiempoIAAPI"];
export type EstimacionIAApi = components["schemas"]["EstimacionIAAPI"];

function formatearDuracion(
  segundos: number,
  { exacto = false }: { exacto?: boolean } = {},
): string {
  const s = Math.max(0, Math.round(segundos));
  if (!exacto && s > 120) {
    return `~${Math.max(2, Math.round(s / 60))} min`;
  }
  if (s >= 120) {
    const min = Math.floor(s / 60);
    const resto = s % 60;
    return exacto && resto > 0 ? `${min} min ${resto} s` : `${Math.round(s / 60)} min`;
  }
  return exacto ? `${s} s` : `~${Math.max(5, Math.round(s / 5) * 5)} s`;
}

function colorEstado(estado: EtapaLineaTiempoApi["estado"]): {
  tono: "positivo" | "info" | "neutral" | "negativo" | "cautela";
  icono: "CircleCheck" | "LoaderCircle" | "CircleDashed" | "CircleAlert" | "CircleMinus";
} {
  switch (estado) {
    case "hecha":
      return { tono: "positivo", icono: "CircleCheck" };
    case "en_curso":
      return { tono: "info", icono: "LoaderCircle" };
    case "fallida":
      return { tono: "negativo", icono: "CircleAlert" };
    case "omitida":
      return { tono: "cautela", icono: "CircleMinus" };
    default:
      return { tono: "neutral", icono: "CircleDashed" };
  }
}

export function LineaTiempoIA({
  etapas,
  progresoPonderado = 0,
  etiquetaEta,
  etiquetaRango,
  origen,
  notaTransparencia,
  transcurridoTotalMs,
  enCurso = false,
  compacto = false,
}: {
  etapas: EtapaLineaTiempoApi[];
  progresoPonderado?: number;
  etiquetaEta?: string;
  etiquetaRango?: string;
  origen?: "calibrado" | "prior_hardware";
  notaTransparencia?: string;
  transcurridoTotalMs?: number;
  enCurso?: boolean;
  compacto?: boolean;
}) {
  const ordenadas = [...etapas].sort((a, b) => a.orden - b.orden);
  const pct = Math.max(0, Math.min(100, Math.round(progresoPonderado * 100)));

  if (compacto) {
    return (
      <div className="flex flex-col gap-1.5" aria-label={TEXTOS.lineaTiempoIA.titulo}>
        {ordenadas.map((et) => {
          const meta = colorEstado(et.estado);
          const durTexto =
            et.duracion_real_ms !== null && et.duracion_real_ms !== undefined
              ? formatearDuracion(et.duracion_real_ms / 1000, { exacto: true })
              : formatearDuracion(et.duracion_estimada_s, { exacto: false });
          return (
            <div
              key={et.id}
              className="flex items-center justify-between gap-2 text-[length:var(--texto-etiqueta)] leading-[16px]"
            >
              <span className="flex min-w-0 items-center gap-1.5 text-texto-2">
                <Icono
                  nombre={meta.icono}
                  size={12}
                  className={
                    et.estado === "en_curso"
                      ? "shrink-0 animate-spin text-acento"
                      : et.estado === "hecha"
                        ? "shrink-0 text-positivo"
                        : et.estado === "fallida"
                          ? "shrink-0 text-negativo"
                          : "shrink-0 text-texto-3"
                  }
                />
                <span
                  className={
                    et.estado === "en_curso" ? "truncate font-medium text-texto" : "truncate"
                  }
                >
                  {et.etiqueta}
                </span>
                {et.pasos_totales > 1 ? (
                  <span className="shrink-0 text-texto-3 tabular-nums">
                    {`${et.pasos_hechos}/${et.pasos_totales}`}
                  </span>
                ) : null}
              </span>
              <span className="shrink-0 text-texto-3 tabular-nums">{durTexto}</span>
            </div>
          );
        })}
      </div>
    );
  }

  return (
    <Tarjeta
      titulo={TEXTOS.lineaTiempoIA.titulo}
      accion={
        <div className="flex items-center gap-1.5">
          {origen ? (
            <Chip tono={origen === "calibrado" ? "positivo" : "neutral"}>
              {origen === "calibrado"
                ? TEXTOS.lineaTiempoIA.calibrado
                : TEXTOS.lineaTiempoIA.priorHardware}
            </Chip>
          ) : null}
          {etiquetaRango ? <Chip tono="info">{etiquetaRango}</Chip> : null}
        </div>
      }
    >
      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between gap-2 text-xs text-texto-2">
          <span>
            {enCurso
              ? (etiquetaEta ?? TEXTOS.lineaTiempoIA.estados.en_curso)
              : transcurridoTotalMs !== undefined
                ? `Completado en ${formatearDuracion(transcurridoTotalMs / 1000, { exacto: true })}`
                : TEXTOS.lineaTiempoIA.estados.hecha}
          </span>
          <span className="font-medium text-texto tabular-nums">{`${pct}%`}</span>
        </div>

        <div
          role="progressbar"
          aria-valuenow={pct}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label={TEXTOS.lineaTiempoIA.titulo}
          className="h-1.5 w-full overflow-hidden rounded-[var(--radio-sm)] bg-hundido"
        >
          <div className="h-full bg-acento transition-all" style={{ width: `${pct}%` }} />
        </div>

        {ordenadas.length > 0 ? (
          <ol className="m-0 flex list-none flex-col gap-2 p-0">
            {ordenadas.map((et) => {
              const meta = colorEstado(et.estado);
              const tieneReal = et.duracion_real_ms !== null && et.duracion_real_ms !== undefined;
              const durLabel = tieneReal
                ? `${formatearDuracion((et.duracion_real_ms ?? 0) / 1000, { exacto: true })} real`
                : `est. ${formatearDuracion(et.duracion_estimada_s)}`;
              return (
                <li
                  key={et.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--radio-md)] border border-borde bg-hundido/50 px-3 py-2 text-sm"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <Icono
                      nombre={meta.icono}
                      size={15}
                      className={
                        et.estado === "en_curso"
                          ? "shrink-0 animate-spin text-acento"
                          : et.estado === "hecha"
                            ? "shrink-0 text-positivo"
                            : et.estado === "fallida"
                              ? "shrink-0 text-negativo"
                              : "shrink-0 text-texto-3"
                      }
                    />
                    <span className="font-medium text-texto">{`${et.orden}. ${et.etiqueta}`}</span>
                    {et.pasos_totales > 1 ? (
                      <span className="text-xs text-texto-3 tabular-nums">
                        {`(${et.pasos_hechos}/${et.pasos_totales})`}
                      </span>
                    ) : null}
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-texto-2 tabular-nums">{durLabel}</span>
                    <Chip tono={meta.tono}>{TEXTOS.lineaTiempoIA.estados[et.estado]}</Chip>
                  </div>
                </li>
              );
            })}
          </ol>
        ) : (
          <p className="m-0 text-xs text-texto-2">
            {notaTransparencia ?? "Análisis reutilizado al instante sin nuevas llamadas."}
          </p>
        )}

        {notaTransparencia && ordenadas.length > 0 ? (
          <p className="m-0 text-xs text-texto-3">{notaTransparencia}</p>
        ) : null}
      </div>
    </Tarjeta>
  );
}
