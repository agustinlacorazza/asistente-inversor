import { useState, type ReactNode } from "react";
import { Boton, EstadoVacio, Tabla, type ColumnaTabla } from "../ui";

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
  claveFila: (fila: T, indice: number) => string;
  nombreArchivoCsv?: string;
  vacio?: boolean;
  mensajeVacio?: string;
  children: ReactNode;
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
  mensajeVacio = "Todavía no hay suficientes puntos para dibujar este gráfico.",
  children,
}: PropiedadesMarcoGrafico<T>) {
  const [comoTabla, setComoTabla] = useState(false);

  return (
    <section className="rounded-[var(--radio-lg)] border border-borde bg-superficie p-[var(--esp-tarjeta)] shadow-[var(--sombra-1)]">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="m-0 text-sm font-semibold text-texto">{titulo}</h3>
          {subtitulo ? <p className="m-0 mt-0.5 text-xs text-texto-2">{subtitulo}</p> : null}
        </div>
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

      {leyenda && leyenda.length > 1 && !comoTabla && !vacio ? (
        <ul className="m-0 mb-2 flex list-none flex-wrap gap-3 p-0 text-xs text-texto-2">
          {leyenda.map((l) => (
            <li key={l.etiqueta} className="inline-flex items-center gap-1.5">
              <span
                aria-hidden="true"
                className="inline-block h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: l.color }}
              />
              <span>{l.etiqueta}</span>
            </li>
          ))}
        </ul>
      ) : null}

      {vacio ? (
        <EstadoVacio titulo={titulo} descripcion={mensajeVacio} />
      ) : comoTabla ? (
        <Tabla
          filas={filasTabla}
          columnas={columnasTabla}
          claveFila={(f) => claveFila(f, filasTabla.indexOf(f))}
          nombreArchivoCsv={nombreArchivoCsv}
          etiquetaTabla={titulo}
        />
      ) : (
        children
      )}
    </section>
  );
}
