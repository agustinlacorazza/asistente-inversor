import { fechaCorta, nombreCortoBroker } from "../../formato";
import type { BrokerResumen } from "../../dominio";
import type { ContextoDecision } from "../../motor";
import { TEXTOS } from "../../textos";
import type { OpcionMultiSelector } from "../../ui";

type Comisiones = ContextoDecision["comisiones"] | undefined;

const B = TEXTOS.decidir.brokers;

/** El texto de tarifa de un broker en la lista (G24 §2.3): lo que cargó la persona manda sobre el tarifario. */
export function descripcionTarifa(id: string, comisiones: Comisiones): string {
  if (comisiones?.propias?.some((f) => f.broker === id && f.valor != null)) return B.tarifaPropia;
  const filas = (comisiones?.tarifario ?? []).filter((f) => f.broker === id && f.valor != null);
  const fechas = filas.map((f) => f.fecha).filter((f): f is string => Boolean(f));
  if (filas.length > 0) {
    const ultima = [...fechas].sort().at(-1);
    return ultima ? B.tarifaDel(fechaCorta(ultima)) : B.tarifaCatalogo;
  }
  const planes = comisiones?.catalogo?.brokers?.[id]?.planes ?? {};
  const hayCatalogo = Object.values(planes).some((clases) =>
    Object.values(clases).some((a) => a.comision_pct != null),
  );
  return hayCatalogo ? B.tarifaCatalogo : B.tarifaSinDato;
}

/** Las opciones del `MultiSelector` de brokers: el catálogo de la API, con el principal y la tarifa de cada uno. */
export function armarOpcionesBrokers(
  catalogo: readonly BrokerResumen[],
  principal: string | null | undefined,
  comisiones: Comisiones,
): OpcionMultiSelector[] {
  return catalogo.map((b) => ({
    id: b.id,
    etiqueta: b.nombre,
    etiquetaCorta: nombreCortoBroker(b.id, b.nombre),
    descripcion: descripcionTarifa(b.id, comisiones),
    insignia: principal === b.id ? B.principal : undefined,
  }));
}
