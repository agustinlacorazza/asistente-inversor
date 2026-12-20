import { useState } from "react";
import { Mosaico, type Procedencia } from "../dominio";
import { useUltimoInforme } from "../funciones/informe";
import { GraficoLineas, type PuntoLinea, type SerieLinea } from "../graficos";
import { conClaves, Esqueleto, EstadoError, EstadoVacio, Segmentado, Tarjeta } from "../ui";

type Plazo = "1m" | "3m" | "6m" | "1a" | "5a";

function aPuntos(crudo: unknown): PuntoLinea[] {
  if (!Array.isArray(crudo)) return [];
  const salida: PuntoLinea[] = [];
  for (const item of crudo) {
    if (Array.isArray(item) && item.length >= 2) {
      const f = String(item[0]);
      const v = Number(item[1]);
      if (Number.isFinite(v)) salida.push({ fecha: f, valor: v });
    } else if (typeof item === "object" && item !== null) {
      const obj = item as Record<string, unknown>;
      const f = String(obj.fecha ?? "");
      const v = Number(obj.valor);
      if (f && Number.isFinite(v)) salida.push({ fecha: f, valor: v });
    }
  }
  return salida;
}

function recortePorPlazo(puntos: PuntoLinea[], plazo: Plazo): PuntoLinea[] {
  const mapa: Record<Plazo, number> = { "1m": 5, "3m": 13, "6m": 26, "1a": 52, "5a": 260 };
  const n = mapa[plazo];
  return puntos.length > n ? puntos.slice(-n) : puntos;
}

export function PantallaRegion({ region }: { region: "argentina" | "mundo" }) {
  const [plazo, setPlazo] = useState<Plazo>("6m");
  const infQuery = useUltimoInforme();
  const inf = infQuery.data;

  if (infQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (infQuery.isError) {
    return <EstadoError error={infQuery.error} alReintentar={() => void infQuery.refetch()} />;
  }
  if (!inf) {
    return (
      <EstadoVacio
        titulo="Sin datos de mercado guardados"
        descripcion="Generá un informe para ver los indicadores y series."
      />
    );
  }

  const items = region === "argentina" ? (inf.tablero.argentina ?? []) : (inf.tablero.mundo ?? []);
  const claves =
    region === "argentina" ? ["ccl", "mep", "oficial", "riesgo"] : ["spy", "qqq", "iwm", "smh"];

  const seriesCrudas = (inf.series ?? {}) as Record<string, unknown>;
  const series: SerieLinea[] = claves
    .map((k) => ({
      id: k,
      etiqueta: k.toUpperCase().replace(/_/g, " "),
      puntos: recortePorPlazo(aPuntos(seriesCrudas[k]), plazo),
    }))
    .filter((s) => s.puntos.length > 1);

  const procBase: Procedencia = {
    fuente: region === "argentina" ? "BCRA / ArgentinaDatos" : "Yahoo Finance / FRED",
    referencia: `Tablero ${region}`,
    fecha_dato: inf.fecha,
    obtenido: null,
    metodo: "directo",
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {conClaves(items, (it) => String(it.clave ?? it.nombre ?? "indicador")).map(
          ({ clave, item: it }) => {
            const esPct = String(it.formato ?? "").includes("pct");
            const valRaw = typeof it.valor === "number" ? it.valor : null;
            const valor = valRaw !== null && esPct ? valRaw / 100 : valRaw;
            const varRaw = typeof it.mes === "number" ? it.mes : null;
            const variacion =
              varRaw !== null && String(it.tipo ?? "") === "dif" ? varRaw / 100 : varRaw;

            return (
              <Mosaico
                key={clave}
                etiqueta={String(it.nombre ?? it.clave ?? "Indicador")}
                valor={valor}
                formato={esPct ? "porcentaje" : "numero"}
                variacion={variacion}
                procedencia={procBase}
              />
            );
          },
        )}
      </div>

      <Tarjeta
        titulo={region === "argentina" ? "Evolución macro local" : "Series internacionales"}
        accion={
          <Segmentado
            etiqueta="Plazo del gráfico"
            valor={plazo}
            alCambiar={setPlazo}
            opciones={[
              { valor: "1m", etiqueta: "1 m" },
              { valor: "3m", etiqueta: "3 m" },
              { valor: "6m", etiqueta: "6 m" },
              { valor: "1a", etiqueta: "1 a" },
              { valor: "5a", etiqueta: "5 a" },
            ]}
          />
        }
      >
        <GraficoLineas
          titulo={region === "argentina" ? "Dólar y variables clave" : "Índices y activos"}
          series={series}
          nombreArchivoCsv={`series_${region}.csv`}
        />
      </Tarjeta>
    </div>
  );
}

export default PantallaRegion;
