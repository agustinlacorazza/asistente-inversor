import { useState, type ReactNode } from "react";
import { CompararBrokers } from "../pantallas/decidir/CompararBrokers";
import { ConvieneBroker } from "../pantallas/decidir/ConvieneBroker";
import { resumirBrokers } from "../pantallas/decidir/brokersTexto";
import {
  BALANZ_NO_LEGIBLE,
  BULL_ORIENTATIVA,
  COCOS_NO_LEGIBLE,
  IEB_NO_LEGIBLE,
  IOL_USADA,
  PPI_VIEJA_RETENIDA,
} from "../pantallas/sistema/tarifas/fixturesTarifas";
import { TarifasBrokersVista } from "../pantallas/sistema/tarifas/TarifasBrokersVista";
import type { ResultadoLecturaTarifa } from "../pantallas/sistema/tarifas/tipos";
import caso1 from "../motor/__vectores__/decision_plazo_caso1.json";
import caso from "../motor/__vectores__/g24_caso_economista.json";
import {
  recalcular,
  type CatalogoCostos,
  type ContextoDecision,
  type FilaTarifa,
  type ResumenTarifarioBroker,
} from "../motor";
import { Tarjeta } from "../ui";

const HOY = "2026-12-19";
const NOMBRES: Record<string, string> = {
  BRK_A: "Alfa",
  BRK_B: "Beta",
  BRK_C: "Gama",
  BRK_S: "Sigma",
};

function estado(parcial: Partial<ResumenTarifarioBroker>): ResumenTarifarioBroker {
  return {
    estado: "usada",
    fecha_lectura: HOY,
    antiguedad_dias: 0,
    vigente_desde: null,
    orientativo: false,
    procedencia: null,
    retenida: false,
    avisos: [],
    ...parcial,
  };
}

function tarifa(broker: string, fecha: string): FilaTarifa[] {
  return ["cedear", "bonos", "letras"].map((clase) => ({
    broker,
    plan: "estandar",
    clase,
    campo: "comision_pct",
    valor: "0.30",
    fecha,
  }));
}

/** El caso del Economista (EJEMPLO INVENTADO) con tarifas bajadas: una de hoy, una vieja y una orientativa. */
function armarCaso() {
  const catalogo = structuredClone(caso.catalogoCostos) as unknown as NonNullable<CatalogoCostos>;
  for (const d of Object.values(catalogo.mercado?.derechos ?? {}))
    Object.assign(d, { supuesto: true });
  const comisiones: ContextoDecision["comisiones"] = {
    catalogo,
    propias: [],
    principal: caso.principal,
    planes: {},
    tarifario: [...tarifa("BRK_A", HOY), ...tarifa("BRK_B", "2026-11-09")],
    tarifario_estado: {
      BRK_A: estado({}),
      BRK_B: estado({ estado: "vieja", fecha_lectura: "2026-11-09", antiguedad_dias: 40 }),
      BRK_C: estado({ orientativo: true }),
    },
  };
  const ctx = {
    huella: "muestrario-tarifas",
    corrida_id: 1,
    fecha: "2026-12-18",
    perfil: caso1.perfil,
    tendencias: null,
    bonos_disponibles: caso1.bonos,
    letras_disponibles: caso1.letras,
    precios: caso1.precios,
    lotes: {},
    planes: caso1.casos.caso1_cinco_claves.planes,
    comisiones,
    tenencias_valuadas: { items: [] },
  } as unknown as ContextoDecision;
  const resultado = recalcular(ctx, {
    aporteArs: caso.aporte,
    horizonte: "moderado_3",
    modo: "aislado",
    ajustes: [],
    brokers: ["BRK_A", "BRK_B", "BRK_C"],
    planBroker: "estandar",
    tenencias: [],
  });
  return { comisiones, resultado };
}

const RESULTADOS: ResultadoLecturaTarifa[] = [
  { broker: "iol", nombre: "InvertirOnline", lectura: "ok", validacion: "valida", se_usa: true },
  {
    broker: "ppi",
    nombre: "Portfolio Personal Inversiones",
    lectura: "ok",
    validacion: "retenida_cambio",
    se_usa: false,
  },
  {
    broker: "bull",
    nombre: "Bull Market Brokers",
    lectura: "sin_dato",
    validacion: "sin_dato",
    mensaje: "no pudimos leer la página",
    se_usa: false,
  },
];

