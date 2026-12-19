import { describe, expect, it } from "vitest";

import { APORTE, CATALOGO, CLASES, comparar, conBrokers, LISTA, planDe } from "./g24Fixtures";
import {
  compararBrokers,
  costoDeBroker,
  Dec,
  normalizarSeleccion,
  tramoMenorVolumen,
  type CatalogoCostos,
  type FilaTarifa,
  type ItemCosto,
} from "./index";

/** Casos del Economista (`g24_casos_economista.md` §2). Brokers `BRK_*` y tickers son EJEMPLOS INVENTADOS. */

describe("2.2 costo por broker, línea por línea", () => {
  it("BRK_A: comisión + derechos + IVA sobre ambos = 4.431,02", () => {
    const c = costoDeBroker(LISTA, CLASES, Dec.from(APORTE), "BRK_A", "estandar", CATALOGO);
    expect(c.lineas.map((l) => l.total)).toEqual(["2662.00", "665.50", "486.42", "617.10"]);
    expect(c.totalArs).toBe("4431.02");
    expect(c.pctAporte).toBe("0.44");
    expect(c.incierto).toBe(false);
    expect(c.procedencia).toBe("catalogo");
    expect(c.procedenciaTexto).toBe("Catálogo de comisiones de BRK_A");
  });

  it("BRK_B: derechos incluidos y mínimo por orden = 5.929,00", () => {
    const c = costoDeBroker(LISTA, CLASES, Dec.from(APORTE), "BRK_B", "estandar", CATALOGO);
    expect(c.lineas.map((l) => [l.total, l.minimoActuo])).toEqual([
      ["1936.00", false],
      ["1815.00", true],
      ["363.00", false],
      ["1815.00", true],
    ]);
    expect(c.totalArs).toBe("5929.00");
    expect(c.pctAporte).toBe("0.59");
  });

  it("BRK_C: banderas sin confirmar suman derechos e IVA y queda incierto = 4.794,02", () => {
    const c = costoDeBroker(LISTA, CLASES, Dec.from(APORTE), "BRK_C", "estandar", CATALOGO);
    expect(c.lineas.map((l) => l.total)).toEqual(["2904.00", "726.00", "486.42", "677.60"]);
    expect(c.totalArs).toBe("4794.02");
    expect(c.pctAporte).toBe("0.48");
    expect(c.incierto).toBe(true);
    expect(c.soloComisionesArs).toBe("3700.00");
  });

  it("BRK_S: una línea sin tarifa y todo el broker es s/d, sin costo parcial", () => {
    const c = costoDeBroker(LISTA, CLASES, Dec.from(APORTE), "BRK_S", "estandar", CATALOGO);
    expect(c.totalArs).toBeNull();
    expect(c.pctAporte).toBeNull();
    expect(c.lineas).toEqual([]);
    expect(c.motivoSd).toBe("BRK_S: falta comisión de cedear en el catálogo.");
    expect(c.procedencia).toBeNull();
  });
});

