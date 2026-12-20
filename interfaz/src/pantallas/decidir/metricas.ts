/**
 * Las seis tarjetas de la fila de resultados de «Decidir hoy» (G24 §1.4), ya resueltas: etiqueta, cifra, contexto,
 * procedencia, texto para lector de pantalla y detalle. Es una función pura: la pantalla solo las dibuja.
 *
 * Todo número sale del resultado del motor; acá solo se formatea. Nunca verde ni rojo para un esperado: el signo, el
 * ícono y la palabra dicen si es ganancia o pérdida.
 */

import { textoProcedencia, type Procedencia } from "../../dominio";
import {
  fechaDiaMes,
  nombreCortoBroker,
  numero,
  pesos,
  pesosConSigno,
  porcentaje,
  porcentajeEnPalabras,
  variacion,
} from "../../formato";
import { evaluarRiesgo } from "../../motor";
import { TEXTOS } from "../../textos";
import type { NombreIcono } from "../../ui";
import { causaSinCosto } from "./brokersTexto";
import { textoPorcentajeCosto, totalRedondeado } from "./costosFormato";
import { tarjetaGanancia } from "./metricaGanancia";
import type { EntradaMetricas, IdMetrica, TarjetaModelo } from "./metricasTipos";
import { procedenciaDelCosto } from "./procedenciaCostos";

export type { EntradaMetricas, IdMetrica, TarjetaModelo } from "./metricasTipos";

const T = TEXTOS.decidir.metricas;

export const ORDEN_METRICAS: readonly IdMetrica[] = [
  "ganancia",
  "rendimiento",
  "chance",
  "escenarioMalo",
  "costo",
  "liquidez",
];

/** `-0` no existe en lo que se muestra. */
function sinCeroNegativo(n: number): number {
  return Object.is(n, -0) ? 0 : n;
}

export function procedenciaMotor(referencia: string, fecha: string | null): Procedencia {
  return {
    fuente: "motor_local",
    referencia,
    fecha_dato: fecha,
    obtenido: null,
    metodo: "calculado",
  };
}

function iconoPorSigno(valor: number): NombreIcono {
  return valor > 0 ? "ArrowUpRight" : valor < 0 ? "ArrowDownRight" : "Minus";
}

/** `15%` o `12,5%`: un decimal solo cuando hace falta. */
function porcentajeLimpio(valorPp: number): string {
  const redondeado = Math.round(valorPp * 10) / 10;
  return porcentaje(valorPp / 100, Number.isInteger(redondeado) ? 0 : 1);
}

function sinDato(
  id: IdMetrica,
  etiqueta: string,
  motivo: string,
  queEs: string,
  referencia: string,
): TarjetaModelo {
  return {
    id,
    etiqueta,
    estado: "sd",
    motivo,
    procedencia: T.procedenciaSinDato,
    detalle: { titulo: etiqueta, queEs, lineas: [motivo], procedencia: T.procedenciaSinDato },
    referencia,
  };
}

function vacio(id: IdMetrica, etiqueta: string, queEs: string, referencia: string): TarjetaModelo {
  return {
    id,
    etiqueta,
    estado: "vacio",
    procedencia: "",
    detalle: { titulo: etiqueta, queEs, lineas: [T.aporteVacio], procedencia: "" },
    referencia,
  };
}

function nombreDe(id: string, nombres: Readonly<Record<string, string>>): string {
  return nombres[id] ?? nombreCortoBroker(id);
}

function tarjetaRendimiento(e: EntradaMetricas, fecha: string): TarjetaModelo {
  const R = T.rendimientoReal;
  const r = e.resultado;
  const plazo = T.meses(e.plazoMeses);
  const ci = r?.contraInflacion ?? null;
  const riesgo = r?.riesgo ?? null;
  const referencia = "escenarios.esperado";
  if (!ci && !riesgo) {
    return sinDato("rendimiento", R.etiqueta, R.sinDatoMotivo, R.queEs, referencia);
  }
  const enDolares = !ci;
  const valor = ci ? ci.esperado : (riesgo?.esperado ?? 0);
  const etiqueta = enDolares ? R.etiquetaDolares : R.etiqueta;
  const contexto = enDolares
    ? R.contextoDolares(plazo)
    : ci?.inflacion != null
      ? R.contexto(plazo, porcentaje(ci.inflacion, 1))
      : R.contextoSinInflacion(plazo);
  const lector = porcentajeEnPalabras(valor, { dec: 1, signo: true });
  return {
    id: "rendimiento",
    etiqueta,
    estado: "normal",
    cifra: { formato: "texto", valor: variacion(valor, 1), signo: false },
    contexto,
    procedencia: T.procedenciaCalculo(fecha),
    lector: enDolares ? R.lectorDolares(lector) : R.lector(lector),
    detalle: {
      titulo: etiqueta,
      valorExacto: variacion(valor, 2),
      queEs: enDolares ? R.queEsDolares : R.queEs,
      lineas: [contexto],
      procedencia: textoProcedencia(procedenciaMotor(referencia, e.fechaDato)),
    },
    referencia,
  };
}