function Bloque({
  titulo,
  ancho,
  children,
}: {
  titulo: string;
  ancho?: string;
  children: ReactNode;
}) {
  return (
    <section aria-label={titulo} className="flex flex-col gap-2">
      <h4 className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2">
        {titulo}
      </h4>
      <div style={ancho ? { maxWidth: ancho } : undefined}>{children}</div>
    </section>
  );
}

const SIN_ACCION = () => undefined;
const BASE = {
  cargando: false,
  error: null,
  buscando: false,
  resultados: null,
  confirmado: null,
  errorTexto: null,
  confirmandoId: null,
  sinLegibles: false,
  alActualizar: SIN_ACCION,
  alConfirmar: SIN_ACCION,
  alReintentar: SIN_ACCION,
};

/**
 * Muestrario de las tarifas por broker (G25): la tarjeta de Configuración en cada estado y la procedencia del costo
 * en «Decidir hoy» (tarifario al día, vieja, orientativa, derechos supuestos). Datos de ejemplo, sin red.
 */
export function MuestrarioTarifas() {
  const [confirmando, setConfirmando] = useState<string | null>(null);
  const { comisiones, resultado } = armarCaso();
  const resumen = resumirBrokers(resultado, NOMBRES, comisiones, HOY);
  const todos = [
    BALANZ_NO_LEGIBLE,
    COCOS_NO_LEGIBLE,
    IOL_USADA,
    BULL_ORIENTATIVA,
    PPI_VIEJA_RETENIDA,
    IEB_NO_LEGIBLE,
  ];
  return (
    <Tarjeta
      titulo="Tarifas de brokers y procedencia del costo"
      subtitulo="Configuración → Perfil y brokers y «Decidir hoy» (datos de ejemplo)"
    >
      <div className="flex flex-col gap-6">
        <Bloque titulo="Tarifas: todos los estados, con una lectura retenida">
          <TarifasBrokersVista
            {...BASE}
            brokers={todos}
            confirmandoId={confirmando}
            alConfirmar={(b) => setConfirmando(confirmando ? null : b.broker)}
          />
        </Bloque>
        <Bloque titulo="Tarifas: buscando («Actualizar tarifas» es síncrono)">
          <TarifasBrokersVista {...BASE} brokers={todos} buscando />
        </Bloque>
        <Bloque titulo="Tarifas: resultado de la búsqueda en línea">
          <TarifasBrokersVista {...BASE} brokers={todos} resultados={RESULTADOS} />
        </Bloque>
        <Bloque titulo="Tarifas: ningún broker se puede leer (botón deshabilitado con su motivo)">
          <TarifasBrokersVista
            {...BASE}
            brokers={[BALANZ_NO_LEGIBLE, COCOS_NO_LEGIBLE, IEB_NO_LEGIBLE]}
            sinLegibles
          />
        </Bloque>
        <Bloque titulo="Decidir hoy: costos con su procedencia (tarifario al día, vieja, orientativa y derechos supuestos)">
          <div className="flex flex-col gap-4">
            <ConvieneBroker resumen={resumen} />
            <CompararBrokers
              filas={resultado.costosPorBroker}
              modo={resultado.brokersModo}
              empatados={resultado.brokersEmpatados}
              principal={caso.principal}
              nombres={NOMBRES}
              comisiones={comisiones}
              hoy={HOY}
            />
          </div>
        </Bloque>
        <Bloque titulo="Decidir hoy: la misma tabla en una columna angosta" ancho="440px">
          <CompararBrokers
            filas={resultado.costosPorBroker}
            modo={resultado.brokersModo}
            empatados={resultado.brokersEmpatados}
            principal={caso.principal}
            nombres={NOMBRES}
            comisiones={comisiones}
            hoy={HOY}
          />
        </Bloque>
      </div>
    </Tarjeta>
  );
}
