import { nombreCortoBroker } from "../../formato";
import type { BrokerResumen } from "../../dominio";
import { TEXTOS } from "../../textos";
import { MultiSelector, type SalidaMultiSelector } from "../../ui";

/**
 * «Brokers que usás» (G24 §2.11): el mismo `MultiSelector` de «Decidir hoy», pero lo que se elige acá es la
 * lista guardada en `perfil.brokers.seleccionados` (vacía = todos). Lo que se elige en «Decidir hoy» no la cambia.
 */
export function BrokersUsados({
  catalogo,
  elegidos,
  principal,
  estado,
  alReintentar,
  alCambiar,
}: {
  catalogo: readonly BrokerResumen[];
  /** `perfil.brokers.seleccionados`: la lista vacía significa «todos». */
  elegidos: readonly string[];
  principal: string | null;
  estado: "listo" | "cargando" | "error";
  alReintentar: () => void;
  /** Recibe la lista a guardar: vacía cuando se eligen todos. */
  alCambiar: (siguiente: string[]) => void;
}) {
  const opciones = catalogo.map((b) => ({
    id: b.id,
    etiqueta: b.nombre,
    etiquetaCorta: nombreCortoBroker(b.id, b.nombre),
    insignia: principal === b.id ? TEXTOS.decidir.brokers.principal : undefined,
  }));
  return (
    <MultiSelector
      etiqueta={TEXTOS.decidir.brokers.configuracion.etiqueta}
      opciones={opciones}
      valor={elegidos.length === 0 ? "todos" : elegidos}
      estado={estado}
      alReintentar={alReintentar}
      alCambiar={(valor: SalidaMultiSelector) => alCambiar(valor === "todos" ? [] : valor)}
    />
  );
}
