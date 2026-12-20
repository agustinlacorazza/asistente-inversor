import type { ReactNode } from "react";
import { BarraLimites, type LimiteClaseBarra } from "../../dominio";
import type { CostoPorBroker, ModoBrokers } from "../../motor";
import { TEXTOS } from "../../textos";
import { Alerta, Boton } from "../../ui";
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

const T = TEXTOS.decidir;

export interface PropiedadesZonaResultado {
  /** «Resultado para $ 500.000 a 6 meses, con riesgo prudente.» o `null` si no se dibuja. */
  contexto: string | null;
  /** La línea de estado de IA (solo con el panel acoplado cerrado o en cajón). */
  lineaIA: ReactNode;
  avisoPlan: ReactNode;
  aprobacionExitosa: ReactNode;
  /** «La venta tiene costo»: se repite acá mientras siga elegido «Comprar y vender» a plazo corto. */
  ventaCara: boolean;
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
  fundamentos: ReactNode;
  franjaMiPlan: ReactNode;
  lecturaIA: ReactNode;
}

/**
 * Zona 2: el resultado (G27 §1.3). Una columna de bloques, cada uno con su propia superficie y en un orden fijo; no
 * hay una tarjeta «Resultado» que los contenga.
 */
export function ZonaResultado(p: PropiedadesZonaResultado) {
  return (
    <section
      aria-label={T.zonas.resultado.region}
      className="@container flex min-w-0 flex-col gap-4"
      data-testid="zona-resultado"
    >
      <h2 className="sr-only">{T.zonas.resultado.region}</h2>
      {p.contexto ? (
        <p
          data-testid="linea-contexto"
          className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
        >
          {p.contexto}
        </p>
      ) : null}
      {p.lineaIA}
      {p.avisoPlan}
      {p.ventaCara ? (
        <Alerta
          variante="cautela"
          titulo={T.avisos.ventaCostoTitulo}
          datos={{ "data-testid": "aviso-venta-cuesta" }}
        >
          {T.avisos.ventaCostoCuerpo}
        </Alerta>
      ) : null}
      {p.aprobacionExitosa}
      <FilaMetricas tarjetas={p.tarjetas} cargando={p.cargando} recalculadoSeq={p.recalculadoSeq} />
      <AvisosResultado avisos={p.avisos} alGenerarInforme={p.alGenerarInforme} />
      <BarraLimites clases={p.barras} />
      <TablaCompras
        filas={p.filasCompra}
        puedePasarAOrdenes={p.puedePasarAOrdenes}
        creandoLote={p.creandoLote}
        alCopiar={p.alCopiar}
        alPasarAOrdenes={p.alPasarAOrdenes}
        conviene={p.resumenBrokers ? <ConvieneBroker resumen={p.resumenBrokers} /> : null}
      />
      {p.comparar ? <CompararBrokers {...p.comparar} /> : null}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-borde pt-4">
        <span className="text-[length:var(--texto-cuerpo-sm)] text-texto-2">{p.resumenPie}</span>
        <Boton variante="primario" disabled={p.aprobarDeshabilitado} onClick={p.alAprobar}>
          {T.aprobarCompra}
        </Boton>
      </div>
      {p.fundamentos}
      {p.franjaMiPlan}
      {p.lecturaIA}
    </section>
  );
}
