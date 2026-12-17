import type { components } from "./esquema";

export type EventoTrabajo = components["schemas"]["EventoAPI"];

const TIPOS_SSE = [
  "paso",
  "detalle",
  "aviso",
  "seccion_lista",
  "propuesta_lista",
  "fin",
  "latido",
  "ia_avance",
] as const;

export interface OpcionesSuscripcionSSE {
  tipos?: string[];
  alEvento: (evento: EventoTrabajo) => void;
  alTerminar?: (evento?: EventoTrabajo) => void;
  alError?: (err: Event) => void;
}

export function suscribirEventosTrabajo(
  trabajoId: string,
  opciones: OpcionesSuscripcionSSE,
): () => void {
  const qs = opciones.tipos?.length ? `?tipos=${encodeURIComponent(opciones.tipos.join(","))}` : "";
  const url = `/api/v1/trabajos/${encodeURIComponent(trabajoId)}/eventos${qs}`;
  const fuente = new EventSource(url, { withCredentials: true });
  let cerrado = false;

  const manejar = (ev: MessageEvent<string>) => {
    if (cerrado) return;
    try {
      const dato = JSON.parse(ev.data) as EventoTrabajo;
      opciones.alEvento(dato);
      if (dato.tipo === "fin") {
        cerrado = true;
        fuente.close();
        opciones.alTerminar?.(dato);
      }
    } catch {
      // Ignoramos líneas malformadas sin cortar la transmisión
    }
  };

  for (const tipo of TIPOS_SSE) {
    fuente.addEventListener(tipo, manejar as EventListener);
  }

  fuente.onerror = (err) => {
    if (!cerrado) {
      opciones.alError?.(err);
    }
  };

  return () => {
    cerrado = true;
    fuente.close();
  };
}
