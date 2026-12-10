import type { components } from "../api/esquema";
import { numero } from "../formato";
import { Alerta, Boton, Chip, EnlaceExterno, Esqueleto, Tarjeta } from "../ui";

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
        <ul className="m-0 list-disc pl-5 text-[15px] leading-[1.6] text-texto">
          {c.resumen.map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
        {c.por_que.length > 0 ? (
          <ul className="m-0 list-disc pl-5 text-sm text-texto-2">
            {c.por_que.map((item, i) => (
              <li key={i}>{item}</li>
            ))}
          </ul>
        ) : null}
      </div>
    );
  }

  if ("mes" in c) {
    return (
      <div className="flex flex-col gap-2 text-[15px] leading-[1.6] text-texto">
        <p className="m-0">{c.mes}</p>
        {c.anio ? <p className="m-0 text-texto-2">{c.anio}</p> : null}
      </div>
    );
  }

  if ("que_vigilar" in c) {
    return (
      <ul className="m-0 list-disc pl-5 text-[15px] leading-[1.6] text-texto">
        {c.que_vigilar.map((q, i) => (
          <li key={i}>{q}</li>
        ))}
      </ul>
    );
  }

  if ("parrafos" in c) {
    return (
      <div className="flex flex-col gap-2 text-[15px] leading-[1.6] text-texto">
        {c.parrafos.map((p, i) => (
          <p key={i} className="m-0">
            {p}
          </p>
        ))}
      </div>
    );
  }

  if ("ajustes" in c) {
    return (
      <div className="flex flex-col gap-2 text-[15px] leading-[1.6]">
        {c.razonamiento.map((r, i) => (
          <p key={i} className="m-0 text-texto">
            {r}
          </p>
        ))}
        {c.riesgos.length > 0 ? (
          <ul className="m-0 list-disc pl-5 text-sm text-texto-2">
            {c.riesgos.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        ) : null}
      </div>
    );
  }

  return null;
}

export function SeccionInforme({
  seccion,
  alReintentar,
}: {
  seccion: SeccionApi;
  alReintentar?: (nombre: SeccionApi["seccion"]) => void;
}) {
  const titulo = TITULO_SECCION[seccion.seccion] ?? seccion.seccion;
  const entradasFuentes = Object.entries(seccion.fuentes ?? {});

  const chipEstado =
    seccion.estado === "lista" ? (
      <Chip tono="positivo" conIcono>
        Lista
      </Chip>
    ) : seccion.estado === "generando" ? (
      <Chip tono="info">Redactando</Chip>
    ) : seccion.estado === "fallida" ? (
      <Chip tono="negativo" conIcono>
        No se pudo generar
      </Chip>
    ) : seccion.estado === "no_disponible" ? (
      <Chip tono="neutral">Sin IA</Chip>
    ) : (
      <Chip tono="neutral">Pendiente</Chip>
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

  return (
    <Tarjeta titulo={titulo} accion={chipEstado} pie={pie} className="border-l-2 border-l-acento">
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
    </Tarjeta>
  );
}
