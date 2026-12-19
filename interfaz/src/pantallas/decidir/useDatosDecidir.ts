import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { api, extraerDatos } from "../../api/cliente";
import { ErrorApi } from "../../api/errores";
import type { PropuestaTarjeta } from "../../dominio";
import { useAnalisisInforme, useCatalogoBrokers, useUltimoInforme } from "../../funciones/informe";
import type { ContextoDecision } from "../../motor";

/** Todo lo que «Decidir hoy» lee del servidor: el informe, el contexto del motor, las propuestas y el catálogo. */
export function useDatosDecidir() {
  const infQuery = useUltimoInforme();
  const inf = infQuery.data;

  const ctxQuery = useQuery({
    queryKey: ["decidir", "contexto", inf?.corrida ?? null],
    enabled: Boolean(inf),
    queryFn: async () => {
      try {
        return extraerDatos(
          await api.GET("/api/v1/decidir/contexto", {
            params: { query: inf?.corrida ? { corrida_id: inf.corrida } : undefined },
          }),
        ) as unknown as ContextoDecision;
      } catch (err) {
        if (err instanceof ErrorApi && err.status === 404) return null;
        throw err;
      }
    },
  });

  const propuestasQuery = useQuery({
    queryKey: ["decidir", "propuestas", inf?.corrida ?? null, inf?.analisis?.version ?? null],
    enabled: Boolean(inf),
    queryFn: async () => {
      try {
        return extraerDatos(
          await api.GET("/api/v1/decidir/propuestas", {
            params: {
              query: {
                corrida_id: inf?.corrida ?? undefined,
                analisis_version: inf?.analisis?.version ?? undefined,
              },
            },
          }),
        );
      } catch (err) {
        if (err instanceof ErrorApi && err.status === 404) return null;
        throw err;
      }
    },
  });

  const brokersQuery = useCatalogoBrokers();
  const analisisQuery = useAnalisisInforme(inf?.corrida ?? null, inf?.analisis?.version ?? null);
  const tesisObsQuery = useQuery({
    queryKey: ["observatorio", "tesis"],
    queryFn: async () => {
      try {
        return extraerDatos(await api.GET("/api/v1/observatorio/tesis"));
      } catch {
        return null;
      }
    },
  });

  const listaPropuestas = useMemo<PropuestaTarjeta[]>(
    () => (propuestasQuery.data?.propuestas ?? []) as PropuestaTarjeta[],
    [propuestasQuery.data],
  );

  return {
    infQuery,
    inf,
    ctxQuery,
    ctx: ctxQuery.data ?? null,
    propuestasQuery,
    listaPropuestas,
    brokersQuery,
    analisisQuery,
    tesisObsQuery,
  };
}