function tarjetaChance(e: EntradaMetricas, fecha: string): TarjetaModelo {
  const C = T.chance;
  const ci = e.resultado?.contraInflacion ?? null;
  const referencia = "escenarios.prob_perder";
  if (!ci) return sinDato("chance", C.etiqueta, C.sinDatoMotivo, C.queEs, referencia);
  const p = ci.probPerder;
  const menosDeUno = p > 0 && p < 0.005;
  const valor = menosDeUno ? C.valorMenosDeUno : porcentaje(p, 0);
  const sobreCien = Math.round(p * 100);
  const contexto = menosDeUno ? C.contextoMenosDeUno : C.contexto(sobreCien);
  const lectorValor = menosDeUno
    ? "menos de 1 por ciento"
    : porcentajeEnPalabras(p, { dec: 0, signo: false });
  const lineas = [contexto];
  if (ci.inflacion != null) {
    lineas.push(C.inflacionUsada(porcentaje(ci.inflacion, 1), T.meses(e.plazoMeses)));
  }
  return {
    id: "chance",
    etiqueta: C.etiqueta,
    estado: "normal",
    cifra: { formato: "texto", valor, signo: false },
    contexto,
    procedencia: T.procedenciaCalculo(fecha),
    lector: C.lector(lectorValor),
    detalle: {
      titulo: C.etiqueta,
      valorExacto: porcentaje(p, 1),
      queEs: C.queEs,
      lineas,
      procedencia: textoProcedencia(procedenciaMotor(referencia, e.fechaDato)),
    },
    referencia,
  };
}

/**
 * `riesgo.cvar` es la pérdida promedio del peor 5 % como número positivo (`−media de la cola`): lo que se muestra es
 * el rendimiento de esa cola, `−cvar × aporte`, con el signo que salga del dato. Casi siempre es una pérdida; si el
 * promedio del 5 % peor fuera una ganancia, se dice así.
 */
function tarjetaEscenarioMalo(e: EntradaMetricas, fecha: string): TarjetaModelo {
  const M = T.escenarioMalo;
  const riesgo = e.resultado?.riesgo ?? null;
  const referencia = "escenarios.cvar95";
  if (!riesgo) return sinDato("escenarioMalo", M.etiqueta, M.sinDatoMotivo, M.queEs, referencia);
  // B1: el aporte no se reparte como el objetivo (sobrante, plata sin precio, rebalanceo): la cola se mide con lo
  // que se compra. Se calcula solo para esta tarjeta; el resultado del motor y su huella no cambian.
  const compra = e.resultado?.pesosDeCompra ?? null;
  const escenarios = e.plan?.escenarios;
  if (!compra || !escenarios) {
    const codigo = e.resultado?.motivoPesosDeCompra ?? "sin_pesos_de_compra";
    return sinDato(
      "escenarioMalo",
      M.etiqueta,
      M.motivosSinCompra[codigo] ?? M.sinDatoMotivo,
      M.queEs,
      referencia,
    );
  }
  const cvarCompra = evaluarRiesgo(escenarios, compra).cvar;
  const monto = sinCeroNegativo(Math.round(-cvarCompra * e.aporte));
  const enReales = e.resultado?.contraInflacion?.enPesosReales === true;
  const contexto = monto > 0 ? M.contextoGanancia : enReales ? M.contextoReal : M.contextoDolares;
  const absoluto = numero(Math.abs(monto), 0);
  return {
    id: "escenarioMalo",
    etiqueta: M.etiqueta,
    estado: "normal",
    cifra: { formato: "pesos", valor: monto, signo: true },
    icono: iconoPorSigno(monto),
    contexto,
    procedencia: T.procedenciaCalculo(fecha),
    lector: monto > 0 ? M.lectorGanancia(absoluto) : M.lectorPerdida(absoluto),
    detalle: {
      titulo: M.etiqueta,
      valorExacto: pesosConSigno(monto),
      queEs: M.queEs,
      lineas: [contexto],
      procedencia: textoProcedencia(procedenciaMotor(referencia, e.fechaDato)),
    },
    referencia,
  };
}

