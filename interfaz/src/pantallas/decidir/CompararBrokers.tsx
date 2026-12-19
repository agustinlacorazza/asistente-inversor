import { useId } from "react";
import { nombreCortoBroker } from "../../formato";
import type { CostoPorBroker, ModoBrokers } from "../../motor";
import { TEXTOS } from "../../textos";
import { Chip, cn } from "../../ui";
import { procedenciaTabla, textoPorcentajeCosto, textoTotalCosto } from "./costosFormato";

const B = TEXTOS.decidir.brokers;
const TB = B.tabla;

interface PropiedadesCompararBrokers {
  /** En el orden del motor: menor costo primero, los «s/d» al final. */
  filas: readonly CostoPorBroker[];
  modo: ModoBrokers;
  /** Los que cuestan lo mismo que el más barato. */
  empatados: readonly string[];
  principal: string | null;
  /** Nombre completo por id (el catálogo de la API); lo que falta usa el nombre del motor. */
  nombres: Readonly<Record<string, string>>;
}

const OCULTA_ANGOSTA = "@max-[519px]:hidden";
const SOLO_ANGOSTA = "@min-[520px]:hidden";

/** El motivo del «s/d» con el nombre del broker en lugar de su id (el motor habla de «BRK_S»). */
function motivoDe(fila: CostoPorBroker, nombre: string): string {
  return fila.motivoSd ? fila.motivoSd.split(fila.broker).join(nombre) : TB.motivoGenerico;
}

function CeldaTarifa({ fila, nombre }: { fila: CostoPorBroker; nombre: string }) {
  if (fila.totalArs === null) {
    return <span className="text-texto">{motivoDe(fila, nombre)}</span>;
  }
  const { fuente, fecha } = procedenciaTabla(fila, nombre);
  return (
    <>
      <span className="block text-texto">{fuente}</span>
      {fecha ? (
        <span className="block text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          {fecha}
        </span>
      ) : null}
      {fila.incierto ? (
        <span className="block text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          {TB.estimado}
        </span>
      ) : null}
    </>
  );
}

/**
 * «Comparar brokers» (G24 §2.9): el costo del mismo aporte en cada broker elegido, de menor a mayor. Solo con dos o
 * más brokers elegidos. Los que no tienen tarifa van al final con su motivo a la vista y sin costo: nunca `$ 0`.
 */
export function CompararBrokers({
  filas,
  modo,
  empatados,
  principal,
  nombres,
}: PropiedadesCompararBrokers) {
  const idTitulo = useId();
  if (filas.length < 2) return null;
  return (
    <section className="@container border-t border-borde pt-4" data-testid="comparar-brokers">
      <table aria-labelledby={idTitulo} className="w-full border-collapse text-left">
        <caption className="pb-3 text-left">
          <h3
            id={idTitulo}
            className="m-0 text-[length:var(--texto-cuerpo)] leading-[20px] font-semibold text-texto"
          >
            {TB.titulo}
          </h3>
          <p className="m-0 mt-1 text-[length:var(--texto-etiqueta)] leading-[16px] font-normal text-texto-2">
            {TB.subtitulo} {TEXTOS.decidir.metricas.costo.noIncluyeCaucion}
          </p>
        </caption>
        <thead>
          <tr className="border-b border-borde text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
            <th scope="col" className="py-2 pr-3 text-left font-medium">
              {TB.colBroker}
            </th>
            <th scope="col" className="px-3 py-2 text-right font-medium">
              {TB.colCosto}
            </th>
            <th scope="col" className={cn("px-3 py-2 text-right font-medium", OCULTA_ANGOSTA)}>
              {TB.colPorcentaje}
            </th>
            <th scope="col" className={cn("py-2 pl-3 text-left font-medium", OCULTA_ANGOSTA)}>
              {TB.colTarifa}
            </th>
          </tr>
        </thead>
        <tbody>
          {filas.map((fila) => {
            const nombre = nombres[fila.broker] ?? fila.nombre;
            const corto = nombreCortoBroker(fila.broker, nombre);
            const sinDato = fila.totalArs === null;
            const masBarato = modo === "conviene" && empatados.includes(fila.broker);
            return (
              <tr
                key={fila.broker}
                data-broker={fila.broker}
                className="min-h-[52px] border-b border-borde align-top last:border-b-0"
              >
                <th scope="row" className="py-2 pr-3 text-left align-top font-normal">
                  <span className="flex flex-wrap items-center gap-2 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto">
                    <span>{nombre}</span>
                    {principal === fila.broker ? (
                      <Chip tono="info" conIcono>
                        {B.principal}
                      </Chip>
                    ) : null}
                    {sinDato ? (
                      <Chip tono="neutral" conIcono>
                        {TB.sinTarifa}
                      </Chip>
                    ) : null}
                    {masBarato ? (
                      <Chip tono="positivo" conIcono>
                        {TB.masBarato}
                      </Chip>
                    ) : null}
                  </span>
                  <span
                    className={cn(
                      "mt-1 block text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2",
                      SOLO_ANGOSTA,
                    )}
                  >
                    {sinDato
                      ? motivoDe(fila, nombre)
                      : `${textoPorcentajeCosto(fila)} · ${procedenciaTabla(fila, corto).fuente}`}
                  </span>
                </th>
                <td className="px-3 py-2 text-right align-top text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-medium tabular-nums text-texto">
                  {textoTotalCosto(fila)}
                </td>
                <td
                  className={cn(
                    "px-3 py-2 text-right align-top text-[length:var(--texto-cuerpo-sm)] leading-[20px] tabular-nums text-texto",
                    OCULTA_ANGOSTA,
                  )}
                >
                  {textoPorcentajeCosto(fila)}
                </td>
                <td
                  className={cn(
                    "py-2 pl-3 align-top text-[length:var(--texto-cuerpo-sm)] leading-[20px]",
                    OCULTA_ANGOSTA,
                  )}
                >
                  <CeldaTarifa fila={fila} nombre={corto} />
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
