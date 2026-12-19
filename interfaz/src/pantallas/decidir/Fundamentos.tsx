import { Link } from "@tanstack/react-router";
import { Mosaico } from "../../dominio";
import { fechaCorta } from "../../formato";
import type { InformeApi } from "../../funciones/informe";
import { TEXTOS } from "../../textos";
import { Tarjeta } from "../../ui";
import { procPorDefecto } from "./tipos";

interface Tesis {
  fecha: string;
  panorama: { nacional: string; internacional: string };
}

/** Los cuatro indicadores de la corrida con su procedencia y la visión del Observatorio. */
export function Fundamentos({ inf, tesis }: { inf: InformeApi; tesis: Tesis | null | undefined }) {
  const indicadores = [...(inf.tablero.argentina ?? []), ...(inf.tablero.mundo ?? [])];
  const buscar = (clave: string) =>
    indicadores.find((it) =>
      String(it.nombre ?? it.clave ?? "")
        .toLowerCase()
        .includes(clave),
    );
  const indRiesgo = buscar("riesgo");
  const indInf = buscar("infla");
  const indSp = buscar("s&p") ?? buscar("sp500");

  return (
    <>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Mosaico
          etiqueta="Dólar CCL"
          valor={inf.ccl.valor}
          formato="pesos"
          procedencia={inf.ccl.procedencia}
        />
        <Mosaico
          etiqueta="Riesgo país"
          valor={indRiesgo?.valor != null ? Number(indRiesgo.valor) : null}
          decimales={0}
          unidad="pts"
          procedencia={procPorDefecto("ArgentinaDatos · riesgo país", inf.fecha)}
        />
        <Mosaico
          etiqueta="Inflación mensual"
          valor={indInf?.valor != null ? Number(indInf.valor) / 100 : null}
          formato="porcentaje"
          procedencia={procPorDefecto("BCRA / ArgentinaDatos · IPC", inf.fecha)}
        />
        <Mosaico
          etiqueta="S&P 500"
          valor={indSp?.valor != null ? Number(indSp.valor) : null}
          decimales={0}
          procedencia={procPorDefecto("Yahoo Finance · ^GSPC", inf.fecha)}
        />
      </div>

      {tesis ? (
        <Tarjeta
          titulo={TEXTOS.resumen.visionObservatorio}
          subtitulo={fechaCorta(tesis.fecha)}
          accion={
            <Link
              to="/observatorio"
              className="text-xs font-medium text-acento no-underline hover:underline"
            >
              {TEXTOS.resumen.abrirObservatorio}
            </Link>
          }
        >
          <p className="m-0 text-sm text-texto">
            <strong>Argentina: </strong>
            {tesis.panorama.nacional}
          </p>
          <p className="m-0 mt-2 text-sm text-texto-2">
            <strong>Mundo: </strong>
            {tesis.panorama.internacional}
          </p>
        </Tarjeta>
      ) : null}
    </>
  );
}
