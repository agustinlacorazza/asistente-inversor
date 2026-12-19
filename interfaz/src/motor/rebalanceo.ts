/**
 * Espejo exacto de `inversor/dominio/cartera/compras_con_costos.py` en punto fijo Decimal.
 */

import {
  armarItemsAislado,
  armarItemsRebalanceo,
  fmt2,
  type ItemOrdenTS,
  type ModoRebalanceo,
  type TenenciaRebalanceo,
} from "./armarItems";
import { LIQUIDEZ, type FilaAsignacion } from "./compras";
import {
  costoOperacion,
  MAPA_CLASE_COSTO,
  type CatalogoCostos,
  type ComisionPropia,
} from "./costos";
import { Dec } from "./decimal";
import type { FilaTarifa } from "./tarifas";

export { LIQUIDEZ };
export type { ItemOrdenTS, ModoRebalanceo, TenenciaRebalanceo };

export interface DesgloseCostoItemTS {
  ticker: string;
  lado: string;
  clase: string;
  monto: string;
  costo: string | null;
}

export interface ResultadoComprasModo {
  compras: ItemOrdenTS[];
  liquidez: string;
  sinAsignar: string;
  costoTotal: string | null;
  desgloseCostos: DesgloseCostoItemTS[];
  avisos: string[];
}

/** Un catálogo ausente o vacío (`{}`) cuenta como ausente, igual que en Python. */
export function catalogoVacio(cat: CatalogoCostos | null | undefined): boolean {
  return !cat || Object.keys(cat).length === 0;
}

function evaluarCostosLista(
  items: readonly ItemOrdenTS[],
  claseDeTk: Record<string, string>,
  broker: string | null | undefined,
  plan: string,
  catalogoCostos: CatalogoCostos | null | undefined,
  comisionesPropias: readonly ComisionPropia[],
  tarifario: readonly FilaTarifa[] = [],
): { total: Dec | null; desglose: DesgloseCostoItemTS[]; avisos: string[] } {
  if (!broker || !catalogoCostos || catalogoVacio(catalogoCostos)) {
    // Sin broker o sin catálogo el costo es «s/d», nunca 0 (OG-4 d).
    return { total: null, desglose: [], avisos: [] };
  }

  let total = Dec.CERO;
  const desglose: DesgloseCostoItemTS[] = [];
  let faltaComision = false;

  for (const it of items) {
    if (it.ticker === LIQUIDEZ) continue;
    const montoAbs = Dec.from(it.monto).abs();
    if (montoAbs.lte(Dec.CERO)) continue;
    const claseCartera = claseDeTk[it.ticker] ?? "mercado_amplio";
    const claseCosto = MAPA_CLASE_COSTO[claseCartera] ?? "cedear";
    const lado = it.lado || "compra";
    const desg = costoOperacion(
      montoAbs,
      broker,
      plan,
      claseCosto,
      lado,
      catalogoCostos,
      comisionesPropias,
      undefined,
      undefined,
      tarifario,
    );
    if (desg.totalArs === null) {
      faltaComision = true;
      desglose.push({
        ticker: it.ticker,
        lado,
        clase: claseCosto,
        monto: fmt2(montoAbs),
        costo: null,
      });
    } else {
      total = total.add(Dec.from(desg.totalArs));
      desglose.push({
        ticker: it.ticker,
        lado,
        clase: claseCosto,
        monto: fmt2(montoAbs),
        costo: fmt2(Dec.from(desg.totalArs)),
      });
    }
  }

  if (faltaComision) {
    return {
      total: null,
      desglose,
      avisos: [`Cargá la comisión de ${broker} en Mi cartera / Costos.`],
    };
  }
  return { total: total.roundHalfEven(2), desglose, avisos: [] };
}

function prioridadRecorte(items: readonly ItemOrdenTS[], pesoPorTk: Record<string, Dec>): number[] {
  const indices: number[] = [];
  for (let i = 0; i < items.length; i++) {
    const it = items[i];
    if (it && it.ticker !== LIQUIDEZ && it.lado === "compra" && (it.cantidad ?? 0) > 0) {
      indices.push(i);
    }
  }
  indices.sort((a, b) => {
    const itA = items[a];
    const itB = items[b];
    const pa = (itA ? pesoPorTk[itA.ticker] : undefined) ?? Dec.CERO;
    const pb = (itB ? pesoPorTk[itB.ticker] : undefined) ?? Dec.CERO;
    const cmpP = pa.cmp(pb);
    if (cmpP !== 0) return cmpP;
    return a - b;
  });
  return indices;
}

