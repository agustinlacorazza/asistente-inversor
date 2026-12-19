import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { suscribirEventosTrabajo, type EventoTrabajo } from "../api/eventos";
import { useMotorIA } from "../funciones/motorIA";
import { TEXTOS } from "../textos";
import { Alerta, Boton, Chip, Globo, Icono, Tarjeta } from "../ui";
import { nombreProveedor } from "./EstadoProveedorIA";
import { LineaTiempoIA, type EtapaLineaTiempoApi } from "./LineaTiempoIA";
import { SelectorMotorIA } from "./SelectorMotorIA";

const ORDEN_ETAPAS: ReadonlyArray<{
  id: "leyendo_corrida" | "pensando" | "verificando_cifras";
  etiqueta: string;
}> = [
  { id: "leyendo_corrida", etiqueta: TEXTOS.consultasIA.etapas.leyendo_corrida },
  { id: "pensando", etiqueta: TEXTOS.consultasIA.etapas.pensando },
  { id: "verificando_cifras", etiqueta: TEXTOS.consultasIA.etapas.verificando_cifras },
];

function etapasIniciales(): EtapaLineaTiempoApi[] {
  return ORDEN_ETAPAS.map((et, i) => ({
    id: et.id,
    etiqueta: et.etiqueta,
    orden: i + 1,
    estado: i === 0 ? "en_curso" : "pendiente",
    pasos_hechos: 0,
    pasos_totales: 1,
    duracion_estimada_s: 3,
    duracion_real_ms: null,
  }));
}

