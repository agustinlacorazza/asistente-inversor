import { max, min } from "d3-array";
import { scaleLinear } from "d3-scale";
import { area, line } from "d3-shape";
import { numero } from "../formato";
import { TEXTOS } from "../textos";
import { LecturaCursor, LineaCursor } from "./CursorVisible";
import { MarcoGrafico } from "./MarcoGrafico";
import { useCursorGrafico } from "./useCursorGrafico";

export interface PuntoAbanico {
  etiqueta: string;
  x: number;
  p10: number;
  p25: number;
  p50: number;
  p75: number;
  p90: number;
}

export interface PropiedadesGraficoAbanico {
  titulo: string;
  /** Solo el muestrario: deja el cursor puesto en este punto. */
  cursorInicial?: number;
  subtitulo?: string;
  puntos: PuntoAbanico[];
  meta?: number | null;
  puntoReal?: { x: number; y: number; etiqueta: string } | null;
  formatearY?: (v: number) => string;
  nombreArchivoCsv?: string;
}

export function GraficoAbanico({
  titulo,
  cursorInicial,
  subtitulo,
  puntos,
  meta = null,
  puntoReal = null,
  formatearY = (v) => numero(v, 0),
  nombreArchivoCsv,
}: PropiedadesGraficoAbanico) {
  const ancho = 680;
  const alto = 260;
  const m = { t: 18, r: 24, b: 28, l: 72 };
  const vacio = puntos.length < 2;

  const ys = puntos.flatMap((p) => [p.p10, p.p90]);
  if (meta !== null) ys.push(meta);
  if (puntoReal) ys.push(puntoReal.y);

  const minY = Math.min(0, min(ys) ?? 0);
  const maxY = Math.max(1, max(ys) ?? 1) * 1.06;
  const minX = puntos[0]?.x ?? 0;
  const maxX = puntos[puntos.length - 1]?.x ?? 1;

  const sx = scaleLinear()
    .domain([minX, Math.max(minX + 1, maxX)])
    .range([m.l, ancho - m.r]);
  const sy = scaleLinear()
    .domain([minY, maxY])
    .nice()
    .range([alto - m.b, m.t]);

  const banda1090 =
    area<PuntoAbanico>()
      .x((p) => sx(p.x))
      .y0((p) => sy(p.p10))
      .y1((p) => sy(p.p90))(puntos) ?? "";

  const banda2575 =
    area<PuntoAbanico>()
      .x((p) => sx(p.x))
      .y0((p) => sy(p.p25))
      .y1((p) => sy(p.p75))(puntos) ?? "";

  const lineaMediana =
    line<PuntoAbanico>()
      .x((p) => sx(p.x))
      .y((p) => sy(p.p50))(puntos) ?? "";

  const cursor = useCursorGrafico({
    cursorInicial,
    puntos: puntos.map((p) => ({
      clave: p.etiqueta,
      x: sx(p.x),
      etiqueta: TEXTOS.graficos.abanico.lectura(
        p.etiqueta,
        formatearY(p.p50),
        formatearY(p.p10),
        formatearY(p.p90),
      ),
    })),
    largoVista: ancho,
    nombre: titulo,
  });
  const activo = cursor.indice !== null ? (puntos[cursor.indice] ?? null) : null;

  return (
    <MarcoGrafico
      titulo={titulo}
      subtitulo={subtitulo}
      vacio={vacio}
      nombreArchivoCsv={nombreArchivoCsv}
      leyenda={[
        { etiqueta: TEXTOS.graficos.abanico.leyendaMediana, color: "var(--s1)" },
        { etiqueta: TEXTOS.graficos.abanico.leyendaCentral, color: "var(--info)" },
        { etiqueta: TEXTOS.graficos.abanico.leyendaAmplia, color: "var(--s6)" },
      ]}
      filasTabla={puntos}
      claveFila={(p) => p.etiqueta}
      columnasTabla={[
        {
          clave: "et",
          titulo: "Período",
          renderizar: (p) => p.etiqueta,
          textoCsv: (p) => p.etiqueta,
        },
        {
          clave: "p10",
          titulo: TEXTOS.graficos.abanico.columnaMalo,
          alineacion: "derecha",
          renderizar: (p) => formatearY(p.p10),
          textoCsv: (p) => String(p.p10),
        },
        {
          clave: "p50",
          titulo: "Mediana",
          alineacion: "derecha",
          renderizar: (p) => formatearY(p.p50),
          textoCsv: (p) => String(p.p50),
        },
        {
          clave: "p90",
          titulo: TEXTOS.graficos.abanico.columnaBueno,
          alineacion: "derecha",
          renderizar: (p) => formatearY(p.p90),
          textoCsv: (p) => String(p.p90),
        },
      ]}
    >
      {(descId) => (
        <div className="w-full overflow-x-auto">
          <svg
            {...cursor.propsDelElemento}
            aria-describedby={descId}
            viewBox={`0 0 ${ancho} ${alto}`}
            className="h-auto w-full rounded-[var(--radio-sm)]"
          >
            {sy.ticks(4).map((t) => (
              <g key={t}>
                <line
                  x1={m.l}
                  x2={ancho - m.r}
                  y1={sy(t)}
                  y2={sy(t)}
                  stroke="var(--borde)"
                  strokeWidth={1}
                />
                <text
                  x={m.l - 8}
                  y={sy(t) + 4}
                  textAnchor="end"
                  fontSize={12}
                  fill="var(--texto-3)"
                >
                  {formatearY(t)}
                </text>
              </g>
            ))}
            <path d={banda1090} fill="var(--s6)" fillOpacity={0.08} />
            <path d={banda2575} fill="var(--s1)" fillOpacity={0.14} />
            <path
              d={lineaMediana}
              fill="none"
              stroke="var(--s1)"
              strokeWidth={2}
              strokeLinecap="round"
            />
            {meta !== null ? (
              <g>
                <line
                  x1={m.l}
                  x2={ancho - m.r}
                  y1={sy(meta)}
                  y2={sy(meta)}
                  stroke="var(--cautela)"
                  strokeWidth={1.5}
                />
                <text
                  x={ancho - m.r - 4}
                  y={sy(meta) - 6}
                  textAnchor="end"
                  fontSize={12}
                  fill="var(--texto-2)"
                >
                  {`Meta ${formatearY(meta)}`}
                </text>
              </g>
            ) : null}
            {puntoReal ? (
              <g>
                <circle cx={sx(puntoReal.x)} cy={sy(puntoReal.y)} r={4} fill="var(--positivo)" />
                <text
                  x={sx(puntoReal.x) + 8}
                  y={sy(puntoReal.y) + 4}
                  fontSize={12}
                  fill="var(--texto)"
                >
                  {puntoReal.etiqueta}
                </text>
              </g>
            ) : null}
            {puntos
              .filter(
                (_, i) => i === 0 || i === Math.floor(puntos.length / 2) || i === puntos.length - 1,
              )
              .map((p) => (
                <text
                  key={p.etiqueta}
                  x={sx(p.x)}
                  y={alto - 6}
                  textAnchor="middle"
                  fontSize={12}
                  fill="var(--texto-3)"
                >
                  {p.etiqueta}
                </text>
              ))}
            {activo ? (
              <>
                <LineaCursor pos={sx(activo.x)} desde={m.t} hasta={alto - m.b} />
                <circle
                  cx={sx(activo.x)}
                  cy={sy(activo.p50)}
                  r={5}
                  fill="var(--s1)"
                  stroke="var(--superficie)"
                  strokeWidth={2}
                />
              </>
            ) : null}
          </svg>
          <LecturaCursor texto={cursor.texto} />
        </div>
      )}
    </MarcoGrafico>
  );
}
