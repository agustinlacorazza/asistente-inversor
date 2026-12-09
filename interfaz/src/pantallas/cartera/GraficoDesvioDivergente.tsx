import type { components } from "../../api/esquema";
import { numero, porcentaje } from "../../formato";
import { MarcoGrafico } from "../../graficos/MarcoGrafico";
import type { ColumnaTabla } from "../../ui";

type DesvioClaseAPI = components["schemas"]["DesvioClaseAPI"];

export function GraficoDesvioDivergente({ desvios }: { desvios: DesvioClaseAPI[] }) {
  const maxAbs = Math.max(10, ...desvios.map((d) => Math.abs(d.desvio_pp)));
  const filasConSigno = desvios.map((d) => ({
    ...d,
    signoDesvio: `${d.desvio_pp >= 0 ? "+" : ""}${numero(d.desvio_pp, 1)} pp`,
  }));

  const columnasTabla: ColumnaTabla<(typeof filasConSigno)[number]>[] = [
    {
      clave: "nombre",
      titulo: "Clase",
      renderizar: (f) => <span className="font-medium">{f.nombre}</span>,
      textoCsv: (f) => f.nombre,
    },
    {
      clave: "actual",
      titulo: "Actual",
      alineacion: "derecha",
      renderizar: (f) => porcentaje(f.peso_actual_pct / 100, 1),
      textoCsv: (f) => porcentaje(f.peso_actual_pct / 100, 1),
    },
    {
      clave: "objetivo",
      titulo: "Objetivo",
      alineacion: "derecha",
      renderizar: (f) => porcentaje(f.peso_objetivo_pct / 100, 1),
      textoCsv: (f) => porcentaje(f.peso_objetivo_pct / 100, 1),
    },
    {
      clave: "desvio",
      titulo: "Desvío",
      alineacion: "derecha",
      renderizar: (f) => f.signoDesvio,
      textoCsv: (f) => f.signoDesvio,
    },
  ];

  const altoFila = 36;
  const ancho = 640;
  const alto = Math.max(120, desvios.length * altoFila + 28);
  const inicioGraf = 175;
  const anchoGraf = 365;
  const xCero = inicioGraf + anchoGraf / 2;

  return (
    <MarcoGrafico
      titulo="Desvío contra el reparto objetivo (en puntos porcentuales)"
      subtitulo="Barras azules indican exceso; rojas indican déficit para priorizar el aporte"
      filasTabla={filasConSigno}
      columnasTabla={columnasTabla}
      claveFila={(f) => f.clase}
      nombreArchivoCsv="desvio-cartera.csv"
      vacio={desvios.length === 0}
      leyenda={[
        { etiqueta: "Sobre objetivo (+ pp)", color: "var(--s1)" },
        { etiqueta: "Por debajo (− pp)", color: "var(--s8)" },
      ]}
    >
      <div className="overflow-x-auto">
        <svg
          viewBox={`0 0 ${ancho} ${alto}`}
          className="h-auto w-full min-w-[460px]"
          role="img"
          aria-label="Gráfico divergente de desvío por clase de activo"
        >
          <line
            x1={xCero}
            y1={10}
            x2={xCero}
            y2={alto - 14}
            stroke="var(--borde-fuerte)"
            strokeWidth={1.5}
          />
          {filasConSigno.map((d, idx) => {
            const y = 14 + idx * altoFila;
            const proporcion = Math.min(1, Math.abs(d.desvio_pp) / maxAbs);
            const anchoBarra = proporcion * (anchoGraf / 2 - 12);
            const esPos = d.desvio_pp >= 0;
            const xBarra = esPos ? xCero : xCero - anchoBarra;
            return (
              <g key={d.clase}>
                <text
                  x={inicioGraf - 10}
                  y={y + 18}
                  textAnchor="end"
                  fill="var(--texto)"
                  fontSize="12"
                >
                  {d.nombre}
                </text>
                <rect
                  x={xBarra}
                  y={y + 5}
                  width={Math.max(2, anchoBarra)}
                  height={20}
                  rx={3}
                  fill={esPos ? "var(--s1)" : "var(--s8)"}
                />
                <text
                  x={inicioGraf + anchoGraf + 10}
                  y={y + 18}
                  fill="var(--texto)"
                  fontSize="12"
                  className="tabular-nums"
                >
                  {d.signoDesvio}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </MarcoGrafico>
  );
}
