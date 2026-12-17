import { max, min } from "d3-array";
import { scaleLinear } from "d3-scale";
import { numero } from "../formato";
import { MarcoGrafico, PALETA_SERIES } from "./MarcoGrafico";

export interface ItemBarra {
  etiqueta: string;
  valor: number;
  textoValor?: string;
}

export interface PropiedadesGraficoBarras {
  titulo: string;
  subtitulo?: string;
  items: ItemBarra[];
  divergente?: boolean;
  formatearValor?: (v: number) => string;
  nombreArchivoCsv?: string;
}

export function GraficoBarras({
  titulo,
  subtitulo,
  items,
  divergente = false,
  formatearValor = (v) => numero(v, 1),
  nombreArchivoCsv,
}: PropiedadesGraficoBarras) {
  const ancho = 640;
  const filaAlto = 32;
  const m = { t: 10, r: 80, b: 14, l: 150 };
  const alto = Math.max(100, items.length * filaAlto + m.t + m.b);

  const vals = items.map((i) => i.valor);
  const lo = divergente ? Math.min(0, min(vals) ?? 0) : 0;
  const hi = Math.max(0.01, max(vals) ?? 1);
  const domMin = divergente ? Math.min(lo, -hi * 0.2) : 0;
  const domMax = divergente ? Math.max(hi, Math.abs(lo) * 0.2) : hi * 1.1;

  const x = scaleLinear()
    .domain([domMin, domMax])
    .range([m.l, ancho - m.r]);
  const xCero = x(0);

  return (
    <MarcoGrafico
      titulo={titulo}
      subtitulo={subtitulo}
      vacio={items.length === 0}
      nombreArchivoCsv={nombreArchivoCsv}
      filasTabla={items}
      claveFila={(f) => f.etiqueta}
      columnasTabla={[
        {
          clave: "etiqueta",
          titulo: "Concepto",
          renderizar: (f) => f.etiqueta,
          textoCsv: (f) => f.etiqueta,
        },
        {
          clave: "valor",
          titulo: "Valor",
          alineacion: "derecha",
          renderizar: (f) => f.textoValor ?? formatearValor(f.valor),
          textoCsv: (f) => String(f.valor),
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
            <line x1={xCero} x2={xCero} y1={m.t} y2={alto - m.b} stroke="var(--borde-fuerte)" />
            {items.map((item, idx) => {
              const yFila = m.t + idx * filaAlto + 5;
              const xVal = x(item.valor);
              const xIni = Math.min(xCero, xVal);
              const wBar = Math.max(2, Math.abs(xVal - xCero));
              const color = divergente
                ? item.valor >= 0
                  ? "var(--positivo)"
                  : "var(--negativo)"
                : (PALETA_SERIES[idx % 4] ?? "var(--s1)");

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
                  <rect x={xIni} y={yFila} width={wBar} height={22} rx={2} fill={color} />
                  <text x={xIni + wBar + 6} y={yFila + 14} fontSize={12} fill="var(--texto)">
                    {item.textoValor ?? formatearValor(item.valor)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      )}
    </MarcoGrafico>
  );
}
