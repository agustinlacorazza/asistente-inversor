import { describe, expect, it } from "vitest";

import { APORTE, CATALOGO, CLASES, conBrokers, LISTA, planDe, seleccion } from "./g24Fixtures";
import {
  capas,
  compararBrokers,
  costoOperacion,
  normalizarSeleccion,
  resolverArancel,
  type FilaTarifa,
} from "./index";

/** Casos del Economista (`g24_casos_economista.md` §2.7 a §2.9). EJEMPLOS INVENTADOS. */

describe("C-5 «todos», empate y determinismo", () => {
  const catD = conBrokers({ BRK_D: CATALOGO.brokers?.BRK_A });
  const ids = Object.keys(catD.brokers ?? {});
  const cmp = (pedido: string[], principal: string | null = "BRK_B") =>
    compararBrokers(LISTA, CLASES, APORTE, normalizarSeleccion(pedido, ids), {
      principal,
      catalogo: catD,
    });

  it("[], la lista completa y cualquier permutación dan lo mismo", () => {
    const base = cmp([]);
    expect(base.todos).toBe(true);
    expect(cmp([...ids])).toEqual(base);
    expect(cmp([...ids].reverse())).toEqual(base);
    expect(cmp(["todos"])).toEqual(base);
  });

  it("los ids desconocidos se ignoran y, si no queda ninguno, equivale a todos y se avisa", () => {
    const r = normalizarSeleccion(["BRK_B", "XYZ"], ids);
    expect(r).toMatchObject({
      ids: ["BRK_B"],
      todos: false,
      ignorados: ["XYZ"],
      sinReconocidos: false,
    });
    const nada = normalizarSeleccion(["XYZ"], ids);
    expect(nada).toMatchObject({ ids, todos: true, ignorados: ["XYZ"], sinReconocidos: true });
  });

  it("empate al centavo: gana el primero del catálogo, igual para [A, D] y [D, A]", () => {
    const ad = cmp(["BRK_A", "BRK_D"], null);
    const da = cmp(["BRK_D", "BRK_A"], null);
    expect(ad.brokerElegido).toBe("BRK_A");
    expect(da.brokerElegido).toBe("BRK_A");
    expect(ad.empatados).toEqual(["BRK_A", "BRK_D"]);
    expect(da).toEqual(ad);
  });

  it("con empate, el principal gana si está entre los empatados", () => {
    const r = cmp(["BRK_A", "BRK_D"], "BRK_D");
    expect(r.brokerElegido).toBe("BRK_D");
    expect(r.contraPrincipal.estado).toBe("es_el_elegido");
    const otro = cmp(["BRK_A", "BRK_D", "BRK_B"], "BRK_B");
    expect(otro.contraPrincipal.estado).toBe("mas_caro");
  });

  it("I-C3: agregar o sacar un broker s/d no cambia el elegido ni los costos de los demás", () => {
    const sin = cmp(["BRK_A", "BRK_B"]);
    const con = cmp(["BRK_A", "BRK_B", "BRK_S"]);
    expect(con.brokerElegido).toBe(sin.brokerElegido);
    expect(con.costosPorBroker.slice(0, 2)).toEqual(sin.costosPorBroker);
  });

  it("I-C4: si X gana en S y X está en un subconjunto S′, X gana en S′", () => {
    expect(cmp(["BRK_A", "BRK_B", "BRK_C"]).brokerElegido).toBe("BRK_A");
    expect(cmp(["BRK_A", "BRK_C"]).brokerElegido).toBe("BRK_A");
  });

  it("sin operaciones (100 % liquidez): todos dan 0,00, no hay elegido ni «conviene»", () => {
    const r = compararBrokers(
      [{ ticker: "LIQUIDEZ", monto: "1000000.00" }],
      CLASES,
      APORTE,
      seleccion(["BRK_A", "BRK_B"]),
      {
        principal: "BRK_A",
        catalogo: CATALOGO,
      },
    );
    expect(r.modo).toBe("sin_operaciones");
    expect(r.brokerElegido).toBeNull();
    expect(r.costosPorBroker.map((c) => c.totalArs)).toEqual(["0.00", "0.00"]);
    expect(r.contraPrincipal.estado).toBe("no_aplica");
  });
});

