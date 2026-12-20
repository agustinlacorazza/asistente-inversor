import type { ReactNode } from "react";
import type { PropiedadesControles } from "./ControlesDecision";
import type { useCalculoDecidir } from "./useCalculoDecidir";

type Calculo = ReturnType<typeof useCalculoDecidir>;

/** Lo que la barra de decisión necesita de la pantalla: cada cambio recalcula y olvida la aprobación anterior. */
export function armarControles(
  c: Calculo,
  brokers: ReactNode,
  marcarRecalculo: () => void,
): Omit<PropiedadesControles, "variante"> {
  const y = <T>(poner: (v: T) => void) => {
    return (v: T) => {
      poner(v);
      marcarRecalculo();
    };
  };
  return {
    brokers,
    monto: c.montoEfectivo,
    alCambiarMonto: y(c.setAporte),
    objetivo: c.objetivoPlazo,
    alCambiarObjetivo: y(c.setObjetivoPlazo),
    riesgo: c.nivelRiesgo,
    alCambiarRiesgo: y(c.setNivelRiesgo),
    tieneTenencias: c.tieneTenencias,
    aporteInteligente: c.aporteInteligente,
    alCambiarAporteInteligente: y(c.setAporteInteligente),
    modoRebalanceo: c.modoRebalanceo,
    alCambiarModo: y(c.setModoRebalanceo),
  };
}
