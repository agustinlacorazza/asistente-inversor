import type { ContextoDecision, PlanContexto, ResultadoDecision } from "../../motor";
import type { NombreIcono } from "../../ui";

export type IdMetrica =
  "ganancia" | "rendimiento" | "chance" | "escenarioMalo" | "costo" | "liquidez";

export interface EntradaMetricas {
  /** `null` mientras no hay contexto de decisión (la pantalla muestra cada «s/d» con su motivo). */
  resultado: ResultadoDecision | null;
  aporte: number;
  plazoMeses: number;
  /** Fecha del informe (ISO): es la fecha de «Cálculo propio · 18 dic». */
  fechaDato: string | null;
  plan?: PlanContexto;
  /** Nombre corto por id de broker («IOL»); lo que falta usa el mapa de `formato/brokers`. */
  nombresBrokers: Readonly<Record<string, string>>;
  /** `ctx.comisiones`: de dónde sale cada tarifa (fecha, orientativa, retenida) y qué derechos son supuesto. */
  comisiones?: ContextoDecision["comisiones"];
  /** Hoy en Buenos Aires (`AAAA-MM-DD`); solo lo inyectan las pruebas. */
  hoy?: string;
}

export interface CifraModelo {
  formato: "pesos" | "texto";
  valor: number | string;
  /** Pesos con signo explícito («+$ 25.000»). */
  signo: boolean;
}

export interface DetalleModelo {
  titulo: string;
  /** Valor completo aunque la tarjeta lo muestre compacto. */
  valorExacto?: string;
  queEs: string;
  lineas: string[];
  procedencia: string;
}

export interface TarjetaModelo {
  id: IdMetrica;
  etiqueta: string;
  estado: "normal" | "vacio" | "sd";
  cifra?: CifraModelo;
  icono?: NombreIcono;
  contexto?: string;
  /** El motivo de un «s/d», que se ve en la tarjeta. */
  motivo?: string;
  /** Una línea al pie: «Cálculo propio · 18 dic». */
  procedencia: string;
  /** Lo que lee el lector de pantalla en lugar de la cifra y el contexto. */
  lector?: string;
  detalle: DetalleModelo;
  /** De dónde sale el dato (`escenarios.cvar95`): para pruebas y para el atributo `data-procedencia`. */
  referencia: string;
}
