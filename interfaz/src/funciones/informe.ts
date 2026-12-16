import { useQuery } from "@tanstack/react-query";
import { api, extraerDatos } from "../api/cliente";
import { ErrorApi } from "../api/errores";
import type { components } from "../api/esquema";

export type InformeApi = components["schemas"]["InformeAPI"];
export type AnalisisApi = components["schemas"]["AnalisisAPI"];
export type CompraApi = components["schemas"]["CompraAPI"];

export function esNoEncontrado(error: unknown): boolean {
  return (
    error instanceof ErrorApi &&
    (error.codigo === "no_encontrado" || error.codigo === "sin_informe" || error.status === 404)
  );
}

export function normalizarClases(crudo: unknown): Array<{ clase: string; peso: number }> | null {
  if (!crudo) return null;
  if (Array.isArray(crudo)) {
    return crudo.map((item) => {
      const rec = item as Record<string, unknown>;
      const val = Number(rec.peso ?? 0);
      return {
        clase: String(rec.clase ?? ""),
        peso: val > 1 ? val / 100 : val,
      };
    });
  }
  if (typeof crudo === "object") {
    return Object.entries(crudo as Record<string, unknown>).map(([clase, valor]) => {
      const n = Number(valor ?? 0);
      return { clase, peso: n > 1 ? n / 100 : n };
    });
  }
  return null;
}

export function normalizarCompras(crudo: unknown): CompraApi[] | null {
  if (!Array.isArray(crudo)) return null;
  return crudo.map((item) => {
    const c = item as Record<string, unknown>;
    return {
      ticker: String(c.ticker ?? ""),
      cantidad: typeof c.cantidad === "number" ? c.cantidad : null,
      precio: c.precio != null ? String(c.precio) : null,
      monto: String(c.monto ?? 0),
      nota: String(c.nota ?? ""),
      costo_estimado:
        typeof c.costo_estimado === "object" && c.costo_estimado !== null
          ? (c.costo_estimado as Record<string, unknown>)
          : null,
    };
  });
}

export function useUltimoInforme() {
  return useQuery({
    queryKey: ["informe", "ultimo"],
    queryFn: async () => {
      try {
        return extraerDatos(await api.GET("/api/v1/informes/ultimo"));
      } catch (err) {
        if (esNoEncontrado(err)) return null;
        throw err;
      }
    },
    retry: false,
  });
}

export function useInformePorId(corridaId: number | null) {
  return useQuery({
    queryKey: ["informe", corridaId],
    enabled: corridaId !== null && Number.isFinite(corridaId),
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/informes/{corrida_id}", {
          params: { path: { corrida_id: corridaId as number } },
        }),
      ),
    retry: false,
  });
}

export function useAnalisisInforme(corridaId: number | null, version?: number | null) {
  return useQuery({
    queryKey: ["analisis", corridaId, version ?? null],
    enabled: corridaId !== null && Number.isFinite(corridaId) && version != null,
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/informes/{corrida_id}/analisis/{version}", {
          params: { path: { corrida_id: corridaId as number, version: version as number } },
        }),
      ),
    retry: false,
  });
}

export function useEstadoIA() {
  return useQuery({
    queryKey: ["ia", "estado"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/ia")),
    retry: false,
  });
}

export type EstadoLocalApi = components["schemas"]["EstadoLocalAPI"];

export function useEstadoIALocal(habilitado = true) {
  return useQuery({
    queryKey: ["ia", "local", "estado"],
    enabled: habilitado,
    queryFn: async () => extraerDatos(await api.GET("/api/v1/ia/local/estado")),
    retry: false,
    refetchInterval: (q) => (q.state.data?.descarga?.en_curso ? 1500 : false),
  });
}

export function useListaPlanes() {
  return useQuery({
    queryKey: ["planes", "lista"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/planes")),
    retry: false,
  });
}

export function useCatalogoBrokers() {
  return useQuery({
    queryKey: ["brokers"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/brokers")),
    retry: false,
  });
}

export function useActualizacionEstado() {
  return useQuery({
    queryKey: ["app", "actualizacion"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/app/actualizacion")),
    retry: false,
    staleTime: 60_000,
  });
}
