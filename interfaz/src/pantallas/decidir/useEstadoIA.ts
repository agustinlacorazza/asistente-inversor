import { useMemo } from "react";
import type { EstadoProgresoTrabajo } from "../../dominio";
import { TEXTOS } from "../../textos";

const Z = TEXTOS.decidir.zonas.ia;

/** Las ocho situaciones de la línea de estado de IA (G27 §1.5), más «cargando» mientras llegan las propuestas. */
export type EstadoLineaIA =
  | { tipo: "cargando" }
  | { tipo: "sin_analisis" }
  | { tipo: "en_curso"; paso: number; total: number; porcentaje: number; eta?: string }
  | { tipo: "listo"; propuestas: number; aplicadas: number }
  | { tipo: "listo_con_avisos"; propuestas: number; aplicadas: number; detalle: string }
  | { tipo: "error_trabajo"; motivo?: string }
  | { tipo: "error_carga" }
  | { tipo: "cancelado" };

export interface EntradaEstadoIA {
  cargandoPropuestas: boolean;
  errorPropuestas: boolean;
  propuestas: number;
  aplicadas: number;
  /** Hay un análisis guardado para esta corrida (aunque no tenga propuestas). */
  hayAnalisis: boolean;
  seccionesFallidas: number;
  revisorObserva: boolean;
  trabajo: EstadoProgresoTrabajo | null;
}

/** Un trabajo es de IA si es el análisis o si trae su línea de tiempo (la misma regla de siempre en esta pantalla). */
export function esTrabajoIA(t: EstadoProgresoTrabajo | null): t is EstadoProgresoTrabajo {
  return Boolean(t) && (t?.pasoActual === "ia" || (t?.etapas?.length ?? 0) > 0);
}

export function calcularEstadoIA(e: EntradaEstadoIA): EstadoLineaIA {
  const t = esTrabajoIA(e.trabajo) ? e.trabajo : null;
  if (t?.enCurso) {
    const total = Math.max(1, t.pasosTotalesEstimados ?? t.total ?? 1);
    const paso = Math.min(total, Math.max(1, t.pasoIndice ?? t.hechos + 1));
    const porcentaje = Math.max(
      0,
      Math.min(100, Math.round((t.progresoPonderado ?? t.hechos / total) * 100)),
    );
    return { tipo: "en_curso", paso, total, porcentaje, eta: t.etiquetaEta };
  }
  if (t?.resultado === "error") return { tipo: "error_trabajo", motivo: t.motivo };
  if (t?.resultado === "cancelado") return { tipo: "cancelado" };
  if (e.cargandoPropuestas) return { tipo: "cargando" };
  if (e.errorPropuestas) return { tipo: "error_carga" };
  if (e.propuestas === 0 && !e.hayAnalisis) return { tipo: "sin_analisis" };
  const avisos: string[] = [];
  if (e.seccionesFallidas > 0) avisos.push(Z.avisoSeccionesFallidas(e.seccionesFallidas));
  if (e.revisorObserva) avisos.push(Z.avisoRevisor);
  if (avisos.length > 0) {
    return {
      tipo: "listo_con_avisos",
      propuestas: e.propuestas,
      aplicadas: e.aplicadas,
      detalle: avisos.join(" · "),
    };
  }
  return { tipo: "listo", propuestas: e.propuestas, aplicadas: e.aplicadas };
}

export function useEstadoLineaIA(e: EntradaEstadoIA): EstadoLineaIA {
  return useMemo(
    () => calcularEstadoIA(e),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- la entrada es un objeto nuevo en cada pintada
    [
      e.cargandoPropuestas,
      e.errorPropuestas,
      e.propuestas,
      e.aplicadas,
      e.hayAnalisis,
      e.seccionesFallidas,
      e.revisorObserva,
      e.trabajo,
    ],
  );
}

/** El texto de la línea, con su prefijo («Análisis de IA · …»). */
export function textoEstadoIA(estado: EstadoLineaIA): string {
  switch (estado.tipo) {
    case "cargando":
      return Z.cargando;
    case "sin_analisis":
      return Z.sinAnalisis;
    case "en_curso":
      return Z.enCurso(estado.paso, estado.total, `${estado.porcentaje}%`, estado.eta);
    case "listo":
      return Z.listo(estado.propuestas, estado.aplicadas);
    case "listo_con_avisos":
      return Z.listoConAvisos(estado.detalle);
    case "error_trabajo":
      return Z.error;
    case "error_carga":
      return Z.errorCarga;
    case "cancelado":
      return Z.cancelado;
  }
}
