import { useQuery } from "@tanstack/react-query";
import { api, extraerDatos } from "../../api/cliente";
import { fechaCorta } from "../../formato";
import {
  Alerta,
  Boton,
  Chip,
  Esqueleto,
  EstadoVacio,
  Tarjeta,
  claveDeTexto,
  conClaves,
} from "../../ui";
import { etiquetaCanal, etiquetaClase, etiquetaEfecto } from "../../textos/etiquetas";
import { etiquetaVerosimilitud, ordenarEscenarios } from "./etiquetas";

type Mecanismo = { causa: string; efecto: string; canal: string; evidencia: string[] };
type ContenidoModulo = {
  titulo: string;
  tendencia: string;
  conviccion: string;
  diagnostico: string;
  mecanismos: Mecanismo[];
  riesgos: string[];
  que_cambiaria_el_cuadro: string[];
  brechas_de_datos: string[];
};
type ModuloGuardado = {
  id: string;
  nombre: string;
  estado: string;
  contenido: ContenidoModulo | null;
  controles: { marcas_citadas: number; avisos: string[] } | null;
};
type Sintesis = {
  tesis_central: string;
  interacciones: Mecanismo[];
  escenarios: {
    nombre: string;
    verosimilitud: string;
    narrativa: string;
    disparadores: string[];
  }[];
  por_clase: { clase: string; h3: string; h6: string; h12: string; motivo: string }[];
  que_vigilar: string[];
  limites: string[];
};
type ContenidoEstudio = {
  modulos?: ModuloGuardado[];
  sintesis?: Sintesis | null;
  revision?: {
    veredicto: string;
    objeciones: { modulo: string; tipo: string; detalle: string }[];
  } | null;
  avisos?: string[];
  metricas?: { modulos_ok?: number; marcas_citadas?: number; marcas_por_modulo?: number };
  proveedores?: { proveedor: string; modelo: string | null }[];
};

function tonoTendencia(t: string): "positivo" | "negativo" | "neutral" | "cautela" {
  if (t === "mejora") return "positivo";
  if (t === "empeora") return "negativo";
  return t === "incierto" ? "cautela" : "neutral";
}
function tonoEfecto(e: string): "positivo" | "negativo" | "neutral" | "cautela" {
  if (e === "favorece") return "positivo";
  if (e === "perjudica") return "negativo";
  return e === "incierto" ? "cautela" : "neutral";
}

function ListaMecanismos({ items }: { items: Mecanismo[] }) {
  return (
    <ul className="flex flex-col divide-y divide-borde">
      {conClaves(items, (m) => `${m.canal}|${m.causa}`).map(({ clave, item: m }) => (
        <li key={clave} className="py-3 text-sm first:pt-0 last:pb-0">
          <div className="mb-1 flex items-center gap-2">
            <Chip tono="neutral">{etiquetaCanal(m.canal)}</Chip>
          </div>
          <p>
            <strong>Si:</strong> {m.causa}
          </p>
          <p>
            <strong>Entonces:</strong> {m.efecto}
          </p>
          {m.evidencia.length > 0 ? (
            <p className="mt-1 text-xs text-texto-2">Evidencia: {m.evidencia.join(" · ")}</p>
          ) : null}
        </li>
      ))}
    </ul>
  );
}

function Modulo({ m }: { m: ModuloGuardado }) {
  if (m.estado !== "ok" || !m.contenido) {
    return (
      <Tarjeta titulo={`${m.id} · ${m.nombre}`}>
        <Alerta variante="cautela">
          No se pudo completar este módulo. El resto del estudio no depende de él.
        </Alerta>
      </Tarjeta>
    );
  }
  const c = m.contenido;
  return (
    <Tarjeta
      titulo={`${m.id} · ${m.nombre}`}
      accion={
        <div className="flex gap-2">
          <Chip tono={tonoTendencia(c.tendencia)}>{c.tendencia}</Chip>
          <Chip tono="neutral">Convicción {c.conviccion}</Chip>
        </div>
      }
    >
      <div className="flex flex-col gap-3 text-sm">
        <p className="whitespace-pre-line">{c.diagnostico}</p>
        <ListaMecanismos items={c.mecanismos} />
        <div>
          <strong>Riesgos</strong>
          <ul className="list-disc pl-5">
            {claveDeTexto(c.riesgos).map(({ clave, item: r }) => (
              <li key={clave}>{r}</li>
            ))}
          </ul>
        </div>
        <div>
          <strong>Qué cambiaría el cuadro</strong>
          <ul className="list-disc pl-5">
            {claveDeTexto(c.que_cambiaria_el_cuadro).map(({ clave, item: r }) => (
              <li key={clave}>{r}</li>
            ))}
          </ul>
        </div>
        {c.brechas_de_datos.length > 0 ? (
          <p className="text-xs text-texto-2">
            Datos que faltaron: {c.brechas_de_datos.join(" · ")}
          </p>
        ) : null}
        {m.controles && m.controles.avisos.length > 0 ? (
          <Alerta variante="cautela" titulo="Controles de calidad">
            {m.controles.avisos.join(" ")}
          </Alerta>
        ) : null}
      </div>
    </Tarjeta>
  );
}

