import { useMemo } from "react";
import type { BrokerResumen } from "../../dominio";
import type { ContextoDecision } from "../../motor";
import { TEXTOS } from "../../textos";
import {
  AYUDA_BROKERS_DECIDIR,
  MultiSelector,
  type AyudaMultiSelector,
  type SalidaMultiSelector,
} from "../../ui";
import { armarOpcionesBrokers, descripcionTarifa } from "./opcionesBrokers";

const B = TEXTOS.decidir.brokers;

/** Con ninguna tarifa entre los elegidos no se promete «el más barato»: se compara lo que tenga tarifa cargada. */
const AYUDA_SIN_TARIFAS: AyudaMultiSelector = {
  todos: B.ayudaSinTarifas,
  uno: B.ayudaSinTarifas,
  varios: B.ayudaSinTarifas,
};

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
  const sinTarifas = useMemo(() => {
    const elegidos = valor === "todos" ? catalogo.map((b) => b.id) : valor;
    return !elegidos.some((id) => descripcionTarifa(id, comisiones) !== B.tarifaSinDato);
  }, [catalogo, comisiones, valor]);
  return (
    <MultiSelector
      etiqueta={TEXTOS.decidir.brokers.etiqueta}
      opciones={opciones}
      valor={valor}
      estado={estado}
      alReintentar={alReintentar}
      alCambiar={alCambiar}
      ayuda={sinTarifas ? AYUDA_SIN_TARIFAS : AYUDA_BROKERS_DECIDIR}
    />
  );
}
