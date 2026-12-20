import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent, type Ref } from "react";
import { Checkbox } from "radix-ui";
import { Boton } from "./Boton";
import { Chip } from "./Chip";
import { cn } from "./cn";
import { Icono } from "./Icono";
import {
  alternarId,
  filtrarOpciones,
  type OpcionMultiSelector,
  resolverSeleccion,
  type SalidaMultiSelector,
  type TextosMultiSelector,
  TODOS,
  type ValorMultiSelector,
} from "./multiSelectorLogica";

/** Clave interna de la fila «Todos» (no puede chocar con el id de una opción). */
const FILA_TODOS = "\u0000todos";

export interface PropiedadesPanelMultiSelector {
  opciones: readonly OpcionMultiSelector[];
  valor: ValorMultiSelector;
  alCambiar: (valor: SalidaMultiSelector) => void;
  textos: TextosMultiSelector;
  busqueda: string;
  alCambiarBusqueda: (texto: string) => void;
  refBuscador?: Ref<HTMLInputElement>;
  /** «Listo»: solo cierra, los cambios ya se aplicaron. */
  alListo: () => void;
  /** Tab desde el último control (o Shift+Tab desde el primero): el panel se cierra. */
  alSalirConTab: () => void;
  className?: string;
}

/** El interior del popover del `MultiSelector`: buscador, fila «Todos», lista con una sola parada de Tab y pie. */
export function PanelMultiSelector({
  opciones,
  valor,
  alCambiar,
  textos: t,
  busqueda,
  alCambiarBusqueda,
  refBuscador,
  alListo,
  alSalirConTab,
  className,
}: PropiedadesPanelMultiSelector) {
  const idBuscador = useId();
  const raiz = useRef<HTMLDivElement | null>(null);
  const buscador = useRef<HTMLInputElement | null>(null);
  const filas = useRef(new Map<string, HTMLButtonElement>());
  const [activa, setActiva] = useState<string | null>(null);
  const [anuncio, setAnuncio] = useState("");

  const sel = resolverSeleccion(valor, opciones);
  const visibles = useMemo(() => filtrarOpciones(opciones, busqueda), [opciones, busqueda]);
  const buscando = busqueda.trim().length > 0;
  const total = opciones.length;
  const ordenFilas = useMemo(
    () => [...(buscando ? [] : [FILA_TODOS]), ...visibles.map((o) => o.id)],
    [buscando, visibles],
  );

  // La única parada de Tab: la fila activa si se ve; si no, «Todos» (con todo elegido) o la primera elegida.
  const porDefecto =
    (sel.todos ? undefined : ordenFilas.find((id) => sel.ids.includes(id))) ??
    ordenFilas[0] ??
    null;
  const paradaTab = activa !== null && ordenFilas.includes(activa) ? activa : porDefecto;

  useEffect(() => {
    // Cada vez que cambia la búsqueda se anuncia cuántos resultados hay (y no antes de escribir nada).
    if (!buscando) return;
    setAnuncio(t.resultados(visibles.length));
  }, [buscando, visibles.length, t]);

  const asignarBuscador = (nodo: HTMLInputElement | null) => {
    buscador.current = nodo;
    if (typeof refBuscador === "function") refBuscador(nodo);
    else if (refBuscador) refBuscador.current = nodo;
  };

  const alternar = (id: string) => {
    const r = alternarId(sel, id, opciones);
    alCambiar(r.valor);
    setAnuncio(
      r.anuncio === "ningunoVacio"
        ? t.anuncioNingunoVacio
        : t.anuncioCuenta(r.valor === TODOS ? total : r.valor.length, total),
    );
  };

  const alternarTodos = () => {
    if (sel.todos) {
      setAnuncio(t.anuncioYaTodos);
      return;
    }
    alCambiar(TODOS);
    setAnuncio(t.anuncioCuenta(total, total));
  };

  const accionFila = (id: string) => (id === FILA_TODOS ? alternarTodos() : alternar(id));

  const enfocarFila = (id: string | undefined) => {
    if (id === undefined) return;
    setActiva(id);
    filas.current.get(id)?.focus();
  };

  const alTecladoFila = (evento: KeyboardEvent<HTMLElement>, id: string) => {
    const pos = ordenFilas.indexOf(id);
    switch (evento.key) {
      case "ArrowDown":
        evento.preventDefault();
        enfocarFila(ordenFilas[pos + 1]);
        return;
      case "ArrowUp":
        evento.preventDefault();
        if (pos <= 0) buscador.current?.focus();
        else enfocarFila(ordenFilas[pos - 1]);
        return;
      case "Home":
        evento.preventDefault();
        enfocarFila(ordenFilas[0]);
        return;
      case "End":
        evento.preventDefault();
        enfocarFila(ordenFilas[ordenFilas.length - 1]);
        return;
      case "Enter":
        evento.preventDefault();
        accionFila(id);
        return;
      default:
    }
    if (
      evento.key.length === 1 &&
      evento.key !== " " &&
      !evento.ctrlKey &&
      !evento.metaKey &&
      !evento.altKey
    ) {
      // Un carácter imprimible: se sigue escribiendo en el buscador.
      evento.preventDefault();
      alCambiarBusqueda(busqueda + evento.key);
      buscador.current?.focus();
    }
  };

  const alTecladoBuscador = (evento: KeyboardEvent<HTMLInputElement>) => {
    if (evento.key === "ArrowDown") {
      evento.preventDefault();
      enfocarFila(ordenFilas[0]);
    } else if (evento.key === "Enter") {
      evento.preventDefault();
    }
  };

  // Tab: buscador → fila activa → «Listo»; salir por cualquiera de los extremos cierra el panel.
  const alTecladoPanel = (evento: KeyboardEvent<HTMLDivElement>) => {
    if (evento.key !== "Tab" || evento.defaultPrevented) return;
    const paradas = Array.from(
      raiz.current?.querySelectorAll<HTMLElement>(
        'input, button:not([disabled]), [tabindex="0"]',
      ) ?? [],
    ).filter((el) => el.tabIndex >= 0);
    const primero = paradas[0];
    const ultimo = paradas[paradas.length - 1];
    const activo = document.activeElement;
    if ((!evento.shiftKey && activo === ultimo) || (evento.shiftKey && activo === primero)) {
      alSalirConTab();
    }
  };

  const cuentaTexto = t.elegidos(sel.ids.length, total);

  const fila = (
    id: string,
    nombre: string,
    etiquetaVisible: string,
    opciones2: {
      marcada: boolean | "indeterminate";
      descripcion?: string;
      insignia?: string;
      conteo?: string;
    },
  ) => {
    const idCheck = `${idBuscador}-${id === FILA_TODOS ? "todos" : id}`;
    const idDesc = `${idCheck}-desc`;
    const parada = paradaTab === id;
    return (
      <label
        key={id}
        htmlFor={idCheck}
        className={cn(
          "flex min-h-[44px] cursor-pointer items-start gap-3 px-3 py-2 hover:bg-superficie has-[:focus-visible]:bg-superficie",
        )}
      >
        <Checkbox.Root
          id={idCheck}
          ref={(nodo) => {
            if (nodo) filas.current.set(id, nodo);
            else filas.current.delete(id);
          }}
          checked={opciones2.marcada}
          onCheckedChange={() => accionFila(id)}
          tabIndex={parada ? 0 : -1}
          onFocus={() => setActiva(id)}
          onKeyDown={(e) => alTecladoFila(e, id)}
          aria-label={nombre}
          aria-describedby={opciones2.descripcion ? idDesc : undefined}
          className="translate-y-0.5 flex h-4 w-4 shrink-0 cursor-pointer items-center justify-center rounded-[var(--radio-sm)] border border-borde-fuerte bg-hundido text-primario-texto transition-colors duration-[var(--dur-rapida)] data-[state=checked]:border-primario-fondo data-[state=checked]:bg-primario-fondo data-[state=indeterminate]:border-primario-fondo data-[state=indeterminate]:bg-primario-fondo"
        >
          <Checkbox.Indicator>
            <Icono nombre={opciones2.marcada === "indeterminate" ? "Minus" : "Check"} size={12} />
          </Checkbox.Indicator>
        </Checkbox.Root>
        <span className="flex min-w-0 flex-1 flex-col">
          <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
            <span className="text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto">
              {etiquetaVisible}
            </span>
            {opciones2.insignia ? (
              <Chip tono="info" conIcono>
                {opciones2.insignia}
              </Chip>
            ) : null}
          </span>
          {opciones2.descripcion ? (
            <span
              id={idDesc}
              className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
            >
              {opciones2.descripcion}
            </span>
          ) : null}
        </span>
        {opciones2.conteo ? (
          <span className="shrink-0 text-[length:var(--texto-etiqueta)] leading-[20px] text-texto-2">
            {opciones2.conteo}
          </span>
        ) : null}
      </label>
    );
  };

  return (
    // El teclado del panel solo agrega la salida con Tab; cada control ya es enfocable por sí mismo.
    // eslint-disable-next-line jsx-a11y/no-static-element-interactions
    <div
      ref={raiz}
      onKeyDown={alTecladoPanel}
      className={cn("flex min-h-0 flex-1 flex-col", className)}
    >
      <div className="relative border-b border-borde p-2">
        <label htmlFor={`${idBuscador}-buscar`} className="sr-only">
          {t.buscar}
        </label>
        <Icono
          nombre="Search"
          size={14}
          className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-texto-3"
        />
        <input
          id={`${idBuscador}-buscar`}
          ref={asignarBuscador}
          type="search"
          value={busqueda}
          onChange={(e) => alCambiarBusqueda(e.target.value)}
          onKeyDown={alTecladoBuscador}
          placeholder={t.buscar}
          autoComplete="off"
          className="h-8 w-full rounded-[var(--radio-md)] border border-borde-fuerte bg-hundido pl-8 pr-3 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto placeholder:text-texto-3"
        />
      </div>

      <div role="group" aria-label={t.grupoNombre} className="min-h-0 flex-1 overflow-y-auto py-1">
        {!buscando
          ? fila(FILA_TODOS, t.todos, t.todos, {
              marcada: sel.todos ? true : "indeterminate",
              conteo: t.conteoFila(sel.ids.length, total),
            })
          : null}
        {visibles.map((o) =>
          fila(
            o.id,
            o.insignia && o.insignia.length > 0 ? t.principalNombre(o.etiqueta) : o.etiqueta,
            o.etiqueta,
            {
              marcada: sel.ids.includes(o.id),
              descripcion: o.descripcion,
              insignia: o.insignia,
            },
          ),
        )}
        {buscando && visibles.length === 0 ? (
          <div className="flex flex-col items-start gap-1 px-3 py-3">
            <span className="text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
              {t.sinResultados(busqueda.trim())}
            </span>
            <Boton
              variante="enlace"
              tamano="sm"
              onClick={() => {
                alCambiarBusqueda("");
                buscador.current?.focus();
              }}
            >
              {t.limpiarBusqueda}
            </Boton>
          </div>
        ) : null}
      </div>

      <div className="flex items-center justify-between gap-2 border-t border-borde p-2 pl-3">
        <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          {cuentaTexto}
        </span>
        <Boton variante="secundario" tamano="sm" onClick={alListo}>
          {t.listo}
        </Boton>
      </div>

      <div role="status" className="sr-only">
        {anuncio}
      </div>
    </div>
  );
}
