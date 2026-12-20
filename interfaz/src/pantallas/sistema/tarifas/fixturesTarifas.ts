/** Datos de ejemplo INVENTADOS para las pruebas y el Muestrario de «Tarifas de brokers». */
import type { RespuestaTarifarios, TarifarioBroker } from "./tipos";

const TARIFA_BASE = {
  descargado_en: "2026-12-19T10:00:00-03:00",
  orientativo: false,
  url: "https://ejemplo.invalido/tarifas",
  procedencia: "tarifario de ejemplo",
  instrumentos: [],
  derechos_mercado: [],
};

export const IOL_USADA: TarifarioBroker = {
  broker: "iol",
  nombre: "InvertirOnline",
  legible: true,
  estado: "usada",
  avisos: [],
  tarifa: {
    ...TARIFA_BASE,
    fecha_lectura: "2026-12-19",
    antiguedad_dias: 0,
    vigente_desde: "2026-11-01",
  },
  ultima_lectura: {
    fecha_lectura: "2026-12-19",
    descargado_en: "2026-12-19T10:00:00-03:00",
    estado: "ok",
    validacion: "valida",
  },
};

export const PPI_VIEJA_RETENIDA: TarifarioBroker = {
  broker: "ppi",
  nombre: "Portfolio Personal Inversiones",
  legible: true,
  estado: "vieja",
  avisos: ["La tarifa que se usa es de hace 45 días."],
  tarifa: { ...TARIFA_BASE, fecha_lectura: "2026-11-04", antiguedad_dias: 45, vigente_desde: null },
  ultima_lectura: {
    fecha_lectura: "2026-12-19",
    descargado_en: "2026-12-19T10:00:00-03:00",
    estado: "ok",
    validacion: "retenida_cambio",
  },
  retenida: {
    id: 7,
    fecha_lectura: "2026-12-19",
    validacion: "retenida_cambio",
    mensaje: "La comisión de CEDEAR pasó de 0,5 % a 1,2 %: cambió más de la mitad.",
    confirmable: true,
    hallazgos: [
      {
        codigo: "cambio_mayor_50",
        tipo: "cambio",
        campo: "cedear.comision_pct",
        anterior: "0.5",
        nuevo: "1.2",
        detalle: "La comisión de CEDEAR cambió más de 50 %.",
        bloquea: true,
      },
    ],
  },
};

export const BULL_ORIENTATIVA: TarifarioBroker = {
  broker: "bull",
  nombre: "Bull Market Brokers",
  legible: true,
  estado: "usada",
  avisos: [],
  tarifa: {
    ...TARIFA_BASE,
    fecha_lectura: "2026-12-19",
    antiguedad_dias: 0,
    vigente_desde: null,
    orientativo: true,
  },
};

function noLegible(broker: string, nombre: string, motivo: string): TarifarioBroker {
  return {
    broker: broker as TarifarioBroker["broker"],
    nombre,
    legible: false,
    motivo_no_legible: motivo,
    estado: "no_legible",
    avisos: [],
  };
}

export const BALANZ_NO_LEGIBLE = noLegible(
  "balanz",
  "Balanz",
  "La página no muestra sus tarifas de forma que podamos leerlas.",
);
export const COCOS_NO_LEGIBLE = noLegible(
  "cocos",
  "Cocos Capital",
  "La página no deja que un programa lea sus tarifas.",
);
export const IEB_NO_LEGIBLE = noLegible(
  "ieb",
  "IEB",
  "Las tarifas están en un archivo PDF y todavía no sabemos leerlo.",
);

export const RESPUESTA_TARIFARIOS: RespuestaTarifarios = {
  hoy: "2026-12-19",
  brokers: [
    BALANZ_NO_LEGIBLE,
    COCOS_NO_LEGIBLE,
    IOL_USADA,
    BULL_ORIENTATIVA,
    PPI_VIEJA_RETENIDA,
    IEB_NO_LEGIBLE,
  ],
};
