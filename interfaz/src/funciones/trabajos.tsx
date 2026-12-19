import { useQueryClient } from "@tanstack/react-query";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { api, extraerDatos } from "../api/cliente";
import { suscribirEventosTrabajo, type EventoTrabajo } from "../api/eventos";
import type { EstadoProgresoTrabajo, EtapaLineaTiempoApi, ResultadoTrabajo } from "../dominio";
import { avisar } from "../ui";

interface ValorContextoTrabajo {
  estado: EstadoProgresoTrabajo | null;
  /** La persona cerró la tarjeta con el trabajo en curso: el trabajo sigue y la barra superior la reabre. */
  tarjetaOculta: boolean;
  ocultarTarjeta: () => void;
  mostrarTarjeta: () => void;
  /** Saca la tarjeta (estado en null y marca de oculta borrada). Solo para trabajos terminados. */
  descartar: () => void;
  lanzarTrabajo: (
    tipo: "informe_mensual" | "planes" | "actualizar_datos",
    opciones?: {
      descargar?: boolean;
      ia?: "gemini" | "claude" | "openai" | "openrouter" | "local" | null;
    },
  ) => Promise<void>;
  lanzarAnalisisIA: (
    corridaId: number,
    opciones?: {
      proveedor?: "gemini" | "claude" | "openai" | "openrouter" | "local" | null;
      forzar?: boolean;
    },
  ) => Promise<void>;
  seguirTrabajo: (trabajoId: string, opciones: { titulo: string; total?: number }) => void;
  cancelarTrabajo: (trabajoId: string) => Promise<void>;
}

const LARGO_MAX_MOTIVO = 120;

function motivoCorto(valor: unknown): string | undefined {
  if (typeof valor !== "string") return undefined;
  const texto = valor.replace(/\s+/g, " ").trim();
  if (!texto) return undefined;
  return texto.length > LARGO_MAX_MOTIVO ? `${texto.slice(0, LARGO_MAX_MOTIVO - 1)}…` : texto;
}

const ContextoTrabajo = createContext<ValorContextoTrabajo | null>(null);

