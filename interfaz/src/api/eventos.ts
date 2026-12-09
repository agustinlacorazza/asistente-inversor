import type { components } from "./esquema";

export type EventoTrabajo = components["schemas"]["EventoAPI"];

const TIPOS_CONOCIDOS = [
  "inicio",
  "paso",
  "progreso",
  "metrica",
  "reintento",
  "advertencia",
  "error",
  "fin",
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
      // Ignoramos líneas malformadas sin romper la transmisión
    }
  };

  for (const tipo of TIPOS_CONOCIDOS) {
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