describe("C-1 tres brokers (A y B con tarifa, S sin dato)", () => {
  it("elige BRK_A, ordena con S al final y compara contra el principal BRK_B", () => {
    const r = comparar(["BRK_A", "BRK_B", "BRK_S"], "BRK_B");
    expect(r.costosPorBroker.map((c) => [c.broker, c.totalArs])).toEqual([
      ["BRK_A", "4431.02"],
      ["BRK_B", "5929.00"],
      ["BRK_S", null],
    ]);
    expect(r.brokerElegido).toBe("BRK_A");
    expect(r.modo).toBe("conviene");
    expect(r.sinDato).toEqual(["BRK_S"]);
    expect(r.incluyeCaucion).toBe(false);
    expect(r.contraPrincipal).toEqual({
      principal: "BRK_B",
      estado: "mas_caro",
      diferenciaArs: "1497.98",
      diferenciaPp: "0.15",
    });
  });

  it("principal elegido, principal sin dato, principal fuera de la selección y sin principal", () => {
    expect(comparar(["BRK_A", "BRK_B", "BRK_S"], "BRK_A").contraPrincipal).toMatchObject({
      estado: "es_el_elegido",
      diferenciaArs: "0.00",
    });
    expect(comparar(["BRK_A", "BRK_B", "BRK_S"], "BRK_S").contraPrincipal).toMatchObject({
      estado: "sin_dato",
      diferenciaArs: null,
    });
    expect(comparar(["BRK_A", "BRK_B"], "BRK_C").contraPrincipal.estado).toBe("no_elegido");
    expect(comparar(["BRK_A", "BRK_B"], null).contraPrincipal.estado).toBe("no_aplica");
  });

  it("un solo broker: modo `unico`, sin tabla", () => {
    const r = comparar(["BRK_A"], "BRK_B");
    expect(r.modo).toBe("unico");
    expect(r.brokerElegido).toBe("BRK_A");
  });

  it("B pierde contra A aunque su porcentaje sea menor: se comparan pesos de la misma lista", () => {
    const a = costoDeBroker(LISTA, CLASES, Dec.from(APORTE), "BRK_A", "estandar", CATALOGO);
    const b = costoDeBroker(LISTA, CLASES, Dec.from(APORTE), "BRK_B", "estandar", CATALOGO);
    expect(Number(b.totalArs)).toBeGreaterThan(Number(a.totalArs));
  });
});

describe("C-2 IVA y derechos incluidos o no, de forma pareja", () => {
  it("[A, C]: gana A y C queda incierto", () => {
    const r = comparar(["BRK_A", "BRK_C"], null);
    expect(r.brokerElegido).toBe("BRK_A");
    expect(r.costosPorBroker[1]).toMatchObject({
      broker: "BRK_C",
      totalArs: "4794.02",
      incierto: true,
    });
    expect(r.elegidoIncierto).toBe(false);
  });

  it("BRK_C′ con 0,40 / 0,15 / 0,40 y banderas sin confirmar gana con el peor supuesto: 3.584,02 incierto", () => {
    const cat = conBrokers({
      CP: planDe({ cedear: "0.40", letras: "0.15", bonos: "0.40" }, { der: null, iva: null }),
    });
    const r = compararBrokers(
      LISTA,
      CLASES,
      APORTE,
      normalizarSeleccion(["BRK_A", "CP"], Object.keys(cat.brokers ?? {})),
      {
        principal: null,
        catalogo: cat,
      },
    );
    expect(r.brokerElegido).toBe("CP");
    expect(r.costosPorBroker[0]).toMatchObject({ totalArs: "3584.02", incierto: true });
    expect(r.elegidoIncierto).toBe(true);
    expect(r.costosPorBroker[0]?.lineas.map((l) => l.total)).toEqual([
      "2178.00",
      "544.50",
      "365.42",
      "496.10",
    ]);
  });

  it("sin derechos de mercado, todo broker que no los incluye es s/d (no gana B por default en silencio)", () => {
    const sinDerechos = {
      ...CATALOGO,
      mercado: {
        ...CATALOGO.mercado,
        derechos: { cedear: { pct: null }, letras: { pct: null }, bonos: { pct: null } },
      },
    } as CatalogoCostos;
    const r = compararBrokers(
      LISTA,
      CLASES,
      APORTE,
      normalizarSeleccion(["BRK_A", "BRK_B"], ["BRK_A", "BRK_B"]),
      {
        principal: null,
        catalogo: sinDerechos,
      },
    );
    expect(r.sinDato).toEqual(["BRK_A"]);
    expect(r.modo).toBe("entre_los_que_tienen_tarifa");
    expect(r.costosPorBroker[1]?.motivoSd).toBe("Faltan derechos de mercado para cedear.");
  });
});

