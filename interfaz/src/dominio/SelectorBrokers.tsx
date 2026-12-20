import type { components } from "../api/esquema";
import { nombreCortoBroker } from "../formato";
import { etiquetaPlan } from "../textos/etiquetas";
import { TEXTOS } from "../textos";
import { Boton, Chip, Selector } from "../ui";

export type BrokerResumen = components["schemas"]["BrokerResumenAPI"];

const T = TEXTOS.decidir.brokers.configuracion;

/**
 * Las letras del círculo de un broker (hasta 3). Primero el nombre corto si tiene 3 letras o menos («IOL», «PPI»,
 * «IEB»); si no, una sigla entre paréntesis; si no, las iniciales de las dos primeras palabras, solo letras (nunca
 * un «(» ni un número, como pasaba con «I(» en IEB).
 */
export function letrasMonograma(nombre: string, nombreCorto?: string): string {
  const soloLetras = (texto: string) => (texto.match(/\p{L}/gu) ?? []).join("");
  const corto = nombreCorto ? soloLetras(nombreCorto) : "";
  if (corto.length > 0 && corto.length <= 3) return corto.toUpperCase();
  const sigla = /\(([^)]*)\)/.exec(nombre)?.[1]?.trim() ?? "";
  if (/^\p{Lu}{2,4}$/u.test(sigla)) return sigla.slice(0, 3);
  const palabras = nombre
    .replace(/\([^)]*\)/g, " ")
    .split(/\s+/)
    .map(soloLetras)
    .filter((p) => p.length > 0);
  if (palabras.length >= 2)
    return palabras
      .slice(0, 2)
      .map((p) => p.charAt(0).toUpperCase())
      .join("");
  const unica = palabras[0] ?? soloLetras(nombre);
  return unica.slice(0, 2).toUpperCase();
}

/** El círculo con las letras de un broker. Sin borde: es un adorno, no una caja. */
export function Monograma({ nombre, id }: { nombre: string; id?: string }) {
  const letras = letrasMonograma(nombre, id ? nombreCortoBroker(id, nombre) : undefined);
  return (
    <span
      aria-hidden="true"
      className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-elevado text-[12px] leading-[16px] font-semibold text-texto-2"
    >
      {letras}
    </span>
  );
}

export interface SeleccionBrokers {
  elegidos: string[];
  principal: string | null;
  planes: Record<string, string>;
}

/**
 * Los brokers con su plan de comisiones y cuál es el principal.
 *
 * - Sin `soloElegidos` (la bienvenida): es el único control de selección, cada fila lleva su casilla.
 * - Con `soloElegidos` (Configuración): la selección se hace en el «MultiSelector» de arriba; acá solo hay filas
 *   para los elegidos, sin casilla, para definir el plan y marcar el principal.
 */
export function SelectorBrokers({
  catalogo,
  elegidos,
  principal,
  planes,
  alCambiar,
  soloElegidos = false,
}: {
  catalogo: BrokerResumen[];
  elegidos: string[];
  principal: string | null;
  planes: Record<string, string>;
  alCambiar: (siguiente: SeleccionBrokers) => void;
  soloElegidos?: boolean;
}) {
  const alternar = (id: string) => {
    const yaEsta = elegidos.includes(id);
    const nuevos = yaEsta ? elegidos.filter((x) => x !== id) : [...elegidos, id];
    const nuevoPrincipal =
      yaEsta && principal === id ? (nuevos[0] ?? null) : (principal ?? nuevos[0] ?? null);
    alCambiar({ elegidos: nuevos, principal: nuevoPrincipal, planes });
  };
  const filas = soloElegidos ? catalogo.filter((b) => elegidos.includes(b.id)) : catalogo;

  return (
    <div className="flex flex-col gap-4">
      {soloElegidos ? (
        <p className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          {T.ayudaTusBrokers}
        </p>
      ) : null}
      <ul className="m-0 flex list-none flex-col divide-y divide-borde p-0">
        {filas.map((b) => {
          const activo = elegidos.includes(b.id);
          const esPrincipal = principal === b.id;
          const planActual = planes[b.id] ?? b.planes[0] ?? "estandar";
          const cabecera = (
            <>
              <Monograma nombre={b.nombre} id={b.id} />
              <span className="text-sm font-semibold text-texto">{b.nombre}</span>
            </>
          );

          return (
            <li
              key={b.id}
              className={
                soloElegidos
                  ? "grid grid-cols-1 items-center gap-x-4 gap-y-2 py-3 first:pt-0 last:pb-0 md:grid-cols-[minmax(0,1fr)_14rem_11rem]"
                  : "flex flex-col gap-2 py-3 first:pt-0 last:pb-0"
              }
            >
              <div className="flex items-center justify-between gap-2">
                {soloElegidos ? (
                  <span className="flex items-center gap-3">{cabecera}</span>
                ) : (
                  <label className="flex cursor-pointer items-center gap-3">
                    <input
                      type="checkbox"
                      checked={activo}
                      onChange={() => alternar(b.id)}
                      className="h-4 w-4 cursor-pointer"
                    />
                    {cabecera}
                  </label>
                )}
                {esPrincipal ? <Chip tono="info">Principal</Chip> : null}
              </div>

              {activo ? (
                <div
                  className={
                    soloElegidos
                      ? "contents"
                      : "flex flex-wrap items-end justify-between gap-2 pt-1"
                  }
                >
                  <Selector
                    etiqueta="Plan de comisiones"
                    ocultarEtiqueta={soloElegidos}
                    valor={planActual}
                    opciones={b.planes.map((p) => ({ valor: p, etiqueta: etiquetaPlan(p) }))}
                    alCambiar={(p) =>
                      alCambiar({
                        elegidos,
                        principal,
                        planes: { ...planes, [b.id]: p },
                      })
                    }
                  />
                  {!esPrincipal ? (
                    <Boton
                      variante="secundario"
                      tamano="sm"
                      className="md:justify-self-end"
                      onClick={() => alCambiar({ elegidos, principal: b.id, planes })}
                    >
                      Marcar como principal
                    </Boton>
                  ) : null}
                </div>
              ) : null}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
