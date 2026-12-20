import { useQuery } from "@tanstack/react-query";
import { extent } from "d3-array";
import { scaleLinear } from "d3-scale";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import type { components } from "../api/esquema";
import { fechaCorta, porcentaje } from "../formato";
import { MarcoGrafico } from "../graficos";
import { TEXTOS } from "../textos";
import {
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Segmentado,
  TablaFinanciera,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

type SeguimientoFila = components["schemas"]["SeguimientoFilaAPI"];

export default function Seguimiento() {
  const [horizonte, setHorizonte] = useState<"1" | "3" | "6" | "12">("3");

  const segQuery = useQuery({
    queryKey: ["seguimiento", horizonte],
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/seguimiento", {
          params: { query: { horizonte: Number(horizonte) } },
        }),
      ),
  });

  if (segQuery.isLoading) return <Esqueleto className="h-56 w-full" />;
  if (segQuery.isError) {
    return <EstadoError error={segQuery.error} alReintentar={() => void segQuery.refetch()} />;
  }

  const filas = segQuery.data?.filas ?? [];
  const resumen = segQuery.data?.resumen ?? { ganadas_vs_fija: 0, total: 0 };

  const puntos = filas
    .filter((f) => f.rend_recomendada != null && f.rend_fija != null)
    .map((f) => ({
      id: f.corrida_id,
      x: Number(f.rend_fija),
      y: Number(f.rend_recomendada),
    }));

  const [minVal = -0.1, maxVal = 0.2] = extent(puntos.flatMap((p) => [p.x, p.y]));
  const pad = Math.max((maxVal - minVal) * 0.15, 0.03);
  const lo = minVal - pad;
  const hi = maxVal + pad;

  const ancho = 560;
  const alto = 230;
  const m = { t: 16, r: 24, b: 36, l: 58 };
  const sx = scaleLinear()
    .domain([lo, hi])
    .range([m.l, ancho - m.r]);
  const sy = scaleLinear()
    .domain([lo, hi])
    .range([alto - m.b, m.t]);

  const columnas: ColumnaTabla<SeguimientoFila>[] = [
    {
      clave: "fecha",
      titulo: "Corrida",
      renderizar: (f) => `#${f.corrida_id} · ${fechaCorta(f.fecha)}`,
      textoCsv: (f) => `${f.corrida_id} (${f.fecha})`,
    },
    {
      clave: "rec",
      titulo: "Recomendada (US$)",
      alineacion: "derecha",
      mono: true,
      renderizar: (f) => {
        if (f.rend_recomendada == null) return TEXTOS.consultasIA.sinDato;
        const val = Number(f.rend_recomendada);
        return (
          <span className={val >= 0 ? "font-medium text-positivo" : "font-medium text-negativo"}>
            {porcentaje(val, 2)}
          </span>
        );
      },
      textoCsv: (f) => f.rend_recomendada ?? TEXTOS.consultasIA.sinDato,
    },
    {
      clave: "fija",
      titulo: "Asignación fija",
      alineacion: "derecha",
      mono: true,
      renderizar: (f) =>
        f.rend_fija != null ? porcentaje(Number(f.rend_fija), 2) : TEXTOS.consultasIA.sinDato,
      textoCsv: (f) => f.rend_fija ?? TEXTOS.consultasIA.sinDato,
    },
    {
      clave: "sp",
      titulo: "S&P 500",
      alineacion: "derecha",
      mono: true,
      renderizar: (f) =>
        f.rend_sp500 != null ? porcentaje(Number(f.rend_sp500), 2) : TEXTOS.consultasIA.sinDato,
      textoCsv: (f) => f.rend_sp500 ?? TEXTOS.consultasIA.sinDato,
    },
    {
      clave: "flujos",
      titulo: "Flujos",
      renderizar: (f) => (
        <Chip tono={f.incluye_flujos ? "info" : "neutral"}>
          {f.incluye_flujos ? "Con cupones" : "Solo precio"}
        </Chip>
      ),
      textoCsv: (f) => (f.incluye_flujos ? "Con cupones" : "Solo precio"),
    },
  ];

  return (
    <Tarjeta
      titulo={TEXTOS.seguimiento.titulo}
      subtitulo={TEXTOS.seguimiento.subtitulo}
      accion={
        <Chip tono="info">
          {TEXTOS.seguimiento.resumenGanadas(resumen.ganadas_vs_fija, resumen.total)}
        </Chip>
      }
    >
      <div className="mb-4">
        <Segmentado
          etiqueta={TEXTOS.seguimiento.horizonteLabel}
          valor={horizonte}
          alCambiar={(v) => setHorizonte(v)}
          tamano="sm"
          opciones={TEXTOS.seguimiento.horizontes}
        />
      </div>

      {filas.length === 0 ? (
        <EstadoVacio
          icono="ChartSpline"
          titulo={TEXTOS.seguimiento.vacioTitulo}
          descripcion={TEXTOS.seguimiento.vacioDesc}
        />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <TablaFinanciera
            filas={filas}
            columnas={columnas}
            claveFila={(f) => `${f.corrida_id}-${f.horizonte_meses}`}
            nombreArchivoCsv={`seguimiento_${horizonte}m.csv`}
            etiquetaTabla={TEXTOS.seguimiento.titulo}
            compacta
          />

          <MarcoGrafico
            titulo={TEXTOS.seguimiento.dispersionTitulo}
            vacio={puntos.length === 0}
            leyenda={[
              { etiqueta: "Sobre diagonal = superó a asignación fija", color: "var(--s1)" },
            ]}
            filasTabla={puntos}
            claveFila={(p) => String(p.id)}
            columnasTabla={[
              {
                clave: "id",
                titulo: "Corrida",
                renderizar: (p) => `#${p.id}`,
                textoCsv: (p) => String(p.id),
              },
              {
                clave: "x",
                titulo: TEXTOS.seguimiento.ejeX,
                alineacion: "derecha",
                renderizar: (p) => porcentaje(p.x, 2),
                textoCsv: (p) => String(p.x),
              },
              {
                clave: "y",
                titulo: TEXTOS.seguimiento.ejeY,
                alineacion: "derecha",
                renderizar: (p) => porcentaje(p.y, 2),
                textoCsv: (p) => String(p.y),
              },
            ]}
          >
            {(descId) => (
              <svg
                viewBox={`0 0 ${ancho} ${alto}`}
                className="w-full"
                role="img"
                aria-label={TEXTOS.seguimiento.dispersionTitulo}
                aria-describedby={descId}
              >
                <line
                  x1={sx(lo)}
                  y1={sy(lo)}
                  x2={sx(hi)}
                  y2={sy(hi)}
                  stroke="var(--texto-3)"
                  strokeDasharray="4 4"
                  strokeWidth={1.2}
                />
                {puntos.map((p) => (
                  <circle
                    key={p.id}
                    cx={sx(p.x)}
                    cy={sy(p.y)}
                    r={5}
                    fill="var(--s1)"
                    stroke="var(--superficie)"
                    strokeWidth={1.5}
                  >
                    <title>{`#${p.id}: rec ${porcentaje(p.y, 2)} vs fija ${porcentaje(p.x, 2)}`}</title>
                  </circle>
                ))}
                <text
                  x={(m.l + ancho - m.r) / 2}
                  y={alto - 8}
                  textAnchor="middle"
                  className="fill-texto-2 text-etiqueta"
                >
                  {TEXTOS.seguimiento.ejeX}
                </text>
                <text x={m.l + 4} y={m.t + 10} className="fill-texto-2 text-etiqueta">
                  {TEXTOS.seguimiento.ejeY}
                </text>
              </svg>
            )}
          </MarcoGrafico>
        </div>
      )}
    </Tarjeta>
  );
}