function tarjetaCosto(e: EntradaMetricas): TarjetaModelo {
  const K = T.costo;
  const r = e.resultado;
  const referencia = "costos.broker";
  const elegido = r?.brokerElegido ?? null;
  const unico = r && r.brokers.length === 1 ? (r.brokers[0] ?? null) : null;
  const nombreBase = elegido ?? unico;
  const etiqueta =
    nombreBase !== null ? K.etiqueta(nombreDe(nombreBase, e.nombresBrokers)) : K.etiquetaSinBroker;

  if (!r) return sinDato("costo", etiqueta, T.liquidez.sinDatoMotivo, K.queEs, referencia);
  if (r.brokersModo === "sin_operaciones") {
    return sinDato("costo", etiqueta, K.sinOperaciones, K.queEs, referencia);
  }
  const fila = elegido ? r.costosPorBroker.find((c) => c.broker === elegido) : undefined;
  if (!elegido || !fila || fila.totalArs === null) {
    const causa = causaSinCosto(r);
    const motivo =
      causa === "derechos"
        ? K.sinDatoDerechos
        : causa === "mixta"
          ? K.sinDatoMixto
          : unico
            ? K.sinDatoUno(nombreDe(unico, e.nombresBrokers))
            : K.sinDatoVarios;
    return sinDato("costo", etiqueta, motivo, K.queEs, referencia);
  }

  const nombre = nombreDe(elegido, e.nombresBrokers);
  const total = totalRedondeado(fila) ?? 0;
  const pct = Number(fila.pctAporte ?? "0");
  const textoPct = textoPorcentajeCosto(fila);
  const origen = procedenciaDelCosto(fila, nombre, e.comisiones, e.hoy);
  const base = !fila.incierto
    ? K.contexto(textoPct)
    : origen.derechosSupuestos
      ? K.contextoDerechosSupuestos(textoPct, nombreDe("iol", e.nombresBrokers))
      : K.contextoIncierto(textoPct);
  const contexto = r.brokersModo === "conviene" ? `${base}. ${K.esElMasBarato}` : base;
  return {
    id: "costo",
    etiqueta,
    estado: "normal",
    cifra: { formato: "pesos", valor: total, signo: false },
    contexto,
    procedencia: origen.lineaCorta,
    lector: K.lector(nombre, numero(total, 0), porcentajeEnPalabras(pct / 100, { dec: 2 })),
    detalle: {
      titulo: etiqueta,
      valorExacto: pesos(total),
      queEs: K.queEs,
      lineas: [
        K.comoSeCalcula,
        K.noIncluyeCaucion,
        ...(fila.incierto ? [contexto] : []),
        ...origen.notas,
      ],
      procedencia: origen.fuente,
    },
    referencia,
  };
}

function tarjetaLiquidez(e: EntradaMetricas): TarjetaModelo {
  const L = T.liquidez;
  const r = e.resultado;
  const referencia = "cartera.liquidez";
  if (!r) return sinDato("liquidez", L.etiqueta, L.sinDatoMotivo, L.queEs, referencia);
  // B1: el monto y el porcentaje salen de la misma compra (los pesos que usa la ganancia), no del objetivo.
  if (!r.pesosDeCompra) {
    const codigo = r.motivoPesosDeCompra ?? "sin_pesos_de_compra";
    return sinDato(
      "liquidez",
      L.etiqueta,
      L.motivosSinCompra[codigo] ?? L.sinDatoMotivo,
      L.queEs,
      referencia,
    );
  }
  // El porcentaje es monto / aporte: lo que queda ya descuenta el costo del broker elegido, y así los dos números de
  // la tarjeta se corresponden (el peso de compra sin costos daría unas décimas más).
  const monto = Math.round(Number(r.compras.liquidez || 0));
  const pct = e.aporte > 0 ? (Number(r.compras.liquidez || 0) / e.aporte) * 100 : 0;
  const textoPct = porcentajeLimpio(pct);
  return {
    id: "liquidez",
    etiqueta: L.etiqueta,
    estado: "normal",
    cifra: { formato: "pesos", valor: monto, signo: false },
    contexto: L.contexto(textoPct),
    procedencia: T.procedenciaCalculo(fechaDiaMes(e.fechaDato)),
    lector: L.lector(numero(monto, 0), porcentajeEnPalabras(pct / 100, { dec: 1 })),
    detalle: {
      titulo: L.etiqueta,
      valorExacto: pesos(monto),
      queEs: L.queEs,
      lineas: [L.contexto(textoPct)],
      procedencia: textoProcedencia(procedenciaMotor(referencia, e.fechaDato)),
    },
    referencia,
  };
}

/** Las seis tarjetas, siempre en el mismo orden (G24 M1). */
export function armarMetricas(e: EntradaMetricas): TarjetaModelo[] {
  const fecha = fechaDiaMes(e.fechaDato);
  const tarjetas: TarjetaModelo[] = [
    tarjetaGanancia(e, fecha),
    tarjetaRendimiento(e, fecha),
    tarjetaChance(e, fecha),
    tarjetaEscenarioMalo(e, fecha),
    tarjetaCosto(e),
    tarjetaLiquidez(e),
  ];
  if (e.aporte > 0) return tarjetas;
  // Sin aporte no hay nada que mostrar: cada tarjeta dice qué falta (G24 §1.7), con su etiqueta y su detalle.
  return tarjetas.map((t) => vacio(t.id, t.etiqueta, t.detalle.queEs, t.referencia));
}
