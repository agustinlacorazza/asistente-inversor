/**
 * La tarjeta «Ganancia esperada» y su detalle (G24 §1.4 y §1.5, objeciones del Economista OG-1, OG-2, OG-6, OG-7 y
 * O13 de G23). La cifra es del aporte, en pesos, por encima de la inflación y con los pesos de lo que realmente se
 * compra. Neutral siempre: signo, flecha y palabra; nunca verde ni rojo.
 */

import { fechaCorta, numero, pesos, pesosConSigno, porcentaje } from "../../formato";
import type { GananciaOk, GananciaSd } from "../../motor";
import { TEXTOS } from "../../textos";
import type { NombreIcono } from "../../ui";
import type { EntradaMetricas, TarjetaModelo } from "./metricasTipos";
import { PROCEDENCIA_CALCULO, PROCEDENCIA_SIN_DATO } from "./procedenciaLinea";

const T = TEXTOS.decidir.metricas;
const G = T.ganancia;

const REFERENCIA = "escenarios.esperado × aporte (pesos de la compra)";

const ICONO: Record<GananciaOk["comparacion"], NombreIcono> = {
  por_encima: "ArrowUpRight",
  por_debajo: "ArrowDownRight",
  igual: "Minus",
};

function contextoDe(g: GananciaOk, plazo: string): string {
  if (g.comparacion === "por_encima") return G.contextoSobre(plazo);
  if (g.comparacion === "por_debajo") return G.contextoBajo(plazo);
  return G.contextoIgual(plazo);
}

function lectorDe(g: GananciaOk, plazo: string): string {
  const monto = numero(Math.abs(g.gananciaArs), 0);
  if (g.comparacion === "igual") return G.lectorCero(plazo);
  if (g.comparacion === "por_debajo") return G.lectorPerdida(monto, plazo);
  return g.titulo === "ganancia"
    ? G.lectorGanancia(monto, plazo)
    : G.lectorResultadoPositivo(monto, plazo);
}

/** Lo que se agrega al detalle debajo del rango: el equivalente nominal, la fuente y lo que rinde la liquidez sola. */
export function lineasDetalleGanancia(g: GananciaOk, plazo: string): string[] {
  const lineas: string[] = [];

  if (g.rango) {
    lineas.push(G.rango(pesosConSigno(g.rango.p10Ars), pesosConSigno(g.rango.p90Ars)));
    if (g.rango.estimado) lineas.push(G.rangoEstimado);
    if (g.promedioFueraDeRango) {
      lineas.push(g.gananciaArs > g.rango.p90Ars ? G.promedioFueraArriba : G.promedioFueraAbajo);
    }
  } else {
    lineas.push(G.rangoSinDato);
  }

  if (g.nominal && g.inflacion !== null) {
    // Una sola frase: cuánto crece el aporte entero en pesos de ese día y cuánto de eso es solo inflación. La
    // inflación va con dos decimales, como la publica la fuente, para que cierre con el monto.
    const nominal = G.nominal(
      pesosConSigno(g.nominal.gananciaArs),
      porcentaje(g.inflacion, 2),
      plazo,
    );
    lineas.push(
      g.soloInflacionArs !== null
        ? `${nominal} ${G.soloInflacion(pesos(g.soloInflacionArs))}`
        : nominal,
    );
    if (g.gananciaArs <= 0 && g.nominal.gananciaArs > 0) lineas.push(G.nominalMasRealMenos);
  } else {
    lineas.push(G.nominalSinDato);
  }
  lineas.push(g.fuenteInflacion ? G.fuenteInflacion(g.fuenteInflacion) : G.fuenteInflacionSinDato);

  if (g.liquidez) {
    lineas.push(G.liquidezSola(pesosConSigno(g.liquidez.solaArs)));
    const suma = g.liquidez.repartoSumaArs;
    lineas.push(
      suma > 0
        ? G.repartoSuma(pesosConSigno(suma))
        : suma < 0
          ? G.repartoResta(pesos(Math.abs(suma)))
          : G.repartoIgual,
    );
    lineas.push(G.caucion);
  }
  lineas.push(G.costosDelModelo);
  if (g.fechaPaquete) lineas.push(G.planGenerado(fechaCorta(g.fechaPaquete)));
  lineas.push(G.baseCompra);
  return lineas;
}

function tarjetaSd(g: GananciaSd): TarjetaModelo {
  const motivo = G.motivos[g.motivo];
  return {
    id: "ganancia",
    etiqueta: G.etiqueta,
    estado: "sd",
    motivo,
    procedencia: PROCEDENCIA_SIN_DATO,
    detalle: {
      titulo: G.etiqueta,
      queEs: G.queEs,
      lineas: [motivo],
      procedencia: PROCEDENCIA_SIN_DATO,
    },
    referencia: REFERENCIA,
  };
}

export function tarjetaGanancia(e: EntradaMetricas): TarjetaModelo {
  const g = e.resultado?.ganancia ?? null;
  if (!g) {
    return tarjetaSd({
      estado: "sd",
      motivo: "sin_plan",
      motivoTexto: G.motivos.sin_plan,
      aporteArs: null,
      plazoMeses: e.plazoMeses,
    });
  }
  if (g.estado === "sd") return tarjetaSd(g);

  const plazo = T.meses(e.plazoMeses);
  const etiqueta = g.titulo === "ganancia" ? G.etiqueta : G.etiquetaResultado;
  return {
    id: "ganancia",
    etiqueta,
    estado: "normal",
    cifra: { formato: "pesos", valor: g.gananciaArs, signo: true },
    icono: ICONO[g.comparacion],
    contexto: contextoDe(g, plazo),
    procedencia: PROCEDENCIA_CALCULO,
    lector: lectorDe(g, plazo),
    detalle: {
      titulo: etiqueta,
      valorExacto: pesosConSigno(g.gananciaArs),
      queEs: g.titulo === "ganancia" ? G.queEs : G.queEsResultado,
      lineas: lineasDetalleGanancia(g, plazo),
      procedencia: G.procedenciaDetalle(T.plazoDelPlan(e.plazoMeses), fechaCorta(e.fechaDato)),
    },
    referencia: REFERENCIA,
  };
}
