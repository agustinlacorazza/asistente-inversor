import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, extraerDatos } from "../../../api/cliente";
import type { RespuestaActualizarTarifarios, RespuestaTarifarios, TarifarioBroker } from "./tipos";

export const CLAVE_TARIFARIOS = ["costos", "tarifarios"] as const;

/** El estado de la tarifa de cada broker (sin descargar nada). */
export function useTarifarios() {
  return useQuery({
    queryKey: CLAVE_TARIFARIOS,
    queryFn: async (): Promise<RespuestaTarifarios> =>
      extraerDatos(await api.GET("/api/v1/costos/tarifarios")),
  });
}

/** Lo que cambia una tarifa también cambia los costos de «Decidir hoy»: su contexto se vuelve a pedir. */
function useRefrescarCostos() {
  const qc = useQueryClient();
  return (estado: RespuestaTarifarios) => {
    qc.setQueryData(CLAVE_TARIFARIOS, estado);
    void qc.invalidateQueries({ queryKey: ["decidir", "contexto"] });
  };
}

/** «Actualizar tarifas»: el pedido es síncrono (puede tardar unos segundos), sin trabajo en segundo plano. */
export function useActualizarTarifas() {
  const refrescar = useRefrescarCostos();
  return useMutation({
    mutationFn: async (): Promise<RespuestaActualizarTarifarios> =>
      extraerDatos(await api.POST("/api/v1/costos/tarifarios/actualizar", { body: null })),
    onSuccess: (res) => refrescar(res.estado),
  });
}

/** Confirma la lectura retenida de un broker. El 409 `estado_invalido` es «ya no hay nada para confirmar». */
export function useConfirmarTarifa() {
  const refrescar = useRefrescarCostos();
  return useMutation({
    mutationFn: async (broker: TarifarioBroker["broker"]) =>
      extraerDatos(
        await api.POST("/api/v1/costos/tarifarios/{broker}/confirmacion", {
          params: { path: { broker } },
        }),
      ),
    onSuccess: (res) => refrescar(res.estado),
  });
}
