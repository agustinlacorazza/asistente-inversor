import { useId, useState, type ReactNode } from "react";
import { TEXTOS } from "../textos";
import { Boton, EstadoVacio, TablaFinanciera, type ColumnaTabla } from "../ui";

export const PALETA_SERIES = [
  "var(--s1)",
  "var(--s2)",
  "var(--s3)",
  "var(--s4)",
  "var(--s5)",
  "var(--s6)",
  "var(--s7)",
  "var(--s8)",
] as const;

export interface ItemLeyenda {
  etiqueta: string;
  color: string;
}

export interface PropiedadesMarcoGrafico<T> {
  titulo: string;
  subtitulo?: string;
  leyenda?: ItemLeyenda[];
  filasTabla: T[];
  columnasTabla: ColumnaTabla<T>[];
  /** La clave sale del contenido de la fila, nunca de su posición (DS13). */
  claveFila: (fila: T) => string;
  nombreArchivoCsv?: string;
  vacio?: boolean;
  mensajeVacio?: string;
  controlesCabecera?: ReactNode;
  children: ReactNode | ((descripcionId: string) => ReactNode);
}

export function MarcoGrafico<T>({
  titulo,
  subtitulo,
  leyenda,
  filasTabla,
  columnasTabla,
  claveFila,
  nombreArchivoCsv,
  vacio = false,
  mensajeVacio = TEXTOS.graficos.vacio,
  controlesCabecera,
  children,
}: PropiedadesMarcoGrafico<T>) {
  const [comoTabla, setComoTabla] = useState(false);
  const descId = useId();

  return (
    <section
      data-superficie="grafico"
      className="rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie p-[var(--esp-tarjeta)]"
    >
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="m-0 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto">
            {titulo}
          </h3>
          {subtitulo ? (
            <p
              id={descId}
              className="m-0 mt-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
            >
              {subtitulo}
            </p>
          ) : (
            <span id={descId} className="sr-only">
              {`Gráfico de ${titulo}`}
            </span>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {controlesCabecera}
          {!vacio ? (
            <Boton
              variante="fantasma"
              tamano="sm"
              icono="Table2"
              aria-pressed={comoTabla}
              onClick={() => setComoTabla((v) => !v)}
            >
              {comoTabla ? "Ver gráfico" : "Ver como tabla"}
            </Boton>
          ) : null}
        </div>
      </div>

      {leyenda && leyenda.length > 1 && !comoTabla && !vacio ? (
        <ul className="m-0 mb-3 flex list-none flex-wrap gap-3 p-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          {leyenda.map((l) => (
            <li key={l.etiqueta} className="inline-flex items-center gap-2">
              <span
                aria-hidden="true"
                className="inline-block h-2 w-2 rounded-[var(--radio-pill)]"
                style={{ backgroundColor: l.color }}
              />
              <span>{l.etiqueta}</span>
            </li>
          ))}
        </ul>
      ) : null}

      {vacio ? (
        <EstadoVacio incrustada titulo={TEXTOS.graficos.vacioTitulo} descripcion={mensajeVacio} />
      ) : comoTabla ? (
        <TablaFinanciera
          incrustada
          filas={filasTabla}
          columnas={columnasTabla}
          claveFila={claveFila}
          nombreArchivoCsv={nombreArchivoCsv}
          etiquetaTabla={titulo}
        />
      ) : typeof children === "function" ? (
        children(descId)
      ) : (
        children
      )}
    </section>
  );
}
