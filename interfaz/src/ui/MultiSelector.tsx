import { Fragment, useId, useRef, useState, type KeyboardEvent } from "react";
import { Boton } from "./Boton";
import { Chip } from "./Chip";
import { cn } from "./cn";
import { Esqueleto } from "./Esqueleto";
import { Globo } from "./Globo";
import { Icono } from "./Icono";
import { PanelMultiSelector } from "./MultiSelectorPanel";
import {
  type AyudaMultiSelector,
  type OpcionMultiSelector,
  resolverSeleccion,
  resumirSeleccion,
  type SalidaMultiSelector,
  type TextosMultiSelector,
  TEXTOS_MULTISELECTOR_BROKERS,
  type ValorMultiSelector,
} from "./multiSelectorLogica";
import { Popover } from "./Popover";

export interface PropiedadesMultiSelector {
  /** Etiqueta de 12 px sobre el botón («Brokers»). */
  etiqueta: string;
  opciones: readonly OpcionMultiSelector[];
  /** `"todos"` o una lista de ids; la lista vacía equivale a «todos». */
  valor: ValorMultiSelector;
  /** Se llama en el momento de cada cambio. Nunca entrega una lista vacía: entrega `"todos"`. */
  alCambiar: (valor: SalidaMultiSelector) => void;
  /** Estado del catálogo de opciones. */
  estado?: "listo" | "cargando" | "error";
  alReintentar?: () => void;
  deshabilitado?: boolean;
  /** Por qué está deshabilitado (globo y texto accesible). */
  motivoDeshabilitado?: string;
  /** Línea de ayuda de 12 px bajo el botón; sin ella no se muestra nada. */
  ayuda?: AyudaMultiSelector;
  /** Textos (por defecto, los de brokers de G24 §4). */
  textos?: TextosMultiSelector;
  /** Solo para el muestrario y las pruebas: arranca abierto y/o con el buscador lleno. */
  abiertoInicial?: boolean;
  busquedaInicial?: string;
  /** Para la barra de decisión: el botón ocupa el ancho que le da su contenedor y la etiqueta va a 4 px. */
  compacto?: boolean;
  className?: string;
}

const CLASE_ETIQUETA =
  "text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2";
const CLASE_BOTON =
  "inline-flex h-8 w-full items-center justify-between gap-2 rounded-[var(--radio-md)] border px-3 text-left text-[length:var(--texto-cuerpo-sm)] leading-[20px]";
const ANCHO_BOTON = "sm:w-60";

/**
 * Selector de varios con «Todos» (G24 §2). Sin saber de qué son las opciones: la pantalla le pasa las
 * opciones y los textos. Los cambios se aplican al instante (no hay «Aplicar»).
 */
