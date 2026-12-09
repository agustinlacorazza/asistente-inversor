import { Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Boton, BotonIcono, Chip, Icono } from "../ui";

export interface EstadoProgresoTrabajo {
  trabajoId: string;
  titulo: string;
  pasoActual: string;
  hechos: number;
  total: number;
  ultimaLinea: string;
  ultimoLatidoMs: number;
  seccionesListas?: number;
  enCurso: boolean;
}

export function TarjetaProgreso({
  estado,
  alCancelar,
}: {
  estado: EstadoProgresoTrabajo | null;
  alCancelar?: (trabajoId: string) => void;
}) {
  const [plegada, setPlegada] = useState(false);
  const [ahora, setAhora] = useState(() => Date.now());

  useEffect(() => {
    if (!estado?.enCurso) return;
    const id = window.setInterval(() => setAhora(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [estado?.enCurso]);

  if (!estado) return null;

  const segsDesdeLatido = Math.max(0, Math.floor((ahora - estado.ultimoLatidoMs) / 1000));
  const alertaLento = estado.enCurso && segsDesdeLatido >= 15;
  const pct = Math.min(100, Math.round((estado.hechos / Math.max(1, estado.total)) * 100));

  return (
    <aside
      aria-label="Progreso de tarea en curso"
      className="fixed bottom-4 right-4 z-[var(--z-panel)] w-[min(92vw,23rem)] rounded-[var(--radio-lg)] border border-borde bg-superficie p-3.5 shadow-[var(--sombra-2)]"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <Icono
            nombre={estado.enCurso ? "LoaderCircle" : "CircleCheck"}
            size={16}
            className={
              estado.enCurso ? "shrink-0 animate-spin text-acento" : "shrink-0 text-positivo"
            }
          />
          <strong className="truncate text-sm text-texto">{estado.titulo}</strong>
        </div>
        <div className="flex items-center gap-1">
          <Chip tono={estado.enCurso ? "info" : "positivo"}>
            {`${estado.hechos} de ${estado.total}`}
          </Chip>
          <BotonIcono
            icono={plegada ? "ChevronDown" : "X"}
            etiqueta={plegada ? "Expandir progreso" : "Plegar progreso"}
            onClick={() => setPlegada((p) => !p)}
          />
        </div>
      </div>

      {!plegada ? (
        <div className="mt-2.5 flex flex-col gap-2">
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-hundido">
            <div
              className="h-full bg-primario-fondo transition-[width] duration-200"
              style={{ width: `${pct}%` }}
            />
          </div>
          <p aria-live="polite" className="m-0 truncate text-xs text-texto-2">
            {estado.ultimaLinea || estado.pasoActual}
          </p>
          <div className="flex items-center justify-between text-[11px] text-texto-3">
            <span className={alertaLento ? "font-medium text-cautela" : ""}>
              {estado.enCurso ? `Último movimiento: hace ${segsDesdeLatido} s` : "Finalizado"}
            </span>
            {estado.seccionesListas !== undefined ? (
              <span>{`IA: ${estado.seccionesListas}/7 secciones`}</span>
            ) : null}
          </div>
          <div className="flex items-center justify-between gap-2 pt-1">
            <Link
              to="/actividad/$trabajo"
              params={{ trabajo: estado.trabajoId }}
              className="text-xs font-medium text-acento no-underline hover:underline"
            >
              Ver actividad
            </Link>
            {estado.enCurso && alCancelar ? (
              <Boton variante="fantasma" tamano="sm" onClick={() => alCancelar(estado.trabajoId)}>
                Cancelar
              </Boton>
            ) : null}
          </div>
        </div>
      ) : null}
    </aside>
  );
}
