import type { FilaAsignacion, ItemOrdenTS } from "../../motor";
import type { FilaCompraTabla } from "./tipos";

interface CompraApi {
  ticker: string;
  monto?: string | null;
  cantidad?: number | null;
  precio?: string | null;
  nota?: string | null;
}

/**
 * Las filas de «Qué comprar ahora»: las del motor; si todavía no hay contexto de decisión, las de la recomendación
 * del informe.
 */
export function armarFilasCompra(
  itemsMotor: readonly ItemOrdenTS[],
  filas: readonly FilaAsignacion[],
  comprasInforme: readonly CompraApi[],
  aporte: number,
): FilaCompraTabla[] {
  const filasPorTk = new Map(filas.map((f) => [f.ticker, f]));
  if (itemsMotor.length > 0) {
    return itemsMotor.map((c, idx) => {
      const fila = filasPorTk.get(c.ticker);
      const claseRaw = c.ticker === "LIQUIDEZ" ? "liquidez" : (fila?.clase ?? "mercado_amplio");
      const montoNum = Number(c.monto || 0);
      return {
        clave: `${c.lado}-${c.ticker}-${idx}`,
        ticker: c.ticker,
        lado: c.lado,
        clase: claseRaw,
        cantidad: c.cantidad,
        precio: c.precio,
        monto: montoNum,
        pesoPct: aporte > 0 ? (montoNum / aporte) * 100 : 0,
        nota: c.nota,
      };
    });
  }
  return comprasInforme.map((c, idx) => ({
    clave: `api-${c.ticker}-${idx}`,
    ticker: c.ticker,
    lado: "compra",
    clase: c.ticker === "LIQUIDEZ" ? "liquidez" : "mercado_amplio",
    cantidad: c.cantidad ?? null,
    precio: c.precio ?? null,
    monto: Number(c.monto || 0),
    pesoPct: aporte > 0 ? (Number(c.monto || 0) / aporte) * 100 : 0,
    nota: c.nota ?? "",
  }));
}
