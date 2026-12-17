import { extent } from "d3-array";
import { scaleLinear } from "d3-scale";
import { line } from "d3-shape";
import { useState, type ReactNode } from "react";
import { fechaCorta, numero } from "../formato";
import { MarcoGrafico, PALETA_SERIES } from "./MarcoGrafico";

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
  subtitulo?: string;
  series: SerieLinea[];
  formatearY?: (valor: number) => string;
  nombreArchivoCsv?: string;
  controlesCabecera?: ReactNode;
  alto?: number;
}

export function GraficoLineas({
  titulo,
  subtitulo,
  series,
  formatearY = (v) => numero(v, 1),
  nombreArchivoCsv,
  controlesCabecera,
  alto = 260,
}: PropiedadesGraficoLineas) {
  const [indiceActivo, setIndiceActivo] = useState<number | null>(null);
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
  const marcasX =
    fechas.length <= 4
      ? fechas.map((_, i) => i)
      : [0, Math.floor((fechas.length - 1) / 2), fechas.length - 1];

  const filasTabla = fechas.map((fecha) => {
    const fila: Record<string, string | number | null> = { fecha };
    for (const s of visibles) {
      const encontrado = s.puntos.find((p) => p.fecha === fecha);
      fila[s.id] = encontrado ? encontrado.valor : null;
    }
    return fila;
  });

  const fechaActiva = indiceActivo !== null ? fechas[indiceActivo] : null;
  const alMover = (clientX: number, rect: DOMRect) => {
    if (fechas.length === 0 || rect.width <= 0) return;
    const xSvg = ((clientX - rect.left) / rect.width) * ancho;
    const clamped = Math.max(m.l, Math.min(ancho - m.r, xSvg));
    const idx = Math.round(x.invert(clamped));
    setIndiceActivo(Math.max(0, Math.min(fechas.length - 1, idx)));
  };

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
            typeof f[s.id] === "number" ? formatearY(f[s.id] as number) : "Sin dato",
          textoCsv: (f: Record<string, string | number | null>) =>
            typeof f[s.id] === "number" ? String(f[s.id]) : "",
        })),
      ]}
    >
      {(descId) => (
        <div className="relative w-full overflow-x-auto">
          <svg
            role="img"
            aria-label={titulo}
            aria-describedby={descId}
            tabIndex={0}
            viewBox={`0 0 ${ancho} ${alto}`}
            onMouseMove={(e) => alMover(e.clientX, e.currentTarget.getBoundingClientRect())}
            onMouseLeave={() => setIndiceActivo(null)}
            onKeyDown={(e) => {
              if (e.key === "ArrowRight") {
                e.preventDefault();
                setIndiceActivo((prev) =>
                  prev === null ? fechas.length - 1 : Math.min(fechas.length - 1, prev + 1),
                );
              } else if (e.key === "ArrowLeft") {
                e.preventDefault();
                setIndiceActivo((prev) =>
                  prev === null ? fechas.length - 1 : Math.max(0, prev - 1),
                );
              } else if (e.key === "Escape") {
                setIndiceActivo(null);
              }
            }}
            className="h-auto w-full min-w-[440px] outline-none"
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
                  fontSize={11}
                  fill="var(--texto-3)"
                >
                  {formatearY(tick)}
                </text>
              </g>
            ))}

            {marcasX.map((idx) => (
              <text
                key={idx}
                x={x(idx)}
                y={alto - 6}
                textAnchor="middle"
                fontSize={11}
                fill="var(--texto-3)"
              >
                {fechaCorta(fechas[idx] ?? "")}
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
                      fontSize={11}
                      fill="var(--texto-2)"
                    >
                      {s.etiqueta}
                    </text>
                  ) : null}
                </g>
              );
            })}

            {indiceActivo !== null ? (
              <line
                x1={x(indiceActivo)}
                x2={x(indiceActivo)}
                y1={m.t}
                y2={alto - m.b}
                stroke="var(--borde-fuerte)"
                strokeWidth={1}
              />
            ) : null}
          </svg>

          {fechaActiva ? (
            <div
              role="status"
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
                      <span className="inline-flex items-center gap-1.5 text-texto-2">
                        <span
                          aria-hidden="true"
                          className="h-2 w-2 rounded-[var(--radio-pill)]"
                          style={{ backgroundColor: color }}
                        />
                        <span>{s.etiqueta}</span>
                      </span>
                      <span className="tabular-nums font-medium text-texto">
                        {encontrado ? formatearY(encontrado.valor) : "Sin dato"}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : null}
        </div>
      )}
    </MarcoGrafico>
  );
}
