/**
 * Espejo exacto de `inversor/dominio/cartera/compras_con_costos.py` en punto fijo Decimal.
 */

import { compras as comprasAislado, cantidadLotes, type FilaAsignacion } from "./compras";
import { costoOperacion, type CatalogoCostos, type ComisionPropia } from "./costos";
import { Dec } from "./decimal";

export const LIQUIDEZ = "LIQUIDEZ";

export type ModoRebalanceo = "aislado" | "rebalanceo_compra" | "rebalanceo_compra_venta";

export interface TenenciaRebalanceo {
  ticker: string;
  cantidad?: string | number | null;
  valor_ars?: string | number | null;
}

export interface ItemOrdenTS {
  ticker: string;
  lado: "compra" | "venta";
  cantidad: number | null;
  precio: string | null;
  monto: string;
  nota: string;
}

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

const MAPA_CLASE_COSTO: Record<string, string> = {
  mercado_amplio: "cedear",
  tecnologia_ia: "cedear",
  energia: "cedear",
  refugio: "cedear",
  cripto: "cedear",
  acciones_ar: "acciones_ar",
  bonos_usd: "bonos",
  pesos: "letras",
  dolares: "dolar_mep",
  liquidez: "fci",
};

function fmt2(val: Dec): string {
  return val.toFixed(2);
}

