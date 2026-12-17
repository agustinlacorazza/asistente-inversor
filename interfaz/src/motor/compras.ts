/**
 * Espejo exacto de `inversor/dominio/cartera/asignacion.py::compras` y `nucleo/dinero.py::cantidad_lotes`.
 */

import { Dec } from "./decimal";

export const LIQUIDEZ = "LIQUIDEZ";

export interface FilaAsignacion {
  clase: string;
  ticker: string;
  peso: number;
  estrategico?: number;
  motivo?: string;
}

export interface ItemCompraAislada {
  ticker: string;
  cantidad: number | null;
  precio: string | null;
  monto: string;
  nota: string;
}

export interface ResultadoComprasAisladas {
  compras: ItemCompraAislada[];
  sinAsignar: string;
}

export function cantidadLotes(montoArs: Dec, precio: Dec, lote = 1): number {
  if (montoArs.lte(Dec.CERO) || precio.lte(Dec.CERO) || lote <= 0) {
    return 0;
  }
  const costoLote = precio.mul(lote);
  if (costoLote.raw <= 0n) {
    return 0;
  }
  const lotes = Number(montoArs.raw / costoLote.raw);
  return Math.max(0, lotes * lote);
}

export function compras(
  filas: readonly FilaAsignacion[],
  aporte: Dec | string | number,
  precios: Record<string, string | number | Dec | null | undefined>,
  lotes: Record<string, number | undefined> = {},
): ResultadoComprasAisladas {
  const aporteDec = Dec.from(aporte);
  const objetivo: Record<string, Dec> = {};
  for (const f of filas) {
    objetivo[f.ticker] = aporteDec.mul(Dec.from(String(f.peso))).div(Dec.CIEN);
  }

  const preciosDec: Record<string, Dec> = {};
  const loteDe: Record<string, number> = {};
  const cantidad: Record<string, number> = {};

  for (const f of filas) {
    const t = f.ticker;
    if (t === LIQUIDEZ) continue;
    const rawPx = precios[t];
    if (rawPx === null || rawPx === undefined || rawPx === "") continue;
    const px = Dec.from(rawPx);
    if (px.lte(Dec.CERO)) continue;
    const lote = Math.max(1, Math.trunc(lotes[t] ?? 1));
    preciosDec[t] = px;
    loteDe[t] = lote;
    const obj = objetivo[t] ?? Dec.CERO;
    cantidad[t] = cantidadLotes(obj, px, lote);
  }

  let invertido = Dec.CERO;
  let sumObj = Dec.CERO;
  for (const t of Object.keys(cantidad)) {
    const px = preciosDec[t];
    const q = cantidad[t] ?? 0;
    if (px) invertido = invertido.add(Dec.from(q).mul(px));
    sumObj = sumObj.add(objetivo[t] ?? Dec.CERO);
  }
  let resto = sumObj.sub(invertido);
  const dos = Dec.from(2);

  while (true) {
    let elegido: string | null = null;
    let mejorFalta: Dec | null = null;

    for (const f of filas) {
      const t = f.ticker;
      const px = preciosDec[t];
      if (!px || !(t in cantidad)) continue;
      const q = cantidad[t] ?? 0;
      const lote = loteDe[t] ?? 1;
      const falta = (objetivo[t] ?? Dec.CERO).sub(Dec.from(q).mul(px));
      const costoLote = px.mul(lote);
      if (costoLote.lte(resto) && falta.gte(costoLote.div(dos))) {
        if (mejorFalta === null || falta.gt(mejorFalta)) {
          mejorFalta = falta;
          elegido = t;
        }
      }
    }

    if (elegido === null) break;
    const pxEl = preciosDec[elegido];
    const loteEl = loteDe[elegido] ?? 1;
    if (!pxEl) break;
    cantidad[elegido] = (cantidad[elegido] ?? 0) + loteEl;
    resto = resto.sub(pxEl.mul(loteEl));
  }

  const salida: ItemCompraAislada[] = [];
  for (const f of filas) {
    const t = f.ticker;
    const objT = objetivo[t] ?? Dec.CERO;
    const pxT = preciosDec[t];
    if (t === LIQUIDEZ) {
      const montoLiq = objT.add(resto);
      salida.push({
        ticker: t,
        cantidad: null,
        precio: null,
        monto: montoLiq.toFixed(2),
        nota: "",
      });
      resto = Dec.CERO;
    } else if (pxT && t in cantidad) {
      const q = cantidad[t] ?? 0;
      const montoItem = Dec.from(q).mul(pxT);
      salida.push({
        ticker: t,
        cantidad: q,
        precio: pxT.toFixed(2),
        monto: montoItem.toFixed(2),
        nota: q > 0 ? "" : "No alcanza para 1 unidad: acumúlalo para el mes que viene.",
      });
    } else {
      resto = resto.add(objT);
      salida.push({
        ticker: t,
        cantidad: null,
        precio: null,
        monto: "0.00",
        nota: "Sin precio local: revísalo en tu broker.",
      });
    }
  }

  const sinAsignar = resto.max(Dec.CERO).toFixed(2);
  return { compras: salida, sinAsignar };
}
