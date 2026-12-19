import type { CandidatoFeed } from "../../../api/errores";
import { TEXTOS } from "../../../textos";
import { Boton, Icono } from "../../../ui";
import { nombreDeRuta } from "./modeloFuentes";

const T = TEXTOS.fuentes.candidatos;

export const MAXIMO_CANDIDATOS = 10;

export interface PropiedadesCandidatosFeed {
  candidatos: CandidatoFeed[];
  alUsar: (candidato: CandidatoFeed) => void;
}

/** Direcciones de feed que el servidor encontró en la página: «Usar este» solo carga la dirección. */
export function CandidatosFeed({ candidatos, alUsar }: PropiedadesCandidatosFeed) {
  const visibles = candidatos.slice(0, MAXIMO_CANDIDATOS);
  return (
    <section className="mt-3 border-t border-borde pt-3" data-testid="candidatos-feed">
      {visibles.length === 0 ? (
        <p className="m-0 flex items-start gap-2 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
          <Icono nombre="Info" size={14} className="mt-[3px] shrink-0 text-info" />
          <span>{T.ninguno}</span>
        </p>
      ) : (
        <>
          <h3 className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
            {T.titulo}
          </h3>
          <p className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
            {T.subtitulo}
          </p>
          <ul className="m-0 mt-2 list-none p-0">
            {visibles.map((c) => {
              const titulo = c.titulo?.trim() || nombreDeRuta(c.url);
              return (
                <li
                  key={c.url}
                  className="flex min-h-11 items-center justify-between gap-3 border-b border-borde py-2 last:border-b-0"
                >
                  <div className="min-w-0">
                    <p className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto">
                      {titulo}
                    </p>
                    <p className="m-0 break-all text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                      {c.url}
                    </p>
                  </div>
                  <Boton
                    variante="secundario"
                    tamano="sm"
                    className="shrink-0"
                    aria-label={T.nombreAccesible(titulo)}
                    onClick={() => alUsar(c)}
                  >
                    {T.usar}
                  </Boton>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </section>
  );
}
