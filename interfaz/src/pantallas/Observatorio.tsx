import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { ErrorApi } from "../api/errores";
import { fechaCorta } from "../formato";
import { useAnalisisInforme, useUltimoInforme } from "../funciones/informe";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import { PanelGenerarInforme } from "./PanelGenerarInforme";
import { DialogoLecturaIA } from "./observatorio/DialogoLecturaIA";
import { EstudioEconomico } from "./observatorio/EstudioEconomico";
import { etiquetaVerosimilitud, ordenarEscenarios } from "./observatorio/etiquetas";
import {
  Alerta,
  avisar,
  Boton,
  Campo,
  Chip,
  Dialogo,
  EnlaceExterno,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Pestanas,
  Selector,
  Tarjeta,
} from "../ui";

type Hecho = {
  codigo: string;
  afirmacion: string;
  confianza: "baja" | "media" | "alta";
  fuentes_distintas: number;
  citas: {
    doc: string;
    fuente: string;
    oficial: boolean;
    fecha: string | null;
    titulo: string;
    url: string | null;
    texto: string;
  }[];
};

function TonoResultado({ resultado }: { resultado: string }) {
  const tono =
    resultado === "cumplida"
      ? "positivo"
      : resultado === "no_cumplida"
        ? "negativo"
        : resultado === "sin_datos"
          ? "cautela"
          : "neutral";
  const etiquetas: Record<string, string> = {
    cumplida: "Cumplida",
    no_cumplida: "No cumplida",
    sin_datos: "Sin datos",
    pendiente: "Pendiente",
  };
  return <Chip tono={tono}>{etiquetas[resultado] ?? resultado}</Chip>;
}

