import type { components } from "../api/esquema";
import { numero, porcentaje } from "../formato";
import {
  Alerta,
  Boton,
  Chip,
  EnlaceExterno,
  Esqueleto,
  Tarjeta,
  claveDeTexto,
  conClaves,
} from "../ui";

export type SeccionApi = components["schemas"]["SeccionAPI"];

const TITULO_SECCION: Record<string, string> = {
  resumen: "1. Resumen ejecutivo",
  argentina: "2. Panorama en Argentina",
  mundo: "3. Panorama internacional",
  propuesta: "4. Ajustes y evaluación de cartera",
  planes: "5. Explicación de los planes",
  que_vigilar: "6. Qué vigilar el próximo mes",
  costos: "7. Impacto de comisiones y costos",
  vision: "8. Visión económica",
};

function cuerpoSeccion(sec: SeccionApi) {
  const c = sec.contenido;
  if (!c) return null;

  if ("resumen" in c) {
    return (
      <div className="flex flex-col gap-2">
        <ul className="m-0 list-disc pl-5 text-cuerpo leading-6 text-texto">
          {claveDeTexto(c.resumen).map(({ clave, item }) => (
            <li key={clave}>{item}</li>
          ))}
        </ul>
        {c.por_que.length > 0 ? (
          <ul className="m-0 list-disc pl-5 text-sm text-texto-2">
            {claveDeTexto(c.por_que).map(({ clave, item }) => (
              <li key={clave}>{item}</li>
            ))}
          </ul>
        ) : null}
      </div>
    );
  }

  if ("mes" in c) {
    return (
      <div className="flex flex-col gap-2 text-cuerpo leading-6 text-texto">
        <p className="m-0">{c.mes}</p>
        {c.anio ? <p className="m-0 text-texto-2">{c.anio}</p> : null}
      </div>
    );
  }

  if ("que_vigilar" in c) {
    return (
      <ul className="m-0 list-disc pl-5 text-cuerpo leading-6 text-texto">
        {claveDeTexto(c.que_vigilar).map(({ clave, item: q }) => (
          <li key={clave}>{q}</li>
        ))}
      </ul>
    );
  }

  if ("parrafos" in c) {
    return (
      <div className="flex flex-col gap-2 text-cuerpo leading-6 text-texto">
        {claveDeTexto(c.parrafos).map(({ clave, item: p }) => (
          <p key={clave} className="m-0">
            {p}
          </p>
        ))}
      </div>
    );
  }

  if ("ajustes" in c) {
    return (
      <div className="flex flex-col gap-3 text-cuerpo leading-6">
        {c.veredicto ? (
          <div className="flex items-center gap-2 text-xs">
            <span className="text-texto-2">Revisión de riesgo:</span>
            <Chip tono={c.veredicto === "aprobar" ? "positivo" : "cautela"}>
              {c.veredicto === "aprobar" ? "Aprobada" : "Observada"}
            </Chip>
          </div>
        ) : null}
        {c.ajustes.length > 0 ? (
          <ul className="m-0 flex list-none flex-col divide-y divide-borde p-0 text-sm">
            {conClaves(c.ajustes, (a) => a.objetivo).map(({ clave, item: a }) => (
              <li key={clave} className="py-3 first:pt-0 last:pb-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-texto">{a.objetivo}</span>
                  <Chip tono="info">
                    {`${a.delta_pp_aplicado >= 0 ? "+" : ""}${porcentaje(a.delta_pp_aplicado, 1)}`}
                  </Chip>
                  {a.contradice_tesis ? <Chip tono="cautela">Contradice la tesis</Chip> : null}
                </div>
                <p className="m-0 mt-1 text-texto-2">{a.motivo}</p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="m-0 text-sm text-texto-2">
            Sin ajustes propuestos: la IA mantuvo la cartera por reglas.
          </p>
        )}
        {claveDeTexto(c.razonamiento).map(({ clave, item: r }) => (
          <p key={clave} className="m-0 text-texto">
            {r}
          </p>
        ))}
        {c.riesgos.length > 0 ? (
          <ul className="m-0 list-disc pl-5 text-sm text-texto-2">
            {claveDeTexto(c.riesgos).map(({ clave, item: r }) => (
              <li key={clave}>{r}</li>
            ))}
          </ul>
        ) : null}
        {c.objeciones.length > 0 ? (
          <ul className="m-0 list-disc pl-5 text-xs text-texto-3">
            {claveDeTexto(c.objeciones).map(({ clave, item: o }) => (
              <li key={clave}>Objeción: {o}</li>
            ))}
          </ul>
        ) : null}
        {c.recortes.length > 0 ? (
          <ul className="m-0 list-disc pl-5 text-xs text-texto-3">
            {claveDeTexto(c.recortes).map(({ clave, item: rec }) => (
              <li key={clave}>Recorte: {rec}</li>
            ))}
          </ul>
        ) : null}
      </div>
    );
  }

  if ("tesis" in c) {
    const tesis = (c.tesis ?? {}) as Record<string, unknown>;
    const panorama = (tesis.panorama ?? {}) as Record<string, unknown>;
    const ejes = Array.isArray(tesis.ejes) ? (tesis.ejes as Array<Record<string, unknown>>) : [];
    const escenarios = Array.isArray(tesis.escenarios)
      ? (tesis.escenarios as Array<Record<string, unknown>>)
      : [];
    const autocritica = typeof tesis.autocritica === "string" ? tesis.autocritica : "";
    return (
      <div className="flex flex-col gap-3 text-sm text-texto">
        {panorama.nacional || panorama.internacional ? (
          <div className="flex flex-col gap-2">
            {panorama.nacional ? (
              <p className="m-0">
                <strong>Argentina: </strong>
                {String(panorama.nacional)}
              </p>
            ) : null}
            {panorama.internacional ? (
              <p className="m-0 text-texto-2">
                <strong>Mundo: </strong>
                {String(panorama.internacional)}
              </p>
            ) : null}
          </div>
        ) : null}
        {ejes.length > 0 ? (
          <ul className="m-0 flex list-none flex-col gap-2 p-0">
            {conClaves(ejes.slice(0, 6), (e) => String(e.eje ?? "")).map(({ clave, item: e }) => (
              <li key={clave} className="flex flex-wrap items-center gap-2">
                <span className="font-medium text-texto">{String(e.eje ?? "")}</span>
                {e.estado ? <Chip tono="neutral">{String(e.estado)}</Chip> : null}
                {e.conviccion ? (
                  <Chip tono="info">{`convicción ${String(e.conviccion)}`}</Chip>
                ) : null}
                {e.lectura ? (
                  <span className="text-xs text-texto-2">{String(e.lectura)}</span>
                ) : null}
              </li>
            ))}
          </ul>
        ) : null}
        {escenarios.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {conClaves(escenarios, (esc) => String(esc.nombre ?? "")).map(
              ({ clave, item: esc }) => (
                <Chip key={clave} tono="neutral">
                  {`${String(esc.nombre ?? "")}: ${String(esc.verosimilitud ?? "")}`}
                </Chip>
              ),
            )}
          </div>
        ) : null}
        {autocritica ? <p className="m-0 text-xs text-texto-2">{autocritica}</p> : null}
        <div>
          <a
            href="/observatorio"
            className="text-xs font-medium text-acento no-underline hover:underline"
          >
            Ver detalle completo en Observatorio
          </a>
        </div>
      </div>
    );
  }

  return null;
}

export function SeccionInforme({
  seccion,
  alReintentar,
  incrustada = false,
}: {
  seccion: SeccionApi;
  alReintentar?: (nombre: SeccionApi["seccion"]) => void;
  /** Dentro de otra `Tarjeta`: sin marco propio, con un divisor arriba y encabezado de nivel 3. */
  incrustada?: boolean;
}) {
  const titulo = TITULO_SECCION[seccion.seccion] ?? seccion.seccion;
  const entradasFuentes = Object.entries(seccion.fuentes ?? {});

  const chipEstado =
    seccion.estado === "lista" ? (
      <Chip tono="positivo">Lista</Chip>
    ) : seccion.estado === "parcial" ? (
      <Chip tono="cautela">Parcial</Chip>
    ) : seccion.estado === "generando" ? (
      <Chip tono="info">Redactando</Chip>
    ) : seccion.estado === "fallida" ? (
      <Chip tono="negativo">No se pudo generar</Chip>
    ) : seccion.estado === "no_disponible" ? (
      <Chip tono="neutral" conIcono>
        Sin IA
      </Chip>
    ) : (
      <Chip tono="neutral" conIcono>
        Pendiente
      </Chip>
    );

  const pie =
    seccion.proveedor || seccion.costo_usd || seccion.duracion_ms ? (
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span>
          {[
            seccion.proveedor
              ? `IA: ${seccion.proveedor}${seccion.modelo ? ` (${seccion.modelo})` : ""}`
              : null,
            seccion.respaldo_de ? `Respaldo de ${seccion.respaldo_de}` : null,
            seccion.costo_usd ? `US$ ${numero(Number(seccion.costo_usd), 4)}` : null,
            seccion.duracion_ms ? `${(seccion.duracion_ms / 1000).toFixed(1)} s` : null,
          ]
            .filter(Boolean)
            .join(" · ")}
        </span>
        {entradasFuentes.length > 0 ? (
          <span className="flex flex-wrap gap-2">
            {entradasFuentes.map(([nombre, url]) => (
              <EnlaceExterno key={url + nombre} href={url}>
                {nombre}
              </EnlaceExterno>
            ))}
          </span>
        ) : null}
      </div>
    ) : undefined;

  const contenido = (
    <>
      {seccion.estado === "pendiente" || seccion.estado === "generando" ? (
        <div className="flex flex-col gap-2">
          <Esqueleto className="h-4 w-11/12" />
          <Esqueleto className="h-4 w-9/12" />
          <Esqueleto className="h-4 w-7/12" />
        </div>
      ) : seccion.estado === "fallida" ? (
        <Alerta
          variante="cautela"
          titulo="No se pudo generar esta sección"
          accion={
            alReintentar ? (
              <Boton
                variante="secundario"
                tamano="sm"
                icono="RefreshCw"
                onClick={() => alReintentar(seccion.seccion)}
              >
                Reintentar sección
              </Boton>
            ) : undefined
          }
        >
          {seccion.motivo ||
            "El proveedor no completó esta parte. El resto del informe sigue completo."}
        </Alerta>
      ) : seccion.estado === "no_disponible" ? (
        <p className="m-0 text-sm text-texto-2">
          {seccion.motivo || "Sin análisis con IA para esta corrida."}
        </p>
      ) : (
        cuerpoSeccion(seccion)
      )}
    </>
  );

  if (incrustada) {
    // Dentro de otra tarjeta («Análisis con IA»): sin marco ni fondo, separada de la anterior por un divisor.
    return (
      <section className="border-t border-borde pt-4 first:border-t-0 first:pt-0">
        <header className="mb-3 flex flex-wrap items-start justify-between gap-2">
          <h3 className="m-0 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto">
            {titulo}
          </h3>
          {chipEstado}
        </header>
        {contenido}
        {pie ? (
          <footer className="mt-3 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
            {pie}
          </footer>
        ) : null}
      </section>
    );
  }

  return (
    <Tarjeta titulo={titulo} accion={chipEstado} pie={pie} className="border-l-2 border-l-acento">
      {contenido}
    </Tarjeta>
  );
}
