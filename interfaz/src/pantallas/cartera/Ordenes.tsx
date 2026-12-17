import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { api, extraerDatos } from "../../api/cliente";
import { ErrorApi } from "../../api/errores";
import { pesos } from "../../formato";
import { TEXTOS } from "../../textos";
import { Alerta, avisar, Esqueleto, EstadoError, EstadoVacio, Tarjeta } from "../../ui";
import { LoteOrdenes } from "./LoteOrdenes";

export default function Ordenes() {
  const qc = useQueryClient();

  const lotesQuery = useQuery({
    queryKey: ["ordenes", "lotes"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/ordenes/lotes")),
  });

  const invalidarPostOrden = () => {
    void qc.invalidateQueries({ queryKey: ["ordenes"] });
    void qc.invalidateQueries({ queryKey: ["tenencias"] });
    void qc.invalidateQueries({ queryKey: ["cartera"] });
    void qc.invalidateQueries({ queryKey: ["decidir"] });
  };

  const editarPrecioMut = useMutation({
    mutationFn: async ({ ordenId, precioLimite }: { ordenId: number; precioLimite: string }) =>
      extraerDatos(
        await api.PATCH("/api/v1/ordenes/{orden_id}", {
          params: { path: { orden_id: ordenId } },
          body: { precio_limite: precioLimite },
        }),
      ),
    onSuccess: () => {
      invalidarPostOrden();
      avisar.exito(TEXTOS.ordenes.precioActualizado);
    },
    onError: (err) => {
      avisar.error(
        err instanceof ErrorApi || err instanceof Error
          ? err.message
          : "No pudimos actualizar el precio.",
      );
    },
  });

  const ejecutarManualMut = useMutation({
    mutationFn: async ({
      ordenId,
      cantidad,
      precio,
    }: {
      ordenId: number;
      cantidad: number;
      precio: string;
    }) =>
      extraerDatos(
        await api.POST("/api/v1/ordenes/{orden_id}/ejecucion-manual", {
          params: { path: { orden_id: ordenId } },
          body: { cantidad, precio },
        }),
      ),
    onSuccess: () => {
      invalidarPostOrden();
      avisar.exito(TEXTOS.ordenes.ejecucionGuardada);
    },
    onError: (err) => {
      avisar.error(
        err instanceof ErrorApi || err instanceof Error
          ? err.message
          : "No pudimos registrar la orden.",
      );
    },
  });

  const cancelarMut = useMutation({
    mutationFn: async (ordenId: number) =>
      extraerDatos(
        await api.POST("/api/v1/ordenes/{orden_id}/cancelacion", {
          params: { path: { orden_id: ordenId } },
          body: { motivo: "Deshecha desde Mi cartera / Órdenes" },
        }),
      ),
    onSuccess: () => {
      invalidarPostOrden();
      avisar.exito(TEXTOS.ordenes.cancelacionGuardada);
    },
    onError: (err) => {
      avisar.error(
        err instanceof ErrorApi || err instanceof Error
          ? err.message
          : "No pudimos cancelar la orden.",
      );
    },
  });

  if (lotesQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (lotesQuery.isError) {
    return <EstadoError error={lotesQuery.error} alReintentar={() => void lotesQuery.refetch()} />;
  }

  const datos = lotesQuery.data;
  const resumen = datos?.resumen_topes;
  const lotes = datos?.lotes ?? [];
  const usado = Number(resumen?.usado_mes_ars ?? 0);
  const maxMensual = resumen?.max_mensual_ars != null ? Number(resumen.max_mensual_ars) : null;
  const pctUsado =
    maxMensual && maxMensual > 0 ? Math.min(100, Math.max(0, (usado / maxMensual) * 100)) : 0;

  return (
    <div className="flex flex-col gap-4">
      {!resumen?.topes_configurados ? (
        <Alerta variante="cautela" titulo={TEXTOS.ordenes.sinTopesTitulo}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span>{TEXTOS.ordenes.sinTopesDesc}</span>
            <Link
              to="/observatorio"
              search={{ pestana: "configuracion" }}
              className="text-xs font-medium text-acento no-underline hover:underline"
            >
              {TEXTOS.ordenes.irAPerfil}
            </Link>
          </div>
        </Alerta>
      ) : (
        <Tarjeta titulo={TEXTOS.ordenes.titulo} subtitulo={TEXTOS.ordenes.subtitulo}>
          <div className="flex flex-col gap-2">
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
              <span className="tabular-nums font-medium text-texto">
                {TEXTOS.ordenes.usadoMes(pesos(usado), pesos(maxMensual ?? 0))}
              </span>
              {resumen.restante_mes_ars != null ? (
                <span className="tabular-nums text-xs text-texto-2">
                  {TEXTOS.ordenes.restanteMes(pesos(Number(resumen.restante_mes_ars)))}
                </span>
              ) : null}
            </div>
            <div className="h-2 w-full overflow-hidden rounded-[var(--radio-pildora)] bg-superficie-2">
              <div
                className="h-full bg-acento transition-all"
                style={{ width: `${pctUsado.toFixed(1)}%` }}
              />
            </div>
          </div>
        </Tarjeta>
      )}

      {lotes.length === 0 ? (
        <EstadoVacio
          icono="ListChecks"
          titulo={TEXTOS.ordenes.vacioTitulo}
          descripcion={TEXTOS.ordenes.vacioDesc}
        />
      ) : (
        lotes.map((lote) => (
          <LoteOrdenes
            key={lote.id}
            lote={lote}
            topesConfigurados={Boolean(resumen?.topes_configurados)}
            ocupado={
              editarPrecioMut.isPending || ejecutarManualMut.isPending || cancelarMut.isPending
            }
            alEditarPrecio={async (ordenId, precioLimite) => {
              await editarPrecioMut.mutateAsync({ ordenId, precioLimite });
            }}
            alEjecutarManual={async (ordenId, cantidad, precio) => {
              await ejecutarManualMut.mutateAsync({ ordenId, cantidad, precio });
            }}
            alCancelar={async (ordenId) => {
              await cancelarMut.mutateAsync(ordenId);
            }}
          />
        ))
      )}
    </div>
  );
}
