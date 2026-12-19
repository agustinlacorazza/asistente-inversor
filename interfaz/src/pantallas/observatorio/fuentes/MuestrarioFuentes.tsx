import { Boton, Tarjeta } from "../../../ui";
import { CandidatosFeed } from "./CandidatosFeed";
import { EstadoFuente } from "./EstadoFuente";
import { FilaFuente } from "./FilaFuente";
import type { Fuente, ResultadoPrueba } from "./modeloFuentes";

const AHORA = new Date("2026-12-19T17:32:00Z");
const nada = () => undefined;

function fuente(extra: Partial<Fuente> & { id: string; nombre: string }): Fuente {
  return {
    activa: false,
    ambito: "nacional",
    idioma: "es",
    oficial: false,
    propia: false,
    tipo: "rss",
    url: "https://www.ejemplo.com/feed",
    salud: null,
    ...extra,
  };
}

const SALUD_OK_HOY = { ultimo_ok: "2026-12-19T15:00:00Z", feeds_vacios_consecutivos: 0 };
const SALUD_OK_AYER = { ultimo_ok: "2026-12-18T15:00:00Z", feeds_vacios_consecutivos: 0 };
const SALUD_OK_ANTES = { ultimo_ok: "2026-12-17T15:00:00Z", feeds_vacios_consecutivos: 0 };
const SALUD_ERROR = {
  ultimo_error: "2026-12-19T17:30:00Z",
  ultimo_ok: "2026-12-17T15:00:00Z",
  detalle: "Tiempo de espera agotado al leer el sitio.",
  feeds_vacios_consecutivos: 0,
};

const FILAS: Array<{
  fuente: Fuente;
  prueba?: ResultadoPrueba;
  probando?: boolean;
  cambiando?: boolean;
}> = [
  {
    fuente: fuente({
      id: "a",
      nombre: "Ámbito · Economía",
      oficial: true,
      activa: true,
      salud: SALUD_OK_HOY,
    }),
    prueba: { tipo: "ok", items: 20 },
  },
  {
    fuente: fuente({ id: "b", nombre: "Diario de ejemplo", salud: SALUD_ERROR }),
    prueba: { tipo: "fallo", motivo: "no respondió" },
  },
  { fuente: fuente({ id: "c", nombre: "Fuente propia", propia: true, salud: SALUD_OK_AYER }) },
  {
    fuente: fuente({ id: "d", nombre: "Probando ahora", activa: true, salud: SALUD_OK_HOY }),
    probando: true,
  },
  {
    fuente: fuente({ id: "e", nombre: "Activando ahora", salud: SALUD_OK_ANTES }),
    cambiando: true,
  },
  { fuente: fuente({ id: "f", nombre: "Sin dirección", url: null }) },
  { fuente: fuente({ id: "g", nombre: "Heredada activa sin dirección", activa: true, url: null }) },
];

const VARIANTES = ["primario", "secundario", "fantasma", "peligro"] as const;

/** Sección «Fuentes» del Muestrario UI: referencia visual de los componentes de la pantalla de fuentes. */
export function MuestrarioFuentes() {
  return (
    <Tarjeta titulo="Fuentes" className="@container">
      <div className="flex flex-col gap-5">
        <div>
          <h3 className="m-0 mb-2 text-[length:var(--texto-cuerpo-sm)] font-semibold text-texto">
            Estado de lectura
          </h3>
          <div className="flex flex-wrap items-center gap-2">
            <EstadoFuente salud={SALUD_OK_HOY} ahora={AHORA} />
            <EstadoFuente salud={SALUD_OK_AYER} ahora={AHORA} />
            <EstadoFuente salud={SALUD_OK_ANTES} ahora={AHORA} />
            <EstadoFuente salud={SALUD_ERROR} ahora={AHORA} />
            <EstadoFuente salud={null} ahora={AHORA} />
          </div>
        </div>

        <div>
          <h3 className="m-0 mb-2 text-[length:var(--texto-cuerpo-sm)] font-semibold text-texto">
            Botón deshabilitado con motivo
          </h3>
          <div className="flex flex-wrap items-center gap-2">
            {VARIANTES.map((v) => (
              <Boton key={v} variante={v} motivoDeshabilitado="Esperá a que termine la prueba.">
                {v}
              </Boton>
            ))}
            <Boton variante="primario" disabled>
              Deshabilitado común
            </Boton>
            <Boton variante="secundario" cargando>
              Cargando
            </Boton>
          </div>
        </div>

        <div>
          <h3 className="m-0 mb-2 text-[length:var(--texto-cuerpo-sm)] font-semibold text-texto">
            Filas de fuente
          </h3>
          <ul className="m-0 list-none p-0">
            {FILAS.map((f) => (
              <FilaFuente
                key={f.fuente.id}
                fuente={f.fuente}
                ahora={AHORA}
                mostrarAmbito={f.fuente.propia}
                prueba={f.prueba}
                probando={f.probando}
                cambiando={f.cambiando}
                alProbar={nada}
                alAlternar={nada}
              />
            ))}
          </ul>
        </div>

        <div>
          <h3 className="m-0 text-[length:var(--texto-cuerpo-sm)] font-semibold text-texto">
            Candidatos «Usar este»
          </h3>
          <CandidatosFeed
            alUsar={nada}
            candidatos={[
              { url: "https://www.ejemplo.com/rss/economia.xml", titulo: "Economía" },
              { url: "https://www.ejemplo.com/rss/mercados.xml", titulo: null },
            ]}
          />
        </div>
      </div>
    </Tarjeta>
  );
}