export function comprasConModo(
  modo: ModoRebalanceo,
  filas: readonly FilaAsignacion[],
  aporte: Dec | string | number,
  precios: Record<string, string | number | Dec | null | undefined>,
  opciones: {
    lotes?: Record<string, number | undefined>;
    tenencias?: readonly TenenciaRebalanceo[];
    broker?: string | null;
    plan?: string;
    catalogoCostos?: CatalogoCostos | null;
    comisionesPropias?: readonly ComisionPropia[];
    tarifario?: readonly FilaTarifa[];
    umbralRebalanceoPp?: number;
  } = {},
): ResultadoComprasModo {
  const aporteDec = Dec.from(aporte).max(Dec.CERO);
  const preciosDec: Record<string, Dec> = {};
  for (const [k, v] of Object.entries(precios)) {
    if (v !== null && v !== undefined && v !== "") {
      const d = Dec.from(v);
      if (d.gt(Dec.CERO)) preciosDec[k] = d;
    }
  }
  const lotesMap: Record<string, number> = {};
  for (const [k, v] of Object.entries(opciones.lotes ?? {})) {
    if (v !== undefined) lotesMap[k] = Math.max(1, Math.trunc(v));
  }
  const claseDeTk: Record<string, string> = {};
  const pesoPorTk: Record<string, Dec> = {};
  for (const f of filas) {
    claseDeTk[f.ticker] = f.clase ?? "mercado_amplio";
    pesoPorTk[f.ticker] = Dec.from(String(f.peso ?? 0));
  }

  const tenLista = opciones.tenencias ?? [];
  let items: ItemOrdenTS[];
  let sinAsignarRef: Dec;
  if (modo === "aislado" || tenLista.length === 0) {
    const res = armarItemsAislado(filas, aporteDec, preciosDec, lotesMap);
    items = res.items;
    sinAsignarRef = res.sinAsignar;
  } else {
    const res = armarItemsRebalanceo(
      modo,
      filas,
      aporteDec,
      preciosDec,
      lotesMap,
      tenLista,
      opciones.umbralRebalanceoPp ?? 5.0,
    );
    items = res.items;
    sinAsignarRef = Dec.CERO;
  }

  const plan = opciones.plan ?? "estandar";
  const comisionesPropias = opciones.comisionesPropias ?? [];
  const tarifario = opciones.tarifario ?? [];
  let evalCostos = evaluarCostosLista(
    items,
    claseDeTk,
    opciones.broker,
    plan,
    opciones.catalogoCostos,
    comisionesPropias,
    tarifario,
  );

  if (evalCostos.total !== null && evalCostos.total.gt(Dec.CERO)) {
    for (let iter = 0; iter < 30; iter++) {
      let ventasTot = Dec.CERO;
      let comprasTot = Dec.CERO;
      for (const it of items) {
        if (it.lado === "venta") ventasTot = ventasTot.add(Dec.from(it.monto));
        else if (it.ticker !== LIQUIDEZ) comprasTot = comprasTot.add(Dec.from(it.monto));
      }
      const liqNeta = aporteDec.add(ventasTot).sub(comprasTot).sub(evalCostos.total);
      if (liqNeta.gte(Dec.CERO)) {
        for (const it of items) {
          if (it.ticker === LIQUIDEZ) it.monto = fmt2(liqNeta);
        }
        break;
      }
      const cands = prioridadRecorte(items, pesoPorTk);
      const idxRec = cands[0];
      if (idxRec === undefined) break;
      const itemRec = items[idxRec];
      if (!itemRec) break;
      const tkRec = itemRec.ticker;
      const loteRec = lotesMap[tkRec] ?? 1;
      const qAct = itemRec.cantidad ?? 0;
      const qNew = Math.max(0, qAct - loteRec);
      const pxRec = preciosDec[tkRec];
      if (!pxRec) break;
      itemRec.cantidad = qNew;
      itemRec.monto = fmt2(Dec.from(qNew).mul(pxRec));
      if (qNew === 0) {
        itemRec.nota = "No alcanza descontando comisiones.";
      }
      evalCostos = evaluarCostosLista(
        items,
        claseDeTk,
        opciones.broker,
        plan,
        opciones.catalogoCostos,
        comisionesPropias,
        tarifario,
      );
      if (evalCostos.total === null) break;
    }
  }

  const liqItem = items.find((it) => it.ticker === LIQUIDEZ);
  const liqMonto = liqItem ? Dec.from(liqItem.monto) : Dec.CERO;
  return {
    compras: items,
    liquidez: fmt2(liqMonto),
    sinAsignar: fmt2(
      !opciones.broker || catalogoVacio(opciones.catalogoCostos) ? sinAsignarRef : Dec.CERO,
    ),
    costoTotal: evalCostos.total !== null ? fmt2(evalCostos.total) : null,
    desgloseCostos: evalCostos.desglose,
    avisos: evalCostos.avisos,
  };
}
