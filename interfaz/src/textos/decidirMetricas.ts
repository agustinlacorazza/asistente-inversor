/**
 * Textos de la fila de resultados de «Decidir hoy» (G24 §4): las seis tarjetas, su detalle y sus motivos de «sin dato».
 * Los montos y porcentajes llegan ya formateados con `formato/`: acá no se arma ningún número a mano.
 */

import type { MotivoSdGanancia } from "../motor/ganancia";

const meses = (n: number) => (n === 1 ? "1 mes" : `${n} meses`);

export const TEXTOS_METRICAS = {
  region: "Resultados esperados",
  verDetalle: (etiqueta: string) => `Ver detalle de ${etiqueta}`,
  cerrarDetalle: "Cerrar detalle",
  valorExacto: "Valor exacto",
  queEs: "Qué es",
  avisoEstimacion: "Es una estimación, no una promesa.",
  aporteVacio: "Cargá un aporte para ver este dato.",
  sinDato: "Sin dato",
  procedenciaSinDato: "Procedencia: sin dato",
  procedenciaCalculo: (fecha: string) => `Cálculo propio · ${fecha}`,
  procedenciaCalculoPerfil: "Cálculo propio · perfil",
  procedenciaTarifario: (broker: string, fecha: string) => `Tarifario de ${broker} · ${fecha}`,
  procedenciaTarifarioSinFecha: (broker: string) => `Tarifario de ${broker} · fecha sin dato`,
  procedenciaPropia: "Cargado por vos",
  procedenciaCatalogo: "Catálogo de comisiones",
  procedenciaMixta: "Varias fuentes",
  procedenciaSinTarifa: "Sin tarifa",
  meses,
  /** El plazo que se está mirando, para el título del detalle y la procedencia larga. */
  plazoDelPlan: (n: number) => `plan de ${meses(n)}`,

  ganancia: {
    etiqueta: "Ganancia esperada",
    etiquetaResultado: "Resultado esperado",
    contextoSobre: (plazo: string) =>
      `en ${plazo}, por encima de la inflación · promedio de los escenarios`,
    contextoBajo: (plazo: string) =>
      `en ${plazo}, por debajo de la inflación · promedio de los escenarios`,
    contextoIgual: (plazo: string) =>
      `en ${plazo}, igual que la inflación · promedio de los escenarios`,
    lectorGanancia: (monto: string, plazo: string) =>
      `Ganancia esperada: ${monto} pesos por encima de la inflación, en ${plazo}.`,
    lectorPerdida: (monto: string, plazo: string) =>
      `Resultado esperado: ${monto} pesos por debajo de la inflación, en ${plazo}.`,
    lectorResultadoPositivo: (monto: string, plazo: string) =>
      `Resultado esperado: ${monto} pesos por encima de la inflación, en ${plazo}.`,
    lectorCero: (plazo: string) => `Resultado esperado: igual que la inflación, en ${plazo}.`,
    queEs:
      "Lo que este reparto espera ganarle a la inflación al final del plazo, promediando todos los escenarios. No está garantizado.",
    queEsResultado:
      "Lo que este reparto espera rendir por encima o por debajo de la inflación al final del plazo, promediando todos los escenarios. No está garantizado.",
    rango: (desde: string, hasta: string) =>
      `En 8 de cada 10 escenarios del modelo, el resultado queda entre ${desde} y ${hasta}.`,
    rangoSinDato: "Rango del 80%: sin dato. Todavía no lo calculamos para este plan.",
    rangoEstimado:
      "Estimado, sin inflación histórica: el rango se desplaza con el promedio en pesos.",
    promedioFueraArriba:
      "El promedio queda fuera del rango porque pocos escenarios muy buenos lo suben.",
    promedioFueraAbajo:
      "El promedio queda fuera del rango porque pocos escenarios muy malos lo bajan.",
    nominal: (monto: string, inflacion: string, plazo: string) =>
      `En pesos de ese día, tu aporte pasaría a valer unos ${monto} más (inflación esperada de ${inflacion} en ${plazo}).`,
    nominalSinDato: "En pesos de ese día: sin dato. Sin inflación esperada para este plazo.",
    nominalMasRealMenos:
      "Tu plata crece en pesos, pero los precios suben más: por eso el resultado real es menor.",
    soloInflacion: (monto: string) => `De eso, ${monto} solo acompañan a la inflación.`,
    fuenteInflacion: (fuente: string) => `Fuente de la inflación: ${fuente}.`,
    fuenteInflacionSinDato: "Fuente de la inflación: sin dato.",
    liquidezSola: (monto: string) => `Solo quedándote en liquidez: ${monto}.`,
    repartoSuma: (monto: string) => `Este reparto suma ${monto} más.`,
    repartoResta: (monto: string) => `Este reparto rinde ${monto} menos que quedarte en liquidez.`,
    repartoIgual: "Este reparto rinde lo mismo que quedarte en liquidez.",
    caucion:
      "La tasa de caución cambia todos los días y la comisión de la caución no está descontada.",
    costosDelModelo:
      "Ya incluye costos estimados del modelo (ida y vuelta con tu broker principal o 1,2%), que pueden diferir del costo del broker elegido.",
    planGenerado: (fecha: string) => `Plan generado el ${fecha}.`,
    procedenciaDetalle: (plazo: string, fecha: string) =>
      `Cálculo propio con los escenarios del ${plazo} · datos del ${fecha}.`,
    baseCompra: "Se mide con lo que realmente se compra, no con el reparto objetivo.",
    motivos: {
      sin_aporte: "Cargá un aporte para ver este dato.",
      sin_plan: "No hay plan generado para este plazo.",
      sin_inflacion_esperada:
        "Sin inflación esperada para este plazo: no se puede medir contra la inflación.",
      sin_escenarios: "No hay escenarios en pesos reales para este plazo.",
      dato_no_finito: "El cálculo dio un valor que no se puede mostrar.",
      rebalanceo_con_ventas:
        "Con ventas, la ganancia del aporte no se puede separar de lo que se vende.",
      sin_pesos_de_compra: "No se pudo calcular qué se compra con este aporte.",
    } satisfies Record<MotivoSdGanancia, string>,
    sinDatoMotivo: "No hay escenarios en pesos reales para este plazo.",
  },

  rendimientoReal: {
    etiqueta: "Rendimiento real esperado",
    etiquetaDolares: "Rendimiento esperado en dólares",
    contexto: (plazo: string, inflacion: string) =>
      `a ${plazo}, descontada la inflación de ${inflacion}`,
    contextoSinInflacion: (plazo: string) => `a ${plazo}, sobre la inflación del plazo`,
    contextoDolares: (plazo: string) => `a ${plazo}, en dólares`,
    lector: (valor: string) => `Rendimiento real esperado: ${valor}.`,
    lectorDolares: (valor: string) => `Rendimiento esperado en dólares: ${valor}.`,
    queEs:
      "Cuánto espera rendir el reparto por encima de la inflación, en porcentaje, promediando los escenarios.",
    queEsDolares: "Cuánto espera rendir el reparto en dólares, promediando los escenarios.",
    sinDatoMotivo: "No hay escenarios para este plazo.",
  },

  chance: {
    etiqueta: "Chance de perderle a la inflación",
    valorMenosDeUno: "menos de 1%",
    contexto: (n: number) => `En ${n} de cada 100 escenarios terminás por debajo de la inflación.`,
    contextoMenosDeUno: "En menos de 1 de cada 100 escenarios terminás por debajo de la inflación.",
    lector: (valor: string) => `Chance de perderle a la inflación: ${valor}.`,
    queEs:
      "En cuántos de cada 100 escenarios el resultado queda por debajo de la inflación del plazo.",
    inflacionUsada: (inflacion: string, plazo: string) =>
      `Inflación usada: ${inflacion} en ${plazo}.`,
    sinDatoMotivo: "Sin inflación esperada para comparar.",
  },

  escenarioMalo: {
    etiqueta: "Escenario muy malo",
    contextoReal: "Pérdida promedio en el 5% de los peores escenarios, en poder de compra.",
    contextoDolares: "Pérdida promedio en el 5% de los peores escenarios.",
    contextoGanancia: "Ganancia promedio en el 5% de los peores escenarios.",
    lectorPerdida: (monto: string) => `Escenario muy malo: pérdida promedio de ${monto} pesos.`,
    lectorGanancia: (monto: string) => `Escenario muy malo: ganancia promedio de ${monto} pesos.`,
    queEs:
      "El promedio de lo que pasaría en el 5% de los escenarios más malos (1 de cada 20). No es el peor caso posible.",
    sinDatoMotivo: "No hay escenarios para este plazo.",
    motivosSinCompra: {
      rebalanceo_con_ventas:
        "Con ventas, el escenario muy malo del aporte no se puede separar de lo que se vende.",
      sin_pesos_de_compra: "No se pudo calcular qué se compra con este aporte.",
    } as Readonly<Record<string, string>>,
  },

  costo: {
    etiqueta: (broker: string) => `Costo con ${broker}`,
    etiquetaSinBroker: "Costo estimado",
    contexto: (porcentaje: string) => `${porcentaje} del aporte · comisión, derechos e IVA`,
    contextoIncierto: (porcentaje: string) =>
      `${porcentaje} del aporte · estimado: falta confirmar IVA o derechos`,
    contextoDerechosSupuestos: (porcentaje: string, brokerDerechos: string) =>
      `${porcentaje} del aporte · estimado: derechos de ${brokerDerechos} supuestos`,
    menosDe: "menos de 0,01%",
    esElMasBarato: "Es el más barato.",
    lector: (broker: string, monto: string, porcentaje: string) =>
      `Costo con ${broker}: ${monto} pesos, ${porcentaje} del aporte.`,
    queEs: "Lo que te cuesta operar el aporte completo en el broker que conviene.",
    comoSeCalcula:
      "Cómo se calcula: comisión + derechos de mercado + IVA, sobre el aporte completo.",
    noIncluyeCaucion: "No incluye el costo de la caución de la plata que queda en liquidez.",
    sinDatoUno: (broker: string) => `No tenemos la tarifa de ${broker}.`,
    sinDatoVarios: "Ninguno de los brokers elegidos tiene tarifa.",
    sinDatoDerechos:
      "Falta el dato de derechos de mercado: solo hay costo si tu broker informa que los incluye.",
    sinDatoMixto: "A algunos brokers les falta la tarifa y a otros el dato de derechos de mercado.",
    sinOperaciones: "No hay operaciones para costear con este reparto.",
  },

  liquidez: {
    etiqueta: "Queda en liquidez",
    contexto: (porcentaje: string) => `${porcentaje} del aporte · lo que no se invierte`,
    lector: (monto: string, porcentaje: string) =>
      `Queda en liquidez: ${monto} pesos, ${porcentaje} del aporte.`,
    queEs: "La parte del aporte que no se invierte y queda como reserva.",
    sinDatoMotivo: "Todavía no hay una compra calculada.",
    motivosSinCompra: {
      rebalanceo_con_ventas:
        "Con ventas, lo que queda en liquidez no se puede separar de lo que se vende.",
      sin_pesos_de_compra: "No se pudo calcular qué se compra con este aporte.",
    } as Readonly<Record<string, string>>,
  },
};