describe("C-6 un solo broker con dato", () => {
  const propias: FilaTarifa[] = ["cedear", "letras", "bonos"].flatMap((clase) => [
    {
      broker: "BRK_B",
      plan: "estandar",
      clase,
      campo: "comision_pct",
      valor: clase === "letras" ? "0.15" : "0.40",
      desde: "2026-03-01",
    },
    {
      broker: "BRK_B",
      plan: "estandar",
      clase,
      campo: "minimo_ars",
      valor: clase === "letras" ? null : "1500",
      desde: "2026-03-01",
    },
    {
      broker: "BRK_B",
      plan: "estandar",
      clase,
      campo: "incluye_derechos",
      valor: true,
      desde: "2026-03-01",
    },
    {
      broker: "BRK_B",
      plan: "estandar",
      clase,
      campo: "incluye_iva",
      valor: false,
      desde: "2026-03-01",
    },
  ]);
  const vacio = () => planDe({}, { der: null, iva: null });
  const cat = conBrokers({ BRK_A: vacio(), BRK_B: vacio(), BRK_S: vacio() });

  it("elige BRK_B pero NO dice «conviene»: modo `entre_los_que_tienen_tarifa`", () => {
    const r = compararBrokers(
      LISTA,
      CLASES,
      APORTE,
      normalizarSeleccion(["BRK_A", "BRK_B", "BRK_S"], ["BRK_A", "BRK_B", "BRK_S"]),
      {
        principal: null,
        catalogo: cat,
        propias,
      },
    );
    expect(r.brokerElegido).toBe("BRK_B");
    expect(r.modo).toBe("entre_los_que_tienen_tarifa");
    expect(r.sinDato).toEqual(["BRK_A", "BRK_S"]);
    expect(r.costosPorBroker[0]).toMatchObject({
      totalArs: "5929.00",
      procedencia: "propia",
      fechaTarifa: "2026-03-01",
      procedenciaTexto: "Cargada por vos el 2026-03-01",
    });
  });

  it("si ninguno tiene dato no hay elegido y el modo es `ninguno` (nunca `$ 0`)", () => {
    const r = compararBrokers(
      LISTA,
      CLASES,
      APORTE,
      normalizarSeleccion(["BRK_A", "BRK_S"], ["BRK_A", "BRK_B", "BRK_S"]),
      {
        principal: null,
        catalogo: cat,
      },
    );
    expect(r.brokerElegido).toBeNull();
    expect(r.modo).toBe("ninguno");
    expect(r.elegidoIncierto).toBe(false);
    expect(r.costosPorBroker.every((c) => c.totalArs === null)).toBe(true);
  });
});

describe("C-7 precedencia de la tarifa por campo (B5)", () => {
  const base = {
    comision_pct: null,
    minimo_ars: null,
    incluye_derechos: false,
    incluye_iva: false,
  };
  const fila = (campo: string, valor: unknown, extra: Partial<FilaTarifa> = {}): FilaTarifa => ({
    broker: "B",
    plan: "estandar",
    clase: "cedear",
    campo,
    valor,
    ...extra,
  });
  const resolver = (b: Record<string, unknown>, propias: FilaTarifa[], tarifario: FilaTarifa[]) =>
    resolverArancel(b, capas(propias, tarifario), "B", "estandar", "cedear");

  it("propia 0,40 sobre tarifario 0,50 sobre catálogo null: 0,40, cargada por vos", () => {
    const r = resolver(
      base,
      [fila("comision_pct", "0.40", { desde: "2026-03-01" })],
      [fila("comision_pct", "0.50", { fecha: "2026-12-19" })],
    );
    expect(r.arancel.comision_pct).toBe("0.40");
    expect(r.origen.comision_pct).toEqual({ origen: "propia", fecha: "2026-03-01", tramo: false });
  });

  it("solo tarifario: 0,50 y procedencia de tarifario con su fecha", () => {
    const r = resolver(base, [], [fila("comision_pct", "0.50", { fecha: "2026-12-19" })]);
    expect(r.arancel.comision_pct).toBe("0.50");
    expect(r.origen.comision_pct?.origen).toBe("tarifario");
  });

  it("el tarifario le gana al catálogo cargado a mano (0,45 contra 0,50)", () => {
    const r = resolver(
      { ...base, comision_pct: "0.45" },
      [],
      [fila("comision_pct", "0.50", { fecha: "2026-12-19" })],
    );
    expect(r.arancel.comision_pct).toBe("0.50");
  });

  it("un `null` propio no pisa al tarifario ni al catálogo", () => {
    const r = resolver({ ...base, comision_pct: "0.45" }, [fila("comision_pct", null)], []);
    expect(r.arancel.comision_pct).toBe("0.45");
    const r2 = resolver(
      base,
      [fila("comision_pct", null)],
      [fila("comision_pct", "0.50", { fecha: "2026-12-19" })],
    );
    expect(r2.arancel.comision_pct).toBe("0.50");
  });

  it("por campo: mínimo propio 1.000 y porcentaje del tarifario, cada uno con su origen", () => {
    const r = resolver(
      base,
      [fila("minimo_ars", "1000", { desde: "2026-03-01" })],
      [fila("comision_pct", "0.50", { fecha: "2026-12-19" })],
    );
    expect(r.arancel).toMatchObject({ comision_pct: "0.50", minimo_ars: "1000" });
    expect(r.origen.minimo_ars?.origen).toBe("propia");
    expect(r.origen.comision_pct?.origen).toBe("tarifario");
  });

  it("nada: s/d con el motivo del catálogo", () => {
    const cat = conBrokers({ B: { nombre: "B", planes: { estandar: { cedear: base } } } });
    const d = costoOperacion("1000", "B", "estandar", "cedear", "compra", cat);
    expect(d.totalArs).toBeNull();
    expect(d.motivoSd).toBe("B: falta comisión de cedear en el catálogo.");
  });

  it("el último valor de un campo en una misma capa gana", () => {
    const r = resolver(base, [fila("comision_pct", "0.30"), fila("comision_pct", "0.35")], []);
    expect(r.arancel.comision_pct).toBe("0.35");
  });
});
