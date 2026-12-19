import { TEXTOS } from "../textos";
import { Icono } from "../ui";
import { ID_INDICADOR_TAREA, type EstadoProgresoTrabajo } from "./TarjetaProgreso";

/**
 * Indicador de la barra superior para la tarjeta de progreso oculta (G24 §3.9).
 * Con el trabajo en curso dice «1 tarea en curso»; si terminó con error, «Una tarea no se completó».
 * Un trabajo que terminó bien o cancelado con la tarjeta oculta se descarta solo: no hay indicador.
 */
export function IndicadorTareaOculta({
  estado,
  alMostrar,
}: {
  estado: EstadoProgresoTrabajo | null;
  alMostrar: () => void;
}) {
  if (!estado) return null;
  const conError = !estado.enCurso && estado.resultado === "error";
  if (!estado.enCurso && !conError) return null;

  const texto = conError ? TEXTOS.progreso.tareaConError : TEXTOS.progreso.tareasEnCurso(1);
  return (
    <button
      type="button"
      id={ID_INDICADOR_TAREA}
      aria-label={TEXTOS.progreso.mostrarProgreso(texto, estado.titulo)}
      onClick={alMostrar}
      className={
        conError
          ? "inline-flex h-6 cursor-pointer items-center gap-2 rounded-[var(--radio-sm)] border border-negativo-borde bg-negativo-fondo px-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-negativo"
          : "inline-flex h-6 cursor-pointer items-center gap-2 rounded-[var(--radio-sm)] border border-info-borde bg-info-fondo px-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-info"
      }
    >
      {conError ? (
        <Icono nombre="CircleX" size={14} className="shrink-0" />
      ) : (
        <span aria-hidden="true" className="anim-pulso-estado h-1.5 w-1.5 rounded-full bg-info" />
      )}
      <span>{texto}</span>
    </button>
  );
}
