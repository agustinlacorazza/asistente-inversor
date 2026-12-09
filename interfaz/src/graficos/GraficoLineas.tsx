import { extent } from "d3-array";
import { scaleLinear } from "d3-scale";
import { line } from "d3-shape";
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
  alto?: number;
}

export function GraficoLineas({
  titulo,
  subtitulo,
  series,
  formatearY = (v) => numero(v, 1),
  nombreArchivoCsv,
  alto = 240,
}: PropiedadesGraficoLineas) {
  const ancho = 680;
  const m = { t: 16, r: series.length <= 4 ? 105 : 20, b: 28, l: 58 };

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
  const marcasY = y.ticks(4);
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

  return (
    <MarcoGrafico
      titulo={titulo}
      subtitulo={subtitulo}
      vacio={vacio}
      nombreArchivoCsv={nombreArchivoCsv}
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
            typeof f[s.id] === "number" ? formatearY(f[s.id] as number) : "s/d",
          textoCsv: (f: Record<string, string | number | null>) =>
            typeof f[s.id] === "number" ? String(f[s.id]) : "",
        })),
      ]}
    >
      <div className="w-full overflow-x-auto">
        <svg
          role="img"
          aria-label={titulo}
          viewBox={`0 0 ${ancho} ${alto}`}
          className="h-auto w-full min-w-[440px]"
        >
          {marcasY.map((tick) => (
            <g key={tick}>
              <line
                x1={m.l}
                x2={ancho - m.r}
                y1={y(tick)}
                y2={y(tick)}
                stroke="var(--borde)"
                strokeDasharray="2 3"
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
            return (
              <g key={s.id}>
                <path d={d} fill="none" stroke={color} strokeWidth={2} />
                {visibles.length <= 4 && ultimo ? (
                  <text
                    x={x(idxFecha.get(ultimo.fecha) ?? 0) + 6}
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
        </svg>
      </div>
    </MarcoGrafico>
  );
}
