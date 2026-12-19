/**
 * Espejo de `inversor/dominio/cartera/compras_multibroker.py` (G24, B6): la compra del aporte con varios brokers a la
 * vez, con una sola lista de compras y el costo en cada broker.
 *
 * 1. Se normaliza la selección (`[]` = todos, orden del catálogo, ids desconocidos fuera).
 * 2. Se arma la lista base **sin costos de broker** (`comprasConModo` con `broker: null`): es una sola (OG-4 a).
 * 3. Se mide esa lista en cada broker (`compararBrokers`) y se elige el más barato con dato.
 * 4. Con elegido, la lista final es la misma compra descontando **sus** costos de la liquidez (puede recortar lotes si
 *    no alcanza); sin elegido, la lista base, sin descontar nada y con costo «s/d».
 */

import {
  claseCostoPorTicker,
  compararBrokers,
  idsDelCatalogo,
  normalizarSeleccion,
  type ComparacionBrokers,
} from "./brokers";
import type { FilaAsignacion } from "./compras";
import type { CatalogoCostos, ComisionPropia } from "./costos";
import type { Dec } from "./decimal";
import {
  comprasConModo,
  type ModoRebalanceo,
  type ResultadoComprasModo,
  type TenenciaRebalanceo,
} from "./rebalanceo";
import type { FilaTarifa } from "./tarifas";

export interface OpcionesMultibroker {
  /** `[]` o `"todos"` = todos los del catálogo. */
  brokers: readonly string[] | string | null;
  principal: string | null;
  planes?: Readonly<Record<string, string>>;
  planDefecto?: string;
  catalogoCostos: CatalogoCostos | null | undefined;
  comisionesPropias?: readonly ComisionPropia[];
  tarifario?: readonly FilaTarifa[];
  lotes?: Record<string, number | undefined>;
  tenencias?: readonly TenenciaRebalanceo[];
  umbralRebalanceoPp?: number;
}

export interface ResultadoMultibroker extends ComparacionBrokers {
  /** La compra del broker elegido (o la base, sin costos, si no hay elegido). */
  compras: ResultadoComprasModo;
}

export function comprasMultibroker(
  modo: ModoRebalanceo,
  filas: readonly FilaAsignacion[],
  aporte: Dec | string | number,
  precios: Record<string, string | number | Dec | null | undefined>,
  opciones: OpcionesMultibroker,
): ResultadoMultibroker {
  const planes = opciones.planes ?? {};
  const planDefecto = opciones.planDefecto ?? "estandar";
  const propias = opciones.comisionesPropias ?? [];
  const tarifario = opciones.tarifario ?? [];
  const comunes = {
    lotes: opciones.lotes,
    tenencias: opciones.tenencias,
    umbralRebalanceoPp: opciones.umbralRebalanceoPp,
  };
  const base = comprasConModo(modo, filas, aporte, precios, { ...comunes, broker: null });
  const seleccion = normalizarSeleccion(opciones.brokers, idsDelCatalogo(opciones.catalogoCostos));
  const comparacion = compararBrokers(base.compras, claseCostoPorTicker(filas), aporte, seleccion, {
    principal: opciones.principal,
    planes,
    planDefecto,
    catalogo: opciones.catalogoCostos,
    propias,
    tarifario,
  });
  const elegido = comparacion.brokerElegido;
  const final =
    elegido === null
      ? base
      : comprasConModo(modo, filas, aporte, precios, {
          ...comunes,
          broker: elegido,
          plan: planes[elegido] || planDefecto,
          catalogoCostos: opciones.catalogoCostos,
          comisionesPropias: propias,
          tarifario,
        });
  return { ...comparacion, compras: final };
}
