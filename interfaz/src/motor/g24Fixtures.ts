import caso from "./__vectores__/g24_caso_economista.json";
import { compararBrokers, normalizarSeleccion, type CatalogoCostos, type ItemCosto } from "./index";

/** Fixture del Economista (`g24_casos_economista.md` §2.1) compartido por los tests de brokers. EJEMPLO INVENTADO. */

export const CATALOGO = caso.catalogoCostos as unknown as CatalogoCostos;
export const CLASES = { SPY: "cedear", QQQ: "cedear", LT03: "letras", XB01: "bonos" };
export const LISTA: ItemCosto[] = [
  { ticker: "SPY", monto: "400000.00" },
  { ticker: "QQQ", monto: "100000.00" },
  { ticker: "LT03", monto: "200000.00" },
  { ticker: "XB01", monto: "100000.00" },
  { ticker: "LIQUIDEZ", monto: "200000.00" },
];
export const APORTE = "1000000";

export function seleccion(ids: string[]) {
  return normalizarSeleccion(ids, Object.keys(CATALOGO.brokers ?? {}));
}

export function comparar(
  ids: string[],
  principal: string | null,
  extra: Partial<Parameters<typeof compararBrokers>[4]> = {},
) {
  return compararBrokers(LISTA, CLASES, APORTE, seleccion(ids), {
    principal,
    catalogo: CATALOGO,
    ...extra,
  });
}

/** Copia del catálogo con brokers nuevos o cambiados (todo `estandar`). */
export function conBrokers(nuevos: Record<string, unknown>): CatalogoCostos {
  const brokers = { ...(CATALOGO.brokers as Record<string, unknown>), ...nuevos };
  return { ...CATALOGO, brokers } as unknown as CatalogoCostos;
}

export function planDe(
  pct: Record<string, string | null>,
  banderas: { der: boolean | null; iva: boolean | null },
  minimo: string | null = null,
) {
  const arancel = (clase: string) => ({
    comision_pct: pct[clase] ?? null,
    minimo_ars: minimo,
    incluye_derechos: banderas.der,
    incluye_iva: banderas.iva,
  });
  return {
    nombre: "X",
    planes: {
      estandar: { cedear: arancel("cedear"), letras: arancel("letras"), bonos: arancel("bonos") },
    },
  };
}
