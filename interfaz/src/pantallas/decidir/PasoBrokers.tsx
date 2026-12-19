import { useMemo } from "react";
import type { BrokerResumen } from "../../dominio";
import type { ContextoDecision } from "../../motor";
import { TEXTOS } from "../../textos";
import { AYUDA_BROKERS_DECIDIR, MultiSelector, type SalidaMultiSelector } from "../../ui";
import { armarOpcionesBrokers } from "./opcionesBrokers";

/**
 * Los brokers entre los que se compara el costo (G24 §2): el primer control del paso 1. Lo que se elige acá no
 * cambia el perfil: se recuerda como preferencia de «Decidir hoy».
 */
export function PasoBrokers({
  catalogo,
  principal,
  comisiones,
  valor,
  estado,
  alReintentar,
  alCambiar,
}: {
  catalogo: readonly BrokerResumen[];
  principal: string | null | undefined;
  comisiones: ContextoDecision["comisiones"] | undefined;
  valor: readonly string[] | "todos";
  estado: "listo" | "cargando" | "error";
  alReintentar: () => void;
  alCambiar: (valor: SalidaMultiSelector) => void;
}) {
  const opciones = useMemo(
    () => armarOpcionesBrokers(catalogo, principal, comisiones),
    [catalogo, principal, comisiones],
  );
  return (
    <MultiSelector
      etiqueta={TEXTOS.decidir.brokers.etiqueta}
      opciones={opciones}
      valor={valor}
      estado={estado}
      alReintentar={alReintentar}
      alCambiar={alCambiar}
      ayuda={AYUDA_BROKERS_DECIDIR}
    />
  );
}
