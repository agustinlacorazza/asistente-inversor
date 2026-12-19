import { useId } from "react";
import { TEXTOS } from "../../textos";
import { TarjetaMetrica, TarjetaMetricaCargando } from "./TarjetaMetrica";
import type { TarjetaModelo } from "./metricasTipos";

const T = TEXTOS.decidir.metricas;

const ETIQUETAS_CARGANDO = [
  T.ganancia.etiqueta,
  T.rendimientoReal.etiqueta,
  T.chance.etiqueta,
  T.escenarioMalo.etiqueta,
  T.costo.etiquetaSinBroker,
  T.liquidez.etiqueta,
];

/**
 * La fila de seis resultados (G24 §1.1): una lista de definiciones con una tarjeta por dato, siempre en el mismo
 * orden. La grilla sigue el ancho de la propia fila (3 × 2, 2 × 3 o 1 × 6), no el de la pantalla.
 */
export function FilaMetricas({
  tarjetas,
  cargando,
  recalculadoSeq,
  detalleAbierto,
}: {
  tarjetas: readonly TarjetaModelo[];
  cargando: boolean;
  recalculadoSeq: number;
  /** Para el Muestrario: la tarjeta cuyo detalle arranca abierto. */
  detalleAbierto?: TarjetaModelo["id"];
}) {
  const idTitulo = useId();
  return (
    <section aria-labelledby={idTitulo} aria-busy={cargando} className="@container">
      <h3 id={idTitulo} className="sr-only">
        {T.region}
      </h3>
      <div role="status" aria-live="polite" className="sr-only">
        {recalculadoSeq > 0 ? TEXTOS.decidir.recalculoAnuncio : ""}
      </div>
      <dl className="m-0 grid grid-cols-1 gap-3 @min-[400px]:grid-cols-2 @min-[600px]:grid-cols-3">
        {cargando
          ? ETIQUETAS_CARGANDO.map((etiqueta) => (
              <TarjetaMetricaCargando key={etiqueta} etiqueta={etiqueta} />
            ))
          : tarjetas.map((t) => (
              <TarjetaMetrica
                key={t.id}
                modelo={t}
                destacada={t.id === "ganancia"}
                detalleAbiertoInicial={t.id === detalleAbierto}
              />
            ))}
      </dl>
    </section>
  );
}
