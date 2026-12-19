import { describe, expect, it } from "vitest";

import caso1 from "./__vectores__/decision_plazo_caso1.json";
import caso from "./__vectores__/g24_caso_economista.json";
import {
  recalcular,
  type CatalogoCostos,
  type ContextoDecision,
  type EntradaDecision,
  type HorizontePlan,
} from "./index";

/**
 * El fixture del Economista (catálogo `BRK_A/B/C/S`, aporte 1.000.000, principal `BRK_B`) sobre las cinco claves del
 * plan de G23: lo que Python (la aprobación) da y TypeScript tiene que repetir. Todo es EJEMPLO INVENTADO.
 */

function contexto(): ContextoDecision {
  return {
    huella: "h-g24",
    corrida_id: 1,
    fecha: "2026-12-18",
    perfil: caso1.perfil,
    tendencias: null,
    bonos_disponibles: caso1.bonos,
    letras_disponibles: caso1.letras,
    precios: caso1.precios,
    lotes: {},
    planes: caso1.casos.caso1_cinco_claves.planes,
    comisiones: {
      catalogo: caso.catalogoCostos as unknown as CatalogoCostos,
      propias: [],
      principal: caso.principal,
      planes: {},
    },
    tenencias_valuadas: { items: [] },
  } as unknown as ContextoDecision;
}

function entrada(clave: HorizontePlan, brokers: string[]): EntradaDecision {
  return {
    aporteArs: caso.aporte,
    horizonte: clave,
    modo: "aislado",
    ajustes: [],
    brokers,
    planBroker: "estandar",
    tenencias: [],
  };
}

const CLAVES: HorizontePlan[] = ["largo", "moderado_3", "moderado_6", "alto_3", "alto_6"];

describe("G24: el fixture del Economista sobre las cinco claves", () => {
  const ctx = contexto();

  for (const [nombre, c] of Object.entries(caso.casos)) {
    it(`brokers «${nombre}»: ganancia, pesos de compra, costos por broker y elegido iguales a Python`, () => {
      for (const clave of CLAVES) {
        const esperado = c.porClave[clave];
        const r = recalcular(ctx, entrada(clave, c.brokers));
        const ref = `${nombre}.${clave}`;
        expect(r.pesosDeCompra, `${ref}.pesosDeCompra`).toEqual(esperado.pesosDeCompra);
        expect(r.ganancia, `${ref}.ganancia`).toEqual(esperado.ganancia);
        expect(r.brokers, `${ref}.brokers`).toEqual(esperado.brokers);
        expect(r.costosPorBroker, `${ref}.costosPorBroker`).toEqual(esperado.costosPorBroker);
        expect(r.brokerElegido, `${ref}.brokerElegido`).toEqual(esperado.brokerElegido);
        expect(r.brokerElegidoIncierto, `${ref}.incierto`).toEqual(esperado.brokerElegidoIncierto);
        expect(r.brokersEmpatados, `${ref}.empatados`).toEqual(esperado.brokersEmpatados);
        expect(r.brokersSinDato, `${ref}.sinDato`).toEqual(esperado.brokersSinDato);
        expect(r.brokersModo, `${ref}.modo`).toEqual(esperado.brokersModo);
        expect(r.contraPrincipal, `${ref}.contraPrincipal`).toEqual(esperado.contraPrincipal);
        expect(r.compras, `${ref}.compras`).toEqual(esperado.compras);
      }
    });
  }

  it("alto_3 y alto_6 dan «s/d» de costo a propósito: el fixture no tiene tarifa de acciones_ar ni de cripto", () => {
    for (const clave of ["alto_3", "alto_6"] as const) {
      const r = recalcular(ctx, entrada(clave, []));
      expect(r.brokerElegido).toBeNull();
      expect(r.brokersModo).toBe("ninguno");
      expect(r.compras.costoTotal).toBeNull();
    }
  });

  it("I-G6: moderado_3 y moderado_6 dan titulares distintos y cada uno es el de su propio plazo", () => {
    const m3 = recalcular(ctx, entrada("moderado_3", [])).ganancia;
    const m6 = recalcular(ctx, entrada("moderado_6", [])).ganancia;
    if (m3.estado !== "ok" || m6.estado !== "ok") throw new Error("se esperaba ok");
    expect(m3.gananciaArs).not.toBe(m6.gananciaArs);
    expect([m3.plazoMeses, m6.plazoMeses]).toEqual([3, 6]);
    expect(m3.fuenteInflacion).toBe("REM del BCRA (ejemplo inventado)");
    expect(m3.fechaPaquete).toBe("2026-12-18");
  });

  it("I-C6: [], la lista completa y cualquier permutación dan el mismo resultado y la misma huella", () => {
    const todos = ["BRK_A", "BRK_B", "BRK_C", "BRK_S"];
    const base = recalcular(ctx, entrada("moderado_3", []));
    for (const pedido of [todos, [...todos].reverse(), ["todos"]]) {
      const r = recalcular(ctx, entrada("moderado_3", pedido));
      expect(r.huellaEntrada).toBe(base.huellaEntrada);
      expect(r.costosPorBroker).toEqual(base.costosPorBroker);
      expect(r.brokerElegido).toBe(base.brokerElegido);
    }
    expect(recalcular(ctx, entrada("moderado_3", ["BRK_A"])).huellaEntrada).not.toBe(
      base.huellaEntrada,
    );
  });

  it("I-C7: la lista de compras es una sola; no depende de a cuántos brokers se compare", () => {
    const uno = recalcular(ctx, entrada("moderado_3", ["BRK_A"]));
    const tres = recalcular(ctx, entrada("moderado_3", ["BRK_A", "BRK_B", "BRK_S"]));
    expect(uno.compras.compras).toEqual(tres.compras.compras);
    expect(uno.costosPorBroker[0]).toEqual(tres.costosPorBroker[0]);
  });

  it("OG-4 d: sin ningún broker con tarifa el costo total es null (s/d), nunca 0,00", () => {
    const r = recalcular(ctx, entrada("moderado_3", ["BRK_S"]));
    expect(r.brokerElegido).toBeNull();
    expect(r.compras.costoTotal).toBeNull();
  });
  it("OG-1: con ventas en el rebalanceo la ganancia del aporte es s/d con su motivo; sin ventas usa lo que se compra", () => {
    const tenencias = [{ ticker: "SPY", cantidad: 1000, valor_ars: "20000000.00" }];
    const conVentas = recalcular(ctx, {
      ...entrada("largo", ["BRK_A"]),
      modo: "rebalanceo_compra_venta",
      tenencias,
    });
    expect(conVentas.compras.compras.some((i) => i.lado === "venta")).toBe(true);
    expect(conVentas.pesosDeCompra).toBeNull();
    expect(conVentas.motivoPesosDeCompra).toBe("rebalanceo_con_ventas");
    expect(conVentas.ganancia).toMatchObject({ estado: "sd", motivo: "rebalanceo_con_ventas" });

    // Solo comprando, el aporte va a lo que falta: los pesos de la compra no son los del objetivo.
    const soloCompra = recalcular(ctx, {
      ...entrada("largo", ["BRK_A"]),
      modo: "rebalanceo_compra",
      tenencias,
    });
    expect(soloCompra.pesosDeCompra?.[0]).toBe(0);
    expect(soloCompra.pesosDeCompra).not.toEqual(soloCompra.pesosPorClase);
    expect(soloCompra.ganancia.estado).toBe("ok");
  });
});
