/**
 * Espejo exacto de `inversor/dominio/costos/calculo.py` en punto fijo Decimal.
 */

import { Dec } from "./decimal";
import {
  AVISO_TRAMOS_SIN_DESDE,
  capas,
  ORIGEN_CATALOGO,
  resolverArancel,
  type FilaTarifa,
  fechaIso,
  type OrigenCampo,
  type OrigenTarifa,
} from "./tarifas";

export type LadoOperacion = "compra" | "venta";

/** Lo que cargó la persona (`valor` es una lista de tramos en `comision_tramos`). */
export type ComisionPropia = FilaTarifa;

/** De clase de la cartera a clase de costo; lo que no está acá cuesta como `cedear` (igual que Python). */
export const MAPA_CLASE_COSTO: Readonly<Record<string, string>> = {
  mercado_amplio: "cedear",
  tecnologia_ia: "cedear",
  energia: "cedear",
  refugio: "cedear",
  cripto: "cedear",
  acciones_ar: "acciones_ar",
  bonos_usd: "bonos",
  pesos: "letras",
};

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
    derechos?: Record<
      string,
      { pct?: string | number | null; fuente?: string; supuesto?: boolean | null }
    >;
    iva_pct?: { valor?: string | number | null; fuente?: string };
    iva_sobre_derechos?: { valor?: boolean | null; fuente?: string; supuesto?: boolean | null };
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
  /** De dónde salió la comisión: la persona, el tarifario bajado o `comisiones.json`. */
  comisionOrigen: OrigenTarifa;
  /** Fecha ISO de carga o de lectura de esa comisión (`null` en el catálogo). */
  comisionFecha: string | null;
  /** Avisos de los tramos (`tramos_no_decrecientes`). */
  avisos: string[];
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

function desgloseSd(motivo: string, origen?: OrigenCampo): DesgloseCostoTS {
  return {
    totalArs: null,
    comisionArs: null,
    derechosArs: null,
    ivaArs: null,
    minimoActuo: false,
    incierto: false,
    motivoSd: motivo,
    comisionOrigen: origen?.origen ?? ORIGEN_CATALOGO,
    comisionFecha: fechaDeOrigen(origen),
    avisos: [],
  };
}

function fechaDeOrigen(origen: OrigenCampo | undefined): string | null {
  return origen ? fechaIso(origen.fecha) : null;
}

const ORIGEN_BASE: OrigenCampo = { origen: ORIGEN_CATALOGO, fecha: null, tramo: false };

/**
 * Costo exacto de una operación en Decimal (comisión + derechos + IVA). El arancel sale por campo de
 * propias > tarifario bajado > `comisiones.json` (B5); un `null` propio o del tarifario no pisa. `tarifario` es lo que
 * entrega G25 (hoy llega vacío).
 */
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
  tarifario: readonly FilaTarifa[] = [],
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
  const base: Record<string, unknown> = { ...(bInfo.planes?.[plan]?.[clase] ?? {}) };
  const { arancel, origen } = resolverArancel(
    base,
    capas(comisionesPropias, tarifario),
    broker,
    plan,
    clase,
  );
  const origenDe = (campo: string): OrigenCampo => origen[campo] ?? ORIGEN_BASE;

  if (monto.lte(Dec.CERO)) {
    return {
      totalArs: "0.00",
      comisionArs: "0.00",
      derechosArs: "0.00",
      ivaArs: "0.00",
      minimoActuo: false,
      incierto: false,
      motivoSd: "",
      comisionOrigen: origenDe("comision_pct").origen,
      comisionFecha: fechaDeOrigen(origenDe("comision_pct")),
      avisos: [],
    };
  }

  const mercado = catalogo.mercado ?? {};
  const ivaPct = aDec(mercado.iva_pct?.valor);

  if (clase === "fci") {
    const campo = lado === "compra" ? "suscripcion_pct" : "rescate_pct";
    const tasa = aDec(arancel[campo]);
    if (tasa === null) {
      return desgloseSd(`${broker}: falta ${campo} de FCI.`, origenDe("comision_pct"));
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
      comisionOrigen: origenDe(campo).origen,
      comisionFecha: fechaDeOrigen(origenDe(campo)),
      avisos: [],
    };
  }

  let comPct: Dec | null;
  let minArs: Dec | null;
  let origenCom = origenDe("comision_pct");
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
    origenCom = origen.comision_pct_venta ?? origenCom;
  } else {
    comPct = aDec(arancel.comision_pct);
    minArs = aDec(arancel.minimo_ars);
  }

  if (comPct === null) {
    const motivo =
      arancel.tramos_aviso === AVISO_TRAMOS_SIN_DESDE
        ? `${broker}: los tramos de comisión de ${clase} no dicen desde qué volumen rige cada uno.`
        : `${broker}: falta comisión de ${clase} en el catálogo.`;
    return desgloseSd(motivo, origenCom);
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
    if (derPct !== null && derInfo.supuesto) {
      incierto = true; // derechos que no publica BYMA: supuesto declarado (G25, OG-5)
    }
    if (derPct === null) {
      return desgloseSd(`Faltan derechos de mercado para ${claseDer}.`, origenCom);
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
      return desgloseSd("Falta alícuota de IVA.", origenCom);
    }
    const infoSobreDer = mercado.iva_sobre_derechos;
    const sobreDerRaw = infoSobreDer?.valor;
    if (sobreDerRaw !== null && sobreDerRaw !== undefined && infoSobreDer?.supuesto) {
      incierto = true; // IVA sobre derechos tomado de un tarifario como supuesto declarado (G25, OG-5)
    }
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
    comisionOrigen: origenCom.origen,
    comisionFecha: fechaDeOrigen(origenCom),
    avisos: arancel.tramos_aviso ? [String(arancel.tramos_aviso)] : [],
  };
}