export function PreguntaleIA({
  corridaId,
  analisisVersion,
}: {
  corridaId: number;
  analisisVersion?: number | null;
}) {
  const qc = useQueryClient();
  const [texto, setTexto] = useState("");
  const [errorLinea, setErrorLinea] = useState<string | null>(null);
  const [trabajoActivo, setTrabajoActivo] = useState<{
    trabajoId: string;
    consultaId: number;
    etapas: EtapaLineaTiempoApi[];
  } | null>(null);
  const cerrarSseRef = useRef<(() => void) | null>(null);

  const { motor, elegirMotor, respaldoExterno, setRespaldoExterno } = useMotorIA("consulta");
  const [eligiendoMotor, setEligiendoMotor] = useState(false);

  const consultasQuery = useQuery({
    queryKey: ["decidir", "consultas", corridaId, motor ?? "auto"],
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/decidir/consultas", {
          params: { query: { corrida_id: corridaId, proveedor: motor ?? undefined } },
        }),
      ),
    retry: false,
  });

  useEffect(() => {
    return () => {
      cerrarSseRef.current?.();
      cerrarSseRef.current = null;
    };
  }, []);

  const seguirTrabajoConsulta = (trabajoId: string, consultaId: number) => {
    cerrarSseRef.current?.();
    setTrabajoActivo({ trabajoId, consultaId, etapas: etapasIniciales() });

    const desconectar = suscribirEventosTrabajo(trabajoId, {
      alEvento: (ev: EventoTrabajo) => {
        if (ev.tipo === "paso") {
          const estadoEv = String((ev.datos as Record<string, unknown>)?.estado ?? "");
          setTrabajoActivo((prev) => {
            if (!prev || prev.trabajoId !== trabajoId) return prev;
            const etapasAct = prev.etapas.map((et) => {
              if (et.id !== ev.paso) return et;
              const nuevoEstado: EtapaLineaTiempoApi["estado"] =
                estadoEv === "empieza"
                  ? "en_curso"
                  : estadoEv === "termina"
                    ? "hecha"
                    : estadoEv === "fallido"
                      ? "fallida"
                      : et.estado;
              return {
                ...et,
                estado: nuevoEstado,
                pasos_hechos: nuevoEstado === "hecha" ? 1 : 0,
              };
            });
            return { ...prev, etapas: etapasAct };
          });
        } else if (ev.tipo === "propuesta_lista") {
          void qc.invalidateQueries({ queryKey: ["decidir"] });
        }
      },
      alTerminar: () => {
        setTrabajoActivo(null);
        cerrarSseRef.current = null;
        void qc.invalidateQueries({ queryKey: ["decidir"] });
        void qc.invalidateQueries({ queryKey: ["ia", "calidad"] });
      },
      alError: () => {
        setTrabajoActivo(null);
        cerrarSseRef.current = null;
        void qc.invalidateQueries({ queryKey: ["decidir"] });
      },
    });
    cerrarSseRef.current = desconectar;
  };

  const enviarMut = useMutation({
    mutationFn: async (entrada: { chip?: string; pregunta: string }) =>
      extraerDatos(
        await api.POST("/api/v1/decidir/consultas", {
          body: {
            corrida_id: corridaId,
            analisis_version: analisisVersion ?? undefined,
            chip: entrada.chip,
            pregunta: entrada.pregunta,
            proveedor: motor ?? undefined,
            permitir_respaldo_externo: motor === "local" ? respaldoExterno : false,
          },
        }),
      ),
    onMutate: () => {
      setErrorLinea(null);
    },
    onSuccess: (resp) => {
      setTexto("");
      seguirTrabajoConsulta(resp.trabajo_id, resp.consulta_id);
      void qc.invalidateQueries({ queryKey: ["decidir", "consultas", corridaId] });
    },
    onError: (err) => {
      setErrorLinea(err instanceof Error ? err.message : "No pudimos enviar la consulta.");
    },
  });

  const cancelarConsulta = async () => {
    if (!trabajoActivo) return;
    try {
      await api.POST("/api/v1/trabajos/{trabajo_id}/cancelacion", {
        params: { path: { trabajo_id: trabajoActivo.trabajoId } },
      });
    } catch {
      // Si ya cerró, actualizamos la vista igual
    } finally {
      cerrarSseRef.current?.();
      cerrarSseRef.current = null;
      setTrabajoActivo(null);
      void qc.invalidateQueries({ queryKey: ["decidir"] });
    }
  };

  const datos = consultasQuery.data;
  const chips = (datos?.chips ?? []).slice(0, 5);
  const estimacion = datos?.estimacion;
  const topeAgotado = Boolean(estimacion?.tope_agotado);
  const topeTexto = estimacion?.tope_mensual_usd?.replace(".", ",") ?? "10,00";
  const ultimaLista = datos?.consultas.find((c) => c.estado === "lista");

  const enviarLibre = () => {
    const limpio = texto.trim();
    if (!limpio || topeAgotado || enviarMut.isPending || trabajoActivo) return;
    enviarMut.mutate({ pregunta: limpio });
  };

  const botonEnviar = (
    <Boton
      variante="secundario"
      tamano="sm"
      disabled={topeAgotado || !texto.trim() || Boolean(trabajoActivo)}
      cargando={enviarMut.isPending}
      onClick={enviarLibre}
    >
      {TEXTOS.consultasIA.enviar}
    </Boton>
  );

  return (
    <Tarjeta
      titulo={TEXTOS.consultasIA.titulo}
      subtitulo={TEXTOS.consultasIA.subtitulo}
      accion={
        estimacion ? (
          <span className="text-[length:var(--texto-cuerpo-sm)] leading-4 text-texto-3">
            {estimacion.etiqueta}
          </span>
        ) : null
      }
    >
      <div className="flex flex-col gap-3">
        <div className="flex flex-col gap-2">
          <button
            type="button"
            aria-expanded={eligiendoMotor}
            onClick={() => setEligiendoMotor((v) => !v)}
            className="inline-flex w-fit cursor-pointer items-center gap-1 text-[length:var(--texto-cuerpo-sm)] text-texto-2 hover:text-texto"
          >
            <Icono nombre="ChevronDown" size={14} />
            {`Motor: ${motor ? nombreProveedor(motor) : "Automático"}`}
          </button>
          {eligiendoMotor ? (
            <SelectorMotorIA
              valor={motor}
              alCambiar={elegirMotor}
              respaldoExterno={respaldoExterno}
              alCambiarRespaldo={setRespaldoExterno}
            />
          ) : null}
        </div>
        {chips.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {chips.map((c) => (
              <button
                key={c.id}
                type="button"
                disabled={topeAgotado || enviarMut.isPending || Boolean(trabajoActivo)}
                onClick={() => enviarMut.mutate({ chip: c.id, pregunta: c.plantilla })}
                className="inline-flex h-7 cursor-pointer items-center gap-2 rounded-[var(--radio-sm)] border border-borde bg-hundido px-3 text-[length:var(--texto-cuerpo-sm)] text-texto transition-colors hover:bg-elevado disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Icono nombre="Sparkles" size={14} className="text-acento" />
                <span>{c.texto}</span>
              </button>
            ))}
          </div>
        ) : null}

        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-2">
            <div className="relative flex-1">
              <input
                type="text"
                maxLength={280}
                value={texto}
                disabled={topeAgotado || Boolean(trabajoActivo)}
                aria-label={TEXTOS.consultasIA.titulo}
                placeholder={TEXTOS.consultasIA.placeholder}
                onChange={(e) => {
                  setTexto(e.target.value);
                  if (errorLinea) setErrorLinea(null);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    enviarLibre();
                  }
                }}
                className="h-9 w-full rounded-[var(--radio-md)] border border-borde-fuerte bg-hundido px-3 pr-12 text-[length:var(--texto-cuerpo-sm)] text-texto placeholder:text-texto-3 focus:border-acento focus:outline-none disabled:opacity-50"
              />
              <span className="tabular-nums pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-xs text-texto-3">
                {texto.length}/280
              </span>
            </div>

            {topeAgotado ? (
              <Globo contenido={TEXTOS.consultasIA.topeGlobo(topeTexto)}>
                <span className="inline-flex">{botonEnviar}</span>
              </Globo>
            ) : (
              botonEnviar
            )}
          </div>

          {errorLinea ? (
            <Alerta variante="cautela" titulo="No enviamos la consulta">
              {errorLinea}
            </Alerta>
          ) : null}
        </div>

        {trabajoActivo ? (
          <div className="flex flex-col gap-2 rounded-[var(--radio-md)] border border-borde bg-hundido p-3">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[length:var(--texto-cuerpo-sm)] font-medium text-texto">
                {trabajoActivo.etapas.find((e) => e.estado === "en_curso")?.etiqueta ??
                  TEXTOS.consultasIA.etapas.pensando}
              </span>
              <Boton variante="fantasma" tamano="sm" onClick={() => void cancelarConsulta()}>
                {TEXTOS.consultasIA.cancelar}
              </Boton>
            </div>
            <LineaTiempoIA
              compacto
              enCurso
              etiquetaEta="Unos segundos"
              origen="prior_hardware"
              progresoPonderado={
                trabajoActivo.etapas.filter((e) => e.estado === "hecha").length /
                Math.max(1, trabajoActivo.etapas.length)
              }
              notaTransparencia="Consulta puntual en porcentaje sin descargar datos."
              etapas={trabajoActivo.etapas}
            />
          </div>
        ) : null}

        {ultimaLista && (ultimaLista.parrafos?.length ?? 0) > 0 ? (
          <div className="flex flex-col gap-2 rounded-[var(--radio-md)] border border-borde bg-hundido p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-medium text-texto-2">
                {ultimaLista.pregunta_saneada}
              </span>
              <div className="flex items-center gap-2">
                {(ultimaLista.propuestas_creadas ?? 0) > 0 ? (
                  <Chip tono="info">
                    {TEXTOS.consultasIA.tarjetasAgregadas(ultimaLista.propuestas_creadas ?? 0)}
                  </Chip>
                ) : null}
                {ultimaLista.proveedor ? <Chip tono="neutral">{ultimaLista.proveedor}</Chip> : null}
              </div>
            </div>
            <div className="flex flex-col gap-2 text-[length:var(--texto-cuerpo-sm)] leading-relaxed text-texto">
              {(ultimaLista.parrafos ?? []).map((p, idx) => (
                <p key={idx} className="m-0">
                  {p}
                </p>
              ))}
            </div>
          </div>
        ) : null}
      </div>
    </Tarjeta>
  );
}
