import type { ReactNode } from "react";
import { BarraLimites, type LimiteClaseBarra } from "../../dominio";
import type { CostoPorBroker, ModoBrokers } from "../../motor";
import { TEXTOS } from "../../textos";
import { Boton } from "../../ui";
import { AvisosResultado } from "./AvisosResultado";
import type { AvisosResultado as ModeloAvisos } from "./avisos";
import type { ResumenBrokers } from "./brokersTexto";
import { CompararBrokers } from "./CompararBrokers";
import { ConvieneBroker } from "./ConvieneBroker";
import { FilaMetricas } from "./FilaMetricas";
import type { TarjetaModelo } from "./metricasTipos";
import type { Comisiones } from "./procedenciaCostos";
import { TablaCompras } from "./TablaCompras";
import type { FilaCompraTabla } from "./tipos";

interface PropiedadesPasoResultado {
  tarjetas: readonly TarjetaModelo[];
  cargando: boolean;
  recalculadoSeq: number;
  avisos: ModeloAvisos;
  alGenerarInforme: () => void;
  barras: LimiteClaseBarra[];
  resumenBrokers: ResumenBrokers | null;
  filasCompra: FilaCompraTabla[];
  puedePasarAOrdenes: boolean;
  creandoLote: boolean;
  alCopiar: () => void;
  alPasarAOrdenes: () => void;
  comparar: {
    filas: readonly CostoPorBroker[];
    modo: ModoBrokers;
    empatados: readonly string[];
    principal: string | null;
    nombres: Readonly<Record<string, string>>;
    comisiones?: Comisiones;
  } | null;
  /** «2 de 3 propuestas aplicadas · 3 meses · Prudente». */
  resumenPie: ReactNode;
  aprobarDeshabilitado: boolean;
  alAprobar: () => void;
}

/** Paso 3: el resultado en vivo (fila de métricas, avisos, límites, qué comprar, comparar brokers y aprobar). */
export function PasoResultado(p: PropiedadesPasoResultado) {
  return (
    <section
      className="flex min-w-0 flex-col gap-4 xl:col-span-8"
      aria-label={TEXTOS.decidir.paso3Titulo}
    >
      <FilaMetricas tarjetas={p.tarjetas} cargando={p.cargando} recalculadoSeq={p.recalculadoSeq} />
      <AvisosResultado avisos={p.avisos} alGenerarInforme={p.alGenerarInforme} />
      <BarraLimites clases={p.barras} />
      {p.resumenBrokers ? <ConvieneBroker resumen={p.resumenBrokers} /> : null}
      <TablaCompras
        filas={p.filasCompra}
        puedePasarAOrdenes={p.puedePasarAOrdenes}
        creandoLote={p.creandoLote}
        alCopiar={p.alCopiar}
        alPasarAOrdenes={p.alPasarAOrdenes}
      />
      {p.comparar ? <CompararBrokers {...p.comparar} /> : null}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radio-lg)] border border-borde bg-superficie px-4 py-3">
        <span className="text-[length:var(--texto-cuerpo-sm)] text-texto-2">{p.resumenPie}</span>
        <Boton variante="primario" disabled={p.aprobarDeshabilitado} onClick={p.alAprobar}>
          {TEXTOS.decidir.aprobarCompra}
        </Boton>
      </div>
    </section>
  );
}