describe("C-3 mínimos y cantidad de líneas", () => {
  const cedears = (n: number): ItemCosto[] =>
    Array.from({ length: n }, (_, i) => ({ ticker: `C${i}`, monto: (400000 / n).toFixed(2) }));
  const claseTodas = (n: number) => Object.fromEntries(cedears(n).map((i) => [i.ticker, "cedear"]));
  const totales = (n: number) =>
    ["BRK_A", "BRK_B"].map(
      (b) =>
        costoDeBroker(cedears(n), claseTodas(n), Dec.from(APORTE), b, "estandar", CATALOGO)
          .totalArs,
    );

  it("una línea de 400.000: gana B; cuatro de 100.000: gana A", () => {
    expect(totales(1)).toEqual(["2662.00", "1936.00"]);
    expect(totales(4)).toEqual(["2662.00", "7260.00"]);
  });
});

describe("C-4 tramos por volumen: se usa el de menor volumen", () => {
  const tramos = [
    { desde: 0, comision_pct: "0.60" },
    { desde: 5000000, comision_pct: "0.40" },
    { desde: 10000000, comision_pct: "0.25" },
  ];
  const catT = (t: unknown): CatalogoCostos =>
    conBrokers({
      BRK_T: {
        nombre: "BRK_T",
        planes: {
          estandar: { cedear: { comision_tramos: t, incluye_derechos: false, incluye_iva: false } },
        },
      },
    });
  const linea: ItemCosto[] = [{ ticker: "SPY", monto: "6000000.00" }];
  const total = (cat: CatalogoCostos, tarifario: FilaTarifa[] = []) =>
    costoDeBroker(linea, CLASES, Dec.from("12000000"), "BRK_T", "estandar", cat, [], tarifario);

  it("usa 0,60 % (no 0,25 %) = 47.190,00, y pierde contra BRK_A (39.930,00)", () => {
    expect(total(catT(tramos)).totalArs).toBe("47190.00");
    const a = costoDeBroker(linea, CLASES, Dec.from("12000000"), "BRK_A", "estandar", CATALOGO);
    expect(a.totalArs).toBe("39930.00");
  });

  it("no importa el orden en que llegaron los tramos", () => {
    expect(total(catT([...tramos].reverse())).totalArs).toBe("47190.00");
    expect(tramoMenorVolumen([tramos[2], tramos[0], tramos[1]]).comisionPct?.toFixed(2)).toBe(
      "0.60",
    );
  });

  it("sin `desde` en alguno es s/d con su motivo; un solo tramo sin `desde` vale", () => {
    const sinDesde = tramos.map(({ comision_pct }) => ({ comision_pct }));
    const c = total(catT(sinDesde));
    expect(c.totalArs).toBeNull();
    expect(c.motivoSd).toBe(
      "BRK_T: los tramos de comisión de cedear no dicen desde qué volumen rige cada uno.",
    );
    expect(total(catT([{ comision_pct: "0.60" }])).totalArs).toBe("47190.00");
  });

  it("tramos crecientes se usan igual y dejan un aviso", () => {
    const crec = [
      { desde: 0, comision_pct: "0.20" },
      { desde: 5000000, comision_pct: "0.40" },
    ];
    const c = total(catT(crec));
    expect(c.totalArs).not.toBeNull();
    expect(c.avisos).toEqual(["tramos_no_decrecientes"]);
  });

  it("los tramos también llegan por el tarifario, y las propias les ganan", () => {
    const cat = conBrokers({
      BRK_T: {
        nombre: "BRK_T",
        planes: { estandar: { cedear: { incluye_derechos: false, incluye_iva: false } } },
      },
    });
    const fila: FilaTarifa = {
      broker: "BRK_T",
      plan: "estandar",
      clase: "cedear",
      campo: "comision_tramos",
      valor: tramos,
      fecha: "2026-12-19",
    };
    const c = total(cat, [fila]);
    expect(c.totalArs).toBe("47190.00");
    expect(c.procedencia).toBe("tarifario");
    expect(c.procedenciaTexto).toBe("Tarifario de BRK_T al 19/12/2026");
  });
});
