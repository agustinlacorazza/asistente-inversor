import { extent } from "d3-array";
import { scaleLinear } from "d3-scale";
import { numero, porcentaje } from "../formato";
import { MarcoGrafico } from "./MarcoGrafico";

export interface PuntoDispersion {
  etiqueta: string;
  x: number;
  y: number;
  serie: "local" | "ny" | "otro";
}

export interface PropiedadesGraficoDispersion {
  titulo: string;
  subtitulo?: string;
  etiquetaX: string;
  etiquetaY: string;
  puntos: PuntoDispersion[];
  nombreArchivoCsv?: string;
}

const COLOR_SERIE = {
  local: "var(--s1)",
  ny: "var(--s2)",
  otro: "var(--s4)",
} as const;

export function GraficoDispersion({
  titulo,
  subtitulo,
  etiquetaX,
  etiquetaY,
  puntos,
  nombreArchivoCsv,
}: PropiedadesGraficoDispersion) {
  const ancho = 640;
  const alto = 250;
  const m = { t: 16, r: 28, b: 36, l: 58 };

  const [minX = 0, maxX = 10] = extent(puntos, (p) => p.x);
  const [minY = 0, maxY = 0.25] = extent(puntos, (p) => p.y);
  const padX = Math.max((maxX - minX) * 0.12, 0.5);
  const padY = Math.max((maxY - minY) * 0.12, 0.01);

  const sx = scaleLinear()
    .domain([Math.max(0, minX - padX), maxX + padX])
    .range([m.l, ancho - m.r]);
  const sy = scaleLinear()
    .domain([Math.max(0, minY - padY), maxY + padY])
    .range([alto - m.b, m.t]);

  return (
    <MarcoGrafico
      titulo={titulo}
      subtitulo={subtitulo}
      vacio={puntos.length === 0}
      nombreArchivoCsv={nombreArchivoCsv}
      leyenda={[
        { etiqueta: "Ley local", color: "var(--s1)" },
        { etiqueta: "Ley Nueva York", color: "var(--s2)" },
      ]}
      filasTabla={puntos}
      claveFila={(p) => p.etiqueta}
      columnasTabla={[
        {
          clave: "etiqueta",
          titulo: "Bono",
          renderizar: (p) => p.etiqueta,
          textoCsv: (p) => p.etiqueta,
        },
        {
          clave: "x",
          titulo: etiquetaX,
          alineacion: "derecha",
          renderizar: (p) => numero(p.x, 1),
          textoCsv: (p) => String(p.x),
        },
        {
          clave: "y",
          titulo: etiquetaY,
          alineacion: "derecha",
          renderizar: (p) => porcentaje(p.y, 1),
          textoCsv: (p) => String(p.y),
        },
      ]}
    >
      {(descId) => (
        <div className="w-full overflow-x-auto">
          <svg
            role="img"
            aria-label={titulo}
            aria-describedby={descId}
            viewBox={`0 0 ${ancho} ${alto}`}
            className="h-auto w-full"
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
                  fontSize={11}
                  fill="var(--texto-3)"
                >
                  {porcentaje(t, 1)}
                </text>
              </g>
            ))}
            {sx.ticks(5).map((t) => (
              <text
                key={t}
                x={sx(t)}
                y={alto - 14}
                textAnchor="middle"
                fontSize={11}
                fill="var(--texto-3)"
              >
                {numero(t, 1)}
              </text>
            ))}
            {puntos.map((p) => (
              <g key={p.etiqueta}>
                <circle cx={sx(p.x)} cy={sy(p.y)} r={5} fill={COLOR_SERIE[p.serie]} />
                <text x={sx(p.x) + 7} y={sy(p.y) + 4} fontSize={11} fill="var(--texto)">
                  {p.etiqueta}
                </text>
              </g>
            ))}
          </svg>
        </div>
      )}
    </MarcoGrafico>
  );
}
