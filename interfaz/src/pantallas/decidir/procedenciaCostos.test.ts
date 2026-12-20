import { describe, expect, it } from "vitest";
import type { CostoPorBroker, ContextoDecision, ResumenTarifarioBroker } from "../../motor";
import {
  inciertosQuePodrianGanar,
  procedenciaDelCosto,
  textoCostosAl,
  type Comisiones,
} from "./procedenciaCostos";

const HOY = "2026-12-19";

function costo(parcial: Partial<CostoPorBroker> = {}): CostoPorBroker {
  return {
    broker: "iol",
    nombre: "InvertirOnline",
    plan: "estandar",
    totalArs: "665.50",
    pctAporte: "0.67",
    incierto: false,
    motivoSd: null,
    procedencia: "tarifario",
    fechaTarifa: "2026-12-19",
    procedenciaTexto: "Tarifario de InvertirOnline al 19/12/2026",
    soloComisionesArs: "500.00",
    lineas: [
      {
        ticker: "SPY",
        lado: "compra",
        clase: "cedear",
        monto: "100000.00",
        comision: "500.00",
        derechos: "50.00",
        iva: "115.50",
        total: "665.50",
        minimoActuo: false,
        incierto: false,
      },
    ],
    avisos: [],
    ...parcial,
  };
}

function estado(parcial: Partial<ResumenTarifarioBroker> = {}): ResumenTarifarioBroker {
  return {
    estado: "usada",
    fecha_lectura: "2026-12-19",
    antiguedad_dias: 0,
    vigente_desde: null,
    orientativo: false,
    procedencia: "tarifario de IOL, hoy",
    retenida: false,
    avisos: [],
    ...parcial,
  };
}

function comisiones(parcial: Partial<Comisiones> = {}): NonNullable<Comisiones> {
  return {
    catalogo: { mercado: { derechos: { cedear: { pct: "0.05" } } } },
    propias: [],
    ...parcial,
  } as NonNullable<Comisiones>;
}

