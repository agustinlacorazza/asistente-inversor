import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { api, extraerDatos } from "../../api/cliente";
import { ErrorApi } from "../../api/errores";
import type { InformeApi } from "../../funciones/informe";
import type { ContextoDecision, EntradaDecision, ResultadoDecision } from "../../motor";
import { TEXTOS } from "../../textos";
import { avisar } from "../../ui";

interface Parametros {
  inf: InformeApi | null | undefined;
  ctx: ContextoDecision | null;
  resultado: ResultadoDecision | null;
  entradaMotor: EntradaDecision;
  propuestasAplicadas: number[];
}

/** El broker del lote: el que conviene o, si se eligió uno solo sin tarifa, ese. */
function brokerDelLote(resultado: ResultadoDecision | null): string | undefined {
  if (!resultado) return undefined;
  if (resultado.brokerElegido) return resultado.brokerElegido;
  return resultado.brokers.length === 1 ? resultado.brokers[0] : undefined;
}

/**
 * Aprobar la compra y armar el lote de órdenes. La aprobación manda lo que la persona eligió (`brokers`) y lo que
 * calculó el cliente (`broker_elegido`, `ganancia_ars`): el servidor recalcula todo y, si no coincide, avisa con 409.
 */
export function useAprobacionDecision({
  inf,
  ctx,
  resultado,
  entradaMotor,
  propuestasAplicadas,
}: Parametros) {
  const qc = useQueryClient();
  const navegar = useNavigate();
  const [confirmando, setConfirmando] = useState(false);
  const [exito, setExito] = useState(false);
  const [aprobacionId, setAprobacionId] = useState<number | null>(null);
  const [planSeguido, setPlanSeguido] = useState<{ id: number | null; motivo: string } | null>(
    null,
  );

  const olvidar = () => {
    setExito(false);
    setAprobacionId(null);
    setPlanSeguido(null);
  };

  const aprobar = useMutation({
    mutationFn: async () => {
      if (!inf || !ctx || !resultado) return null;
      const ganancia = resultado.ganancia;
      return extraerDatos(
        await api.POST("/api/v1/decidir/aprobaciones", {
          body: {
            corrida_id: inf.corrida,
            huella_contexto: ctx.huella,
            entrada: {
              aporte_ars: entradaMotor.aporteArs,
              horizonte: entradaMotor.horizonte,
              modo: entradaMotor.modo,
              ajustes: entradaMotor.ajustes,
              propuestas_aplicadas: propuestasAplicadas,
              brokers: entradaMotor.brokers,
              plan_broker: entradaMotor.planBroker,
            },
            resultado_cliente: {
              compras: resultado.compras.compras,
              liquidez: resultado.compras.liquidez,
              pesos_por_clase: resultado.pesosPorClase,
              filas: resultado.filas,
              broker_elegido: resultado.brokerElegido,
              ganancia_ars: ganancia.estado === "ok" ? ganancia.gananciaArs : null,
            },
          },
        }),
      );
    },
    onSuccess: (resp) => {
      if (!resp) return;
      setConfirmando(false);
      setExito(true);
      setAprobacionId(resp.aprobacion_id);
      setPlanSeguido({ id: resp.plan_seguido_id ?? null, motivo: resp.plan_seguido_motivo ?? "" });
      avisar.exito(TEXTOS.decidir.aprobadaExito);
      void qc.invalidateQueries({ queryKey: ["informe"] });
      void qc.invalidateQueries({ queryKey: ["mi-plan"] });
      void qc.invalidateQueries({ queryKey: ["planes"] });
    },
    onError: (err) => {
      setConfirmando(false);
      if (err instanceof ErrorApi && err.status === 409) {
        avisar.info(
          err.codigo === "contexto_viejo"
            ? TEXTOS.decidir.contextoViejo
            : TEXTOS.decidir.calculoDistinto,
        );
        void qc.invalidateQueries({ queryKey: ["decidir"] });
        return;
      }
      avisar.error(err instanceof Error ? err.message : "No pudimos guardar la aprobación.");
    },
  });

  const crearLote = useMutation({
    mutationFn: async () => {
      if (aprobacionId == null) {
        throw new Error("Aprobá esta compra primero para armar el lote manual.");
      }
      return extraerDatos(
        await api.POST("/api/v1/ordenes/lotes", {
          body: {
            aprobacion_id: aprobacionId,
            broker: brokerDelLote(resultado),
            entorno: "manual",
          },
        }),
      );
    },
    onSuccess: (lote) => {
      void qc.invalidateQueries({ queryKey: ["ordenes"] });
      avisar.exito(`Lote #${lote.id} creado para carga manual.`);
      void navegar({ to: "/cartera", search: { pestana: "ordenes" } });
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos armar el lote de órdenes.");
    },
  });

  return {
    aprobar,
    crearLote,
    confirmando,
    setConfirmando,
    exito,
    aprobacionId,
    planSeguido,
    olvidar,
  };
}
