import { extent } from "d3-array";
import { scaleLinear } from "d3-scale";
import { numero, porcentaje } from "../formato";
import { TEXTOS } from "../textos";
import { LecturaCursor } from "./CursorVisible";
import { MarcoGrafico, type ItemLeyenda } from "./MarcoGrafico";
import { useCursorGrafico } from "./useCursorGrafico";

export interface PuntoDispersion {
  etiqueta: string;
  x: number;
  y: number;
  serie: "local" | "ny" | "otro";
}

export interface PropiedadesGraficoDispersion {
  titulo: string;
  /** Solo el muestrario: deja el cursor puesto en este punto. */
  cursorInicial?: number;
  subtitulo?: string;
  etiquetaX: string;
  etiquetaY: string;
  puntos: PuntoDispersion[];
  nombreArchivoCsv?: string;
  formatearX?: (v: number) => string;
  formatearY?: (v: number) => string;
  leyenda?: ItemLeyenda[];
  /** Título de la primera columna de «Ver como tabla» (por defecto «Bono»). */
  tituloPunto?: string;
  /** Dibuja la diagonal x = y y usa la misma escala en los dos ejes (por ejemplo, «recomendada contra fija»). */
  diagonal?: boolean;
  /** Escribe el nombre al lado de cada punto (por defecto sí). */
  etiquetasEnPuntos?: boolean;
  /** Nombre accesible del gráfico si difiere del título. */
  nombreAccesible?: string;
}

const COLOR_SERIE = {
  local: "var(--s1)",
  ny: "var(--s2)",
  otro: "var(--s4)",
} as const;

export function GraficoDispersion({
  titulo,
  cursorInicial,
  subtitulo,
  etiquetaX,
  etiquetaY,
  puntos,
  nombreArchivoCsv,
  formatearX = (v) => numero(v, 1),
  formatearY = (v) => porcentaje(v, 1),
  leyenda = [
    { etiqueta: "Ley local", color: "var(--s1)" },
    { etiqueta: "Ley Nueva York", color: "var(--s2)" },
  ],
  tituloPunto = "Bono",
  diagonal = false,
  etiquetasEnPuntos = true,
  nombreAccesible,
}: PropiedadesGraficoDispersion) {
  const ancho = 640;
  const alto = 250;
  const m = { t: 16, r: 28, b: 36, l: 58 };

  const [minX = 0, maxX = 10] = extent(puntos, (p) => p.x);
  const [minY = 0, maxY = 0.25] = extent(puntos, (p) => p.y);
  const padX = Math.max((maxX - minX) * 0.12, 0.5);
  const padY = Math.max((maxY - minY) * 0.12, 0.01);

  const dominioX: [number, number] = [Math.max(0, minX - padX), maxX + padX];
  const dominioY: [number, number] = [Math.max(0, minY - padY), maxY + padY];
  if (diagonal) {
    // La diagonal compara rendimientos en fracción: el margen mínimo es 0,03, no el 0,5 pensado para bonos.
    const menor = Math.min(minX, minY);
    const mayor = Math.max(maxX, maxY);
    const margen = Math.max((mayor - menor) * 0.12, 0.03);
    const lo = menor - margen;
    const hi = mayor + margen;
    dominioX[0] = lo;
    dominioX[1] = hi;
    dominioY[0] = lo;
    dominioY[1] = hi;
  }
  const sx = scaleLinear()
    .domain(dominioX)
    .range([m.l, ancho - m.r]);
  const sy = scaleLinear()
    .domain(dominioY)
    .range([alto - m.b, m.t]);

  const cursor = useCursorGrafico({
    cursorInicial,
    puntos: puntos.map((p) => ({
      clave: p.etiqueta,
      x: sx(p.x),
      etiqueta: TEXTOS.graficos.dispersion.lectura(
        p.etiqueta,
        formatearX(p.x),
        formatearY(p.y),
        etiquetaX,
        etiquetaY,
      ),
    })),
    largoVista: ancho,
    anchoVista: ancho,
    altoVista: alto,
    nombre: nombreAccesible ?? titulo,
    cercano: (vx, vy) => {
      let mejor: number | null = null;
      let distMejor = Number.POSITIVE_INFINITY;
      puntos.forEach((p, k) => {
        const d = (sx(p.x) - vx) ** 2 + (sy(p.y) - vy) ** 2;
        if (d < distMejor) {
          distMejor = d;
          mejor = k;
        }
      });
      return mejor;
    },
  });
  const activo = cursor.indice !== null ? (puntos[cursor.indice] ?? null) : null;

  return (
    <MarcoGrafico
      titulo={titulo}
      subtitulo={subtitulo}
      vacio={puntos.length === 0}
      nombreArchivoCsv={nombreArchivoCsv}
      leyenda={leyenda}
      filasTabla={puntos}
      claveFila={(p) => p.etiqueta}
      columnasTabla={[
        {
          clave: "etiqueta",
          titulo: tituloPunto,
          renderizar: (p) => p.etiqueta,
          textoCsv: (p) => p.etiqueta,
        },
        {
          clave: "x",
          titulo: etiquetaX,
          alineacion: "derecha",
          renderizar: (p) => formatearX(p.x),
          textoCsv: (p) => String(p.x),
        },
        {
          clave: "y",
          titulo: etiquetaY,
          alineacion: "derecha",
          renderizar: (p) => formatearY(p.y),
          textoCsv: (p) => String(p.y),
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
            {diagonal ? (
              <line
                x1={sx(dominioX[0])}
                y1={sy(dominioX[0])}
                x2={sx(dominioX[1])}
                y2={sy(dominioX[1])}
                stroke="var(--texto-3)"
                strokeDasharray="4 4"
                strokeWidth={1.2}
              />
            ) : null}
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
            {sx.ticks(5).map((t) => (
              <text
                key={t}
                x={sx(t)}
                y={alto - 14}
                textAnchor="middle"
                fontSize={12}
                fill="var(--texto-3)"
              >
                {formatearX(t)}
              </text>
            ))}
            {puntos.map((p) => (
              <g key={p.etiqueta}>
                <circle
                  cx={sx(p.x)}
                  cy={sy(p.y)}
                  r={5}
                  fill={COLOR_SERIE[p.serie]}
                  stroke="var(--superficie)"
                  strokeWidth={1.5}
                />
                {etiquetasEnPuntos ? (
                  <text x={sx(p.x) + 7} y={sy(p.y) + 4} fontSize={12} fill="var(--texto)">
                    {p.etiqueta}
                  </text>
                ) : null}
              </g>
            ))}
            {activo ? (
              <circle
                data-cursor=""
                cx={sx(activo.x)}
                cy={sy(activo.y)}
                r={9}
                fill="none"
                stroke="var(--texto)"
                strokeWidth={2}
                pointerEvents="none"
              />
            ) : null}
          </svg>
          <LecturaCursor texto={cursor.texto} />
        </div>
      )}
    </MarcoGrafico>
  );
}
