import type { LimiteClaseBarra, PropuestaTarjeta } from "../../dominio";
import { pesos, pesosConSigno } from "../../formato";
import {
  CLASES_RIESGO,
  type ImpactoPropuesta,
  type PlanContexto,
  type ResultadoDecision,
} from "../../motor";
import { TEXTOS } from "../../textos";
import type { FilaCompraTabla } from "./tipos";

/** Las barras de límites por clase (sin cripto, acciones AR ni dólares: no entran en los planes de aporte). */
export function barrasDeLimites(
  resultado: ResultadoDecision | null,
  plan: PlanContexto | undefined,
): LimiteClaseBarra[] {
  return CLASES_RIESGO.map((clase, idx) => ({ clase, idx }))
    .filter(({ clase }) => clase !== "cripto" && clase !== "acciones_ar" && clase !== "dolares")
    .map(({ clase, idx }) => {
      const pesoActual = resultado ? (resultado.pesosPorClase[idx] ?? 0) : 0;
      const estSum = (resultado?.filas ?? [])
        .filter((f) => (f.ticker === "LIQUIDEZ" ? "liquidez" : f.clase) === clase)
        .reduce((acc, f) => acc + (f.estrategico ?? 0), 0);
      const limPlan = plan?.limites;
      return {
        clase,
        actualPct: pesoActual,
        estrategicoPct: estSum,
        maxPct: limPlan?.max_clase[clase] ?? (clase === "liquidez" ? 100 : 40),
        minPct: clase === "liquidez" ? (limPlan?.liquidez_minima ?? 5) : 0,
      };
    });
}

/** La lista de «Qué comprar ahora» como texto plano, una línea por instrumento, para copiar. */
export function textoListaCompras(filas: readonly FilaCompraTabla[]): string {
  return filas
    .map((f) => {
      const cant = f.cantidad !== null ? String(f.cantidad) : TEXTOS.estados.sinDato;
      const px = f.precio ? pesos(Number(f.precio)) : TEXTOS.estados.sinDato;
      return `${f.ticker} (${f.lado}): ${cant} u · ${px} · ${pesos(f.monto)}`;
    })
    .join("\n");
}

/** Las propuestas en tres grupos: aplicables (por impacto), las que contradicen la tesis y las que no se pueden. */
export function agruparPropuestas(
  lista: readonly PropuestaTarjeta[],
  impactos: ReadonlyMap<number, ImpactoPropuesta>,
) {
  const aplicables = lista
    .filter((p) => p.estado === "aplicable" || p.estado === "acotada")
    .sort(
      (a, b) =>
        Math.abs(impactos.get(b.id)?.esperadoPp ?? 0) -
        Math.abs(impactos.get(a.id)?.esperadoPp ?? 0),
    );
  return {
    aplicables,
    contradicen: lista.filter((p) => p.estado === "contradice_tesis"),
    noAplicables: lista.filter(
      (p) => p.estado === "sin_respaldo" || p.estado === "fuera_de_cartera",
    ),
  };
}

/**
 * Lo que dice el diálogo de aprobación: lo que se va a aprobar, con el broker, su costo y la ganancia esperada
 * (o «sin dato» si falta el dato: nunca $ 0).
 */
export function textoResumenAprobacion(p: {
  etiquetaObjetivo: string;
  aporte: number;
  instrumentos: number;
  propuestas: number;
  resultado: ResultadoDecision | null;
  nombresBrokers: Readonly<Record<string, string>>;
}): string {
  const r = p.resultado;
  const broker = r?.brokerElegido ? (p.nombresBrokers[r.brokerElegido] ?? r.brokerElegido) : null;
  const costo = r?.costosPorBroker.find((c) => c.broker === r.brokerElegido);
  const g = r?.ganancia.estado === "ok" ? r.ganancia : null;
  return [
    p.etiquetaObjetivo,
    pesos(p.aporte),
    `${p.instrumentos} instrumentos`,
    `${p.propuestas} propuestas`,
    `Broker ${broker ?? "sin dato"}`,
    `Costo ${costo?.totalArs != null ? pesos(Math.round(Number(costo.totalArs))) : "sin dato"}`,
    `${g?.titulo === "resultado" ? "Resultado esperado" : "Ganancia esperada"} ${g ? pesosConSigno(g.gananciaArs) : "sin dato"}`,
  ].join(" · ");
}
