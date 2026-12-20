import { useMemo } from "react";
import type { BrokerResumen } from "../../dominio";
import type { ContextoDecision } from "../../motor";
import { TEXTOS } from "../../textos";
import {
  AYUDA_BROKERS_DECIDIR,
  Globo,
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
  compacto = false,
  className,
}: {
  catalogo: readonly BrokerResumen[];
  principal: string | null | undefined;
  comisiones: ContextoDecision["comisiones"] | undefined;
  valor: readonly string[] | "todos";
  estado: "listo" | "cargando" | "error";
  alReintentar: () => void;
  alCambiar: (valor: SalidaMultiSelector) => void;
  /** En la barra de decisión: sin la línea de ayuda debajo; el texto va en un globo del botón. */
  compacto?: boolean;
  className?: string;
}) {
  const opciones = useMemo(
    () => armarOpcionesBrokers(catalogo, principal, comisiones),
    [catalogo, principal, comisiones],
  );
  const sinTarifas = useMemo(() => {
    const elegidos = valor === "todos" ? catalogo.map((b) => b.id) : valor;
    return !elegidos.some((id) => descripcionTarifa(id, comisiones) !== B.tarifaSinDato);
  }, [catalogo, comisiones, valor]);
  const ayuda = sinTarifas ? AYUDA_SIN_TARIFAS : AYUDA_BROKERS_DECIDIR;
  const selector = (
    <MultiSelector
      etiqueta={TEXTOS.decidir.brokers.etiqueta}
      opciones={opciones}
      valor={valor}
      estado={estado}
      alReintentar={alReintentar}
      alCambiar={alCambiar}
      ayuda={compacto ? undefined : ayuda}
      compacto={compacto}
      className={compacto ? undefined : className}
    />
  );
  if (!compacto) return selector;
  if (estado !== "listo") return <div className={className}>{selector}</div>;
  const textoAyuda =
    valor === "todos" ? ayuda.todos : valor.length === 1 ? ayuda.uno : ayuda.varios;
  return (
    <Globo contenido={textoAyuda}>
      <div className={className}>{selector}</div>
    </Globo>
  );
}
