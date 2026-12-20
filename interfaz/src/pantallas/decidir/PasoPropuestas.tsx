import { useState } from "react";
import {
  LineaTiempoIA,
  PreguntaleIA,
  TarjetaPropuesta,
  type EvidenciaItem,
  type PropuestaTarjeta,
} from "../../dominio";
import type { ImpactoPropuesta } from "../../motor";
import type { EstadoProgresoTrabajo } from "../../dominio";
import { TEXTOS } from "../../textos";
import { Boton, Chip, Esqueleto, EstadoVacio, Tarjeta } from "../../ui";

/** Paso 2: las propuestas de la IA, ordenadas por impacto, con las que no se pueden aplicar plegadas. */
export function PasoPropuestas({
  cargando,
  propuestasAplicables,
  propuestasContradicen,
  propuestasNoAplicables,
  seleccion,
  impactos,
  revisorObserva,
  estadoTrabajo,
  mostrarTimelineIA,
  corridaId,
  analisisVersion,
  alCambiarSeleccion,
  alAbrirEvidencia,
  alPedirAnalisis,
}: {
  cargando: boolean;
  propuestasAplicables: PropuestaTarjeta[];
  propuestasContradicen: PropuestaTarjeta[];
  propuestasNoAplicables: PropuestaTarjeta[];
  seleccion: Record<number, boolean>;
  impactos: ReadonlyMap<number, ImpactoPropuesta>;
  revisorObserva: boolean;
  estadoTrabajo: EstadoProgresoTrabajo | null;
  mostrarTimelineIA: boolean;
  corridaId: number;
  analisisVersion: number | null;
  alCambiarSeleccion: (id: number, aplicada: boolean) => void;
  alAbrirEvidencia: (ev: EvidenciaItem) => void;
  alPedirAnalisis: () => void;
}) {
  const [mostrarNoAplicables, setMostrarNoAplicables] = useState(false);
  const sinPropuestas =
    propuestasAplicables.length + propuestasContradicen.length + propuestasNoAplicables.length ===
    0;

  const tarjeta = (p: PropuestaTarjeta) => (
    <TarjetaPropuesta
      key={p.id}
      propuesta={p}
      aplicada={Boolean(seleccion[p.id])}
      impacto={impactos.get(p.id) ?? null}
      alCambiar={alCambiarSeleccion}
      alAbrirEvidencia={alAbrirEvidencia}
    />
  );

  return (
    <section className="flex flex-col gap-3 xl:col-span-4" aria-label={TEXTOS.decidir.paso2Titulo}>
      <div className="flex items-center justify-between">
        <h2 className="m-0 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto">
          {TEXTOS.decidir.paso2Titulo}
        </h2>
        {revisorObserva ? <Chip tono="neutral">{TEXTOS.propuestas.revisorObservar}</Chip> : null}
      </div>

      {mostrarTimelineIA && estadoTrabajo?.etapas ? (
        <LineaTiempoIA
          etapas={estadoTrabajo.etapas}
          progresoPonderado={estadoTrabajo.progresoPonderado}
          etiquetaEta={estadoTrabajo.etiquetaEta}
          enCurso={estadoTrabajo.enCurso}
          compacto
        />
      ) : null}

      {cargando ? (
        <div className="flex flex-col gap-3">
          <Esqueleto className="h-28 w-full" />
          <Esqueleto className="h-28 w-full" />
        </div>
      ) : sinPropuestas ? (
        <Tarjeta>
          <EstadoVacio
            incrustada
            icono="Sparkles"
            titulo={TEXTOS.propuestas.soloReglasTitulo}
            descripcion={TEXTOS.propuestas.soloReglasDesc}
            accion={
              <Boton variante="secundario" tamano="sm" onClick={alPedirAnalisis}>
                {TEXTOS.propuestas.pedirAnalisis}
              </Boton>
            }
          />
        </Tarjeta>
      ) : (
        <div className="flex flex-col gap-3">
          {propuestasAplicables.map(tarjeta)}
          {propuestasContradicen.map(tarjeta)}
          {propuestasNoAplicables.length > 0 ? (
            <div className="rounded-[var(--radio-lg)] border border-borde bg-superficie p-3">
              <button
                type="button"
                onClick={() => setMostrarNoAplicables((v) => !v)}
                className="flex w-full cursor-pointer items-center justify-between border-0 bg-transparent p-0 text-[length:var(--texto-cuerpo-sm)] font-medium text-texto-2 hover:text-texto"
              >
                <span>{TEXTOS.propuestas.grupoNoAplicables(propuestasNoAplicables.length)}</span>
                <span>{mostrarNoAplicables ? "Ocultar" : "Ver"}</span>
              </button>
              {mostrarNoAplicables ? (
                <div className="mt-3 flex flex-col gap-2">
                  {propuestasNoAplicables.map((p) => (
                    <TarjetaPropuesta
                      key={p.id}
                      propuesta={p}
                      aplicada={false}
                      impacto={null}
                      alCambiar={() => undefined}
                      alAbrirEvidencia={alAbrirEvidencia}
                    />
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}
        </div>
      )}
      <PreguntaleIA corridaId={corridaId} analisisVersion={analisisVersion} />
    </section>
  );
}
