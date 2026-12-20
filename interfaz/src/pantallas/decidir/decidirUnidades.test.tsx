import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import caso1 from "../../motor/__vectores__/decision_plazo_caso1.json";
import caso from "../../motor/__vectores__/g24_caso_economista.json";
import {
  recalcular,
  type CatalogoCostos,
  type ContextoDecision,
  type HorizontePlan,
  type ResultadoDecision,
} from "../../motor";
import { AvisosResultado } from "./AvisosResultado";
import { calcularAvisos, DIAS_PAQUETE_VIEJO } from "./avisos";
import { diasEntre, hoyBuenosAires } from "./fechas";
import { resumirBrokers } from "./brokersTexto";
import { armarMetricas } from "./metricas";
import { evaluarRiesgo } from "../../motor";
import { EXPRESION_LINEA_PROCEDENCIA } from "../../formato/procedencia";
import { ControlesDecision } from "./ControlesDecision";

const CTX = {
  huella: "h",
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

function resolver(clave: HorizontePlan, brokers: string[] = []): ResultadoDecision {
  return recalcular(CTX, {
    aporteArs: caso.aporte,
    horizonte: clave,
    modo: "aislado",
    ajustes: [],
    brokers,
    planBroker: "estandar",
    tenencias: [],
  });
}

const NOMBRES = { BRK_A: "Alfa", BRK_B: "Beta", BRK_C: "Gama", BRK_S: "Sigma" };
const CLAVES: HorizontePlan[] = ["largo", "moderado_3", "moderado_6", "alto_3", "alto_6"];

afterEach(cleanup);

describe("armarMetricas (G24 §1)", () => {
  for (const clave of CLAVES) {
    it(`«${clave}»: seis tarjetas en el orden pedido, cada una con su procedencia`, () => {
      const plan = CTX.planes[clave];
      const t = armarMetricas({
        resultado: resolver(clave),
        aporte: Number(caso.aporte),
        plazoMeses: plan?.meses ?? 12,
        fechaDato: "2026-12-18",
        plan,
        nombresBrokers: NOMBRES,
      });
      expect(t.map((x) => x.id)).toEqual([
        "ganancia",
        "rendimiento",
        "chance",
        "escenarioMalo",
        "costo",
        "liquidez",
      ]);
      for (const x of t) expect(x.procedencia.length).toBeGreaterThan(0);
      expect(t[0]?.etiqueta).toBe("Ganancia esperada");
      expect(t[4]?.etiqueta.startsWith("Costo")).toBe(true);
    });
  }

  it("«Escenario muy malo» es una pérdida: el CVaR del motor es un número positivo y la cifra sale negativa", () => {
    const r = resolver("moderado_3");
    const t = armarMetricas({
      resultado: r,
      aporte: Number(caso.aporte),
      plazoMeses: 3,
      fechaDato: "2026-12-18",
      plan: CTX.planes["moderado_3"],
      nombresBrokers: NOMBRES,
    });
    const malo = t.find((x) => x.id === "escenarioMalo");
    const cvar = r.riesgo?.cvar ?? 0;
    expect(cvar).toBeGreaterThan(0);
    // B1: la cola se mide con los pesos de la compra (lo que de verdad se invierte), no con el reparto objetivo.
    const escenarios = CTX.planes["moderado_3"]?.escenarios;
    const cvarCompra =
      escenarios && r.pesosDeCompra ? evaluarRiesgo(escenarios, r.pesosDeCompra).cvar : 0;
    expect(cvarCompra).toBeGreaterThan(0);
    expect(malo?.cifra?.valor).toBe(Math.round(-cvarCompra * Number(caso.aporte)));
    expect(malo?.detalle.queEs).toMatch(/promedio de lo que pasaría en el 5%/);
    expect(malo?.detalle.queEs).toMatch(/no es el peor caso/i);
  });

  it("sin aporte todas las tarjetas son «vacío»; sin resultado, «sin dato»: nunca un cero inventado", () => {
    const vacias = armarMetricas({
      resultado: resolver("largo"),
      aporte: 0,
      plazoMeses: 12,
      fechaDato: "2026-12-18",
      plan: CTX.planes["largo"],
      nombresBrokers: NOMBRES,
    });
    expect(vacias.every((x) => x.estado === "vacio")).toBe(true);
    const sin = armarMetricas({
      resultado: null,
      aporte: 1000,
      plazoMeses: 3,
      fechaDato: "2026-12-18",
      plan: undefined,
      nombresBrokers: NOMBRES,
    });
    expect(sin.every((x) => x.estado === "sd" || x.estado === "vacio")).toBe(true);
  });

  it("la línea de procedencia de las seis tarjetas cumple la expresión en los cinco planes y en los tres estados (G27 §2.4)", () => {
    const lineas: string[] = [];
    for (const clave of CLAVES) {
      const plan = CTX.planes[clave];
      const normal = armarMetricas({
        resultado: resolver(clave),
        aporte: Number(caso.aporte),
        plazoMeses: plan?.meses ?? 12,
        fechaDato: "2026-12-18",
        plan,
        nombresBrokers: NOMBRES,
      });
      const vacias = armarMetricas({
        resultado: resolver(clave),
        aporte: 0,
        plazoMeses: plan?.meses ?? 12,
        fechaDato: "2026-12-18",
        plan,
        nombresBrokers: NOMBRES,
      });
      const sinDato = armarMetricas({
        resultado: null,
        aporte: 1000,
        plazoMeses: 3,
        fechaDato: "2026-12-18",
        plan: undefined,
        nombresBrokers: NOMBRES,
      });
      for (const t of [...normal, ...vacias, ...sinDato]) lineas.push(t.procedencia);
    }
    expect(lineas.length).toBe(CLAVES.length * 18);
    for (const linea of lineas) expect(linea, linea).toMatch(EXPRESION_LINEA_PROCEDENCIA);
    // Los cálculos propios no llevan fecha; lo que falta dice «sin dato» y nada más.
    expect(lineas).toContain("cálculo propio");
    expect(lineas).toContain("sin dato");
  });

  it("un resultado esperado negativo se titula «Resultado esperado» y no usa verde ni rojo", () => {
    const r = resolver("moderado_3");
    if (r.ganancia.estado !== "ok") throw new Error("el caso base debería ser «ok»");
    const negativa = {
      ...r,
      ganancia: {
        ...r.ganancia,
        gananciaArs: -4200,
        titulo: "resultado" as const,
        comparacion: "por_debajo" as const,
      },
    };
    const t = armarMetricas({
      resultado: negativa,
      aporte: Number(caso.aporte),
      plazoMeses: 3,
      fechaDato: "2026-12-18",
      plan: CTX.planes["moderado_3"],
      nombresBrokers: NOMBRES,
    });
    expect(t[0]?.etiqueta).toBe("Resultado esperado");
    expect(t[0]?.contexto).toContain("por debajo de la inflación");
    expect(t[0]?.lector).toContain("por debajo de la inflación");
  });
});

describe("calcularAvisos (G23 O6 a O11)", () => {
  const plan = CTX.planes["moderado_3"];

  it("O11: más de 7 días de antigüedad avisa; 7 días justos, no", () => {
    expect(DIAS_PAQUETE_VIEJO).toBe(7);
    expect(calcularAvisos(null, plan, 3, "2026-12-25").paqueteViejoDias).toBeNull();
    expect(calcularAvisos(null, plan, 3, "2026-12-26").paqueteViejoDias).toBe(8);
  });

  it("O6: lleva a pantalla los textos de las infracciones del motor", () => {
    const r = resolver("moderado_3");
    const con = {
      ...r,
      infracciones: [
        {
          clave: "piso",
          valor: 0.4,
          limite: 0.5,
          texto: "Con este reparto el piso queda en 40% (mínimo 50%).",
        },
      ],
    } as unknown as ResultadoDecision;
    const avisos = calcularAvisos(con, plan, 3, "2026-12-19");
    expect(avisos.infracciones).toEqual(["Con este reparto el piso queda en 40% (mínimo 50%)."]);
    render(<AvisosResultado avisos={avisos} />);
    const aviso = screen.getByTestId("aviso-infraccion");
    expect(aviso.textContent).toContain("Este reparto se pasa de un límite del plan");
    expect(aviso.textContent).toContain("el piso queda en 40%");
  });

  it("la frase de la liquidez a 3 meses solo sale a 3 meses", () => {
    const r = resolver("moderado_3");
    const alta = { ...r, pesosPorClase: r.pesosPorClase.map((_, i) => (i === 9 ? 45 : 0)) };
    expect(calcularAvisos(alta, plan, 3, "2026-12-19").liquidezAltaTresMeses).toBe(true);
    expect(calcularAvisos(alta, plan, 6, "2026-12-19").liquidezAltaTresMeses).toBe(false);
  });

  it("las fechas se calculan en Buenos Aires: a las 01:00 UTC todavía es el día anterior", () => {
    expect(hoyBuenosAires(new Date("2026-12-19T01:00:00Z"))).toBe("2026-12-18");
    expect(hoyBuenosAires(new Date("2026-12-19T12:00:00Z"))).toBe("2026-12-19");
    expect(diasEntre("2026-12-05", "2026-12-19")).toBe(14);
    expect(diasEntre(null, "2026-12-19")).toBeNull();
  });
});

describe("ControlesDecision: orden y confirmación del costo de vender (G23 O10, G27 §1.2)", () => {
  function montar(objetivo: "largo" | "3m" | "6m", alCambiarModo = () => undefined) {
    return render(
      <ControlesDecision
        variante="barra"
        brokers={<button type="button">Brokers: Todos los brokers</button>}
        monto={1000000}
        alCambiarMonto={() => undefined}
        tieneTenencias
        aporteInteligente
        alCambiarAporteInteligente={() => undefined}
        modoRebalanceo="solo_comprar"
        alCambiarModo={alCambiarModo}
        objetivo={objetivo}
        alCambiarObjetivo={() => undefined}
        riesgo="prudente"
        alCambiarRiesgo={() => undefined}
      />,
    );
  }

  it("el orden va de brokers a aporte, luego el objetivo y «Más opciones» (con el interruptor adentro)", async () => {
    const user = userEvent.setup();
    montar("largo");
    const masOpciones = screen.getByRole("button", { name: "Más opciones (1)" });
    const nodos = [
      screen.getByRole("button", { name: "Brokers: Todos los brokers" }),
      screen.getByRole("textbox", { name: "Aporte (ARS)" }),
      screen.getByRole("radio", { name: "Largo plazo" }),
      masOpciones,
    ];
    for (let i = 1; i < nodos.length; i++) {
      const previo = nodos[i - 1] as HTMLElement;
      const actual = nodos[i] as HTMLElement;
      expect(
        previo.compareDocumentPosition(actual) & Node.DOCUMENT_POSITION_FOLLOWING,
      ).toBeTruthy();
    }
    await user.click(masOpciones);
    expect(await screen.findByRole("switch")).toBeTruthy();
  });

  it("el riesgo solo se ofrece a 3 o 6 meses; a largo plazo el lugar queda vacío", () => {
    const { unmount } = montar("largo");
    expect(screen.queryByRole("radio", { name: "Prudente" })).toBeNull();
    unmount();
    montar("6m");
    expect(screen.getByRole("radio", { name: "Prudente" })).toBeTruthy();
  });

  it("a 3 meses, elegir «Comprar y vender» pide confirmar y dice que cuesta alrededor de 1,2%", async () => {
    const user = userEvent.setup();
    let modo = "";
    montar("3m", ((v: string) => (modo = v)) as never);
    await user.click(screen.getByRole("button", { name: "Más opciones (1)" }));
    await user.click(await screen.findByRole("radio", { name: "Comprar y vender" }));
    const dialogo = await screen.findByRole("dialog", { name: /costo|vender/i });
    expect(dialogo.textContent).toContain("1,2%");
    expect(modo).toBe("");
    await user.click(screen.getByRole("button", { name: "Sí, comprar y vender" }));
    expect(modo).toBe("comprar_vender");
  });

  it("a largo plazo elige «Comprar y vender» sin confirmar", async () => {
    const user = userEvent.setup();
    let modo = "";
    montar("largo", ((v: string) => (modo = v)) as never);
    await user.click(screen.getByRole("button", { name: "Más opciones (1)" }));
    await user.click(await screen.findByRole("radio", { name: "Comprar y vender" }));
    expect(screen.queryByRole("dialog", { name: /costo|vender/i })).toBeNull();
    expect(modo).toBe("comprar_vender");
  });

  it("un aporte en cero marca el campo con error sin sumar un renglón a la barra", () => {
    const { container } = render(
      <ControlesDecision
        variante="barra"
        brokers={<span>Brokers</span>}
        monto={0}
        alCambiarMonto={() => undefined}
        tieneTenencias={false}
        aporteInteligente={false}
        alCambiarAporteInteligente={() => undefined}
        modoRebalanceo="solo_comprar"
        alCambiarModo={() => undefined}
        objetivo="largo"
        alCambiarObjetivo={() => undefined}
        riesgo="prudente"
        alCambiarRiesgo={() => undefined}
      />,
    );
    const campo = screen.getByRole("textbox", { name: "Aporte (ARS)" });
    expect(campo.getAttribute("aria-invalid")).toBe("true");
    expect(campo.getAttribute("aria-describedby")).toBeTruthy();
    expect(container.textContent).toContain("Ingresá un aporte mayor que cero.");
    // El mensaje no es un párrafo visible debajo del campo: es texto para el lector.
    expect(container.querySelector("p[role='alert']")).toBeNull();
  });
});

describe("«Queda en liquidez» y «Escenario muy malo» miden con la compra, no con el objetivo (G24 B1)", () => {
  function tarjetasDe(r: ResultadoDecision, clave: HorizontePlan = "moderado_3") {
    return armarMetricas({
      resultado: r,
      aporte: Number(caso.aporte),
      plazoMeses: CTX.planes[clave]?.meses ?? 3,
      fechaDato: "2026-12-18",
      plan: CTX.planes[clave],
      nombresBrokers: NOMBRES,
    });
  }

  it("el porcentaje de la liquidez sale de lo que se compra y coincide con el monto de la misma tarjeta", () => {
    const r = resolver("moderado_3");
    const liquidez = tarjetasDe(r).find((x) => x.id === "liquidez");
    const monto = Math.round(Number(r.compras.liquidez));
    expect(liquidez?.cifra?.valor).toBe(monto);
    // El objetivo dice 45 %; la compra real deja 44,7 %: el texto tiene que ser el segundo.
    expect(r.pesosPorClase[9]).toBe(45);
    expect(liquidez?.contexto).toContain("44,7%");
    expect(liquidez?.contexto).not.toContain("45%");
    expect(liquidez?.contexto).not.toContain("reserva del perfil");
  });

  it("el escenario muy malo usa el CVaR de los pesos de la compra, no el del reparto objetivo", () => {
    const r = resolver("moderado_3");
    const compra = r.pesosDeCompra;
    if (!compra) throw new Error("el caso base debería tener pesos de compra");
    const escenarios = CTX.planes["moderado_3"]?.escenarios;
    if (!escenarios) throw new Error("el caso base debería tener escenarios");
    const cvarCompra = evaluarRiesgo(escenarios, compra).cvar;
    const malo = tarjetasDe(r).find((x) => x.id === "escenarioMalo");
    expect(malo?.cifra?.valor).toBe(Math.round(-cvarCompra * Number(caso.aporte)));
    expect(cvarCompra).not.toBe(r.riesgo?.cvar);
  });

  it("si no hay precios todo el aporte queda en liquidez y las seis tarjetas lo dicen coherente", () => {
    const sinPrecios = recalcular({ ...CTX, precios: {} } as ContextoDecision, {
      aporteArs: caso.aporte,
      horizonte: "moderado_3",
      modo: "aislado",
      ajustes: [],
      brokers: [],
      planBroker: "estandar",
      tenencias: [],
    });
    const t = tarjetasDe(sinPrecios);
    const liquidez = t.find((x) => x.id === "liquidez");
    expect(liquidez?.cifra?.valor).toBe(Number(caso.aporte));
    expect(liquidez?.contexto).toContain("100%");
    const malo = t.find((x) => x.id === "escenarioMalo");
    const escenarios = CTX.planes["moderado_3"]?.escenarios;
    const cvarLiquidez = escenarios
      ? evaluarRiesgo(escenarios, sinPrecios.pesosDeCompra ?? []).cvar
      : 0;
    // Todo en caución: la «pérdida» de la cola es la de la liquidez, no la de un reparto que no se compró.
    expect(malo?.cifra?.valor).toBe(Math.round(-cvarLiquidez * Number(caso.aporte)));
    expect(Math.abs(Number(malo?.cifra?.valor ?? 0))).toBeLessThan(
      Math.abs(
        Number(
          tarjetasDe(resolver("moderado_3")).find((x) => x.id === "escenarioMalo")?.cifra?.valor ??
            0,
        ),
      ),
    );
  });

  it("con ventas (o sin pesos de compra) las dos tarjetas dicen «Sin dato» con el motivo, sin cifra", () => {
    const r = resolver("moderado_3");
    const conVentas = {
      ...r,
      pesosDeCompra: null,
      motivoPesosDeCompra: "rebalanceo_con_ventas",
    } as ResultadoDecision;
    const t = tarjetasDe(conVentas);
    for (const id of ["escenarioMalo", "liquidez"] as const) {
      const tarjeta = t.find((x) => x.id === id);
      expect(tarjeta?.estado).toBe("sd");
      expect(tarjeta?.cifra).toBeUndefined();
      expect(tarjeta?.motivo).toMatch(/ventas/i);
    }
  });
});

describe("«Sin costo» por falta de derechos de mercado (G24 N2)", () => {
  function sinCosto(motivos: Array<string | null>): ResultadoDecision {
    const r = resolver("moderado_3");
    const costos = motivos.map((m, i) => ({
      ...(r.costosPorBroker[0] as ResultadoDecision["costosPorBroker"][number]),
      broker: `B${i}`,
      nombre: `B${i}`,
      totalArs: null,
      pctAporte: null,
      motivoSd: m,
    }));
    return {
      ...r,
      brokers: costos.map((c) => c.broker),
      brokersTodos: false,
      costosPorBroker: costos,
      brokerElegido: null,
      brokersEmpatados: [],
      brokersSinDato: costos.map((c) => c.broker),
      brokersModo: "ninguno",
      contraPrincipal: {
        principal: null,
        estado: "no_aplica",
        diferenciaArs: null,
        diferenciaPp: null,
      },
    } as unknown as ResultadoDecision;
  }

  it("si falta el dato de derechos de mercado lo dice y no manda a «Cargar comisiones»", () => {
    const r = sinCosto([
      "Faltan derechos de mercado para cedear.",
      "Faltan derechos de mercado para cedear.",
    ]);
    const resumen = resumirBrokers(r, {});
    expect(resumen.texto).toContain("Falta el dato de derechos de mercado");
    expect(resumen.texto).not.toContain("ningún broker");
    expect(resumen.ofrecerCargar).toBe(false);
    const costo = armarMetricas({
      resultado: r,
      aporte: 1000000,
      plazoMeses: 3,
      fechaDato: "2026-12-18",
      plan: CTX.planes["moderado_3"],
      nombresBrokers: {},
    }).find((x) => x.id === "costo");
    expect(costo?.estado).toBe("sd");
    expect(costo?.motivo).toContain("derechos de mercado");
    expect(costo?.motivo).not.toContain("Ninguno de los brokers elegidos tiene tarifa");
  });

  it("si lo que falta es la tarifa mantiene el aviso y el enlace; si hay de las dos causas no miente", () => {
    const tarifa = resumirBrokers(
      sinCosto(["Falta la comisión de cedear en el catálogo.", null]),
      {},
    );
    expect(tarifa.texto).toContain("Todavía no hay tarifas");
    expect(tarifa.ofrecerCargar).toBe(true);
    const mixta = resumirBrokers(
      sinCosto(["Faltan derechos de mercado para cedear.", "Falta la comisión de cedear."]),
      {},
    );
    expect(mixta.texto).toContain("derechos de mercado");
    expect(mixta.texto).toContain("tarifa");
    expect(mixta.ofrecerCargar).toBe(true);
  });
});