export function EstudioEconomico({ alHacerEstudio }: { alHacerEstudio: () => void }) {
  const q = useQuery({
    queryKey: ["observatorio", "estudio"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/observatorio/estudio")),
  });
  if (q.isLoading) return <Esqueleto className="h-64 w-full" />;
  const guardado = q.data?.estudio ?? null;
  if (!guardado) {
    return (
      <EstadoVacio
        icono="Sparkles"
        titulo="Todavía no hay un estudio económico"
        descripcion="Un economista profesional estudia actividad, precios, tasas, tipo de cambio, deuda, el mundo, los sectores y los instrumentos, y los integra con escenarios para 3, 6 y 12 meses. Tarda varios minutos."
        accion={
          <Boton variante="primario" icono="Sparkles" onClick={alHacerEstudio}>
            Hacer el estudio
          </Boton>
        }
      />
    );
  }
  const c = guardado.contenido as ContenidoEstudio;
  const s = c.sintesis ?? null;
  const proveedor = c.proveedores?.[0];
  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Estudio económico"
        accion={
          <Boton tamano="sm" variante="secundario" icono="Sparkles" onClick={alHacerEstudio}>
            Rehacer el estudio
          </Boton>
        }
      >
        <div className="flex flex-col gap-2 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <Chip tono={guardado.estado === "ok" ? "positivo" : "cautela"}>
              {guardado.estado === "ok" ? "Completo" : "Parcial"}
            </Chip>
            <span>{fechaCorta(guardado.fecha)}</span>
            {proveedor ? (
              <span className="text-texto-2">
                {proveedor.proveedor}
                {proveedor.modelo ? ` · ${proveedor.modelo}` : ""}
              </span>
            ) : null}
            {c.metricas?.marcas_citadas !== undefined ? (
              <span className="text-texto-2">{c.metricas.marcas_citadas} cifras citadas</span>
            ) : null}
          </div>
          {s ? (
            <p className="whitespace-pre-line">{s.tesis_central}</p>
          ) : (
            <Alerta variante="cautela">
              El economista jefe no pudo integrar los módulos; se muestran por separado.
            </Alerta>
          )}
        </div>
      </Tarjeta>

      {s ? (
        <>
          <Tarjeta titulo="Escenarios">
            <div className="grid gap-3 md:grid-cols-3">
              {ordenarEscenarios(s.escenarios).map((e) => (
                <div
                  key={e.nombre}
                  data-testid="escenario"
                  data-nombre={e.nombre}
                  className="rounded-md border border-borde p-3 text-sm"
                >
                  <div className="mb-1 flex items-center justify-between">
                    <strong className="capitalize">{e.nombre}</strong>
                    <Chip tono={e.verosimilitud === "mas_probable" ? "positivo" : "neutral"}>
                      {etiquetaVerosimilitud(e.verosimilitud)}
                    </Chip>
                  </div>
                  <p>{e.narrativa}</p>
                  <p className="mt-2 text-xs text-texto-2">
                    Se vería en: {e.disparadores.join(" · ")}
                  </p>
                </div>
              ))}
            </div>
          </Tarjeta>

          <Tarjeta titulo="Qué favorece a cada tipo de activo">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-texto-2">
                  <th className="py-1">Clase</th>
                  <th>3 meses</th>
                  <th>6 meses</th>
                  <th>12 meses</th>
                  <th>Por qué</th>
                </tr>
              </thead>
              <tbody>
                {s.por_clase.map((f) => (
                  <tr key={f.clase} className="border-t border-borde align-top">
                    <td className="py-1 pr-2">{etiquetaClase(f.clase)}</td>
                    {(
                      [
                        ["3 meses", f.h3],
                        ["6 meses", f.h6],
                        ["12 meses", f.h12],
                      ] as const
                    ).map(([plazo, e]) => (
                      <td key={plazo} className="pr-2">
                        <Chip tono={tonoEfecto(e)}>{etiquetaEfecto(e)}</Chip>
                      </td>
                    ))}
                    <td>{f.motivo}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Tarjeta>

          <Tarjeta titulo="Cómo se conectan los temas">
            <ListaMecanismos items={s.interacciones} />
          </Tarjeta>

          <Tarjeta titulo="Qué vigilar y límites del estudio">
            <div className="grid gap-3 text-sm md:grid-cols-2">
              <ul className="list-disc pl-5">
                {claveDeTexto(s.que_vigilar).map(({ clave, item: x }) => (
                  <li key={clave}>{x}</li>
                ))}
              </ul>
              <ul className="list-disc pl-5 text-texto-2">
                {claveDeTexto(s.limites).map(({ clave, item: x }) => (
                  <li key={clave}>{x}</li>
                ))}
              </ul>
            </div>
          </Tarjeta>
        </>
      ) : null}

      {c.revision && c.revision.objeciones.length > 0 ? (
        <Alerta variante="cautela" titulo="Objeciones del comité crítico">
          <ul className="list-disc pl-5">
            {conClaves(c.revision.objeciones, (o) => `${o.modulo}|${o.detalle}`).map(
              ({ clave, item: o }) => (
                <li key={clave}>
                  {o.modulo}: {o.detalle}
                </li>
              ),
            )}
          </ul>
        </Alerta>
      ) : null}
      {c.avisos && c.avisos.length > 0 ? (
        <Alerta variante="cautela" titulo="Avisos de calidad">
          <ul className="list-disc pl-5">
            {claveDeTexto(c.avisos).map(({ clave, item: a }) => (
              <li key={clave}>{a}</li>
            ))}
          </ul>
        </Alerta>
      ) : null}

      {(c.modulos ?? []).map((m) => (
        <Modulo key={m.id} m={m} />
      ))}
    </div>
  );
}