function evaluarCostosLista(
  items: readonly ItemOrdenTS[],
  claseDeTk: Record<string, string>,
  broker: string | null | undefined,
  plan: string,
  catalogoCostos: CatalogoCostos | null | undefined,
  comisionesPropias: readonly ComisionPropia[],
): { total: Dec | null; desglose: DesgloseCostoItemTS[]; avisos: string[] } {
  if (!broker || !catalogoCostos) {
    return { total: Dec.CERO, desglose: [], avisos: [] };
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

function armarItemsAislado(
  filas: readonly FilaAsignacion[],
  aporte: Dec,
  precios: Record<string, Dec>,
  lotes: Record<string, number | undefined>,
): { items: ItemOrdenTS[]; sinAsignar: Dec } {
  const { compras: crudo, sinAsignar } = comprasAislado(filas, aporte, precios, lotes);
  const salida: ItemOrdenTS[] = crudo.map((it) => {
    const px = it.ticker !== LIQUIDEZ ? precios[it.ticker] : undefined;
    const monto =
      it.cantidad !== null && px !== undefined ? Dec.from(it.cantidad).mul(px) : Dec.from(it.monto);
    return {
      ticker: it.ticker,
      lado: "compra",
      cantidad: it.cantidad,
      precio: px !== undefined ? fmt2(px) : null,
      monto: fmt2(monto),
      nota: it.nota || "",
    };
  });
  return { items: salida, sinAsignar: Dec.from(sinAsignar) };
}

function armarItemsRebalanceo(
  modo: ModoRebalanceo,
  filas: readonly FilaAsignacion[],
  aporte: Dec,
  precios: Record<string, Dec>,
  lotes: Record<string, number | undefined>,
  tenencias: readonly TenenciaRebalanceo[],
  umbralRebalanceoPp: number,
): { items: ItemOrdenTS[]; sinAsignar: Dec } {
  const valorPorTk: Record<string, Dec> = {};
  const cantPorTk: Record<string, Dec> = {};

  for (const row of tenencias) {
    const tk = String(row.ticker ?? "").toUpperCase();
    if (!tk) continue;
    if (row.valor_ars !== undefined && row.valor_ars !== null) {
      const v = Dec.from(String(row.valor_ars)).max(Dec.CERO);
      valorPorTk[tk] = (valorPorTk[tk] ?? Dec.CERO).add(v);
    }
    if (row.cantidad !== undefined && row.cantidad !== null) {
      const q = Dec.from(String(row.cantidad)).max(Dec.CERO);
      cantPorTk[tk] = (cantPorTk[tk] ?? Dec.CERO).add(q);
    }
  }

  let totalActual = Dec.CERO;
  for (const v of Object.values(valorPorTk)) {
    totalActual = totalActual.add(v);
  }
  if (totalActual.lte(Dec.CERO)) {
    return armarItemsAislado(filas, aporte, precios, lotes);
  }

  const totalObjetivo = totalActual.add(aporte);
  const umbral = Dec.from(String(umbralRebalanceoPp));
  const ventas: ItemOrdenTS[] = [];
  let cajaVentas = Dec.CERO;

  if (modo === "rebalanceo_compra_venta") {
    const pesoPorTk: Record<string, Dec> = {};
    for (const f of filas) {
      if (f.ticker !== LIQUIDEZ) {
        pesoPorTk[f.ticker.toUpperCase()] = Dec.from(String(f.peso));
      }
    }
    const tenOrdenadas = Object.entries(valorPorTk).sort((a, b) => {
      const cmpV = b[1].cmp(a[1]);
      if (cmpV !== 0) return cmpV;
      return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0;
    });
    for (const [tk, valAct] of tenOrdenadas) {
      const px = precios[tk];
      if (!px || px.lte(Dec.CERO)) continue;
      const wObjPct = pesoPorTk[tk] ?? Dec.CERO;
      const wActPct = valAct.div(totalActual).mul(Dec.CIEN);
      const excesoPp = wActPct.sub(wObjPct);
      if (excesoPp.lte(umbral)) continue;
      const objVal = totalObjetivo.mul(wObjPct).div(Dec.CIEN);
      const excedenteArs = valAct.sub(objVal).max(Dec.CERO);
      const lote = Math.max(1, Math.trunc(lotes[tk] ?? 1));
      const qCant = cantPorTk[tk] ?? Dec.CERO;
      const qMaxLotes = Number(qCant.div(Dec.from(lote)).floorBigInt()) * lote;
      const qVender = Math.min(qMaxLotes, cantidadLotes(excedenteArs, px, lote));
      if (qVender > 0) {
        const montoV = Dec.from(qVender).mul(px);
        cajaVentas = cajaVentas.add(montoV);
        ventas.push({
          ticker: tk,
          lado: "venta",
          cantidad: -qVender,
          precio: fmt2(px),
          monto: fmt2(montoV),
          nota: "Venta por rebalanceo sobre umbral",
        });
      }
    }
  }

  let liqPeso = Dec.CERO;
  for (const f of filas) {
    if (f.ticker === LIQUIDEZ) liqPeso = liqPeso.add(Dec.from(String(f.peso)));
  }
  const objetivoLiq = totalObjetivo.mul(liqPeso).div(Dec.CIEN);
  const cajaTotal = aporte.add(cajaVentas);
  const reservaLiq = cajaTotal.min(objetivoLiq.sub(valorPorTk[LIQUIDEZ] ?? Dec.CERO).max(Dec.CERO));
  const cajaCompras = cajaTotal.sub(reservaLiq).max(Dec.CERO);

  interface CandCompra {
    faltante: Dec;
    idx: number;
    tk: string;
    px: Dec;
    lote: number;
  }
  const candidatos: CandCompra[] = [];
  for (let idx = 0; idx < filas.length; idx++) {
    const f = filas[idx];
    if (!f) continue;
    const tk = f.ticker;
    if (tk === LIQUIDEZ) continue;
    const px = precios[tk];
    if (!px || px.lte(Dec.CERO)) continue;
    const objVal = totalObjetivo.mul(Dec.from(String(f.peso))).div(Dec.CIEN);
    const actVal = valorPorTk[tk.toUpperCase()] ?? Dec.CERO;
    const ventaRec = ventas.find((v) => v.ticker === tk.toUpperCase());
    const vRec = ventaRec ? Dec.from(ventaRec.monto) : Dec.CERO;
    const faltante = objVal.sub(actVal.sub(vRec));
    if (faltante.gt(Dec.CERO)) {
      const lote = Math.max(1, Math.trunc(lotes[tk] ?? 1));
      candidatos.push({ faltante, idx, tk, px, lote });
    }
  }

  candidatos.sort((a, b) => {
    const cmpF = b.faltante.cmp(a.faltante);
    if (cmpF !== 0) return cmpF;
    return a.idx - b.idx;
  });

  const cantCompra: Record<string, number> = {};
  for (const c of candidatos) cantCompra[c.tk] = 0;
  let restante = cajaCompras;

  for (const c of candidatos) {
    const deseado = c.faltante.min(restante);
    const q = cantidadLotes(deseado, c.px, c.lote);
    if (q > 0) {
      cantCompra[c.tk] = (cantCompra[c.tk] ?? 0) + q;
      restante = restante.sub(Dec.from(q).mul(c.px));
    }
  }

  let progreso = true;
  const dos = Dec.from(2);
  while (progreso) {
    progreso = false;
    for (const c of candidatos) {
      const costoLote = c.px.mul(c.lote);
      const qActC = cantCompra[c.tk] ?? 0;
      const comprado = Dec.from(qActC).mul(c.px);
      const quedaFalta = c.faltante.sub(comprado);
      if (costoLote.lte(restante) && quedaFalta.gte(costoLote.div(dos))) {
        cantCompra[c.tk] = qActC + c.lote;
        restante = restante.sub(costoLote);
        progreso = true;
        break;
      }
    }
  }

  const salida: ItemOrdenTS[] = [...ventas];
  let gastadoCompras = Dec.CERO;
  for (const f of filas) {
    const tk = f.ticker;
    if (tk === LIQUIDEZ) continue;
    if (!(tk in cantCompra)) continue;
    const px = precios[tk];
    if (!px) continue;
    const q = cantCompra[tk] ?? 0;
    const mItem = Dec.from(q).mul(px);
    gastadoCompras = gastadoCompras.add(mItem);
    salida.push({
      ticker: tk,
      lado: "compra",
      cantidad: q,
      precio: fmt2(px),
      monto: fmt2(mItem),
      nota: q > 0 ? "" : "No alcanza para 1 unidad: acumúlalo para el mes que viene.",
    });
  }

  const liqFinal = cajaTotal.sub(gastadoCompras).max(Dec.CERO);
  salida.push({
    ticker: LIQUIDEZ,
    lado: "compra",
    cantidad: null,
    precio: null,
    monto: fmt2(liqFinal),
    nota: "",
  });
  return { items: salida, sinAsignar: liqFinal };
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
  let evalCostos = evaluarCostosLista(
    items,
    claseDeTk,
    opciones.broker,
    plan,
    opciones.catalogoCostos,
    comisionesPropias,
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
      );
      if (evalCostos.total === null) break;
    }
  }

  const liqItem = items.find((it) => it.ticker === LIQUIDEZ);
  const liqMonto = liqItem ? Dec.from(liqItem.monto) : Dec.CERO;
  return {
    compras: items,
    liquidez: fmt2(liqMonto),
    sinAsignar: fmt2(!opciones.broker || !opciones.catalogoCostos ? sinAsignarRef : Dec.CERO),
    costoTotal: evalCostos.total !== null ? fmt2(evalCostos.total) : null,
    desgloseCostos: evalCostos.desglose,
    avisos: evalCostos.avisos,
  };
}
