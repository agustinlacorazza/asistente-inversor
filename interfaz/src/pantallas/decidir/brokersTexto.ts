/**
 * Lo que dice «Qué comprar ahora» sobre el broker (G24 §2.8 y §2.10), resuelto desde el resultado del motor.
 * «Conviene operar en» se reserva para cuando hay al menos dos brokers con tarifa que se pudieron comparar; con uno
 * solo con dato se dice «el más barato entre los que tienen tarifa» y con ninguno, «s/d» (nunca $ 0).
 */

import { nombreCortoBroker, pesos } from "../../formato";
import type { CostoPorBroker, ResultadoDecision } from "../../motor";
import { TEXTOS } from "../../textos";
import { etiquetaClaseCostoPlural } from "../../textos/etiquetas";
import { unirNombres } from "../../ui";
import { textoPorcentajeCosto, textoTotalCosto } from "./costosFormato";
import {
  inciertosQuePodrianGanar,
  procedenciaDelCosto,
  textoCostosAl,
  type Comisiones,
} from "./procedenciaCostos";

const B = TEXTOS.decidir.brokers;
const P = TEXTOS.decidir.procedencia;

export interface ResumenBrokers {
  /** `decision`: hay un broker con costo. `aviso`: no hay con qué decidir (sin tarifas o sin operaciones). */
  tipo: "decision" | "aviso";
  /** Con broker: «Conviene operar en » + **IOL** + «: $ 4.200 (0,42% del aporte).». */
  partes: { inicio: string; broker: string; fin: string } | null;
  /** El texto entero cuando no hay broker destacado. */
  texto: string | null;
  /** Renglones de 12 px debajo. */
  secundarias: string[];
  /** Ofrecer el enlace «Cargar comisiones». */
  ofrecerCargar: boolean;
}

function fila(r: ResultadoDecision, id: string | null): CostoPorBroker | undefined {
  return id ? r.costosPorBroker.find((c) => c.broker === id) : undefined;
}

/**
 * Por qué no hay costo (G24 N2): `derechos` si a todos los que no tienen costo les falta el dato de derechos de
 * mercado (aunque la persona haya cargado sus comisiones), `tarifa` si les falta la comisión y `mixta` si hay de
 * las dos causas o no se puede distinguir.
 */
export function causaSinCosto(r: ResultadoDecision): "derechos" | "tarifa" | "mixta" {
  const sinCosto = r.costosPorBroker.filter((c) => c.totalArs === null);
  const porDerechos = sinCosto.filter((c) => /derechos de mercado/i.test(c.motivoSd ?? ""));
  if (sinCosto.length > 0 && porDerechos.length === sinCosto.length) return "derechos";
  return porDerechos.length === 0 ? "tarifa" : "mixta";
}

/** De qué día son los costos, qué se supone y qué brokers estimados podrían costar menos (G25: N1, OG-8, OG-9). */
function lineasDeProcedencia(
  r: ResultadoDecision,
  elegido: CostoPorBroker,
  nombreElegido: string,
  nombre: (id: string) => string,
  comisiones: Comisiones,
  hoy?: string,
): string[] {
  const origen = procedenciaDelCosto(elegido, nombreElegido, comisiones, hoy);
  const lineas: string[] = [];
  const al = textoCostosAl(elegido, hoy);
  if (al) lineas.push(al);
  lineas.push(...origen.notas);
  if (r.brokerElegidoIncierto) lineas.push(B.costoIncierto(nombreElegido));
  const inciertos = inciertosQuePodrianGanar(r.costosPorBroker, r.brokerElegido).map((f) =>
    nombre(f.broker),
  );
  if (inciertos.length > 0) {
    lineas.push(P.podriaCostarMenos(unirNombres(inciertos), inciertos.length > 1));
  }
  return lineas;
}

