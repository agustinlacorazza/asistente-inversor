import { useMemo, useState, type ReactNode } from "react";
import { Boton } from "./Boton";
import { cn } from "./cn";

export interface ColumnaTabla<T> {
  clave: string;
  titulo: string;
  alineacion?: "izquierda" | "derecha";
  ordenarPor?: (fila: T) => string | number | null;
  renderizar: (fila: T) => ReactNode;
  textoCsv?: (fila: T) => string;
}

export interface PropiedadesTabla<T> {
  filas: T[];
  columnas: ColumnaTabla<T>[];
  claveFila: (fila: T) => string;
  ordenInicial?: { clave: string; direccion: "asc" | "desc" };
  nombreArchivoCsv?: string;
  etiquetaTabla?: string;
  accionesCabecera?: ReactNode;
}

function escaparCsv(celda: string): string {
  const segura = /^[=+\-@\t\r]/.test(celda) ? `'${celda}` : celda;
  return `"${segura.replace(/"/g, '""')}"`;
}

export function Tabla<T>({
  filas,
  columnas,
  claveFila,
  ordenInicial,
  nombreArchivoCsv,
  etiquetaTabla,
  accionesCabecera,
}: PropiedadesTabla<T>) {
  const [orden, setOrden] = useState(ordenInicial ?? null);

  const filasOrdenadas = useMemo(() => {
    if (!orden) return filas;
    const col = columnas.find((c) => c.clave === orden.clave);
    if (!col?.ordenarPor) return filas;
    const obtener = col.ordenarPor;
    const factor = orden.direccion === "asc" ? 1 : -1;
    return [...filas].sort((a, b) => {
      const va = obtener(a);
      const vb = obtener(b);
      if (va === vb) return 0;
      if (va === null) return 1;
      if (vb === null) return -1;
      return va < vb ? -1 * factor : 1 * factor;
    });
  }, [filas, columnas, orden]);

  const exportarCsv = () => {
    const cabecera = columnas.map((c) => escaparCsv(c.titulo)).join(",");
    const cuerpo = filasOrdenadas.map((f) =>
      columnas.map((c) => escaparCsv(c.textoCsv ? c.textoCsv(f) : "")).join(","),
    );
    const bom = "\ufeff";
    const blob = new Blob([bom + [cabecera, ...cuerpo].join("\r\n")], {
      type: "text/csv;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = nombreArchivoCsv ?? "tabla.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex flex-col gap-2">
      {nombreArchivoCsv || accionesCabecera ? (
        <div className="flex flex-wrap items-center justify-end gap-1.5">
          {accionesCabecera}
          {nombreArchivoCsv ? (
            <Boton variante="fantasma" tamano="sm" icono="Download" onClick={exportarCsv}>
              Exportar CSV
            </Boton>
          ) : null}
        </div>
      ) : null}
      <div className="overflow-x-auto rounded-[var(--radio-md)] border border-borde bg-hundido/60">
        <table aria-label={etiquetaTabla} className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-borde bg-hundido text-[11px] uppercase tracking-wider text-texto-3">
              {columnas.map((col) => {
                const activo = orden?.clave === col.clave;
                const ariaSort = !col.ordenarPor
                  ? undefined
                  : activo
                    ? orden.direccion === "asc"
                      ? "ascending"
                      : "descending"
                    : "none";
                const derecha = col.alineacion === "derecha";
                return (
                  <th
                    key={col.clave}
                    scope="col"
                    aria-sort={ariaSort}
                    className={cn(
                      "sticky top-0 bg-hundido px-[var(--esp-celda-x)] py-[var(--esp-celda-y)] font-medium",
                      derecha ? "text-right" : "text-left",
                    )}
                  >
                    {col.ordenarPor ? (
                      <button
                        type="button"
                        onClick={() =>
                          setOrden((prev) =>
                            prev?.clave === col.clave
                              ? {
                                  clave: col.clave,
                                  direccion: prev.direccion === "asc" ? "desc" : "asc",
                                }
                              : { clave: col.clave, direccion: "desc" },
                          )
                        }
                        className={cn(
                          "inline-flex items-center gap-1 border-0 bg-transparent p-0 font-medium text-inherit cursor-pointer hover:text-texto",
                          derecha ? "flex-row-reverse" : "",
                        )}
                      >
                        <span>{col.titulo}</span>
                        {activo ? (
                          <span aria-hidden="true">{orden.direccion === "asc" ? "↑" : "↓"}</span>
                        ) : null}
                      </button>
                    ) : (
                      col.titulo
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {filasOrdenadas.map((fila) => (
              <tr
                key={claveFila(fila)}
                className="border-b border-borde last:border-b-0 hover:bg-elevado/60"
              >
                {columnas.map((col) => (
                  <td
                    key={col.clave}
                    className={cn(
                      "px-[var(--esp-celda-x)] py-[var(--esp-celda-y)] text-texto",
                      col.alineacion === "derecha" ? "tabular-nums text-right" : "text-left",
                    )}
                  >
                    {col.renderizar(fila)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
