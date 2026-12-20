import { Link } from "@tanstack/react-router";
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FocusEvent,
  type KeyboardEvent,
} from "react";
import { TEXTOS } from "../textos";
import { Boton, BotonIcono, Chip, cn, Icono, type NombreIcono } from "../ui";
import { type EtapaLineaTiempoApi, LineaTiempoIA } from "./LineaTiempoIA";

export type ResultadoTrabajo = "ok" | "error" | "cancelado";

export interface EstadoProgresoTrabajo {
  trabajoId: string;
  titulo: string;
  pasoActual: string;
  hechos: number;
  total: number;
  ultimaLinea: string;
  ultimoLatidoMs: number;
  seccionesListas?: number;
  progresoPonderado?: number;
  etiquetaEta?: string;
  pasoIndice?: number;
  pasosTotalesEstimados?: number;
  etapas?: EtapaLineaTiempoApi[];
  enCurso: boolean;
  /** Cómo terminó: ausente mientras corre. Un trabajo terminado sin dato se toma como «ok». */
  resultado?: ResultadoTrabajo;
  /** Texto corto (hasta 120 caracteres) que explica por qué no se pudo completar. */
  motivo?: string;
}

/** Tiempo que la tarjeta con un trabajo terminado bien espera antes de cerrarse sola. */
export const MS_CIERRE_SOLO = 8000;
/** Id del indicador de la barra superior que reabre la tarjeta oculta (recibe el foco al cerrar). */
export const ID_INDICADOR_TAREA = "indicador-tarea-oculta";

const ESTADO_VISUAL: Record<
  "curso" | ResultadoTrabajo,
  { icono: NombreIcono; clase: string; texto: string }
> = {
  curso: { icono: "LoaderCircle", clase: "animate-spin text-acento", texto: "" },
  ok: { icono: "CircleCheck", clase: "text-positivo", texto: TEXTOS.progreso.listo },
  error: { icono: "CircleX", clase: "text-negativo", texto: TEXTOS.progreso.noSePudo },
  cancelado: { icono: "CircleMinus", clase: "text-texto-2", texto: TEXTOS.progreso.cancelado },
};

function enfocarDestino(id: string): void {
  const el = document.getElementById(id);
  if (el) el.focus();
}