function NotaDeHecho({ hecho, alCerrar }: { hecho: Hecho | null; alCerrar: () => void }) {
  return (
    <Dialogo
      abierto={hecho !== null}
      alCerrar={alCerrar}
      titulo="Nota de hecho"
      descripcion={hecho?.afirmacion}
    >
      {hecho ? (
        <div className="flex flex-col gap-3">
          <div className="flex items-center gap-2 text-xs text-texto-2">
            <Chip tono="info">Confianza {hecho.confianza}</Chip>
            <span>{hecho.fuentes_distintas} fuente(s) distinta(s)</span>
          </div>
          <ul className="flex flex-col gap-2">
            {hecho.citas.map((c, i) => (
              <li
                key={`${c.doc}-${i}`}
                className="rounded-[var(--radio-md)] border border-borde p-3 text-xs"
              >
                <p className="m-0 italic text-texto">“{c.texto}”</p>
                <div className="mt-2 flex items-center gap-2 text-texto-2">
                  <span>
                    {c.fuente} {c.oficial ? <Chip tono="info">Oficial</Chip> : null}
                  </span>
                  <span>{fechaCorta(c.fecha)}</span>
                  {c.url ? <EnlaceExterno href={c.url}>Ver fuente</EnlaceExterno> : null}
                </div>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </Dialogo>
  );
}

function TabHoy({ alAbrirIA }: { alAbrirIA: () => void }) {
  const [enfriamientoMsg, setEnfriamientoMsg] = useState<string | null>(null);
  const estadoQuery = useQuery({
    queryKey: ["observatorio", "estado"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/observatorio/estado")),
  });
  const historiasQuery = useQuery({
    queryKey: ["observatorio", "historias"],
    queryFn: async () =>
      extraerDatos(await api.GET("/api/v1/observatorio/historias", { params: { query: {} } })),
  });
  const qc = useQueryClient();
  const { seguirTrabajo } = useTrabajoEnCurso();

  const actualizar = useMutation({
    mutationFn: async (completo: boolean) =>
      extraerDatos(await api.POST("/api/v1/observatorio/ingesta", { body: { completo } })),
    onSuccess: (resp) => {
      setEnfriamientoMsg(null);
      seguirTrabajo(resp.trabajo_id, { titulo: "Actualizando noticias" });
      void qc.invalidateQueries({ queryKey: ["observatorio"] });
    },
    onError: (err) => {
      if (err instanceof ErrorApi && err.codigo === "observatorio_ingesta_reciente") {
        setEnfriamientoMsg(err.message);
        avisar.info(err.message);
        return;
      }
      avisar.error(err instanceof Error ? err.message : "No pudimos actualizar las noticias.");
    },
  });

  if (estadoQuery.isLoading) return <Esqueleto className="h-48 w-full" />;
  if (estadoQuery.isError) {
    return (
      <EstadoError error={estadoQuery.error} alReintentar={() => void estadoQuery.refetch()} />
    );
  }
  const estado = estadoQuery.data;
  if (!estado) return null;
  const historias = historiasQuery.data ?? [];
  const fallasFuentes = Object.entries(estado.salud ?? {}).filter(
    ([, s]) => Boolean(s) && s.ok === false,
  );

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Estado del Observatorio"
        accion={
          <div className="flex flex-wrap items-center gap-2">
            <Boton tamano="sm" variante="secundario" icono="Sparkles" onClick={alAbrirIA}>
              Analizar con IA
            </Boton>
            <Boton
              tamano="sm"
              onClick={() => actualizar.mutate(false)}
              disabled={actualizar.isPending || estado.ingesta_en_curso}
            >
              Actualizar noticias
            </Boton>
          </div>
        }
      >
        <div className="flex flex-wrap gap-4 text-sm">
          <div>
            <p className="m-0 text-xs text-texto-2">Última actualización</p>
            <p className="m-0 font-medium text-texto">
              {estado.ultima_ingesta ? fechaCorta(estado.ultima_ingesta) : "Sin dato"}
            </p>
          </div>
          <div>
            <p className="m-0 text-xs text-texto-2">Fuentes activas</p>
            <p className="m-0 font-medium text-texto">{estado.fuentes_activas}</p>
          </div>
          <div>
            <p className="m-0 text-xs text-texto-2">Documentos del período</p>
            <p className="m-0 font-medium text-texto">{estado.documentos_del_periodo}</p>
          </div>
          <div>
            <p className="m-0 text-xs text-texto-2">Tamaño guardado</p>
            <p className="m-0 font-medium text-texto">
              {estado.tamano_mb !== null ? `${estado.tamano_mb} MB` : "Sin dato"}
            </p>
          </div>
        </div>
        {enfriamientoMsg ? (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-[var(--radio-md)] border border-borde bg-hundido p-3 text-xs text-texto-2">
            <span>{enfriamientoMsg}</span>
            <Boton
              tamano="sm"
              variante="primario"
              disabled={actualizar.isPending}
              onClick={() => actualizar.mutate(true)}
            >
              Forzar actualización
            </Boton>
          </div>
        ) : null}
        {fallasFuentes.length > 0 ? (
          <Alerta
            variante="cautela"
            titulo="Algunas fuentes fallaron en la última actualización"
            className="mt-3"
          >
            {fallasFuentes
              .map(([fid, s]) => `${fid}${s.detalle ? `: ${String(s.detalle)}` : ""}`)
              .join(" · ")}
          </Alerta>
        ) : null}
      </Tarjeta>

      <Tarjeta titulo="Historias recientes">
        {historiasQuery.isLoading ? (
          <Esqueleto className="h-24 w-full" />
        ) : historiasQuery.isError ? (
          <EstadoError
            error={historiasQuery.error}
            alReintentar={() => void historiasQuery.refetch()}
          />
        ) : historias.length === 0 ? (
          <EstadoVacio
            icono="Newspaper"
            titulo={
              estado.documentos_del_periodo > 0
                ? "Hay documentos guardados sin historias agrupadas"
                : "Todavía no hay noticias"
            }
            descripcion={
              estado.documentos_del_periodo > 0
                ? "Se descargaron documentos recientes, pero ninguno alcanzó el umbral de clasificación por eje."
                : "Tocá Actualizar noticias para traer las últimas novedades."
            }
          />
        ) : (
          <ul className="flex flex-col gap-2">
            {historias.map((h, i) => (
              <li
                key={`${h.eje}-${i}`}
                className="flex items-center justify-between gap-2 border-b border-borde pb-2 text-sm last:border-0"
              >
                <div>
                  <p className="m-0 text-texto">{h.titulo}</p>
                  <p className="m-0 text-xs text-texto-2">
                    {h.eje} · {h.fuentes_unicas} fuente(s) · {fechaCorta(h.ultima_fecha)}
                  </p>
                </div>
                {h.oficial ? <Chip tono="info">Oficial</Chip> : null}
              </li>
            ))}
          </ul>
        )}
      </Tarjeta>
    </div>
  );
}

function TabVision({
  alAbrirIA,
  corridaActualId,
  analisisVersion,
}: {
  alAbrirIA: () => void;
  corridaActualId: number | null;
  analisisVersion: number | null;
}) {
  const [hechoAbierto, setHechoAbierto] = useState<Hecho | null>(null);
  const tesisQuery = useQuery({
    queryKey: ["observatorio", "tesis"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/observatorio/tesis")),
    retry: false,
  });
  const estadoQuery = useQuery({
    queryKey: ["observatorio", "estado"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/observatorio/estado")),
  });
  const analisisQuery = useAnalisisInforme(corridaActualId, analisisVersion);

  if (tesisQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (tesisQuery.isError) {
    const secVision = analisisQuery.data?.secciones.find((s) => s.seccion === "vision");
    const docsPeriodo = estadoQuery.data?.documentos_del_periodo ?? null;
    const sinDocs = docsPeriodo === 0;
    const titulo =
      secVision?.estado === "fallida" && !sinDocs
        ? "La lectura económica de la IA falló"
        : "Todavía no hay una lectura de la IA";
    const descripcion = sinDocs
      ? "Primero actualizá noticias en la pestaña Hoy (o generá Todo en el panel de análisis) para descargar comunicados y luego corré la lectura con IA."
      : secVision?.motivo
        ? `Motivo registrado en el último análisis: ${secVision.motivo}`
        : "Generá un análisis con IA después de actualizar noticias para construir la tesis y sus escenarios.";

    return (
      <div className="flex flex-col gap-3">
        {secVision?.motivo && !sinDocs ? (
          <Alerta
            variante={secVision.estado === "fallida" ? "peligro" : "cautela"}
            titulo={
              secVision.estado === "fallida"
                ? "No se pudo completar la Visión económica"
                : "Visión económica sin hechos verificados"
            }
          >
            {secVision.motivo}
          </Alerta>
        ) : null}
        <EstadoVacio
          icono="Sparkles"
          titulo={titulo}
          descripcion={descripcion}
          accion={
            <Boton variante="primario" icono="Sparkles" onClick={alAbrirIA}>
              Generar análisis con IA
            </Boton>
          }
        />
      </div>
    );
  }
  const tesis = tesisQuery.data;
  if (!tesis) return null;
  const hechosPorCodigo = new Map(tesis.hechos.map((h) => [h.codigo, h]));

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Panorama"
        subtitulo={fechaCorta(tesis.fecha)}
        accion={
          <Boton tamano="sm" variante="secundario" icono="Sparkles" onClick={alAbrirIA}>
            Actualizar lectura IA
          </Boton>
        }
      >
        <p className="m-0 text-sm text-texto">
          <strong>Argentina: </strong>
          {tesis.panorama.nacional}
        </p>
        <p className="m-0 mt-2 text-sm text-texto">
          <strong>Mundo: </strong>
          {tesis.panorama.internacional}
        </p>
      </Tarjeta>

      <Tarjeta titulo="Lectura por eje">
        <ul className="flex flex-col gap-3">
          {tesis.ejes.map((e) => (
            <li key={e.eje} className="border-b border-borde pb-3 last:border-0">
              <div className="flex items-center gap-2">
                <span className="font-medium text-texto">{e.eje}</span>
                <Chip
                  tono={
                    e.estado === "mejora"
                      ? "positivo"
                      : e.estado === "empeora"
                        ? "negativo"
                        : "neutral"
                  }
                >
                  {e.estado}
                </Chip>
                <Chip tono="info">convicción {e.conviccion}</Chip>
              </div>
              <p className="m-0 mt-1 text-sm text-texto-2">{e.lectura}</p>
            </li>
          ))}
        </ul>
      </Tarjeta>

      <Tarjeta titulo="Hechos citados">
        <ul className="flex flex-wrap gap-2">
          {tesis.hechos.map((h) => (
            <li key={h.codigo}>
              <button
                type="button"
                onClick={() => setHechoAbierto(hechosPorCodigo.get(h.codigo) ?? null)}
                className="cursor-pointer rounded-[var(--radio-pill)] border border-borde bg-superficie px-3 py-1 text-xs text-texto hover:bg-elevado"
              >
                [{h.codigo}] {h.afirmacion.slice(0, 60)}
                {h.afirmacion.length > 60 ? "…" : ""}
              </button>
            </li>
          ))}
        </ul>
      </Tarjeta>

      <Tarjeta titulo="Autocrítica">
        <p className="m-0 text-sm text-texto-2">{tesis.autocritica}</p>
      </Tarjeta>

      <NotaDeHecho hecho={hechoAbierto} alCerrar={() => setHechoAbierto(null)} />
    </div>
  );
}

function TabEscenarios({ alRehacer }: { alRehacer: (() => void) | null }) {
  const tesisQuery = useQuery({
    queryKey: ["observatorio", "tesis"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/observatorio/tesis")),
    retry: false,
  });
  const senalesQuery = useQuery({
    queryKey: ["observatorio", "senales"],
    queryFn: async () =>
      extraerDatos(await api.GET("/api/v1/observatorio/senales", { params: { query: {} } })),
  });
  const aciertosQuery = useQuery({
    queryKey: ["observatorio", "aciertos"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/observatorio/aciertos")),
  });

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Escenarios"
        accion={
          alRehacer ? (
            <Boton tamano="sm" variante="secundario" icono="Sparkles" onClick={alRehacer}>
              Rehacer escenarios
            </Boton>
          ) : null
        }
      >
        {tesisQuery.isLoading ? (
          <Esqueleto className="h-32 w-full" />
        ) : tesisQuery.isError ? (
          <EstadoVacio
            icono="Sparkles"
            titulo="Sin escenarios todavía"
            descripcion="Se generan junto con la lectura de la IA."
          />
        ) : (
          <div className="flex flex-col gap-3">
            {ordenarEscenarios(tesisQuery.data?.escenarios ?? []).map((esc) => (
              <div key={esc.nombre} className="border-b border-borde pb-3 last:border-0">
                <div className="flex items-center gap-2">
                  <span className="font-medium capitalize text-texto">{esc.nombre}</span>
                  <Chip tono="neutral">{etiquetaVerosimilitud(esc.verosimilitud)}</Chip>
                </div>
                <p className="m-0 mt-1 text-sm text-texto-2">{esc.narrativa}</p>
              </div>
            ))}
          </div>
        )}
      </Tarjeta>

      <Tarjeta titulo="Señales a seguir">
        {senalesQuery.isLoading ? (
          <Esqueleto className="h-32 w-full" />
        ) : senalesQuery.isError ? (
          <EstadoError
            error={senalesQuery.error}
            alReintentar={() => void senalesQuery.refetch()}
          />
        ) : (senalesQuery.data ?? []).length === 0 ? (
          <EstadoVacio
            icono="Newspaper"
            titulo="Sin señales todavía"
            descripcion="Van a aparecer con la próxima lectura de la IA."
          />
        ) : (
          <ul className="flex flex-col gap-2">
            {(senalesQuery.data ?? []).map((s) => (
              <li
                key={s.id}
                className="flex items-center justify-between gap-2 border-b border-borde pb-2 text-sm last:border-0"
              >
                <div>
                  <p className="m-0 text-texto">{s.descripcion}</p>
                  <p className="m-0 text-xs text-texto-2">
                    {s.serie} {s.condicion} ({s.magnitud}) · vence {fechaCorta(s.vence)}
                  </p>
                </div>
                <TonoResultado resultado={s.resultado} />
              </li>
            ))}
          </ul>
        )}
      </Tarjeta>

      <Tarjeta titulo="Tablero de aciertos">
        {aciertosQuery.isLoading ? (
          <Esqueleto className="h-20 w-full" />
        ) : aciertosQuery.isError ? (
          <EstadoError
            error={aciertosQuery.error}
            alReintentar={() => void aciertosQuery.refetch()}
          />
        ) : aciertosQuery.data?.pocas_observaciones !== false ? (
          <EstadoVacio
            icono="Newspaper"
            titulo="Todavía pocas observaciones"
            descripcion="Hacen falta más señales evaluadas para mostrar un tablero confiable."
          />
        ) : (
          <div className="flex flex-wrap gap-4 text-sm">
            {Object.entries(aciertosQuery.data.por_escenario ?? {}).map(([esc, r]) => (
              <div key={esc}>
                <p className="m-0 text-xs text-texto-2 capitalize">{esc}</p>
                <p className="m-0 font-medium text-texto">
                  {r.cumplidas}/{r.evaluadas}
                </p>
              </div>
            ))}
            {aciertosQuery.data.escenario_mas_parecido ? (
              <Chip tono="info">Más parecido: {aciertosQuery.data.escenario_mas_parecido}</Chip>
            ) : null}
          </div>
        )}
      </Tarjeta>
    </div>
  );
}

function TabAgenda() {
  const agendaQuery = useQuery({
    queryKey: ["observatorio", "agenda"],
    queryFn: async () =>
      extraerDatos(await api.GET("/api/v1/observatorio/agenda", { params: { query: {} } })),
  });

  if (agendaQuery.isLoading) return <Esqueleto className="h-48 w-full" />;
  if (agendaQuery.isError) {
    return (
      <EstadoError error={agendaQuery.error} alReintentar={() => void agendaQuery.refetch()} />
    );
  }
  const agenda = agendaQuery.data ?? [];
  if (agenda.length === 0) {
    return (
      <EstadoVacio
        icono="Newspaper"
        titulo="Sin eventos próximos"
        descripcion="No hay eventos agendados por ahora."
      />
    );
  }
  return (
    <Tarjeta titulo="Agenda económica">
      <ul className="flex flex-col gap-2">
        {agenda.map((ev, i) => (
          <li
            key={`${ev.fecha}-${i}`}
            className="flex items-center justify-between gap-2 border-b border-borde pb-2 text-sm last:border-0"
          >
            <div>
              <p className="m-0 text-texto">{ev.titulo}</p>
              <p className="m-0 text-xs text-texto-2">
                {ev.eje} · {ev.fuente}
              </p>
            </div>
            <Chip tono="neutral">{fechaCorta(ev.fecha)}</Chip>
          </li>
        ))}
      </ul>
    </Tarjeta>
  );
}

function TabHistorial() {
  const historialQuery = useQuery({
    queryKey: ["observatorio", "tesis-historial"],
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/observatorio/tesis/historial", { params: { query: {} } }),
      ),
  });

  if (historialQuery.isLoading) return <Esqueleto className="h-48 w-full" />;
  if (historialQuery.isError) {
    return (
      <EstadoError
        error={historialQuery.error}
        alReintentar={() => void historialQuery.refetch()}
      />
    );
  }
  const historial = historialQuery.data ?? [];
  if (historial.length === 0) {
    return (
      <EstadoVacio
        icono="Newspaper"
        titulo="Sin historial todavía"
        descripcion="Cuando haya más de una lectura de la IA, va a quedar guardado acá."
      />
    );
  }
  return (
    <Tarjeta titulo="Historial de lecturas de la IA">
      <ul className="flex flex-col gap-3">
        {historial.map((r) => (
          <li key={r.id} className="border-b border-borde pb-3 last:border-0">
            <p className="m-0 text-sm font-medium text-texto">
              Corrida #{r.corrida_id} · {fechaCorta(r.fecha)}
            </p>
            <div className="mt-1 flex flex-wrap gap-2">
              {r.mapa_ejes.map((e, i) => (
                <Chip
                  key={`${e.eje}-${i}`}
                  tono={
                    e.estado === "mejora"
                      ? "positivo"
                      : e.estado === "empeora"
                        ? "negativo"
                        : "neutral"
                  }
                >
                  {e.eje}: {e.estado}
                </Chip>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </Tarjeta>
  );
}

function TabFuentes() {
  const qc = useQueryClient();
  const [nombre, setNombre] = useState("");
  const [url, setUrl] = useState("");
  const [ambito, setAmbito] = useState<"nacional" | "internacional">("nacional");

  const fuentesQuery = useQuery({
    queryKey: ["observatorio", "fuentes"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/observatorio/fuentes")),
  });

  const activar = useMutation({
    mutationFn: async ({ id, activa }: { id: string; activa: boolean }) =>
      extraerDatos(
        await api.PATCH("/api/v1/observatorio/fuentes/{fuente_id}", {
          params: { path: { fuente_id: id } },
          body: { activa },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["observatorio", "fuentes"] }),
    onError: (err) =>
      avisar.error(err instanceof Error ? err.message : "No pudimos cambiar la fuente."),
  });

  const agregar = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.POST("/api/v1/observatorio/fuentes", {
          body: { nombre, url, ambito, idioma: "es" },
        }),
      ),
    onSuccess: () => {
      avisar.exito("Fuente agregada. Queda inactiva hasta que la actives.");
      setNombre("");
      setUrl("");
      void qc.invalidateQueries({ queryKey: ["observatorio", "fuentes"] });
    },
    onError: (err) =>
      avisar.error(
        err instanceof Error
          ? err.message
          : "Esa dirección no es un RSS público válido (tiene que ser https y de un sitio público).",
      ),
  });

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta titulo="Fuentes de noticias">
        {fuentesQuery.isLoading ? (
          <Esqueleto className="h-48 w-full" />
        ) : fuentesQuery.isError ? (
          <EstadoError
            error={fuentesQuery.error}
            alReintentar={() => void fuentesQuery.refetch()}
          />
        ) : (
          <ul className="flex flex-col gap-2">
            {(fuentesQuery.data ?? []).map((f) => (
              <li
                key={f.id}
                className="flex items-center justify-between gap-2 border-b border-borde pb-2 text-sm last:border-0"
              >
                <div>
                  <p className="m-0 text-texto">
                    {f.nombre} {f.oficial ? <Chip tono="info">Oficial</Chip> : null}{" "}
                    {f.propia ? <Chip tono="neutral">propia</Chip> : null}
                  </p>
                  <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-texto-2">
                    <span>{f.ambito}</span>
                    {f.salud?.ultimo_ok ? (
                      <Chip tono="positivo">OK {fechaCorta(f.salud.ultimo_ok)}</Chip>
                    ) : f.salud?.ultimo_error ? (
                      <Chip tono="negativo">Error {fechaCorta(f.salud.ultimo_error)}</Chip>
                    ) : null}
                  </div>
                </div>
                <Boton
                  tamano="sm"
                  variante={f.activa ? "secundario" : "primario"}
                  disabled={activar.isPending || (!f.activa && f.url === null)}
                  onClick={() => activar.mutate({ id: f.id, activa: !f.activa })}
                >
                  {f.activa ? "Desactivar" : "Activar"}
                </Boton>
              </li>
            ))}
          </ul>
        )}
      </Tarjeta>

      <Tarjeta titulo="Agregar una fuente propia">
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            agregar.mutate();
          }}
        >
          <Campo
            etiqueta="Nombre"
            value={nombre}
            onChange={(e) => setNombre(e.target.value)}
            required
          />
          <Campo
            etiqueta="Dirección (https, RSS)"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://ejemplo.com/rss"
            required
          />
          <Selector
            etiqueta="Ámbito"
            valor={ambito}
            alCambiar={(v) => setAmbito(v as "nacional" | "internacional")}
            opciones={[
              { valor: "nacional", etiqueta: "Nacional" },
              { valor: "internacional", etiqueta: "Internacional" },
            ]}
          />
          <Boton type="submit" disabled={agregar.isPending}>
            Agregar
          </Boton>
        </form>
      </Tarjeta>
    </div>
  );
}

export type PestanaObservatorio =
  "hoy" | "vision" | "escenarios" | "estudio" | "agenda" | "historial" | "fuentes";

export interface PropiedadesObservatorio {
  pestana?: PestanaObservatorio;
  ocultarBarraPestanas?: boolean;
}

export default function Observatorio({
  pestana,
  ocultarBarraPestanas = false,
}: PropiedadesObservatorio = {}) {
  const [panelAbierto, setPanelAbierto] = useState(false);
  const [dialogoLectura, setDialogoLectura] = useState<"vision" | "escenarios" | "estudio" | null>(
    null,
  );
  const { seguirTrabajo } = useTrabajoEnCurso();
  const infQuery = useUltimoInforme();
  const corridaActualId = infQuery.data?.corrida ?? null;
  const analisisVersion = infQuery.data?.analisis?.version ?? null;
  const abrirIA = () => setPanelAbierto(true);
  // Con una corrida a la vista se rehace solo la lectura (con el motor a elección);
  // sin corrida, el panel completo genera todo desde cero.
  const abrirLectura = (superficie: "vision" | "escenarios") =>
    corridaActualId ? setDialogoLectura(superficie) : setPanelAbierto(true);

  const listaPestanas = [
    { valor: "hoy", etiqueta: "Hoy", contenido: <TabHoy alAbrirIA={abrirIA} /> },
    {
      valor: "vision",
      etiqueta: "Visión de la IA",
      contenido: (
        <TabVision
          alAbrirIA={() => abrirLectura("vision")}
          corridaActualId={corridaActualId}
          analisisVersion={analisisVersion}
        />
      ),
    },
    {
      valor: "escenarios",
      etiqueta: "Escenarios y señales",
      contenido: (
        <TabEscenarios alRehacer={corridaActualId ? () => abrirLectura("escenarios") : null} />
      ),
    },
    {
      valor: "estudio",
      etiqueta: "Estudio económico",
      contenido: <EstudioEconomico alHacerEstudio={() => setDialogoLectura("estudio")} />,
    },
    { valor: "agenda", etiqueta: "Agenda", contenido: <TabAgenda /> },
    { valor: "historial", etiqueta: "Historial", contenido: <TabHistorial /> },
    { valor: "fuentes", etiqueta: "Fuentes", contenido: <TabFuentes /> },
  ];

  const tabActiva =
    listaPestanas.find((p) => p.valor === pestana)?.contenido ??
    listaPestanas[0]?.contenido ??
    null;

  return (
    <>
      {ocultarBarraPestanas ? (
        tabActiva
      ) : (
        <Pestanas valorPorDefecto={pestana ?? "hoy"} pestanas={listaPestanas} />
      )}
      {dialogoLectura && (dialogoLectura === "estudio" || corridaActualId) ? (
        <DialogoLecturaIA
          abierto
          alCerrar={() => setDialogoLectura(null)}
          superficie={dialogoLectura}
          corridaId={corridaActualId ?? undefined}
          alLanzado={(id) =>
            dialogoLectura === "estudio"
              ? seguirTrabajo(id, { titulo: "Estudio económico", total: 11 })
              : seguirTrabajo(id, { titulo: "Lectura del Observatorio", total: 4 })
          }
        />
      ) : null}
      {panelAbierto ? (
        <PanelGenerarInforme
          abierto={panelAbierto}
          alCerrar={() => setPanelAbierto(false)}
          corridaActualId={corridaActualId}
          modoInicial={corridaActualId ? "solo_ia" : "todo"}
          usarIAInicial
        />
      ) : null}
    </>
  );
}
