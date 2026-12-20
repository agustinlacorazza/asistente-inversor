import type { ReactNode } from "react";
import { FilaMetricas } from "../pantallas/decidir/FilaMetricas";
import { CompararBrokers } from "../pantallas/decidir/CompararBrokers";
import { armarMetricas } from "../pantallas/decidir/metricas";
import caso1 from "../motor/__vectores__/decision_plazo_caso1.json";
import caso from "../motor/__vectores__/g24_caso_economista.json";
import {
  recalcular,
  type CatalogoCostos,
  type ContextoDecision,
  type CostoPorBroker,
  type HorizontePlan,
  type ResultadoDecision,
} from "../motor";
import { Tarjeta } from "../ui";

/** Datos del Muestrario: el caso del Economista de G24 (EJEMPLO INVENTADO), sin tocar la red. */
const CTX = {
  huella: "muestrario",
  corrida_id: 1,
  fecha: "2026-12-18",
  perfil: caso1.perfil,
  tendencias: null,
  bonos_disponibles: caso1.bonos,
  letras_disponibles: caso1.letras,
  precios: caso1.precios,
  lotes: {},
  planes: caso1.casos.caso1_cinco_claves.planes,
  comisiones: {
    catalogo: caso.catalogoCostos as unknown as CatalogoCostos,
    propias: [],
    principal: caso.principal,
    planes: {},
  },
  tenencias_valuadas: { items: [] },
} as unknown as ContextoDecision;

const NOMBRES: Record<string, string> = {
  BRK_A: "Alfa",
  BRK_B: "Beta",
  BRK_C: "Gama",
  BRK_S: "Sigma",
};

function resolver(clave: HorizontePlan, brokers: string[] = []): ResultadoDecision {
  return recalcular(CTX, {
    aporteArs: caso.aporte,
    horizonte: clave,
    modo: "aislado",
    ajustes: [],
    brokers,
    planBroker: "estandar",
    tenencias: [],
  });
}

export function tarjetasMuestrario(
  clave: HorizontePlan,
  opciones: { aporte?: number; sinPlan?: boolean } = {},
) {
  const plan = opciones.sinPlan ? undefined : CTX.planes[clave];
  return armarMetricas({
    resultado: opciones.sinPlan
      ? recalcular(
          { ...CTX, planes: {} },
          {
            aporteArs: caso.aporte,
            horizonte: clave,
            modo: "aislado",
            ajustes: [],
            brokers: [],
            planBroker: "estandar",
            tenencias: [],
          },
        )
      : resolver(clave),
    aporte: opciones.aporte ?? Number(caso.aporte),
    plazoMeses: plan?.meses ?? 3,
    fechaDato: "2026-12-18",
    plan,
    nombresBrokers: NOMBRES,
  });
}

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

const sinCosto = (f: CostoPorBroker): CostoPorBroker => f;

/**
 * Muestrario de «Decidir hoy» (G24 §1 y §2.9): la fila de seis resultados en cada estado y la tabla «Comparar
 * brokers» con tarifas, con un broker sin dato, sin ninguna tarifa y en una columna angosta.
 */
export function MuestrarioDecidir() {
  const conTarifas = resolver("moderado_3");
  const sinTarifas = resolver("alto_3");
  const dos = resolver("moderado_3", ["BRK_A", "BRK_S"]);
  return (
    <Tarjeta
      titulo="Resultados esperados y comparar brokers"
      subtitulo="La fila de seis tarjetas y la tabla de costos por broker (datos de ejemplo)"
    >
      <div className="flex flex-col gap-6">
        <Bloque titulo="Fila de resultados: ganancia con el detalle abierto">
          <FilaMetricas
            tarjetas={tarjetasMuestrario("moderado_3")}
            cargando={false}
            recalculadoSeq={0}
            detalleAbierto="ganancia"
          />
        </Bloque>
        <Bloque titulo="Fila de resultados: columna angosta (cifras compactas)" ancho="420px">
          <FilaMetricas
            tarjetas={tarjetasMuestrario("largo")}
            cargando={false}
            recalculadoSeq={0}
          />
        </Bloque>
        <Bloque titulo="Fila de resultados: cargando">
          <FilaMetricas tarjetas={[]} cargando recalculadoSeq={0} />
        </Bloque>
        <Bloque titulo="Fila de resultados: sin aporte (vacío)">
          <FilaMetricas
            tarjetas={tarjetasMuestrario("moderado_3", { aporte: 0 })}
            cargando={false}
            recalculadoSeq={0}
          />
        </Bloque>
        <Bloque titulo="Fila de resultados: sin plan para el plazo (sin dato, con el motivo)">
          <FilaMetricas
            tarjetas={tarjetasMuestrario("moderado_3", { sinPlan: true })}
            cargando={false}
            recalculadoSeq={0}
          />
        </Bloque>
        <Bloque titulo="Comparar brokers: con tarifas, uno sin dato al final">
          <CompararBrokers
            filas={conTarifas.costosPorBroker.map(sinCosto)}
            modo={conTarifas.brokersModo}
            empatados={conTarifas.brokersEmpatados}
            principal={caso.principal}
            nombres={NOMBRES}
          />
        </Bloque>
        <Bloque titulo="Comparar brokers: uno con tarifa y otro sin dato">
          <CompararBrokers
            filas={dos.costosPorBroker}
            modo={dos.brokersModo}
            empatados={dos.brokersEmpatados}
            principal={caso.principal}
            nombres={NOMBRES}
          />
        </Bloque>
        <Bloque titulo="Comparar brokers: ninguna tarifa (sin «Conviene»)">
          <CompararBrokers
            filas={sinTarifas.costosPorBroker}
            modo={sinTarifas.brokersModo}
            empatados={sinTarifas.brokersEmpatados}
            principal={caso.principal}
            nombres={NOMBRES}
          />
        </Bloque>
        <Bloque titulo="Comparar brokers: columna angosta" ancho="440px">
          <CompararBrokers
            filas={conTarifas.costosPorBroker}
            modo={conTarifas.brokersModo}
            empatados={conTarifas.brokersEmpatados}
            principal={caso.principal}
            nombres={NOMBRES}
          />
        </Bloque>
      </div>
    </Tarjeta>
  );
}
