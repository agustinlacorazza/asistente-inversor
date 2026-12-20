import { TEXTOS } from "../../../textos";
import { Chip, Globo } from "../../../ui";
import { estadoDeLectura } from "./modeloFuentes";
import type { Fuente } from "./modeloFuentes";

const T = TEXTOS.fuentes.estado;

export interface PropiedadesEstadoFuente {
  salud: Fuente["salud"];
  ahora: Date;
  /**
   * Cuando casi todas las fuentes están sin leer, la lista lo dice una sola vez arriba: la fila lo deja solo para el
   * lector de pantalla y no repite el chip dieciséis veces.
   */
  sinLeerEnResumen?: boolean;
}

/** Texto completo del error (globo y lector de pantalla). */
function detalleDelError(
  e: Extract<ReturnType<typeof estadoDeLectura>, { tipo: "error" }>,
): string {
  const partes = [
    e.detalle ? (/[.!?]$/.test(e.detalle) ? e.detalle : `${e.detalle}.`) : T.globoSinDetalle,
    e.ultimoIntento ? T.globoUltimoIntento(e.ultimoIntento) : null,
    e.ultimaBuena ? T.globoUltimaBuena(e.ultimaBuena) : null,
  ];
  return partes.filter(Boolean).join(" ");
}

/** Estado de lectura de una fuente: ícono y texto, nunca solo color. */
export function EstadoFuente({ salud, ahora, sinLeerEnResumen = false }: PropiedadesEstadoFuente) {
  const estado = estadoDeLectura(salud, ahora);
  if (estado.tipo === "sin_leer" && sinLeerEnResumen) {
    return <span className="sr-only">{T.sinLeer}</span>;
  }
  if (estado.tipo === "sin_leer") {
    return (
      <Chip tono="neutral" conIcono>
        {T.sinLeer}
      </Chip>
    );
  }
  if (estado.tipo === "leida") {
    const texto =
      estado.cuando === "hoy"
        ? T.leidaHoy
        : estado.cuando === "ayer"
          ? T.leidaAyer
          : T.leidaEl(estado.fecha);
    return <Chip tono="positivo">{texto}</Chip>;
  }
  const detalle = detalleDelError(estado);
  return (
    <Globo contenido={detalle}>
      {/* El globo con el detalle del error solo se abre con foco de teclado si el disparador es enfocable. */}
      <span
        // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
        tabIndex={0}
        data-testid="estado-fuente-error"
        className="inline-flex min-w-0 max-w-full rounded-[var(--radio-sm)]"
      >
        <Chip tono="cautela" className="max-w-[16rem]">
          {estado.motivo ? T.error(estado.motivo) : T.errorSinMotivo}
        </Chip>
        <span className="sr-only">{detalle}</span>
      </span>
    </Globo>
  );
}
