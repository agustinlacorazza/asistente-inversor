import { useState } from "react";
import { TarjetaPropuesta, type EvidenciaItem, type PropuestaTarjeta } from "../../dominio";
import type { ImpactoPropuesta } from "../../motor";
import { TEXTOS } from "../../textos";
import { Boton, Esqueleto, EstadoVacio } from "../../ui";
import type { EstadoLineaIA } from "./useEstadoIA";

const Z = TEXTOS.decidir.zonas.ia;

interface Propiedades {
  estado: EstadoLineaIA;
  aplicables: PropuestaTarjeta[];
  contradicen: PropuestaTarjeta[];
  noAplicables: PropuestaTarjeta[];
  seleccion: Record<number, boolean>;
  impactos: ReadonlyMap<number, ImpactoPropuesta>;
  /** Si los escenarios del plan están en pesos reales; si no, el impacto está en dólares. */
  enPesosReales: boolean;
  alCambiarSeleccion: (id: number, aplicada: boolean) => void;
  alAbrirEvidencia: (ev: EvidenciaItem) => void;
  alPedirAnalisis: () => void;
  alReintentar: () => void;
}

/** Las propuestas de la IA: una lista sin cajas, ordenadas por impacto, con las que no se pueden aplicar plegadas. */
export function ListaPropuestas(p: Propiedades) {
  const [verNoAplicables, setVerNoAplicables] = useState(false);
  const total = p.aplicables.length + p.contradicen.length + p.noAplicables.length;

  if (p.estado.tipo === "cargando") {
    return (
      <div className="flex flex-col gap-3" aria-busy="true" aria-label={Z.cargandoPropuestas}>
        <Esqueleto className="h-24 w-full" />
        <Esqueleto className="h-24 w-full" />
      </div>
    );
  }

  if (p.estado.tipo === "error_carga") {
    return (
      <EstadoVacio
        incrustada
        icono="CircleAlert"
        titulo={Z.errorCargaTitulo}
        descripcion={Z.errorCargaDesc}
        accion={
          <Boton variante="secundario" tamano="sm" onClick={p.alReintentar}>
            {Z.reintentar}
          </Boton>
        }
      />
    );
  }

  if (total === 0) {
    // Con el análisis hecho, cero propuestas es un resultado, no un análisis que falta.
    const analizado = p.estado.tipo === "listo" || p.estado.tipo === "listo_con_avisos";
    return (
      <EstadoVacio
        incrustada
        icono="Sparkles"
        titulo={analizado ? Z.sinCambiosTitulo : Z.vacioTitulo}
        descripcion={analizado ? Z.sinCambiosDesc : Z.vacioDesc}
        accion={
          <Boton variante="secundario" tamano="sm" onClick={p.alPedirAnalisis}>
            {analizado ? Z.pedirDeNuevo : Z.vacioAccion}
          </Boton>
        }
      />
    );
  }

  const tarjeta = (pr: PropuestaTarjeta) => (
    <TarjetaPropuesta
      key={pr.id}
      propuesta={pr}
      aplicada={Boolean(p.seleccion[pr.id])}
      impacto={p.impactos.get(pr.id) ?? null}
      enPesosReales={p.enPesosReales}
      alCambiar={p.alCambiarSeleccion}
      alAbrirEvidencia={p.alAbrirEvidencia}
    />
  );

  return (
    <div className="flex flex-col">
      <ul className="m-0 flex list-none flex-col p-0">
        {p.aplicables.map(tarjeta)}
        {p.contradicen.map(tarjeta)}
      </ul>
      {p.noAplicables.length > 0 ? (
        <div className="border-t border-borde pt-4">
          <button
            type="button"
            aria-expanded={verNoAplicables}
            onClick={() => setVerNoAplicables((v) => !v)}
            className="flex w-full cursor-pointer items-center justify-between gap-2 border-0 bg-transparent p-0 text-left text-[length:var(--texto-cuerpo-sm)] font-medium text-texto-2 hover:text-texto"
          >
            <span>{Z.noAplicables(p.noAplicables.length)}</span>
            <span>{verNoAplicables ? Z.noAplicablesOcultar : Z.noAplicablesVer}</span>
          </button>
          {verNoAplicables ? (
            <ul className="m-0 mt-3 flex list-none flex-col p-0">
              {p.noAplicables.map((pr) => (
                <TarjetaPropuesta
                  key={pr.id}
                  propuesta={pr}
                  aplicada={false}
                  impacto={null}
                  enPesosReales={p.enPesosReales}
                  alCambiar={() => undefined}
                  alAbrirEvidencia={p.alAbrirEvidencia}
                />
              ))}
            </ul>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
