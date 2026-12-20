import { useState } from "react";
import { porcentaje } from "../formato";
import { PALETA_SERIES } from "../graficos";
import { TEXTOS } from "../textos";
import { etiquetaClase } from "../textos/etiquetas";
import { Boton, TablaFinanciera, Tarjeta, type ColumnaTabla } from "../ui";

export interface LimiteClaseBarra {
  clase: string;
  actualPct: number;
  estrategicoPct: number;
  maxPct: number;
  minPct?: number;
}

export function BarraLimites({ clases }: { clases: LimiteClaseBarra[] }) {
  const [modoTabla, setModoTabla] = useState(false);

  const activas = clases.filter((c) => c.actualPct > 0.001 || c.estrategicoPct > 0.001);
  const total = clases.reduce((acc, c) => acc + c.actualPct, 0) || 1;

  const columnas: ColumnaTabla<LimiteClaseBarra>[] = [
    {
      clave: "clase",
      titulo: "Clase",
      ordenarPor: (r) => etiquetaClase(r.clase),
      renderizar: (r) => <span className="font-medium text-texto">{etiquetaClase(r.clase)}</span>,
    },
    {
      clave: "estrategico",
      titulo: "Objetivo perfil",
      alineacion: "derecha",
      ordenarPor: (r) => r.estrategicoPct,
      renderizar: (r) => porcentaje(r.estrategicoPct / 100, 1),
    },
    {
      clave: "actual",
      titulo: "Actual",
      alineacion: "derecha",
      ordenarPor: (r) => r.actualPct,
      renderizar: (r) => (
        <span className="font-semibold text-texto">{porcentaje(r.actualPct / 100, 1)}</span>
      ),
    },
    {
      clave: "tope",
      titulo: "Límite",
      alineacion: "derecha",
      ordenarPor: (r) => r.maxPct,
      renderizar: (r) => {
        const enLimite =
          r.actualPct >= r.maxPct - 0.1 || (r.minPct != null && r.actualPct <= r.minPct + 0.1);
        return (
          <span className="inline-flex items-center gap-2">
            <span>{porcentaje(r.maxPct / 100, 0)}</span>
            {enLimite ? (
              <span className="text-etiqueta text-cautela">{TEXTOS.decidir.enElLimite}</span>
            ) : null}
          </span>
        );
      },
    },
  ];

  return (
    <Tarjeta>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="m-0 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto">
          {TEXTOS.decidir.repartoLimitesTitulo}
        </h3>
        <Boton variante="fantasma" tamano="sm" onClick={() => setModoTabla((v) => !v)}>
          {modoTabla ? TEXTOS.decidir.verComoBarras : TEXTOS.decidir.verComoTabla}
        </Boton>
      </div>

      {modoTabla ? (
        <TablaFinanciera
          incrustada
          filas={activas}
          claveFila={(r) => r.clase}
          columnas={columnas}
          etiquetaTabla={TEXTOS.decidir.repartoLimitesTitulo}
        />
      ) : (
        <div className="flex flex-col gap-4">
          <div
            role="img"
            aria-label="Reparto objetivo por clase"
            className="flex h-2 w-full gap-1 overflow-hidden rounded-[var(--radio-sm)] bg-hundido"
          >
            {activas.map((c, idx) => {
              const anchoPct = (c.actualPct / total) * 100;
              const color = PALETA_SERIES[idx % PALETA_SERIES.length] ?? "var(--s1)";
              return (
                <div
                  key={c.clase}
                  title={`${etiquetaClase(c.clase)}: ${porcentaje(c.actualPct / 100, 1)}`}
                  style={{ width: `${anchoPct}%`, backgroundColor: color }}
                  className="h-full"
                />
              );
            })}
          </div>

          <ul className="m-0 flex list-none flex-col gap-2 p-0 text-cuerpo-sm tabular-nums">
            {activas.map((c, idx) => {
              const color = PALETA_SERIES[idx % PALETA_SERIES.length] ?? "var(--s1)";
              const maxEscala = Math.max(c.maxPct, c.actualPct, c.estrategicoPct, 10);
              const posActual = Math.min(100, Math.max(0, (c.actualPct / maxEscala) * 100));
              const posEstrat = Math.min(100, Math.max(0, (c.estrategicoPct / maxEscala) * 100));
              const enLimite =
                (c.maxPct > 0 && c.actualPct >= c.maxPct - 0.1) ||
                (c.minPct !== undefined && c.minPct > 0 && c.actualPct <= c.minPct + 0.1);

              return (
                <li
                  key={c.clase}
                  className="flex items-center justify-between gap-3 rounded-[var(--radio-sm)] px-2 py-1 hover:bg-hover"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <span
                      aria-hidden="true"
                      className="inline-block h-2 w-2 shrink-0 rounded-[var(--radio-pill)]"
                      style={{ backgroundColor: color }}
                    />
                    <span className="truncate text-texto">{etiquetaClase(c.clase)}</span>
                  </div>

                  <div className="flex shrink-0 items-center gap-3">
                    {enLimite ? (
                      <span className="text-etiqueta font-medium text-cautela">
                        {TEXTOS.decidir.enElLimite}
                      </span>
                    ) : null}
                    <div
                      aria-hidden="true"
                      className="relative hidden h-1 w-[120px] rounded-[var(--radio-pill)] bg-hundido sm:block"
                    >
                      <span
                        className="absolute top-[-3px] h-2.5 w-0.5 bg-texto-3"
                        style={{ left: `${posEstrat}%` }}
                      />
                      <span
                        className="absolute top-[-1px] h-1.5 w-1.5 -translate-x-1/2 rounded-[var(--radio-pill)]"
                        style={{
                          left: `${posActual}%`,
                          backgroundColor: enLimite ? "var(--cautela)" : "var(--texto)",
                        }}
                      />
                    </div>
                    <span className="w-12 text-right font-semibold text-texto">
                      {porcentaje(c.actualPct / 100, 1)}
                    </span>
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </Tarjeta>
  );
}
