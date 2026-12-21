import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import type { components } from "../api/esquema";
import { fechaCorta, porcentaje } from "../formato";
import { GraficoDispersion, type PuntoDispersion } from "../graficos";
import { TEXTOS } from "../textos";
import {
  SinDato,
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

  const puntos: PuntoDispersion[] = filas
    .filter((f) => f.rend_recomendada != null && f.rend_fija != null)
    .map((f) => ({
      etiqueta: `#${f.corrida_id}`,
      x: Number(f.rend_fija),
      y: Number(f.rend_recomendada),
      serie: "local" as const,
    }));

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
        if (f.rend_recomendada == null) return <SinDato />;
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
      renderizar: (f) => (f.rend_fija != null ? porcentaje(Number(f.rend_fija), 2) : <SinDato />),
      textoCsv: (f) => f.rend_fija ?? TEXTOS.consultasIA.sinDato,
    },
    {
      clave: "sp",
      titulo: "S&P 500 (SPY)",
      alineacion: "derecha",
      mono: true,
      renderizar: (f) => (f.rend_sp500 != null ? porcentaje(Number(f.rend_sp500), 2) : <SinDato />),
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
    <div className="grid gap-4 lg:grid-cols-2">
      <Tarjeta
        titulo={TEXTOS.seguimiento.titulo}
        subtitulo={TEXTOS.seguimiento.subtitulo}
        accion={
          <Chip tono="info">
            {TEXTOS.seguimiento.resumenGanadas(resumen.ganadas_vs_fija, resumen.total)}
          </Chip>
        }
        className={filas.length === 0 ? "lg:col-span-2" : undefined}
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
            incrustada
            icono="ChartSpline"
            titulo={TEXTOS.seguimiento.vacioTitulo}
            descripcion={TEXTOS.seguimiento.vacioDesc}
          />
        ) : (
          <TablaFinanciera
            incrustada
            filas={filas}
            columnas={columnas}
            claveFila={(f) => `${f.corrida_id}-${f.horizonte_meses}`}
            nombreArchivoCsv={`seguimiento_${horizonte}m.csv`}
            etiquetaTabla={TEXTOS.seguimiento.titulo}
            compacta
          />
        )}
      </Tarjeta>

      {filas.length === 0 ? null : (
        <GraficoDispersion
          titulo={TEXTOS.seguimiento.dispersionTitulo}
          etiquetaX={TEXTOS.seguimiento.ejeX}
          etiquetaY={TEXTOS.seguimiento.ejeY}
          puntos={puntos}
          formatearX={(v) => porcentaje(v, 2)}
          formatearY={(v) => porcentaje(v, 2)}
          leyenda={[{ etiqueta: "Sobre diagonal = superó a asignación fija", color: "var(--s1)" }]}
          tituloPunto="Corrida"
          diagonal
          etiquetasEnPuntos={false}
          nombreArchivoCsv={`seguimiento_dispersion_${horizonte}m.csv`}
        />
      )}
    </div>
  );
}
