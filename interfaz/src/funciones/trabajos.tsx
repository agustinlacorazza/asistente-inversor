import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, extraerDatos } from "../api/cliente";
import { suscribirEventosTrabajo, type EventoTrabajo } from "../api/eventos";
import { TarjetaProgreso, type EstadoProgresoTrabajo } from "../dominio";
import { avisar } from "../ui";

interface ValorContextoTrabajo {
  estado: EstadoProgresoTrabajo | null;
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
  cancelarTrabajo: (trabajoId: string) => Promise<void>;
}

const ContextoTrabajo = createContext<ValorContextoTrabajo | null>(null);

export function TrabajoEnCursoProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const [estado, setEstado] = useState<EstadoProgresoTrabajo | null>(null);
  const [trabajoId, setTrabajoId] = useState<string | null>(null);

  const manejarEvento = useCallback(
    (ev: EventoTrabajo) => {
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
        const d = ev.datos as Record<string, unknown>;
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
          return {
            ...base,
            pasoActual: ev.paso,
            ultimaLinea: String(d.texto ?? ""),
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
          return {
            ...base,
            enCurso: false,
            hechos: base.total,
            ultimaLinea: String(d.resumen ?? "Listo"),
            ultimoLatidoMs: Date.now(),
          };
        }
        return { ...base, ultimoLatidoMs: Date.now() };
      });

      if (ev.tipo === "fin") {
        void qc.invalidateQueries({ queryKey: ["informe"] });
        void qc.invalidateQueries({ queryKey: ["analisis"] });
        void qc.invalidateQueries({ queryKey: ["actividad"] });
        void qc.invalidateQueries({ queryKey: ["planes"] });
        avisar.exito("El proceso terminó. Los datos ya están actualizados.");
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
      setEstado({
        trabajoId: resp.trabajo_id,
        titulo: "Análisis con IA",
        pasoActual: "ia",
        hechos: 0,
        total: 7,
        ultimaLinea: "Redactando secciones...",
        ultimoLatidoMs: Date.now(),
        seccionesListas: 0,
        enCurso: true,
      });
      setTrabajoId(resp.trabajo_id);
    },
    [],
  );

  const cancelarTrabajo = useCallback(async (id: string) => {
    await api.POST("/api/v1/trabajos/{trabajo_id}/cancelacion", {
      params: { path: { trabajo_id: id } },
    });
    avisar.info("Pedimos cancelar el trabajo en curso.");
  }, []);

  return (
    <ContextoTrabajo.Provider value={{ estado, lanzarTrabajo, lanzarAnalisisIA, cancelarTrabajo }}>
      {children}
      <TarjetaProgreso estado={estado} alCancelar={(id) => void cancelarTrabajo(id)} />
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
