import { Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { TEXTOS } from "../textos";
import { Boton, BotonIcono, Chip, Icono } from "../ui";
import { type EtapaLineaTiempoApi, LineaTiempoIA } from "./LineaTiempoIA";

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
}

export function TarjetaProgreso({
  estado,
  alCancelar,
}: {
  estado: EstadoProgresoTrabajo | null;
  alCancelar?: (trabajoId: string) => void;
}) {
  const [minimizada, setMinimizada] = useState(false);
  const [ahora, setAhora] = useState(() => Date.now());

  useEffect(() => {
    if (!estado?.enCurso) return;
    const id = window.setInterval(() => setAhora(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [estado?.enCurso]);

  if (!estado) return null;

  const segsDesdeLatido = Math.max(0, Math.floor((ahora - estado.ultimoLatidoMs) / 1000));
  const alertaLento = estado.enCurso && segsDesdeLatido >= 15;
  const tienePonderado = estado.progresoPonderado !== undefined;
  const pct = tienePonderado
    ? Math.max(0, Math.min(100, Math.round((estado.progresoPonderado ?? 0) * 100)))
    : Math.min(100, Math.round((estado.hechos / Math.max(1, estado.total)) * 100));

  if (minimizada) {
    return (
      <aside
        aria-label="Progreso de tarea en curso"
        className="anim-popover fixed bottom-4 right-4 z-[var(--z-panel)] flex h-8 max-w-[calc(100vw-32px)] items-center gap-2 rounded-[var(--radio-pill)] border border-borde-fuerte bg-elevado px-3 shadow-[var(--sombra-flotante)]"
      >
        <span
          aria-hidden="true"
          className={
            estado.enCurso
              ? "anim-pulso-estado h-1.5 w-1.5 rounded-[var(--radio-pill)] bg-info"
              : "h-1.5 w-1.5 rounded-[var(--radio-pill)] bg-positivo"
          }
        />
        <span className="truncate text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto">
          {tienePonderado
            ? `${estado.titulo} · ${pct}%${estado.etiquetaEta ? ` (${estado.etiquetaEta})` : ""}`
            : `${estado.titulo} · ${estado.hechos} de ${estado.total}`}
        </span>
        <BotonIcono
          icono="Maximize2"
          etiqueta={TEXTOS.progreso.expandir}
          tamanoIcono={14}
          onClick={() => setMinimizada(false)}
        />
      </aside>
    );
  }

  return (
    <aside
      aria-label="Progreso de tarea en curso"
      className="anim-popover fixed bottom-4 right-4 z-[var(--z-panel)] w-[min(calc(100vw-32px),320px)] rounded-[var(--radio-lg)] border border-borde-fuerte bg-elevado p-4 shadow-[var(--sombra-flotante)]"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <Icono
            nombre={estado.enCurso ? "LoaderCircle" : "CircleCheck"}
            size={16}
            className={
              estado.enCurso ? "shrink-0 animate-spin text-acento" : "shrink-0 text-positivo"
            }
          />
          <strong className="truncate text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
            {estado.titulo}
          </strong>
        </div>
        <div className="flex items-center gap-1">
          <Chip tono={estado.enCurso ? "info" : "positivo"}>
            {tienePonderado ? `${pct}%` : `${estado.hechos} de ${estado.total}`}
          </Chip>
          <BotonIcono
            icono="Minimize2"
            etiqueta={TEXTOS.progreso.minimizar}
            tamanoIcono={14}
            onClick={() => setMinimizada(true)}
          />
        </div>
      </div>

      <div className="mt-3 flex flex-col gap-2">
        <div className="h-1 w-full overflow-hidden rounded-[var(--radio-sm)] bg-hundido">
          <div className="h-full bg-acento" style={{ width: `${pct}%` }} />
        </div>
        <p
          aria-live="polite"
          className="m-0 truncate text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
        >
          {estado.ultimaLinea || estado.pasoActual}
        </p>
        <div className="flex items-center justify-between text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
          <span className={alertaLento ? "font-medium text-cautela" : ""}>
            {estado.enCurso
              ? (estado.etiquetaEta ?? `Último movimiento: hace ${segsDesdeLatido} s`)
              : "Finalizado"}
          </span>
          {estado.seccionesListas !== undefined ? (
            <span>{`IA: ${estado.seccionesListas}/7 secciones`}</span>
          ) : null}
        </div>
        {estado.etapas && estado.etapas.length > 0 ? (
          <div className="mt-1 border-t border-borde pt-2">
            <LineaTiempoIA
              etapas={estado.etapas}
              progresoPonderado={estado.progresoPonderado}
              etiquetaEta={estado.etiquetaEta}
              enCurso={estado.enCurso}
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
          {estado.enCurso && alCancelar ? (
            <Boton variante="fantasma" tamano="sm" onClick={() => alCancelar(estado.trabajoId)}>
              {TEXTOS.progreso.cancelar}
            </Boton>
          ) : null}
        </div>
      </div>
    </aside>
  );
}
