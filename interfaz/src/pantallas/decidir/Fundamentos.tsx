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
  // La fecha del dato es la de la última observación del indicador, no la de la corrida.
  const proc = (ref: string, ind: { fecha?: unknown } | undefined) =>
    procPorDefecto(ref, typeof ind?.fecha === "string" ? ind.fecha : inf.fecha);

  return (
    <section aria-labelledby="decidir-fundamentos" className="flex flex-col gap-4">
      <h3
        id="decidir-fundamentos"
        className="m-0 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto"
      >
        {TEXTOS.decidir.fundamentos}
      </h3>
      <div className="grid grid-cols-1 gap-3 @min-[360px]:grid-cols-2 @min-[720px]:grid-cols-4">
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
          procedencia={proc("ArgentinaDatos · riesgo país", indRiesgo)}
        />
        <Mosaico
          etiqueta="Inflación mensual"
          valor={indInf?.valor != null ? Number(indInf.valor) / 100 : null}
          formato="porcentaje"
          procedencia={proc("BCRA / ArgentinaDatos · IPC", indInf)}
        />
        <Mosaico
          etiqueta="S&P 500"
          valor={indSp?.valor != null ? Number(indSp.valor) : null}
          decimales={0}
          procedencia={proc("Yahoo Finance · ^GSPC", indSp)}
        />
      </div>

      {tesis ? (
        <Tarjeta
          nivelTitulo={3}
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
    </section>
  );
}
