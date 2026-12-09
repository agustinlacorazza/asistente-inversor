import type { components } from "../api/esquema";
import { Chip, Selector } from "../ui";

export type BrokerResumen = components["schemas"]["BrokerResumenAPI"];

export function Monograma({ nombre }: { nombre: string }) {
  const letras = nombre
    .split(/\s+/)
    .map((p) => p[0] ?? "")
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <span
      aria-hidden="true"
      className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-borde bg-elevado text-xs font-semibold text-texto-2"
    >
      {letras}
    </span>
  );
}

export function SelectorBrokers({
  catalogo,
  elegidos,
  principal,
  planes,
  alCambiar,
}: {
  catalogo: BrokerResumen[];
  elegidos: string[];
  principal: string | null;
  planes: Record<string, string>;
  alCambiar: (siguiente: {
    elegidos: string[];
    principal: string | null;
    planes: Record<string, string>;
  }) => void;
}) {
  const alternar = (id: string) => {
    const yaEsta = elegidos.includes(id);
    const nuevos = yaEsta ? elegidos.filter((x) => x !== id) : [...elegidos, id];
    const nuevoPrincipal =
      yaEsta && principal === id ? (nuevos[0] ?? null) : (principal ?? nuevos[0] ?? null);
    alCambiar({ elegidos: nuevos, principal: nuevoPrincipal, planes });
  };

  return (
    <div className="grid gap-3 md:grid-cols-2">
      {catalogo.map((b) => {
        const activo = elegidos.includes(b.id);
        const esPrincipal = principal === b.id;
        const planActual = planes[b.id] ?? b.planes[0] ?? "estandar";

        return (
          <div
            key={b.id}
            className="flex flex-col gap-2 rounded-[var(--radio-md)] border border-borde bg-superficie p-3"
          >
            <div className="flex items-center justify-between gap-2">
              <label className="flex items-center gap-2.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={activo}
                  onChange={() => alternar(b.id)}
                  className="h-4 w-4 cursor-pointer accent-[var(--primario-fondo)]"
                />
                <Monograma nombre={b.nombre} />
                <span className="text-sm font-semibold text-texto">{b.nombre}</span>
              </label>
              {esPrincipal ? <Chip tono="info">Principal</Chip> : null}
            </div>

            {activo ? (
              <div className="flex flex-wrap items-end justify-between gap-2 pt-1">
                <Selector
                  etiqueta="Plan de comisiones"
                  valor={planActual}
                  opciones={b.planes.map((p) => ({ valor: p, etiqueta: p }))}
                  alCambiar={(p) =>
                    alCambiar({
                      elegidos,
                      principal,
                      planes: { ...planes, [b.id]: p },
                    })
                  }
                />
                {!esPrincipal ? (
                  <button
                    type="button"
                    onClick={() => alCambiar({ elegidos, principal: b.id, planes })}
                    className="min-h-8 rounded-[var(--radio-md)] border border-borde bg-hundido px-2.5 text-xs font-medium text-texto hover:bg-elevado cursor-pointer"
                  >
                    Marcar como principal
                  </button>
                ) : null}
              </div>
            ) : null}
          </div>
        );
      })}
    </div>
  );
}
