import { useId } from "react";
import { TEXTOS } from "../../../textos";
import { FilaFuente, type PropiedadesFilaFuente } from "./FilaFuente";
import type { GrupoDeFuentes, ResultadoPrueba } from "./modeloFuentes";

const T = TEXTOS.fuentes;

export interface PropiedadesGrupoFuentes extends Pick<
  PropiedadesFilaFuente,
  "ahora" | "alProbar" | "alAlternar" | "sinLeerEnResumen"
> {
  grupo: GrupoDeFuentes;
  pruebas: Readonly<Record<string, ResultadoPrueba>>;
  probando: ReadonlySet<string>;
  cambiando: ReadonlySet<string>;
  registrarBotonActivar?: (id: string, nodo: HTMLButtonElement | null) => void;
}

/** Un grupo de la lista: título, resumen y una lista con una fila por fuente. */
export function GrupoFuentes({
  grupo,
  ahora,
  pruebas,
  probando,
  cambiando,
  alProbar,
  alAlternar,
  registrarBotonActivar,
  sinLeerEnResumen,
}: PropiedadesGrupoFuentes) {
  const idTitulo = useId();
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3 border-b border-borde pb-2">
        <h3
          id={idTitulo}
          className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto"
        >
          {T.grupos[grupo.clave]}
        </h3>
        <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          {T.resumenGrupo(grupo.fuentes.length, grupo.activas)}
        </span>
      </div>
      <ul aria-labelledby={idTitulo} className="m-0 list-none p-0">
        {grupo.fuentes.map((f) => (
          <FilaFuente
            key={f.id}
            fuente={f}
            ahora={ahora}
            mostrarAmbito={grupo.clave === "propias"}
            prueba={pruebas[f.id]}
            probando={probando.has(f.id)}
            cambiando={cambiando.has(f.id)}
            alProbar={alProbar}
            alAlternar={alAlternar}
            sinLeerEnResumen={sinLeerEnResumen}
            refBotonActivar={
              registrarBotonActivar ? (nodo) => registrarBotonActivar(f.id, nodo) : undefined
            }
          />
        ))}
      </ul>
    </div>
  );
}