export function resumirBrokers(
  r: ResultadoDecision,
  nombres: Readonly<Record<string, string>>,
  comisiones?: Comisiones,
  hoy?: string,
): ResumenBrokers {
  const nombre = (id: string) => nombres[id] ?? nombreCortoBroker(id);
  const aviso = (texto: string, ofrecerCargar = false): ResumenBrokers => ({
    tipo: "aviso",
    partes: null,
    texto,
    secundarias: [],
    ofrecerCargar,
  });

  if (r.brokersModo === "sin_operaciones") return aviso(B.sinOperaciones);
  if (r.brokersModo === "ninguno" || !r.brokerElegido) {
    const causa = causaSinCosto(r);
    if (causa === "derechos") return aviso(B.sinDerechos);
    if (causa === "mixta") return aviso(B.sinCostoMixto, true);
    const lista = r.brokers.map(nombre);
    const texto =
      r.brokers.length === 1
        ? B.sinTarifaUno(lista[0] ?? "")
        : r.brokersTodos
          ? B.sinTarifasTodos
          : B.sinTarifasVarios(unirNombres(lista));
    return aviso(texto, true);
  }

  const elegido = fila(r, r.brokerElegido);
  if (!elegido) return aviso(B.sinTarifasTodos, true);
  const nombreElegido = nombre(r.brokerElegido);
  const montoYPct = B.montoYPorcentaje(textoTotalCosto(elegido), textoPorcentajeCosto(elegido));
  const sinDato = r.brokersSinDato.map(nombre);

  const secundarias: string[] = [];
  let inicio: string;
  let fin = montoYPct;
  if (r.brokersModo === "unico") {
    inicio = B.costoConInicio;
  } else if (r.brokersModo === "entre_los_que_tienen_tarifa") {
    inicio = B.masBaratoInicio;
    fin = `${montoYPct}${B.masBaratoSinDato(unirNombres(sinDato))}`;
  } else {
    inicio = B.convieneInicio;
    if (sinDato.length > 0) {
      secundarias.push(B.comparados(r.brokers.length - sinDato.length, r.brokers.length));
    }
    if (r.brokersEmpatados.length > 1) {
      secundarias.push(B.empate(unirNombres(r.brokersEmpatados.map(nombre))));
    }
  }

  const contra = r.contraPrincipal;
  if (contra.principal && r.brokersModo !== "unico") {
    if (contra.estado === "mas_caro" && contra.diferenciaArs !== null) {
      secundarias.push(
        B.principalCuesta(
          nombre(contra.principal),
          pesos(Math.round(Number(contra.diferenciaArs))),
        ),
      );
    } else if (contra.estado === "sin_dato") {
      secundarias.push(B.principalSinTarifa(nombre(contra.principal)));
    }
  }
  secundarias.push(...lineasDeProcedencia(r, elegido, nombreElegido, nombre, comisiones, hoy));
  secundarias.push(TEXTOS.decidir.metricas.costo.noIncluyeCaucion);

  return {
    tipo: "decision",
    partes: { inicio, broker: nombreElegido, fin },
    texto: null,
    secundarias,
    ofrecerCargar: false,
  };
}

/**
 * El motivo por el que un broker no tiene costo, para mostrar: sin el nombre del broker adelante (ya está en la fila),
 * sin el id interno de la clase y sin jerga («catálogo», «cedear»). El texto que manda el motor no cambia.
 */
export function motivoVisible(motivo: string | null | undefined): string | null {
  if (!motivo) return null;
  const sinPrefijo = motivo.replace(/^[^:]+: /, "");
  const T = B.tabla;
  const falta = /^falta comisión de (\S+) en el catálogo\.$/.exec(sinPrefijo);
  if (falta?.[1]) return T.motivoSinComision(etiquetaClaseCostoPlural(falta[1]));
  const tramos =
    /^los tramos de comisión de (\S+) no dicen desde qué volumen rige cada uno\.$/.exec(sinPrefijo);
  if (tramos?.[1]) return T.motivoTramos(etiquetaClaseCostoPlural(tramos[1]));
  const derechos = /^Faltan derechos de mercado para (\S+?)\.$/.exec(sinPrefijo);
  if (derechos?.[1]) return T.motivoSinDerechos(etiquetaClaseCostoPlural(derechos[1]));
  return sinPrefijo.charAt(0).toUpperCase() + sinPrefijo.slice(1);
}
