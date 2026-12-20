import type { Ref } from "react";
import { TEXTOS } from "../../../textos";
import { Boton, Chip, Icono } from "../../../ui";
import { EstadoFuente } from "./EstadoFuente";
import { hostDe, type Fuente, type ResultadoPrueba } from "./modeloFuentes";

const T = TEXTOS.fuentes;

export interface PropiedadesFilaFuente {
  fuente: Fuente;
  ahora: Date;
  /** Se muestra el ámbito en la línea de datos (solo en el grupo «Propias»). */
  mostrarAmbito?: boolean;
  prueba?: ResultadoPrueba;
  probando?: boolean;
  cambiando?: boolean;
  alProbar: (fuente: Fuente) => void;
  alAlternar: (fuente: Fuente) => void;
  refBotonActivar?: Ref<HTMLButtonElement>;
  /** «Sin leer todavía» ya está dicho arriba de la lista. */
  sinLeerEnResumen?: boolean;
}

function capitalizar(texto: string): string {
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

function textoPrueba(p: ResultadoPrueba): { texto: string; ok: boolean } {
  const P = T.probar;
  if (p.tipo === "ok") return { texto: P.okNotas(p.items), ok: true };
  if (p.tipo === "vacio") return { texto: P.okVacio, ok: false };
  if (p.tipo === "app") return { texto: P.falloApp, ok: false };
  return {
    texto: p.motivo ? P.fallo(capitalizar(p.motivo)) : P.falloSinMotivo,
    ok: false,
  };
}

function nombreAccesibleActivar(fuente: Fuente, cambiando: boolean): string {
  const A = T.activar;
  if (cambiando) {
    return fuente.activa ? A.nombreDesactivando(fuente.nombre) : A.nombreActivando(fuente.nombre);
  }
  return fuente.activa ? A.nombreDesactivar(fuente.nombre) : A.nombreActivar(fuente.nombre);
}

export function FilaFuente({
  fuente,
  ahora,
  mostrarAmbito = false,
  prueba,
  probando = false,
  cambiando = false,
  alProbar,
  alAlternar,
  refBotonActivar,
  sinLeerEnResumen = false,
}: PropiedadesFilaFuente) {
  const host = hostDe(fuente.url);
  const sinUrl = fuente.url === null;
  const partesDatos = [
    fuente.activa ? T.activa : T.inactiva,
    mostrarAmbito ? T.grupos[fuente.ambito] : null,
  ].filter(Boolean);
  const resultado = prueba ? textoPrueba(prueba) : null;
  const A = T.activar;

  return (
    <li
      data-testid="fila-fuente"
      className="grid grid-cols-1 gap-x-4 gap-y-2 border-b border-borde py-[var(--esp-celda-y)] last:border-b-0 min-h-[var(--alto-fila-lista)] @xl:grid-cols-[minmax(0,1fr)_auto] @xl:items-center"
    >
      <div className="flex min-w-0 flex-col gap-1">
        <p className="m-0 flex flex-wrap items-center gap-x-2 gap-y-1 text-[length:var(--texto-cuerpo)] leading-[20px] font-medium text-texto">
          <span>{fuente.nombre}</span>
          {fuente.oficial ? <Chip tono="info">{T.etiquetaOficial}</Chip> : null}
          {fuente.propia ? <Chip tono="neutral">{T.etiquetaPropia}</Chip> : null}
        </p>
        <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          <EstadoFuente salud={fuente.salud} ahora={ahora} sinLeerEnResumen={sinLeerEnResumen} />
          <span className="flex min-w-0 items-center gap-1">
            <span>{partesDatos.join(" · ")}</span>
            {host ? (
              <>
                <span aria-hidden="true">·</span>
                <span className="min-w-0 truncate" title={fuente.url ?? undefined}>
                  {host}
                </span>
              </>
            ) : null}
          </span>
        </div>
        <p
          role="status"
          className="m-0 flex items-center gap-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2 empty:hidden"
        >
          {resultado ? (
            <>
              <Icono
                nombre={resultado.ok ? "CircleCheck" : "TriangleAlert"}
                size={12}
                className={resultado.ok ? "shrink-0 text-positivo" : "shrink-0 text-cautela"}
              />
              <span>{resultado.texto}</span>
            </>
          ) : null}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2 @xl:justify-end">
        {sinUrl ? (
          <span className="inline-flex items-center gap-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
            <Icono nombre="CircleDashed" size={12} className="shrink-0" />
            {T.sinDireccion}
          </span>
        ) : (
          <Boton
            variante="fantasma"
            tamano="sm"
            icono="RefreshCw"
            cargando={probando}
            aria-label={
              probando
                ? T.probar.nombreAccesibleProbando(fuente.nombre)
                : T.probar.nombreAccesible(fuente.nombre)
            }
            onClick={() => alProbar(fuente)}
          >
            {probando ? T.probar.probando : T.probar.etiqueta}
          </Boton>
        )}
        {sinUrl && !fuente.activa ? null : (
          <Boton
            ref={refBotonActivar}
            variante="secundario"
            tamano="sm"
            className="min-w-[6.5rem]"
            cargando={cambiando}
            motivoDeshabilitado={probando && !cambiando ? A.motivoProbando : undefined}
            aria-label={nombreAccesibleActivar(fuente, cambiando)}
            onClick={() => alAlternar(fuente)}
          >
            {cambiando
              ? fuente.activa
                ? A.desactivando
                : A.activando
              : fuente.activa
                ? A.desactivar
                : A.activar}
          </Boton>
        )}
      </div>
    </li>
  );
}