describe("procedenciaDelCosto: de dónde sale el costo de un broker", () => {
  it("tarifario de hoy: «Tarifario de IOL al 19/12/2026», sin avisos ni marca de estimado", () => {
    const p = procedenciaDelCosto(
      costo(),
      "IOL",
      comisiones({ tarifario_estado: { iol: estado() } }),
      HOY,
    );
    expect(p.fuente).toBe("Tarifario de IOL al 19/12/2026");
    expect(p.notas).toEqual([]);
    expect(p.estimado).toBe(false);
    expect(p.vieja).toBe(false);
    expect(p.lineaCorta).toBe("tarifario de IOL · 19 dic");
  });

  it("de hace más de 30 días: «hace N días: puede haber cambiado»", () => {
    const fila = costo({ fechaTarifa: "2026-11-09" });
    const p = procedenciaDelCosto(fila, "IOL", comisiones(), HOY);
    expect(p.vieja).toBe(true);
    expect(p.notas).toContain("Hace 40 días: puede haber cambiado.");
    // La línea corta lleva un solo calificativo (G27 §2.1): la edad. La frase entera va en las notas.
    expect(p.lineaCorta).toBe("tarifario de IOL · 9 nov · hace 40 días");
  });

  it("justo 30 días todavía no es vieja", () => {
    const p = procedenciaDelCosto(costo({ fechaTarifa: "2026-11-19" }), "IOL", comisiones(), HOY);
    expect(p.vieja).toBe(false);
  });

  it("sin fecha del tarifario usa la antigüedad que informa el servidor", () => {
    const fila = costo({ fechaTarifa: null });
    const p = procedenciaDelCosto(
      fila,
      "IOL",
      comisiones({
        tarifario_estado: { iol: estado({ fecha_lectura: null, antiguedad_dias: 45 }) },
      }),
      HOY,
    );
    expect(p.vieja).toBe(true);
    expect(p.fuente).toBe("Tarifario de IOL (fecha sin dato)");
    expect(p.lineaCorta).not.toMatch(/s\/d/);
  });

  it("cargado por vos: no es vieja aunque la fecha sea antigua", () => {
    const fila = costo({ procedencia: "propia", fechaTarifa: "2026-01-02" });
    const p = procedenciaDelCosto(fila, "IOL", comisiones(), HOY);
    expect(p.fuente).toBe("Cargado por vos el 02/01/2026");
    expect(p.vieja).toBe(false);
    expect(p.lineaCorta).toBe("cargado por vos");
  });

  it("Bull: orientativo se ve en la línea corta y en las notas", () => {
    const fila = costo({ broker: "bull", incierto: true });
    const p = procedenciaDelCosto(
      fila,
      "Bull",
      comisiones({ tarifario_estado: { bull: estado({ orientativo: true }) } }),
      HOY,
    );
    expect(p.orientativo).toBe(true);
    expect(p.estimado).toBe(true);
    expect(p.lineaCorta).toContain("orientativo");
    expect(p.notas.join(" ")).toContain("orientativos");
  });

  it("derechos supuestos de IOL: lo dice en las notas y en el motivo de «Estimado»", () => {
    const fila = costo({ incierto: true, broker: "ppi" });
    const cat = { mercado: { derechos: { cedear: { pct: "0.05", supuesto: true } } } };
    const p = procedenciaDelCosto(fila, "PPI", comisiones({ catalogo: cat as never }), HOY);
    expect(p.derechosSupuestos).toBe(true);
    expect(p.notas.join(" ")).toContain("Derechos de IOL: supuesto declarado");
    expect(p.motivoEstimado).toBe("Estimado: derechos de IOL supuestos");
  });

  it("si el broker incluye los derechos (derechos en 0) no depende del supuesto", () => {
    const fila = costo({ lineas: costo().lineas.map((l) => ({ ...l, derechos: "0.00" })) });
    const cat = { mercado: { derechos: { cedear: { pct: "0.05", supuesto: true } } } };
    const p = procedenciaDelCosto(fila, "IOL", comisiones({ catalogo: cat as never }), HOY);
    expect(p.derechosSupuestos).toBe(false);
  });

  it("el IVA sobre derechos supuesto también cuenta", () => {
    const cat = {
      mercado: {
        derechos: { cedear: { pct: "0.05" } },
        iva_sobre_derechos: { valor: true, supuesto: true },
      },
    };
    const p = procedenciaDelCosto(costo(), "IOL", comisiones({ catalogo: cat as never }), HOY);
    expect(p.derechosSupuestos).toBe(true);
  });

  it("tarifa con tramos por volumen: «tarifa del primer tramo; con más volumen podría ser menor»", () => {
    const tarifario = [
      {
        broker: "iol",
        plan: "estandar",
        clase: "cedear",
        campo: "comision_tramos",
        valor: [
          { desde: "0", comision_pct: "0.6" },
          { desde: "1000000", comision_pct: "0.4" },
        ],
        fecha: "2026-12-19",
      },
    ];
    const p = procedenciaDelCosto(costo(), "IOL", comisiones({ tarifario }), HOY);
    expect(p.primerTramo).toBe(true);
    expect(p.notas).toContain("Tarifa del primer tramo; con más volumen podría ser menor.");
  });

  it("si cargaste vos la comisión no se avisa de tramos", () => {
    const tarifario = [
      {
        broker: "iol",
        plan: "estandar",
        clase: "cedear",
        campo: "comision_tramos",
        valor: [
          { desde: "0", comision_pct: "0.6" },
          { desde: "1000000", comision_pct: "0.4" },
        ],
      },
    ];
    const propias = [
      { broker: "iol", plan: "estandar", clase: "cedear", campo: "comision_pct", valor: "0.3" },
    ];
    const p = procedenciaDelCosto(
      costo({ procedencia: "propia" }),
      "IOL",
      comisiones({ tarifario, propias } as never),
      HOY,
    );
    expect(p.primerTramo).toBe(false);
  });

  it("una lectura retenida avisa que por ahora se usa la anterior", () => {
    const p = procedenciaDelCosto(
      costo(),
      "IOL",
      comisiones({ tarifario_estado: { iol: estado({ retenida: true }) } }),
      HOY,
    );
    expect(p.notas.join(" ")).toContain("tarifa nueva de IOL sin confirmar");
  });

  it("sin tarifa dice «Sin dato», nunca «s/d»", () => {
    const p = procedenciaDelCosto(
      costo({ procedencia: null, fechaTarifa: null }),
      "IOL",
      undefined,
      HOY,
    );
    expect(p.fuente).toBe("Sin dato");
    expect(JSON.stringify(p)).not.toMatch(/s\/d/);
  });
});

describe("inciertosQuePodrianGanar (N1)", () => {
  const elegido = costo({ broker: "a", totalArs: "700.00" });
  it("un incierto cuyo costo solo de comisiones es menor que el total del elegido, aunque su total sea mayor", () => {
    const b = costo({
      broker: "b",
      incierto: true,
      totalArs: "800.00",
      soloComisionesArs: "600.00",
    });
    const c = costo({
      broker: "c",
      incierto: true,
      totalArs: "900.00",
      soloComisionesArs: "750.00",
    });
    const d = costo({
      broker: "d",
      incierto: false,
      totalArs: "900.00",
      soloComisionesArs: "100.00",
    });
    expect(inciertosQuePodrianGanar([elegido, b, c, d], "a").map((f) => f.broker)).toEqual(["b"]);
  });
  it("sin elegido, sin dato o empatado exacto no hay aviso", () => {
    const b = costo({
      broker: "b",
      incierto: true,
      totalArs: "800.00",
      soloComisionesArs: "700.00",
    });
    const sd = costo({ broker: "s", incierto: true, totalArs: null, soloComisionesArs: null });
    expect(inciertosQuePodrianGanar([elegido, b, sd], "a")).toEqual([]);
    expect(inciertosQuePodrianGanar([elegido, b], null)).toEqual([]);
  });
});

describe("textoCostosAl", () => {
  it("«Costos al 19 dic.» con la fecha de la tarifa y vacío si no hay fecha", () => {
    expect(textoCostosAl(costo({ fechaTarifa: "2026-12-19" }), HOY)).toBe("Costos al 19 dic.");
    expect(textoCostosAl(costo({ fechaTarifa: null }), HOY)).toBeNull();
  });
});

describe("tipos", () => {
  it("Comisiones es la parte de comisiones del contexto", () => {
    const c: Comisiones = undefined;
    const d: ContextoDecision["comisiones"] | undefined = c;
    expect(d).toBeUndefined();
  });
});
