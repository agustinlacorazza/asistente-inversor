import { pesos } from "../../formato";
import type { PlanContexto } from "../../motor";
import { TEXTOS } from "../../textos";
import type { NivelRiesgo, ObjetivoPlazo } from "./tipos";

const B = TEXTOS.decidir.zonas.barra;
const R = TEXTOS.decidir.zonas.resultado;

/** La opción corta del objetivo («Largo plazo», «6 meses», «3 meses»): la que se ve en la barra y en el pie. */
export function objetivoCorto(objetivo: ObjetivoPlazo): string {
  return objetivo === "largo" ? B.objetivoLargo : objetivo === "6m" ? B.objetivo6m : B.objetivo3m;
}

export function riesgoCorto(riesgo: NivelRiesgo): string {
  return riesgo === "prudente" ? B.riesgoPrudente : B.riesgoAlto;
}

/** «IOL, PPI · $ 500.000 · 6 meses · Prudente»: lo que dice la barra en modo resumen. */
export function textoResumenBarra(p: {
  brokers: "todos" | readonly string[];
  nombresCortos: Readonly<Record<string, string>>;
  aporte: number;
  objetivo: ObjetivoPlazo;
  riesgo: NivelRiesgo;
}): string {
  const brokers =
    p.brokers === "todos"
      ? B.todosLosBrokers
      : B.brokersResumen(p.brokers.map((id) => p.nombresCortos[id] ?? id));
  return B.resumen(
    brokers,
    pesos(p.aporte),
    objetivoCorto(p.objetivo),
    p.objetivo === "largo" ? null : riesgoCorto(p.riesgo),
  );
}

/**
 * La línea de contexto de la zona 2: «Resultado para $ 500.000 a 6 meses, con riesgo prudente.». Con un plan que no
 * está justificado no se dibuja (manda el aviso del plan) y sin aporte tampoco (las tarjetas piden cargarlo).
 */
export function textoContexto(p: {
  aporte: number;
  objetivo: ObjetivoPlazo;
  riesgo: NivelRiesgo;
  plan: PlanContexto | undefined;
  hayContexto: boolean;
}): string | null {
  if (!p.hayContexto || p.aporte <= 0) return null;
  if (p.plan?.justificado === false) return null;
  const monto = pesos(p.aporte);
  if (p.objetivo === "largo") return R.contextoLargo(monto);
  if (!p.plan) return null;
  return R.contexto(
    monto,
    R.plazoMeses(p.objetivo === "6m" ? 6 : 3),
    p.riesgo === "prudente" ? "prudente" : "alto",
  );
}

/** El pie de aprobación: «2 de 8 propuestas aplicadas · 6 meses · Prudente». */
export function textoPie(p: {
  aplicadas: number;
  elegibles: number;
  objetivo: ObjetivoPlazo;
  riesgo: NivelRiesgo;
}): string {
  const objetivo =
    p.objetivo === "largo"
      ? objetivoCorto(p.objetivo)
      : `${objetivoCorto(p.objetivo)} · ${riesgoCorto(p.riesgo)}`;
  // Sin propuestas no hay nada que contar: queda solo el objetivo.
  return p.elegibles === 0 ? objetivo : R.pieResumen(p.aplicadas, p.elegibles, objetivo);
}

/** «IA: gemini · US$ 0.04»: quién redactó el análisis y cuánto costó; sin análisis, no hay pie. */
export function textoPieIA(
  analisis: { proveedor?: string | null; costo_usd?: string | number | null } | null | undefined,
): string | null {
  if (!analisis?.proveedor) return null;
  return `IA: ${analisis.proveedor}${analisis.costo_usd ? ` · US$ ${analisis.costo_usd}` : ""}`;
}