export function TarjetaProgreso({
  estado,
  oculta = false,
  enLinea = false,
  minimizadaInicial = false,
  minimizadaPorPanel = false,
  alCancelar,
  alOcultar,
  alDescartar,
}: {
  estado: EstadoProgresoTrabajo | null;
  /** La persona la cerró con el trabajo en curso: no se dibuja, el indicador de la barra la reabre. */
  oculta?: boolean;
  /** Sin posición fija y como grupo, no como región: para el Muestrario UI. */
  enLinea?: boolean;
  /** Arranca como píldora (Muestrario UI). */
  minimizadaInicial?: boolean;
  /**
   * El panel de IA acoplado de «Decidir hoy» está abierto y el trabajo es el de IA: la tarjeta se taparía con el
   * panel, así que arranca como píldora (G27 O3). La persona puede volver a abrirla.
   */
  minimizadaPorPanel?: boolean;
  alCancelar?: (trabajoId: string) => void;
  /** Cerrar con el trabajo en curso: oculta la tarjeta sin cancelar nada. */
  alOcultar?: () => void;
  /** Cerrar con el trabajo terminado (también lo llama el cierre solo): saca la tarjeta. */
  alDescartar?: () => void;
}) {
  const [minimizada, setMinimizada] = useState(minimizadaInicial || minimizadaPorPanel);
  const [idVisto, setIdVisto] = useState<string | null>(estado?.trabajoId ?? null);
  const [ahora, setAhora] = useState(() => Date.now());
  const [mouseDentro, setMouseDentro] = useState(false);
  const [focoDentro, setFocoDentro] = useState(false);
  const asideRef = useRef<HTMLDivElement | null>(null);
  const focoPrevioRef = useRef<HTMLElement | null>(null);
  const restaurarFocoRef = useRef(false);
  const ocultaPrevRef = useRef(oculta);

  // Un trabajo nuevo siempre arranca expandido: la persona lo lanzó y tiene que verlo.
  const idActual = estado?.trabajoId ?? null;
  if (idActual !== idVisto) {
    setIdVisto(idActual);
    setMinimizada(minimizadaPorPanel);
  }
  useEffect(() => {
    if (minimizadaPorPanel) setMinimizada(true);
  }, [minimizadaPorPanel]);

  const visible = estado !== null && !oculta;

  // Si la tarjeta sale del DOM con el mouse o el foco adentro, el navegador no manda `pointerleave` ni
  // `blur`: sin este reinicio, la pausa quedaría pegada y el próximo trabajo nunca se cerraría solo.
  if (!visible && (mouseDentro || focoDentro)) {
    setMouseDentro(false);
    setFocoDentro(false);
  }
  const enCurso = estado?.enCurso ?? false;
  const resultado: ResultadoTrabajo | null = !estado || enCurso ? null : (estado.resultado ?? "ok");

  useEffect(() => {
    if (!enCurso) return;
    const id = window.setInterval(() => setAhora(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [enCurso]);

  // Cierre solo: a los 8 s de terminar bien, salvo con el mouse o el foco encima.
  const cierraSolo = visible && resultado === "ok";
  useEffect(() => {
    if (!cierraSolo || mouseDentro || focoDentro || !alDescartar) return;
    const id = window.setTimeout(alDescartar, MS_CIERRE_SOLO);
    return () => window.clearTimeout(id);
  }, [cierraSolo, idActual, mouseDentro, focoDentro, alDescartar]);

  // El indicador de la barra la reabre: el foco pasa a la tarjeta.
  useEffect(() => {
    if (ocultaPrevRef.current && !oculta) asideRef.current?.focus();
    ocultaPrevRef.current = oculta;
  }, [oculta]);

  // Al cerrar con el foco adentro, el foco nunca queda en `body`.
  useEffect(() => {
    if (visible || !restaurarFocoRef.current) return;
    restaurarFocoRef.current = false;
    if (estado) {
      enfocarDestino(ID_INDICADOR_TAREA);
      return;
    }
    const previo = focoPrevioRef.current;
    if (previo?.isConnected) previo.focus();
    else enfocarDestino("contenido-principal");
  }, [visible, estado]);

  const cerrar = useCallback(() => {
    restaurarFocoRef.current = true;
    if (enCurso) alOcultar?.();
    else alDescartar?.();
  }, [enCurso, alOcultar, alDescartar]);

  const alEnfocar = (e: FocusEvent<HTMLElement>) => {
    const origen = e.relatedTarget;
    if (origen instanceof HTMLElement && !e.currentTarget.contains(origen)) {
      focoPrevioRef.current = origen;
    }
    setFocoDentro(true);
  };
  const alDesenfocar = (e: FocusEvent<HTMLElement>) => {
    if (!e.currentTarget.contains(e.relatedTarget)) setFocoDentro(false);
  };
  const alTeclear = (e: KeyboardEvent<HTMLElement>) => {
    if (e.key !== "Escape" || e.defaultPrevented) return;
    e.preventDefault();
    e.stopPropagation();
    cerrar();
  };

  if (!estado || oculta) return null;

  const segsDesdeLatido = Math.max(0, Math.floor((ahora - estado.ultimoLatidoMs) / 1000));
  const alertaLento = enCurso && segsDesdeLatido >= 15;
  const tienePonderado = estado.progresoPonderado !== undefined;
  const pct = tienePonderado
    ? Math.max(0, Math.min(100, Math.round((estado.progresoPonderado ?? 0) * 100)))
    : Math.min(100, Math.round((estado.hechos / Math.max(1, estado.total)) * 100));
  const visual = ESTADO_VISUAL[resultado ?? "curso"];
  const textoCurso = tienePonderado
    ? `${pct}%${estado.etiquetaEta ? ` (${estado.etiquetaEta})` : ""}`
    : `${estado.hechos} de ${estado.total}`;
  const etiquetaCerrar = enCurso ? TEXTOS.progreso.cerrarSinCancelar : TEXTOS.progreso.cerrar;
  const motivo = estado.motivo?.trim() ? estado.motivo.trim() : null;

  const botonCerrar = (
    <BotonIcono icono="X" etiqueta={etiquetaCerrar} tamanoIcono={14} onClick={cerrar} />
  );

  // Fuera del Muestrario es una región `complementary` fija en pantalla; dentro de `main` sería un
  // landmark anidado, por eso en línea se dibuja como grupo.
  const Raiz = enLinea ? "div" : "aside";
  return (
    // La tarjeta recibe Escape y el foco programático (tabIndex -1); no es un control.
    <Raiz
      ref={asideRef}
      tabIndex={-1}
      role={enLinea ? "group" : undefined}
      aria-label={TEXTOS.progreso.regionNombre}
      onKeyDown={alTeclear}
      onFocus={alEnfocar}
      onBlur={alDesenfocar}
      onPointerEnter={() => setMouseDentro(true)}
      onPointerLeave={() => setMouseDentro(false)}
      className={cn(
        "anim-popover border border-borde-fuerte bg-elevado shadow-[var(--sombra-flotante)]",
        !enLinea && "fixed bottom-4 right-4 z-[var(--z-panel)]",
        minimizada
          ? "flex h-8 max-w-[calc(100vw-32px)] items-center gap-2 rounded-[var(--radio-pill)] px-3"
          : "flex max-h-[calc(100vh-32px)] w-[min(calc(100vw-32px),320px)] flex-col rounded-[var(--radio-lg)] p-4",
      )}
    >
      {minimizada ? (
        <>
          <Icono nombre={visual.icono} size={14} className={cn("shrink-0", visual.clase)} />
          <span className="min-w-0 truncate text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto">
            {estado.titulo}
          </span>
          <span className="shrink-0 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto">
            {`· ${resultado ? visual.texto : textoCurso}`}
          </span>
          <BotonIcono
            icono="Maximize2"
            etiqueta={TEXTOS.progreso.expandir}
            tamanoIcono={14}
            onClick={() => setMinimizada(false)}
          />
          {botonCerrar}
        </>
      ) : (
        <>
          <div className="flex items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2">
              <Icono nombre={visual.icono} size={16} className={cn("shrink-0", visual.clase)} />
              <strong className="truncate text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
                {estado.titulo}
              </strong>
            </div>
            <div className="flex shrink-0 items-center gap-1">
              {enCurso ? <Chip tono="info">{tienePonderado ? `${pct}%` : textoCurso}</Chip> : null}
              <BotonIcono
                icono="Minimize2"
                etiqueta={TEXTOS.progreso.minimizar}
                tamanoIcono={14}
                onClick={() => setMinimizada(true)}
              />
              {botonCerrar}
            </div>
          </div>

          <div className="mt-3 flex min-h-0 flex-col gap-2">
            {resultado ? (
              <p className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
                {visual.texto}
              </p>
            ) : (
              <>
                <div
                  role="progressbar"
                  aria-label={TEXTOS.progreso.barraNombre(estado.titulo)}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={pct}
                  className="h-1 w-full shrink-0 overflow-hidden rounded-[var(--radio-sm)] bg-hundido"
                >
                  <div className="h-full bg-acento" style={{ width: `${pct}%` }} />
                </div>
                <p className="m-0 truncate text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                  {estado.ultimaLinea || estado.pasoActual}
                </p>
                <div className="flex items-center justify-between text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                  <span className={alertaLento ? "font-medium text-cautela" : ""}>
                    {estado.etiquetaEta ?? TEXTOS.progreso.ultimoMovimiento(segsDesdeLatido)}
                  </span>
                  {estado.seccionesListas !== undefined ? (
                    <span>{`IA: ${estado.seccionesListas}/7 secciones`}</span>
                  ) : null}
                </div>
              </>
            )}
            {resultado === "error" ? (
              <p
                title={motivo ?? undefined}
                className="m-0 line-clamp-3 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
              >
                {motivo ?? TEXTOS.progreso.sinMotivo}
              </p>
            ) : null}
            {estado.etapas &&
            estado.etapas.length > 0 &&
            (resultado === null || resultado === "error") ? (
              <div
                // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
                tabIndex={0}
                role="region"
                aria-label={TEXTOS.lineaTiempoIA.titulo}
                className="mt-1 min-h-0 overflow-y-auto border-t border-borde pt-2"
              >
                <LineaTiempoIA
                  etapas={estado.etapas}
                  progresoPonderado={estado.progresoPonderado}
                  etiquetaEta={estado.etiquetaEta}
                  enCurso={enCurso}
                  compacto
                />
              </div>
            ) : null}
            <div className="flex items-center justify-between gap-2 pt-1">
              <Link
                to="/actividad/$trabajo"
                params={{ trabajo: estado.trabajoId }}
                className="text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-acento no-underline hover:underline"
              >
                {TEXTOS.progreso.verDetalle}
              </Link>
              {enCurso && alCancelar ? (
                <Boton variante="fantasma" tamano="sm" onClick={() => alCancelar(estado.trabajoId)}>
                  {TEXTOS.progreso.cancelar}
                </Boton>
              ) : null}
            </div>
          </div>
        </>
      )}
    </Raiz>
  );
}
