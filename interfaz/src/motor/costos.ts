/**
 * Espejo exacto de `inversor/dominio/costos/calculo.py` en punto fijo Decimal.
 */

import { Dec } from "./decimal";

export type LadoOperacion = "compra" | "venta";

export interface ComisionPropia {
  broker: string;
  plan: string;
  clase: string;
  campo: string;
  valor: string | number | boolean | null;
  desde?: string | null;
}

export interface ArancelInfo {
  comision_pct?: string | number | null;
  minimo_ars?: string | number | null;
  comision_pct_venta?: string | number | null;
  minimo_ars_venta?: string | number | null;
  incluye_derechos?: boolean | null;
  incluye_iva?: boolean | null;
  suscripcion_pct?: string | number | null;
  rescate_pct?: string | number | null;
  fuente?: string | null;
}

export interface CatalogoCostos {
  fuentes?: Record<string, { titulo?: string; url?: string }>;
  mercado?: {
    derechos?: Record<string, { pct?: string | number | null; fuente?: string }>;
    iva_pct?: { valor?: string | number | null; fuente?: string };
    iva_sobre_derechos?: { valor?: boolean | null; fuente?: string };
  };
  brokers?: Record<
    string,
    {
      nombre?: string;
      fuente?: string;
      planes?: Record<string, Record<string, ArancelInfo>>;
    }
  >;
}

export interface DesgloseCostoTS {
  totalArs: string | null;
  comisionArs: string | null;
  derechosArs: string | null;
  ivaArs: string | null;
  minimoActuo: boolean;
  incierto: boolean;
  motivoSd: string;
}

function aDec(val: unknown): Dec | null {
  if (val === null || val === undefined || val === "") {
    return null;
  }
  if (val instanceof Dec) {
    return val;
  }
  return Dec.from(String(val));
}

function q2(val: Dec): Dec {
  return val.roundHalfEven(2);
}

function desgloseSd(motivo: string): DesgloseCostoTS {
  return {
    totalArs: null,
    comisionArs: null,
    derechosArs: null,
    ivaArs: null,
    minimoActuo: false,
    incierto: false,
    motivoSd: motivo,
  };
}

export function costoOperacion(
  montoArs: Dec | string | number,
  broker: string,
  plan: string,
  clase: string,
  lado: LadoOperacion | string,
  catalogo: CatalogoCostos,
  comisionesPropias: readonly ComisionPropia[] = [],
  montoUsd?: Dec | string | number | null,
  mep?: Dec | string | number | null,
): DesgloseCostoTS {
  let monto: Dec;
  if (montoUsd !== undefined && montoUsd !== null) {
    const mepDec = aDec(mep);
    const usdDec = aDec(montoUsd) ?? Dec.CERO;
    if (mepDec === null || mepDec.lte(Dec.CERO)) {
      return desgloseSd("Sin cotización de dólar MEP para convertir el monto a pesos.");
    }
    monto = usdDec.mul(mepDec);
  } else {
    monto = aDec(montoArs) ?? Dec.CERO;
  }

  const bInfo = catalogo.brokers?.[broker] ?? {};
  const planInfo = bInfo.planes?.[plan] ?? {};
  const arancel: Record<string, unknown> = { ...(planInfo[clase] ?? {}) };
  for (const item of comisionesPropias) {
    if (item.broker === broker && item.plan === plan && item.clase === clase) {
      arancel[item.campo] = item.valor;
    }
  }

  if (monto.lte(Dec.CERO)) {
    return {
      totalArs: "0.00",
      comisionArs: "0.00",
      derechosArs: "0.00",
      ivaArs: "0.00",
      minimoActuo: false,
      incierto: false,
      motivoSd: "",
    };
  }

  const mercado = catalogo.mercado ?? {};
  const ivaPct = aDec(mercado.iva_pct?.valor);

  if (clase === "fci") {
    const campo = lado === "compra" ? "suscripcion_pct" : "rescate_pct";
    const tasa = aDec(arancel[campo]);
    if (tasa === null) {
      return desgloseSd(`${broker}: falta ${campo} de FCI.`);
    }
    const comV = q2(monto.mul(tasa).div(Dec.CIEN));
    return {
      totalArs: comV.toFixed(2),
      comisionArs: comV.toFixed(2),
      derechosArs: "0.00",
      ivaArs: "0.00",
      minimoActuo: false,
      incierto: false,
      motivoSd: "",
    };
  }

  let comPct: Dec | null;
  let minArs: Dec | null;
  if (
    lado === "venta" &&
    arancel.comision_pct_venta !== undefined &&
    arancel.comision_pct_venta !== null
  ) {
    comPct = aDec(arancel.comision_pct_venta);
    minArs =
      arancel.minimo_ars_venta !== undefined && arancel.minimo_ars_venta !== null
        ? aDec(arancel.minimo_ars_venta)
        : aDec(arancel.minimo_ars);
  } else {
    comPct = aDec(arancel.comision_pct);
    minArs = aDec(arancel.minimo_ars);
  }

  if (comPct === null) {
    return desgloseSd(`${broker}: falta comisión de ${clase} en el catálogo.`);
  }

  const comBruta = monto.mul(comPct).div(Dec.CIEN);
  const minimoActuo = Boolean(minArs !== null && minArs.gt(comBruta));
  const comVal = q2(minimoActuo && minArs !== null ? minArs : comBruta);

  const inclDer = arancel.incluye_derechos as boolean | null | undefined;
  let incierto = false;
  const claseDer = clase === "dolar_mep" ? "bonos" : clase;
  const derInfo = mercado.derechos?.[claseDer] ?? {};

  let derVal = Dec.CERO;
  if (inclDer !== true) {
    if (inclDer === null || inclDer === undefined) {
      incierto = true;
    }
    const derPct = aDec(derInfo.pct);
    if (derPct === null) {
      return desgloseSd(`Faltan derechos de mercado para ${claseDer}.`);
    }
    derVal = q2(monto.mul(derPct).div(Dec.CIEN));
  }

  const inclIva = arancel.incluye_iva as boolean | null | undefined;
  let ivaVal = Dec.CERO;
  if (inclIva !== true) {
    if (inclIva === null || inclIva === undefined) {
      incierto = true;
    }
    if (ivaPct === null) {
      return desgloseSd("Falta alícuota de IVA.");
    }
    const sobreDerRaw = mercado.iva_sobre_derechos?.valor;
    let sobreDer: boolean;
    if (sobreDerRaw === null || sobreDerRaw === undefined) {
      incierto = true;
      sobreDer = true;
    } else {
      sobreDer = Boolean(sobreDerRaw);
    }
    const baseIva = comVal.add(sobreDer ? derVal : Dec.CERO);
    ivaVal = q2(baseIva.mul(ivaPct).div(Dec.CIEN));
  }

  const total = q2(comVal.add(derVal).add(ivaVal));
  return {
    totalArs: total.toFixed(2),
    comisionArs: comVal.toFixed(2),
    derechosArs: derVal.toFixed(2),
    ivaArs: ivaVal.toFixed(2),
    minimoActuo,
    incierto,
    motivoSd: "",
  };
}