export function TrabajoEnCursoProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const [estado, setEstado] = useState<EstadoProgresoTrabajo | null>(null);
  const [trabajoId, setTrabajoId] = useState<string | null>(null);
  const [tarjetaOculta, setTarjetaOculta] = useState(false);
  const analisisPendienteRef = useRef<string | null>(null);

  useEffect(() => {
    let cancelado = false;
    const reconectar = async () => {
      try {
        const datos = extraerDatos(
          await api.GET("/api/v1/actividad", { params: { query: { limite: 5 } } }),
        );
        if (cancelado) return;
        const activo = datos.items.find((t) => t.estado === "corriendo" || t.estado === "en_cola");
        if (activo) {
          setEstado({
            trabajoId: activo.id,
            titulo:
              activo.tipo === "analisis_ia"
                ? "Análisis con IA"
                : activo.tipo === "actualizar_datos"
                  ? "Actualizando datos"
                  : activo.tipo === "ingesta_noticias"
                    ? "Actualizando noticias"
                    : "Generando informe",
            pasoActual: "reconectado",
            hechos: 0,
            total: activo.tipo === "analisis_ia" ? 8 : activo.tipo === "ingesta_noticias" ? 100 : 9,
            ultimaLinea: "Reconectado al trabajo en curso...",
            ultimoLatidoMs: Date.now(),
            seccionesListas: activo.tipo === "analisis_ia" ? 0 : undefined,
            enCurso: true,
          });
          setTrabajoId(activo.id);
          setTarjetaOculta(false);
        }
      } catch {
        // Si todavía no hay sesión o no responde, no interrumpimos la carga
      }
    };
    void reconectar();
    return () => {
      cancelado = true;
    };
  }, []);

  const manejarEvento = useCallback(
    (ev: EventoTrabajo) => {
      const d = ev.datos as Record<string, unknown>;
      if (ev.tipo === "fin") {
        const estadoFinal = String(d.estado ?? "");
        const fallido = estadoFinal === "fallido" || estadoFinal === "cancelado";
        const pendienteIa = !fallido ? analisisPendienteRef.current : null;
        if (pendienteIa && ev.trabajo_id !== pendienteIa) {
          analisisPendienteRef.current = null;
          setEstado({
            trabajoId: pendienteIa,
            titulo: "Análisis con IA",
            pasoActual: "ia",
            hechos: 0,
            total: 8,
            ultimaLinea: "Iniciando análisis con IA...",
            ultimoLatidoMs: Date.now(),
            seccionesListas: 0,
            enCurso: true,
          });
          setTrabajoId(pendienteIa);
          setTarjetaOculta(false);
          void qc.invalidateQueries({ queryKey: ["informe"] });
          void qc.invalidateQueries({ queryKey: ["actividad"] });
          return;
        }
        analisisPendienteRef.current = null;
      }

      setEstado((prev) => {
        const base: EstadoProgresoTrabajo = prev ?? {
          trabajoId: ev.trabajo_id,
          titulo: "Generando informe",
          pasoActual: ev.paso,
          hechos: 0,
          total: 9,
          ultimaLinea: "",
          ultimoLatidoMs: Date.now(),
          enCurso: true,
        };
        if (ev.tipo === "paso") {
          const termino = d.estado === "termina" || d.estado === "omitido";
          return {
            ...base,
            pasoActual: ev.paso,
            hechos: termino ? Math.min(base.total, base.hechos + 1) : base.hechos,
            ultimaLinea: `Paso: ${ev.paso} (${String(d.estado ?? "")})`,
            ultimoLatidoMs: Date.now(),
          };
        }
        if (ev.tipo === "detalle") {
          const avance = typeof d.avance === "number" ? d.avance : null;
          return {
            ...base,
            pasoActual: ev.paso,
            hechos: avance !== null ? Math.round(avance * base.total) : base.hechos,
            ultimaLinea: String(d.texto ?? ""),
            ultimoLatidoMs: Date.now(),
          };
        }
        if (ev.tipo === "aviso") {
          return {
            ...base,
            ultimaLinea: String(d.mensaje ?? d.texto ?? "Aviso durante el proceso"),
            ultimoLatidoMs: Date.now(),
          };
        }
        if (ev.tipo === "ia_avance") {
          const tarea = String(d.tarea ?? ev.paso ?? "ia");
          const prov = d.proveedor ? ` (${String(d.proveedor)})` : "";
          const progNuevo = typeof d.progreso_ponderado === "number" ? d.progreso_ponderado : null;
          const progFinal =
            progNuevo !== null
              ? Math.max(base.progresoPonderado ?? 0, progNuevo)
              : base.progresoPonderado;
          const pasoIdx = typeof d.paso_indice === "number" ? d.paso_indice : base.pasoIndice;
          const pasosTot =
            typeof d.pasos_totales_estimados === "number"
              ? d.pasos_totales_estimados
              : base.pasosTotalesEstimados;
          const etaTxt = typeof d.etiqueta_eta === "string" ? d.etiqueta_eta : base.etiquetaEta;
          const subTxt =
            typeof d.detalle_subpaso === "string" && d.detalle_subpaso.length > 0
              ? d.detalle_subpaso
              : `IA trabajando en ${tarea}${prov}...`;
          const etapasEv = Array.isArray(d.etapas)
            ? (d.etapas as EtapaLineaTiempoApi[])
            : base.etapas;
          return {
            ...base,
            pasoActual: tarea,
            hechos: pasoIdx ?? base.hechos,
            total: pasosTot ?? base.total,
            progresoPonderado: progFinal,
            etiquetaEta: etaTxt,
            pasoIndice: pasoIdx,
            pasosTotalesEstimados: pasosTot,
            etapas: etapasEv,
            ultimaLinea: subTxt,
            ultimoLatidoMs: Date.now(),
          };
        }
        if (ev.tipo === "seccion_lista") {
          return {
            ...base,
            seccionesListas: (base.seccionesListas ?? 0) + 1,
            ultimaLinea: `Sección lista: ${String(d.seccion ?? "")}`,
            ultimoLatidoMs: Date.now(),
          };
        }
        if (ev.tipo === "latido") {
          return { ...base, ultimoLatidoMs: Date.now() };
        }
        if (ev.tipo === "fin") {
          const estadoFin = String(d.estado ?? "");
          const resultado: ResultadoTrabajo =
            estadoFin === "fallido" ? "error" : estadoFin === "cancelado" ? "cancelado" : "ok";
          return {
            ...base,
            enCurso: false,
            resultado,
            motivo: resultado === "error" ? motivoCorto(d.error ?? d.resumen) : undefined,
            hechos: base.total,
            progresoPonderado: base.progresoPonderado !== undefined ? 1 : undefined,
            etiquetaEta: undefined,
            ultimaLinea: String(d.resumen ?? d.error ?? "Listo"),
            ultimoLatidoMs: Date.now(),
          };
        }
        return { ...base, ultimoLatidoMs: Date.now() };
      });

      if (ev.tipo === "seccion_lista" || ev.tipo === "propuesta_lista") {
        void qc.invalidateQueries({ queryKey: ["informe"] });
        void qc.invalidateQueries({ queryKey: ["analisis"] });
        void qc.invalidateQueries({ queryKey: ["decidir"] });
        if (d.seccion === "vision") {
          void qc.invalidateQueries({ queryKey: ["observatorio"] });
        }
      }
      if (ev.tipo === "fin") {
        void qc.invalidateQueries({ queryKey: ["informe"] });
        void qc.invalidateQueries({ queryKey: ["analisis"] });
        void qc.invalidateQueries({ queryKey: ["decidir"] });
        void qc.invalidateQueries({ queryKey: ["actividad"] });
        void qc.invalidateQueries({ queryKey: ["planes"] });
        void qc.invalidateQueries({ queryKey: ["observatorio"] });
        const estadoFinal = String(d.estado ?? "");
        if (estadoFinal === "fallido" || estadoFinal === "cancelado") {
          avisar.error(
            String(d.error ?? d.resumen ?? "El proceso terminó con errores. Revisá Actividad."),
          );
        } else {
          avisar.exito("El proceso terminó. Los datos ya están actualizados.");
        }
      }
    },
    [qc],
  );

  useEffect(() => {
    if (!trabajoId) return;
    const desuscribir = suscribirEventosTrabajo(trabajoId, {
      alEvento: manejarEvento,
    });
    return desuscribir;
  }, [trabajoId, manejarEvento]);

  const lanzarTrabajo = useCallback<ValorContextoTrabajo["lanzarTrabajo"]>(
    async (tipo, opciones) => {
      const resp = extraerDatos(
        await api.POST("/api/v1/trabajos", {
          body: {
            tipo,
            opciones: {
              descargar: opciones?.descargar ?? true,
              ia: opciones?.ia ?? null,
              reutilizar_analistas: false,
            },
          },
        }),
      );
      analisisPendienteRef.current = resp.analisis_trabajo_id ?? null;
      setEstado({
        trabajoId: resp.trabajo_id,
        titulo: tipo === "actualizar_datos" ? "Actualizando datos" : "Generando informe",
        pasoActual: "respaldo",
        hechos: 0,
        total: tipo === "informe_mensual" ? 9 : 4,
        ultimaLinea: "Iniciando...",
        ultimoLatidoMs: Date.now(),
        seccionesListas: resp.analisis_trabajo_id ? 0 : undefined,
        enCurso: true,
      });
      setTrabajoId(resp.trabajo_id);
      setTarjetaOculta(false);
      void qc.invalidateQueries({ queryKey: ["actividad"] });
    },
    [qc],
  );

  const lanzarAnalisisIA = useCallback<ValorContextoTrabajo["lanzarAnalisisIA"]>(
    async (corridaId, opciones) => {
      const resp = extraerDatos(
        await api.POST("/api/v1/informes/{corrida_id}/analisis", {
          params: { path: { corrida_id: corridaId } },
          body: {
            proveedor: opciones?.proveedor ?? null,
            reutilizar_analistas: false,
            forzar: opciones?.forzar ?? false,
          },
        }),
      );
      analisisPendienteRef.current = null;
      setEstado({
        trabajoId: resp.trabajo_id,
        titulo: "Análisis con IA",
        pasoActual: "ia",
        hechos: 0,
        total: 8,
        ultimaLinea: "Redactando secciones...",
        ultimoLatidoMs: Date.now(),
        seccionesListas: 0,
        enCurso: true,
      });
      setTrabajoId(resp.trabajo_id);
      setTarjetaOculta(false);
      void qc.invalidateQueries({ queryKey: ["actividad"] });
    },
    [qc],
  );

  const seguirTrabajo = useCallback<ValorContextoTrabajo["seguirTrabajo"]>(
    (id, opciones) => {
      setEstado({
        trabajoId: id,
        titulo: opciones.titulo,
        pasoActual: "inicio",
        hechos: 0,
        total: opciones.total ?? 100,
        ultimaLinea: "Iniciando...",
        ultimoLatidoMs: Date.now(),
        enCurso: true,
      });
      setTrabajoId(id);
      setTarjetaOculta(false);
      void qc.invalidateQueries({ queryKey: ["actividad"] });
    },
    [qc],
  );

  const cancelarTrabajo = useCallback(async (id: string) => {
    await api.POST("/api/v1/trabajos/{trabajo_id}/cancelacion", {
      params: { path: { trabajo_id: id } },
    });
    avisar.info("Pedimos cancelar el trabajo en curso.");
  }, []);

  const descartar = useCallback(() => {
    setEstado(null);
    setTrabajoId(null);
    setTarjetaOculta(false);
  }, []);
  const ocultarTarjeta = useCallback(() => setTarjetaOculta(true), []);
  const mostrarTarjeta = useCallback(() => setTarjetaOculta(false), []);

  // Con la tarjeta oculta, un trabajo que termina bien o cancelado se descarta solo (el aviso flotante ya
  // informó). Uno con error queda, y la barra superior avisa que no se completó.
  useEffect(() => {
    if (!tarjetaOculta || !estado || estado.enCurso || estado.resultado === "error") return;
    descartar();
  }, [tarjetaOculta, estado, descartar]);

  return (
    <ContextoTrabajo.Provider
      value={{
        estado,
        tarjetaOculta,
        ocultarTarjeta,
        mostrarTarjeta,
        descartar,
        lanzarTrabajo,
        lanzarAnalisisIA,
        seguirTrabajo,
        cancelarTrabajo,
      }}
    >
      {children}
    </ContextoTrabajo.Provider>
  );
}

export function useTrabajoEnCurso(): ValorContextoTrabajo {
  const ctx = useContext(ContextoTrabajo);
  if (!ctx) {
    throw new Error("useTrabajoEnCurso debe usarse dentro de TrabajoEnCursoProvider");
  }
  return ctx;
}
