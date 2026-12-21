import { fechaCorta, pesos, porcentaje } from "../../formato";
import { FECHA_SIN_DATO, lineaProcedencia } from "../../formato/procedencia";
import type { CostoPorBroker } from "../../motor";
import { TEXTOS } from "../../textos";

const T = TEXTOS.decidir.metricas;

/** El costo del aporte completo en pesos enteros, o `null` si el broker no tiene tarifa («s/d»: nunca 0). */
export function totalRedondeado(fila: CostoPorBroker): number | null {
  return fila.totalArs === null ? null : Math.round(Number(fila.totalArs));
}

/** «0,42%»; un costo mayor que cero que redondea a 0,00% se dice «menos de 0,01%». */
export function textoPorcentajeCosto(fila: CostoPorBroker): string {
  const total = totalRedondeado(fila);
  if (total === null || fila.pctAporte === null) return TEXTOS.decidir.metricas.sinDato;
  const pct = Number(fila.pctAporte);
  return total > 0 && Math.round(pct * 100) === 0 ? T.costo.menosDe : porcentaje(pct / 100, 2);
}

export function textoTotalCosto(fila: CostoPorBroker): string {
  const total = totalRedondeado(fila);
  return total === null ? T.sinDato : pesos(total);
}

/**
 * La fuente de la tarifa en una línea corta (G27 §2): «tarifario de IOL · 19 dic», «cargado por vos» o «sin dato».
 * Un calificativo («hace 37 días», «orientativo», «supuesto») va al final: uno solo, el más importante.
 */
export function procedenciaCorta(
  fila: CostoPorBroker,
  nombre: string,
  anioReferencia?: number,
  calificativo?: string | null,
): string {
  switch (fila.procedencia) {
    case "tarifario":
      return lineaProcedencia(
        {
          fuente: T.procedenciaTarifario(nombre),
          fecha: fila.fechaTarifa,
          calificativo,
          avisarSinFecha: true,
        },
        anioReferencia,
      );
    case "propia":
      return lineaProcedencia({ fuente: T.procedenciaPropia });
    case "catalogo":
      return lineaProcedencia({ fuente: T.procedenciaCatalogo });
    case "mixta":
      return lineaProcedencia({ fuente: T.procedenciaMixta });
    default:
      return lineaProcedencia({ fuente: T.procedenciaSinTarifa });
  }
}

/** La fuente en dos renglones para la tabla: quién y cuándo. */
export function procedenciaTabla(
  fila: CostoPorBroker,
  nombre: string,
): { fuente: string; fecha: string | null } {
  const B = TEXTOS.decidir.brokers.tabla;
  const fecha = fila.fechaTarifa ? fechaCorta(fila.fechaTarifa) : null;
  switch (fila.procedencia) {
    case "tarifario":
      return { fuente: B.tarifario(nombre), fecha: fecha ?? FECHA_SIN_DATO };
    case "propia":
      return { fuente: B.propia, fecha };
    case "catalogo":
      return { fuente: B.catalogo, fecha };
    case "mixta":
      return { fuente: B.mixta, fecha };
    default:
      return { fuente: B.sinDato, fecha: null };
  }
}
