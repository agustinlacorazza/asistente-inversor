import { Fragment, isValidElement, useMemo, useState, type ReactNode } from "react";
import { TEXTOS } from "../textos";
import { Boton } from "./Boton";
import { cn } from "./cn";
import { EstadoVacio } from "./EstadoVacio";
import { Icono } from "./Icono";

export interface ColumnaTabla<T> {
  clave: string;
  titulo: string;
  alineacion?: "izquierda" | "derecha";
  mono?: boolean;
  ordenarPor?: (fila: T) => string | number | null;
  pesoBarra?: (fila: T) => number | null;
  renderizar: (fila: T) => ReactNode;
  textoCsv?: (fila: T) => string;
}

export interface PropiedadesTabla<T> {
  filas: T[];
  columnas: ColumnaTabla<T>[];
  claveFila: (fila: T) => string;
  titulo?: ReactNode;
  subtitulo?: ReactNode;
  ordenInicial?: { clave: string; direccion: "asc" | "desc" };
  nombreArchivoCsv?: string;
  etiquetaTabla?: string;
  accionesCabecera?: ReactNode;
  /** Fuerza la fila densa (32 px) en tablas que siempre lo son. Sin la prop manda la preferencia «Densidad». */
  compacta?: boolean;
  /** Dentro de una `Tarjeta`: sin borde, sin fondo ni radio, y sin el margen lateral propio. */
  incrustada?: boolean;
  /** Nivel del título: `2` (por defecto) o `3` bajo una sección con su propio `h2`. */
  nivelTitulo?: 2 | 3;
  /** Un renglón entre la cabecera y la tabla, en la misma superficie (p. ej. la frase de qué broker conviene). */
  renglonPrevio?: ReactNode;
  filtrable?: boolean;
  textoFiltroPlaceholder?: string;
  textoBusqueda?: (fila: T) => string;
  controlesFiltro?: ReactNode;
  esFilaTotal?: (fila: T) => boolean;
  alElegirFila?: (fila: T) => void;
  accionesFila?: (fila: T) => ReactNode;
  className?: string;
}

/** `true` si el nodo dibuja algo: un fragmento vacío, `null`, `false` o una lista de ellos no cuentan. */
function tieneContenido(nodo: ReactNode): boolean {
  if (nodo === null || nodo === undefined || typeof nodo === "boolean" || nodo === "") return false;
  if (Array.isArray(nodo)) return nodo.some(tieneContenido);
  if (isValidElement(nodo) && nodo.type === Fragment) {
    return tieneContenido((nodo.props as { children?: ReactNode }).children);
  }
  return true;
}

function escaparCsv(celda: string): string {
  const segura = /^[=+\-@\t\r]/.test(celda) ? `'${celda}` : celda;
  return `"${segura.replace(/"/g, '""')}"`;
}