export function MultiSelector({
  etiqueta,
  opciones,
  valor,
  alCambiar,
  estado = "listo",
  alReintentar,
  deshabilitado = false,
  motivoDeshabilitado,
  ayuda,
  textos = TEXTOS_MULTISELECTOR_BROKERS,
  abiertoInicial = false,
  busquedaInicial = "",
  compacto = false,
  className,
}: PropiedadesMultiSelector) {
  const id = useId();
  const t = textos;
  const boton = useRef<HTMLButtonElement | null>(null);
  const buscador = useRef<HTMLInputElement | null>(null);
  const [abierto, setAbierto] = useState(abiertoInicial);
  const [busqueda, setBusqueda] = useState(busquedaInicial);

  const sinOpciones = estado === "listo" && opciones.length === 0;
  const apagado = deshabilitado || sinOpciones;
  const motivo = motivoDeshabilitado ?? (sinOpciones ? t.motivoDeshabilitado : undefined);

  const cambiarAbierto = (siguiente: boolean) => {
    setAbierto(siguiente);
    if (!siguiente) setBusqueda("");
  };

  const cerrarYVolver = () => {
    cambiarAbierto(false);
    boton.current?.focus();
  };

  const encabezado = (
    <span id={`${id}-etiqueta`} className={CLASE_ETIQUETA}>
      {etiqueta}
    </span>
  );

  if (estado === "cargando") {
    return (
      <div
        aria-busy="true"
        className={cn("flex flex-col", compacto ? "gap-1" : "gap-2", className)}
      >
        {encabezado}
        <Esqueleto
          retardoMs={0}
          className={cn("h-8 w-full rounded-[var(--radio-md)]", !compacto && ANCHO_BOTON)}
        />
      </div>
    );
  }

  if (estado === "error") {
    return (
      <div className={cn("flex flex-col", compacto ? "gap-1" : "gap-2", className)}>
        {encabezado}
        <div className="flex flex-wrap items-center gap-2">
          <Icono nombre="CircleAlert" size={16} className="shrink-0 text-texto-2" />
          <span className="text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
            {t.errorCarga}
          </span>
          {alReintentar ? (
            <Boton variante="secundario" tamano="sm" onClick={alReintentar}>
              {t.reintentar}
            </Boton>
          ) : null}
        </div>
      </div>
    );
  }

  const sel = resolverSeleccion(valor, opciones);
  const resumen = resumirSeleccion(sel, opciones, t);
  // En la barra (168 px) no entran tres chips, ni dos más el «+N»: con más de dos elegidos va uno y «+N».
  const elegidos = resumen.chips.length + resumen.resto;
  const chips = compacto && elegidos > 2 ? resumen.chips.slice(0, 1) : resumen.chips;
  const resto = elegidos - chips.length;

  if (apagado) {
    const textoApagado = sinOpciones ? t.sinOpciones : resumen.texto;
    const botonApagado = (
      <button
        type="button"
        aria-disabled="true"
        aria-labelledby={`${id}-nombre`}
        aria-describedby={motivo ? `${id}-motivo` : undefined}
        className={cn(
          CLASE_BOTON,
          !compacto && ANCHO_BOTON,
          "cursor-not-allowed border-dashed border-borde-fuerte bg-transparent text-texto-3",
        )}
      >
        <span className="min-w-0 truncate">{textoApagado}</span>
        <Icono nombre="ChevronDown" size={14} className="shrink-0 text-texto-3" />
      </button>
    );
    return (
      <div className={cn("flex flex-col", compacto ? "gap-1" : "gap-2", className)}>
        {encabezado}
        <span id={`${id}-nombre`} className="sr-only">
          {t.disparadorNombre(textoApagado)}
        </span>
        {motivo ? (
          <>
            <Globo contenido={motivo}>{botonApagado}</Globo>
            <span id={`${id}-motivo`} className="sr-only">
              {motivo}
            </span>
          </>
        ) : (
          botonApagado
        )}
      </div>
    );
  }

  const textoAyuda = !ayuda
    ? null
    : sel.todos
      ? ayuda.todos
      : sel.ids.length === 1
        ? ayuda.uno
        : ayuda.varios;

  const alTecladoBoton = (evento: KeyboardEvent<HTMLButtonElement>) => {
    if (evento.key === "ArrowDown" && !abierto) {
      evento.preventDefault();
      setAbierto(true);
    }
  };

  const disparador = (
    <button
      ref={boton}
      type="button"
      aria-labelledby={`${id}-nombre`}
      aria-describedby={`${id}-lista`}
      onKeyDown={alTecladoBoton}
      className={cn(
        CLASE_BOTON,
        !compacto && ANCHO_BOTON,
        "cursor-pointer bg-hundido text-texto transition-colors duration-[var(--dur-rapida)]",
        abierto ? "border-acento" : "border-borde-campo hover:border-texto-3",
      )}
    >
      {sel.todos ? (
        <span className="min-w-0 truncate">{t.todos}</span>
      ) : (
        <span className="flex min-w-0 items-center gap-1 overflow-hidden">
          {/* Un espacio entre chips: en un contenedor flex no se dibuja, pero el texto visible queda separado
              («IOL PPI +2») y axe lo encuentra completo dentro del nombre accesible. */}
          {chips.map((nombre, i) => (
            <Fragment key={nombre}>
              {i > 0 ? " " : null}
              <Chip>{nombre}</Chip>
            </Fragment>
          ))}
          {resto > 0 ? (
            <>
              {" "}
              <Chip>{`+${resto}`}</Chip>
            </>
          ) : null}
        </span>
      )}
      <Icono
        nombre={abierto ? "ChevronUp" : "ChevronDown"}
        size={14}
        className="shrink-0 text-texto-3"
      />
    </button>
  );

  return (
    <div className={cn("flex flex-col", compacto ? "gap-1" : "gap-2", className)}>
      {encabezado}
      <span id={`${id}-nombre`} className="sr-only">
        {t.disparadorNombre(resumen.texto)}
      </span>
      <span id={`${id}-lista`} className="sr-only">
        {t.elegidosLista(resumen.lista)}
      </span>
      <Popover
        abierto={abierto}
        alCambiar={cambiarAbierto}
        disparador={disparador}
        nombre={t.popoverNombre}
        capa="dialogo"
        ancho="max(var(--radix-popover-trigger-width), 320px)"
        altoMaximo="min(360px, var(--radix-popover-content-available-height))"
        alAbrirFoco={(evento) => {
          evento.preventDefault();
          buscador.current?.focus();
        }}
        alEscape={(evento) => {
          // Con texto en el buscador, Esc lo borra; sin texto, cierra.
          if (document.activeElement === buscador.current && busqueda.length > 0) {
            evento.preventDefault();
            setBusqueda("");
          }
        }}
      >
        <PanelMultiSelector
          opciones={opciones}
          valor={valor}
          alCambiar={alCambiar}
          textos={t}
          busqueda={busqueda}
          alCambiarBusqueda={setBusqueda}
          refBuscador={buscador}
          alListo={cerrarYVolver}
          alSalirConTab={cerrarYVolver}
        />
      </Popover>
      {textoAyuda ? (
        <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
          {textoAyuda}
        </span>
      ) : null}
    </div>
  );
}
