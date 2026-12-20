import { extent } from "d3-array";
import { scaleLinear } from "d3-scale";
import { line } from "d3-shape";
import type { ReactNode } from "react";
import { fechaCorta, numero } from "../formato";
import { TEXTOS } from "../textos";
import { LecturaCursor, LineaCursor } from "./CursorVisible";
import { MarcoGrafico, PALETA_SERIES } from "./MarcoGrafico";
import { useCursorGrafico, type PuntoCursor } from "./useCursorGrafico";

export interface PuntoLinea {
  fecha: string;
  valor: number;
}

export interface SerieLinea {
  id: string;
  etiqueta: string;
  puntos: PuntoLinea[];
  color?: string;
}

export interface PropiedadesGraficoLineas {
  titulo: string;
  /** Solo el muestrario: deja el cursor puesto en este punto. */
  cursorInicial?: number;
  subtitulo?: string;
  series: SerieLinea[];
  formatearY?: (valor: number) => string;
  nombreArchivoCsv?: string;
  controlesCabecera?: ReactNode;
  alto?: number;
}

export function GraficoLineas({
  titulo,
  cursorInicial,
  subtitulo,
  series,
  formatearY = (v) => numero(v, 1),
  nombreArchivoCsv,
  controlesCabecera,
  alto = 260,
}: PropiedadesGraficoLineas) {
  const ancho = 680;
  const m = { t: 16, r: series.length <= 4 ? 105 : 24, b: 28, l: 58 };

  const visibles = series.slice(0, 8);
  const todosPuntos = visibles.flatMap((s) => s.puntos);
  const fechas = Array.from(new Set(todosPuntos.map((p) => p.fecha))).sort();
  const vacio = fechas.length < 2;

  const vals = todosPuntos.map((p) => p.valor).filter(Number.isFinite);
  const [minV = 0, maxV = 100] = extent(vals);
  const pad = Math.max((maxV - minV) * 0.08, 0.5);

  const x = scaleLinear()
    .domain([0, Math.max(1, fechas.length - 1)])
    .range([m.l, ancho - m.r]);
  const y = scaleLinear()
    .domain([minV - pad, maxV + pad])
    .nice()
    .range([alto - m.b, m.t]);

  const idxFecha = new Map(fechas.map((f, i) => [f, i]));
  const marcasY = y.ticks(4).slice(0, 5);
  const marcasX = (
    fechas.length <= 4
      ? fechas
      : [fechas[0], fechas[Math.floor((fechas.length - 1) / 2)], fechas[fechas.length - 1]]
  ).filter((f): f is string => f !== undefined);

  const filasTabla = fechas.map((fecha) => {
    const fila: Record<string, string | number | null> = { fecha };
    for (const s of visibles) {
      const encontrado = s.puntos.find((p) => p.fecha === fecha);
      fila[s.id] = encontrado ? encontrado.valor : null;
    }
    return fila;
  });

  const puntosCursor: PuntoCursor[] = fechas.map((fecha, i) => ({
    clave: fecha,
    x: x(i),
    etiqueta: `${fechaCorta(fecha)}: ${visibles
      .map((s) => {
        const p = s.puntos.find((q) => q.fecha === fecha);
        return `${s.etiqueta} ${p ? formatearY(p.valor) : TEXTOS.estados.sinDato}`;
      })
      .join("; ")}`,
  }));
  const cursor = useCursorGrafico({
    cursorInicial,
    puntos: puntosCursor,
    largoVista: ancho,
    nombre: titulo,
    descripcionId: undefined,
  });
  const indiceActivo = cursor.indice;
  const fechaActiva = indiceActivo !== null ? (fechas[indiceActivo] ?? null) : null;
  const tooltipIzq = indiceActivo !== null && indiceActivo > fechas.length / 2;

  return (
    <MarcoGrafico
      titulo={titulo}
      subtitulo={subtitulo}
      vacio={vacio}
      nombreArchivoCsv={nombreArchivoCsv}
      controlesCabecera={controlesCabecera}
      leyenda={visibles.map((s, idx) => ({
        etiqueta: s.etiqueta,
        color: s.color ?? (idx < 3 ? (PALETA_SERIES[idx] ?? "var(--s1)") : "var(--gris1)"),
      }))}
      filasTabla={filasTabla}
      claveFila={(f) => String(f.fecha)}
      columnasTabla={[
        {
          clave: "fecha",
          titulo: "Fecha",
          renderizar: (f) => fechaCorta(String(f.fecha)),
          textoCsv: (f) => String(f.fecha),
        },
        ...visibles.map((s) => ({
          clave: s.id,
          titulo: s.etiqueta,
          alineacion: "derecha" as const,
          renderizar: (f: Record<string, string | number | null>) =>
            typeof f[s.id] === "number" ? formatearY(f[s.id] as number) : TEXTOS.estados.sinDato,
          textoCsv: (f: Record<string, string | number | null>) =>
            typeof f[s.id] === "number" ? String(f[s.id]) : "",
        })),
      ]}
    >
      {(descId) => (
        <div className="relative w-full overflow-x-auto">
          <svg
            {...cursor.propsDelElemento}
            aria-describedby={descId}
            viewBox={`0 0 ${ancho} ${alto}`}
            className="h-auto w-full min-w-[440px] rounded-[var(--radio-sm)]"
          >
            {marcasY.map((tick) => (
              <g key={tick}>
                <line
                  x1={m.l}
                  x2={ancho - m.r}
                  y1={y(tick)}
                  y2={y(tick)}
                  stroke={tick === 0 && minV < 0 ? "var(--borde-fuerte)" : "var(--borde)"}
                  strokeWidth={1}
                />
                <text
                  x={m.l - 8}
                  y={y(tick) + 4}
                  textAnchor="end"
                  fontSize={12}
                  fill="var(--texto-3)"
                >
                  {formatearY(tick)}
                </text>
              </g>
            ))}

            {marcasX.map((fecha) => (
              <text
                key={fecha}
                x={x(idxFecha.get(fecha) ?? 0)}
                y={alto - 6}
                textAnchor="middle"
                fontSize={12}
                fill="var(--texto-3)"
              >
                {fechaCorta(fecha)}
              </text>
            ))}

            {visibles.map((s, idx) => {
              const color =
                s.color ?? (idx < 4 ? (PALETA_SERIES[idx] ?? "var(--s1)") : "var(--gris1)");
              const generador = line<PuntoLinea>()
                .x((p) => x(idxFecha.get(p.fecha) ?? 0))
                .y((p) => y(p.valor));
              const d = generador(s.puntos) ?? "";
              const ultimo = s.puntos[s.puntos.length - 1];
              const puntoActivo =
                fechaActiva !== null ? s.puntos.find((p) => p.fecha === fechaActiva) : null;
              return (
                <g key={s.id}>
                  <path d={d} fill="none" stroke={color} strokeWidth={2} strokeLinecap="round" />
                  {ultimo ? (
                    <circle
                      cx={x(idxFecha.get(ultimo.fecha) ?? 0)}
                      cy={y(ultimo.valor)}
                      r={4}
                      fill={color}
                      stroke="var(--superficie)"
                      strokeWidth={2}
                    />
                  ) : null}
                  {puntoActivo && indiceActivo !== null ? (
                    <circle
                      cx={x(indiceActivo)}
                      cy={y(puntoActivo.valor)}
                      r={5}
                      fill={color}
                      stroke="var(--superficie)"
                      strokeWidth={2}
                    />
                  ) : null}
                  {visibles.length <= 4 && ultimo ? (
                    <text
                      x={x(idxFecha.get(ultimo.fecha) ?? 0) + 8}
                      y={y(ultimo.valor) + 4}
                      fontSize={12}
                      fill="var(--texto-2)"
                    >
                      {s.etiqueta}
                    </text>
                  ) : null}
                </g>
              );
            })}

            {indiceActivo !== null ? (
              <LineaCursor pos={x(indiceActivo)} desde={m.t} hasta={alto - m.b} />
            ) : null}
          </svg>

          {fechaActiva ? (
            <div
              aria-hidden="true"
              className={`pointer-events-none absolute top-2 z-10 min-w-[160px] rounded-[var(--radio-md)] border border-borde-fuerte bg-elevado px-3 py-2 text-[length:var(--texto-etiqueta)] leading-[16px] shadow-[var(--sombra-flotante)] ${
                tooltipIzq ? "left-16" : "right-6"
              }`}
            >
              <div className="mb-1 text-texto-3">{fechaCorta(fechaActiva)}</div>
              <div className="flex flex-col gap-1">
                {visibles.map((s, idx) => {
                  const color =
                    s.color ?? (idx < 4 ? (PALETA_SERIES[idx] ?? "var(--s1)") : "var(--gris1)");
                  const encontrado = s.puntos.find((p) => p.fecha === fechaActiva);
                  return (
                    <div key={s.id} className="flex items-center justify-between gap-3">
                      <span className="inline-flex items-center gap-2 text-texto-2">
                        <span
                          aria-hidden="true"
                          className="h-2 w-2 rounded-[var(--radio-pill)]"
                          style={{ backgroundColor: color }}
                        />
                        <span>{s.etiqueta}</span>
                      </span>
                      <span className="tabular-nums font-medium text-texto">
                        {encontrado ? formatearY(encontrado.valor) : TEXTOS.estados.sinDato}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : null}
          <LecturaCursor texto={cursor.texto} invisible />
        </div>
      )}
    </MarcoGrafico>
  );
}