export function TablaFinanciera<T>({
  filas,
  columnas,
  claveFila,
  titulo,
  subtitulo,
  ordenInicial,
  nombreArchivoCsv,
  etiquetaTabla,
  accionesCabecera,
  compacta = false,
  incrustada = false,
  nivelTitulo = 2,
  renglonPrevio,
  filtrable = false,
  textoFiltroPlaceholder = "Buscar…",
  textoBusqueda,
  controlesFiltro,
  esFilaTotal,
  alElegirFila,
  accionesFila,
  className,
}: PropiedadesTabla<T>) {
  const [orden, setOrden] = useState(ordenInicial ?? null);
  const [filtro, setFiltro] = useState("");
  const [tocoFiltro, setTocoFiltro] = useState(false);

  const filtradas = useMemo(() => {
    const q = filtro.trim().toLowerCase();
    if (!q) return filas;
    return filas.filter((f) => {
      if (textoBusqueda) return textoBusqueda(f).toLowerCase().includes(q);
      return columnas.some((c) => (c.textoCsv ? c.textoCsv(f).toLowerCase().includes(q) : false));
    });
  }, [columnas, filas, filtro, textoBusqueda]);

  const filasOrdenadas = useMemo(() => {
    if (!orden) return filtradas;
    const col = columnas.find((c) => c.clave === orden.clave);
    if (!col?.ordenarPor) return filtradas;
    const obtener = col.ordenarPor;
    const factor = orden.direccion === "asc" ? 1 : -1;
    const normales = esFilaTotal ? filtradas.filter((f) => !esFilaTotal(f)) : filtradas;
    const totales = esFilaTotal ? filtradas.filter((f) => esFilaTotal(f)) : [];
    const ordenadas = [...normales].sort((a, b) => {
      const va = obtener(a);
      const vb = obtener(b);
      if (va === vb) return 0;
      if (va === null) return 1;
      if (vb === null) return -1;
      return va < vb ? -1 * factor : 1 * factor;
    });
    return [...ordenadas, ...totales];
  }, [filtradas, columnas, orden, esFilaTotal]);

  const visibles = filasOrdenadas.length > 200 ? filasOrdenadas.slice(0, 200) : filasOrdenadas;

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

  const tieneCabecera = Boolean(titulo || subtitulo || accionesCabecera || nombreArchivoCsv);
  const tieneBarraFiltro = filtrable || tieneContenido(controlesFiltro);
  const margenIzq = incrustada ? "pl-0" : "pl-[var(--esp-tarjeta)]";
  const margenDer = incrustada ? "pr-0" : "pr-[var(--esp-tarjeta)]";
  const margenBarra = incrustada ? "px-0" : "px-[var(--esp-tarjeta)]";

  const Titulo = nivelTitulo === 3 ? "h3" : "h2";
  return (
    <section
      data-superficie={incrustada ? undefined : "tabla"}
      className={cn(
        "overflow-hidden",
        incrustada ? "" : "rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie",
        className,
      )}
    >
      {tieneCabecera ? (
        <header
          className={cn(
            "flex flex-wrap items-start justify-between gap-2 border-b border-borde py-4",
            margenBarra,
          )}
        >
          <div className="min-w-0">
            {titulo ? (
              <Titulo className="m-0 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto">
                {titulo}
              </Titulo>
            ) : null}
            {subtitulo ? (
              <p className="m-0 mt-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                {subtitulo}
              </p>
            ) : null}
          </div>
          {accionesCabecera || nombreArchivoCsv ? (
            <div className="flex flex-wrap items-center gap-2">
              {accionesCabecera}
              {nombreArchivoCsv ? (
                <Boton variante="fantasma" tamano="sm" icono="Download" onClick={exportarCsv}>
                  Exportar CSV
                </Boton>
              ) : null}
            </div>
          ) : null}
        </header>
      ) : null}

      {renglonPrevio ? (
        <div className={cn("border-b border-borde py-3", margenBarra)}>{renglonPrevio}</div>
      ) : null}

      {tieneBarraFiltro ? (
        <div
          className={cn(
            "flex min-h-10 flex-wrap items-center justify-between gap-2 border-b border-borde py-2",
            margenBarra,
          )}
        >
          <div className="flex flex-wrap items-center gap-2">
            {filtrable ? (
              <div className="relative flex w-60 items-center">
                <Icono
                  nombre="Search"
                  size={14}
                  className="pointer-events-none absolute left-2.5 text-texto-3"
                />
                <input
                  type="search"
                  aria-label={textoFiltroPlaceholder}
                  placeholder={textoFiltroPlaceholder}
                  value={filtro}
                  onChange={(e) => {
                    setFiltro(e.target.value);
                    setTocoFiltro(true);
                  }}
                  className="h-7 w-full rounded-[var(--radio-md)] border border-borde-campo bg-hundido pl-8 pr-3 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto placeholder:text-texto-3"
                />
              </div>
            ) : null}
            {controlesFiltro}
          </div>
          <span className="tabular-nums text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
            {`${filasOrdenadas.length} de ${filas.length}`}
          </span>
        </div>
      ) : null}

      {tocoFiltro && filtro.trim() !== "" && filasOrdenadas.length === 0 ? (
        <div className="p-4">
          <EstadoVacio
            icono="Search"
            titulo={TEXTOS.vacios.tablaTitulo(filtro.trim())}
            descripcion="Probá cambiando o limpiando el filtro actual."
            accion={
              <Boton variante="fantasma" tamano="sm" onClick={() => setFiltro("")}>
                {TEXTOS.vacios.tablaAccion}
              </Boton>
            }
          />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table aria-label={etiquetaTabla} className="w-full border-collapse">
            <thead>
              <tr className="h-8 border-b border-borde bg-superficie text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2">
                {columnas.map((col, idxCol) => {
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
                        "bg-superficie font-medium whitespace-nowrap",
                        compacta ? "py-[4px]" : "py-[var(--esp-celda-y)]",
                        idxCol === 0
                          ? cn("pr-[var(--esp-celda-x)]", margenIzq)
                          : idxCol === columnas.length - 1 && !accionesFila
                            ? cn("pl-[var(--esp-celda-x)]", margenDer)
                            : "px-[var(--esp-celda-x)]",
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
                            "group inline-flex w-full cursor-pointer items-center gap-1 border-0 bg-transparent p-0 font-medium text-inherit hover:text-texto",
                            derecha ? "justify-end" : "justify-start",
                          )}
                        >
                          <span>{col.titulo}</span>
                          {activo ? (
                            <Icono
                              nombre={orden.direccion === "asc" ? "ArrowUp" : "ArrowDown"}
                              size={12}
                              className="shrink-0 text-texto"
                            />
                          ) : (
                            <Icono
                              nombre="ArrowUpDown"
                              size={12}
                              className="invisible shrink-0 text-texto-3 group-hover:visible group-focus-visible:visible"
                            />
                          )}
                        </button>
                      ) : (
                        col.titulo
                      )}
                    </th>
                  );
                })}
                {accionesFila ? (
                  <th scope="col" className="w-10 bg-superficie pr-4">
                    <span className="sr-only">Acciones</span>
                  </th>
                ) : null}
              </tr>
            </thead>
            <tbody>
              {visibles.map((fila) => {
                const esTotal = esFilaTotal ? esFilaTotal(fila) : false;
                return (
                  <tr
                    key={claveFila(fila)}
                    tabIndex={alElegirFila ? 0 : undefined}
                    onClick={alElegirFila ? () => alElegirFila(fila) : undefined}
                    onKeyDown={
                      alElegirFila
                        ? (e) => {
                            if (e.key === "Enter" || e.key === " ") {
                              e.preventDefault();
                              alElegirFila(fila);
                            }
                          }
                        : undefined
                    }
                    className={cn(
                      "group border-b border-borde bg-superficie last:border-b-0 transition-colors duration-[var(--dur-rapida)] hover:bg-hover focus-visible:bg-hover focus-visible:outline-none focus-visible:shadow-[inset_0_0_0_2px_var(--acento)]",
                      compacta ? "h-[32px]" : "h-[var(--alto-fila)]",
                      esTotal ? "border-t border-borde-fuerte font-medium" : "",
                      alElegirFila ? "cursor-pointer" : "",
                    )}
                  >
                    {columnas.map((col, idxCol) => {
                      const barraValor = col.pesoBarra ? col.pesoBarra(fila) : null;
                      const pctBarra =
                        barraValor !== null && Number.isFinite(barraValor)
                          ? Math.max(0, Math.min(100, barraValor * 100))
                          : null;
                      return (
                        <td
                          key={col.clave}
                          data-numerico={col.alineacion === "derecha" || col.mono ? "" : undefined}
                          className={cn(
                            "text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto",
                            compacta ? "py-[4px]" : "py-[var(--esp-celda-y)]",
                            idxCol === 0
                              ? cn("pr-[var(--esp-celda-x)]", margenIzq)
                              : idxCol === columnas.length - 1 && !accionesFila
                                ? cn("pl-[var(--esp-celda-x)]", margenDer)
                                : "px-[var(--esp-celda-x)]",
                            col.alineacion === "derecha" ? "text-right tabular-nums" : "text-left",
                            col.mono ? "fuente-mono font-medium" : "",
                            // Un número partido es un número equivocado: la cifra nunca se parte, el ancho que falte lo cede la columna de texto.
                            col.alineacion === "derecha" || col.mono ? "whitespace-nowrap" : "",
                          )}
                        >
                          {pctBarra !== null ? (
                            <span className="inline-flex items-center justify-end gap-2">
                              <span
                                aria-hidden="true"
                                className="inline-block h-1 w-10 overflow-hidden rounded-[var(--radio-sm)] bg-borde-fuerte"
                              >
                                <span
                                  className="block h-full bg-texto-3"
                                  style={{ width: `${pctBarra}%` }}
                                />
                              </span>
                              <span>{col.renderizar(fila)}</span>
                            </span>
                          ) : (
                            col.renderizar(fila)
                          )}
                        </td>
                      );
                    })}
                    {accionesFila ? (
                      <td className="w-10 py-1 pr-4 text-right">
                        <div className="opacity-0 transition-opacity duration-[var(--dur-rapida)] group-hover:opacity-100 group-focus-within:opacity-100">
                          {accionesFila(fila)}
                        </div>
                      </td>
                    ) : null}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export const Tabla = TablaFinanciera;
