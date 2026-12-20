import { max, min } from "d3-array";
import { scaleLinear } from "d3-scale";
import { numero } from "../formato";
import type { ColumnaTabla } from "../ui";
import { LecturaCursor, LineaCursor } from "./CursorVisible";
import { MarcoGrafico, PALETA_SERIES, type ItemLeyenda } from "./MarcoGrafico";
import { useCursorGrafico } from "./useCursorGrafico";

export interface ItemBarra {
  etiqueta: string;
  valor: number;
  textoValor?: string;
  /** Datos extra de la fila para las columnas adicionales de «Ver como tabla». */
  extra?: Readonly<Record<string, string>>;
}

export interface PropiedadesGraficoBarras {
  titulo: string;
  /** Solo el muestrario: deja el cursor puesto en este punto. */
  cursorInicial?: number;
  subtitulo?: string;
  items: ItemBarra[];
  /**
   * Barras que salen del cero hacia los dos lados. El signo lo dice el texto del valor («+3,2 pp»); el color
   * (`--s1` sobre, `--s8` bajo) acompaña pero no es lo único.
   */
  divergente?: boolean;
  formatearValor?: (v: number) => string;
  nombreArchivoCsv?: string;
  /** Mínimo del largo máximo del eje en una barra divergente (por ejemplo 10 pp: la escala nunca se achica más). */
  escalaMinima?: number;
  leyenda?: ItemLeyenda[];
  /** Títulos y valores de columnas extra para «Ver como tabla» (se leen de `item.extra`). */
  columnasExtra?: { clave: string; titulo: string }[];
  tituloConcepto?: string;
  tituloValor?: string;
  nombreAccesible?: string;
}

export function GraficoBarras({
  titulo,
  cursorInicial,
  subtitulo,
  items,
  divergente = false,
  formatearValor = (v) => numero(v, 1),
  nombreArchivoCsv,
  escalaMinima,
  leyenda,
  columnasExtra = [],
  tituloConcepto = "Concepto",
  tituloValor = "Valor",
  nombreAccesible,
}: PropiedadesGraficoBarras) {
  const ancho = 640;
  const filaAlto = 32;
  const m = { t: 10, r: 80, b: 14, l: 150 };
  const alto = Math.max(100, items.length * filaAlto + m.t + m.b);

  const vals = items.map((i) => i.valor);
  const lo = divergente ? Math.min(0, min(vals) ?? 0) : 0;
  const hi = Math.max(escalaMinima ?? 0.01, max(vals) ?? 1);
  const domMin = divergente ? Math.min(lo, -hi * 0.2, -(escalaMinima ?? 0)) : 0;
  const domMax = divergente ? Math.max(hi, Math.abs(lo) * 0.2) : hi * 1.1;

  const x = scaleLinear()
    .domain([domMin, domMax])
    .range([m.l, ancho - m.r]);
  const xCero = x(0);
  const textoDe = (item: ItemBarra) => item.textoValor ?? formatearValor(item.valor);

  const cursor = useCursorGrafico({
    cursorInicial,
    puntos: items.map((item, k) => ({
      clave: item.etiqueta,
      x: m.t + k * filaAlto + 5 + 11,
      etiqueta: `${item.etiqueta}: ${textoDe(item)}`,
    })),
    largoVista: alto,
    eje: "y",
    nombre: nombreAccesible ?? titulo,
  });

  const columnas: ColumnaTabla<ItemBarra>[] = [
    {
      clave: "etiqueta",
      titulo: tituloConcepto,
      renderizar: (f) => f.etiqueta,
      textoCsv: (f) => f.etiqueta,
    },
    ...columnasExtra.map((c) => ({
      clave: c.clave,
      titulo: c.titulo,
      alineacion: "derecha" as const,
      renderizar: (f: ItemBarra) => f.extra?.[c.clave] ?? "",
      textoCsv: (f: ItemBarra) => f.extra?.[c.clave] ?? "",
    })),
    {
      clave: "valor",
      titulo: tituloValor,
      alineacion: "derecha",
      renderizar: (f) => textoDe(f),
      textoCsv: (f) => (divergente ? textoDe(f) : String(f.valor)),
    },
  ];

  return (
    <MarcoGrafico
      titulo={titulo}
      subtitulo={subtitulo}
      vacio={items.length === 0}
      nombreArchivoCsv={nombreArchivoCsv}
      leyenda={leyenda}
      filasTabla={items}
      claveFila={(f) => f.etiqueta}
      columnasTabla={columnas}
    >
      {(descId) => (
        <div className="w-full overflow-x-auto">
          <svg
            {...cursor.propsDelElemento}
            aria-describedby={descId}
            viewBox={`0 0 ${ancho} ${alto}`}
            className="h-auto w-full min-w-[460px] rounded-[var(--radio-sm)]"
          >
            <line x1={xCero} x2={xCero} y1={m.t} y2={alto - m.b} stroke="var(--borde-fuerte)" />
            {items.map((item, k) => {
              const yFila = m.t + k * filaAlto + 5;
              const xVal = x(item.valor);
              const xIni = Math.min(xCero, xVal);
              const wBar = Math.max(2, Math.abs(xVal - xCero));
              const color = divergente
                ? item.valor >= 0
                  ? "var(--s1)"
                  : "var(--s8)"
                : (PALETA_SERIES[k % 4] ?? "var(--s1)");
              const activa = cursor.indice === k;

              return (
                <g key={item.etiqueta}>
                  <text
                    x={m.l - 10}
                    y={yFila + 14}
                    textAnchor="end"
                    fontSize={12}
                    fill="var(--texto-2)"
                  >
                    {item.etiqueta}
                  </text>
                  <rect
                    x={xIni}
                    y={yFila}
                    width={wBar}
                    height={22}
                    rx={2}
                    fill={color}
                    stroke={activa ? "var(--texto)" : "none"}
                    strokeWidth={activa ? 2 : 0}
                  />
                  <text x={xIni + wBar + 6} y={yFila + 14} fontSize={12} fill="var(--texto)">
                    {textoDe(item)}
                  </text>
                </g>
              );
            })}
            {cursor.indice !== null ? (
              <LineaCursor
                eje="y"
                pos={m.t + cursor.indice * filaAlto + 5 + 11}
                desde={m.l}
                hasta={ancho - m.r}
              />
            ) : null}
          </svg>
          <LecturaCursor texto={cursor.texto} />
        </div>
      )}
    </MarcoGrafico>
  );
}
