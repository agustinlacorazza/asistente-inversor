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
import { armarMetricas } from "./metricas";
import { PasoUno } from "./PasoUno";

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
    expect(malo?.cifra?.valor).toBeCloseTo(-cvar * Number(caso.aporte), 6);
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

describe("PasoUno: orden y confirmación del costo de vender (G23 O10)", () => {
  function montar(objetivo: "largo" | "3m" | "6m", alCambiarModo = () => undefined) {
    return render(
      <PasoUno
        brokers={<button type="button">Brokers: Todos los brokers</button>}
        aviso={null}
        montoEfectivo={1000000}
        alCambiarMonto={() => undefined}
        tieneTenencias
        aporteInteligente
        alCambiarAporteInteligente={() => undefined}
        modoRebalanceo="solo_comprar"
        alCambiarModo={alCambiarModo}
        objetivoPlazo={objetivo}
        alCambiarObjetivo={() => undefined}
        nivelRiesgo="prudente"
        alCambiarRiesgo={() => undefined}
      />,
    );
  }

  it("el orden de la pantalla va de brokers a aporte, luego el interruptor y el objetivo", () => {
    montar("largo");
    const nodos = [
      screen.getByRole("button", { name: "Brokers: Todos los brokers" }),
      screen.getByRole("textbox", { name: "Aporte a invertir (ARS)" }),
      screen.getByRole("switch"),
      screen.getByRole("radio", { name: "Crecer a largo plazo" }),
    ];
    for (let i = 1; i < nodos.length; i++) {
      const previo = nodos[i - 1] as HTMLElement;
      const actual = nodos[i] as HTMLElement;
      expect(
        previo.compareDocumentPosition(actual) & Node.DOCUMENT_POSITION_FOLLOWING,
      ).toBeTruthy();
    }
  });

  it("a 3 meses, elegir «Comprar y vender» pide confirmar y dice que cuesta alrededor de 1,2%", async () => {
    const user = userEvent.setup();
    let modo = "";
    montar("3m", ((v: string) => (modo = v)) as never);
    await user.click(screen.getByRole("radio", { name: "Comprar y vender" }));
    const dialogo = await screen.findByRole("dialog");
    expect(dialogo.textContent).toContain("1,2%");
    expect(modo).toBe("");
    await user.click(screen.getByRole("button", { name: "Sí, comprar y vender" }));
    expect(modo).toBe("comprar_vender");
  });

  it("a largo plazo elige «Comprar y vender» sin confirmar", async () => {
    const user = userEvent.setup();
    let modo = "";
    montar("largo", ((v: string) => (modo = v)) as never);
    await user.click(screen.getByRole("radio", { name: "Comprar y vender" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(modo).toBe("comprar_vender");
  });
});
