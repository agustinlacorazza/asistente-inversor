import { useId } from "react";
import { nombreCortoBroker } from "../../formato";
import type { CostoPorBroker, ModoBrokers } from "../../motor";
import { TEXTOS } from "../../textos";
import { Chip, cn, SinDato, Tarjeta } from "../../ui";
import { procedenciaTabla, textoPorcentajeCosto, textoTotalCosto } from "./costosFormato";
import { motivoVisible } from "./brokersTexto";
import { procedenciaDelCosto, type Comisiones, type ProcedenciaCosto } from "./procedenciaCostos";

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
  /** `ctx.comisiones`: de dónde sale cada tarifa. Sin esto la tabla dice solo la fuente y la fecha. */
  comisiones?: Comisiones;
  /** Hoy en Buenos Aires (`AAAA-MM-DD`); solo lo inyectan las pruebas. */
  hoy?: string;
}

const OCULTA_ANGOSTA = "@max-[519px]:hidden";
const SOLO_ANGOSTA = "@min-[520px]:hidden";

/** El motivo del «Sin dato»: sin el nombre del broker adelante, sin ids ni jerga (`motivoVisible`). */
function motivoDe(fila: CostoPorBroker): string {
  return motivoVisible(fila.motivoSd) ?? TB.motivoGenerico;
}

const LINEA_CHICA = "block text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2";

function CeldaTarifa({
  fila,
  nombre,
  origen,
}: {
  fila: CostoPorBroker;
  nombre: string;
  origen: ProcedenciaCosto;
}) {
  if (fila.totalArs === null) {
    return <span className="text-texto">{motivoDe(fila)}</span>;
  }
  const { fuente, fecha } = procedenciaTabla(fila, nombre);
  return (
    <>
      <span className="block text-texto">{fuente}</span>
      {fecha ? <span className={LINEA_CHICA}>{fecha}</span> : null}
      {origen.motivoEstimado ? <span className={LINEA_CHICA}>{origen.motivoEstimado}</span> : null}
      {origen.notas.map((nota) => (
        <span key={nota} className={LINEA_CHICA}>
          {nota}
        </span>
      ))}
    </>
  );
}

/** La línea de la fila angosta (N5): porcentaje, fuente y las marcas «Estimado», «orientativo», «hace N días». */
function resumenAngosto(fila: CostoPorBroker, origen: ProcedenciaCosto): string {
  const marcas = [textoPorcentajeCosto(fila), origen.lineaCorta];
  if (origen.estimado) marcas.push(TEXTOS.decidir.procedencia.estimado);
  if (origen.derechosSupuestosCorto) marcas.push(origen.derechosSupuestosCorto);
  return marcas.join(" · ");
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
  comisiones,
  hoy,
}: PropiedadesCompararBrokers) {
  const idTitulo = useId();
  if (filas.length < 2) return null;

  // Los brokers que no se pueden comparar y comparten el mismo motivo van en UNA línea, no en una fila cada uno
  // (G27-3): seis veces la misma frase y seis veces «Sin dato» no dicen nada más que una.
  const porMotivo = new Map<string, CostoPorBroker[]>();
  for (const f of filas) {
    if (f.totalArs !== null) continue;
    const motivo = motivoDe(f);
    porMotivo.set(motivo, [...(porMotivo.get(motivo) ?? []), f]);
  }
  const grupos = [...porMotivo.entries()].filter(([, fs]) => fs.length >= 2);
  const agrupados = new Set(grupos.flatMap(([, fs]) => fs.map((f) => f.broker)));
  const filasTabla = filas.filter((f) => !agrupados.has(f.broker));
  const nombreCorto = (id: string, nombreMotor: string) =>
    nombreCortoBroker(id, nombres[id] ?? nombreMotor);

  return (
    <Tarjeta
      superficie="tabla"
      datos={{ "data-testid": "comparar-brokers" }}
      className="@container"
      classNameContenido="flex flex-col gap-3"
    >
      {filasTabla.length > 0 ? (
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
            {filasTabla.map((fila) => {
              const nombre = nombres[fila.broker] ?? fila.nombre;
              const corto = nombreCortoBroker(fila.broker, nombre);
              const sinDato = fila.totalArs === null;
              const origen = procedenciaDelCosto(fila, corto, comisiones, hoy);
              const masBarato = modo === "conviene" && empatados.includes(fila.broker);
              return (
                <tr
                  key={fila.broker}
                  data-broker={fila.broker}
                  className="min-h-[52px] border-b border-borde align-top last:border-b-0"
                >
                  <th scope="row" className="py-2 pr-3 text-left align-top font-normal">
                    <span
                      data-nombre-broker
                      className="block text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto"
                    >
                      {nombre}
                    </span>
                    {principal === fila.broker || sinDato || masBarato ? (
                      // Los chips siempre van debajo del nombre: así la altura de la fila no depende de cuánto entre al lado.
                      <span data-chips-broker className="mt-1 flex flex-wrap items-center gap-2">
                        {principal === fila.broker ? (
                          <Chip tono="info" conIcono className="whitespace-nowrap">
                            {B.principal}
                          </Chip>
                        ) : null}
                        {sinDato ? (
                          <Chip tono="neutral" conIcono className="whitespace-nowrap">
                            {TB.sinTarifa}
                          </Chip>
                        ) : null}
                        {masBarato ? (
                          <Chip tono="positivo" className="whitespace-nowrap">
                            {TB.masBarato}
                          </Chip>
                        ) : null}
                      </span>
                    ) : null}
                    <span
                      className={cn(
                        "mt-1 block text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2",
                        SOLO_ANGOSTA,
                      )}
                    >
                      {sinDato ? motivoDe(fila) : resumenAngosto(fila, origen)}
                    </span>
                  </th>
                  <td className="px-3 py-2 text-right align-top text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-medium tabular-nums text-texto">
                    {sinDato ? <SinDato /> : textoTotalCosto(fila)}
                  </td>
                  <td
                    className={cn(
                      "px-3 py-2 text-right align-top text-[length:var(--texto-cuerpo-sm)] leading-[20px] tabular-nums text-texto",
                      OCULTA_ANGOSTA,
                    )}
                  >
                    {sinDato ? <SinDato /> : textoPorcentajeCosto(fila)}
                  </td>
                  <td
                    className={cn(
                      "py-2 pl-3 align-top text-[length:var(--texto-cuerpo-sm)] leading-[20px]",
                      OCULTA_ANGOSTA,
                    )}
                  >
                    <CeldaTarifa fila={fila} nombre={corto} origen={origen} />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      ) : (
        <div>
          <h3
            id={idTitulo}
            className="m-0 text-[length:var(--texto-cuerpo)] leading-[20px] font-semibold text-texto"
          >
            {TB.titulo}
          </h3>
          <p className="m-0 mt-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
            {TB.subtitulo} {TEXTOS.decidir.metricas.costo.noIncluyeCaucion}
          </p>
        </div>
      )}
      {grupos.map(([motivo, fs]) => (
        <p
          key={motivo}
          data-testid="comparar-brokers-sin-costo"
          className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2"
        >
          {TEXTOS.decidir.zonas.brokersComparar.sinCosto(
            fs
              .map((f) => {
                const corto = nombreCorto(f.broker, f.nombre);
                return f.broker === principal ? `${corto} (${B.principal})` : corto;
              })
              .join(", "),
            motivo,
          )}
        </p>
      ))}
    </Tarjeta>
  );
}
