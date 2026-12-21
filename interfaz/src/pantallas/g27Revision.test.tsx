import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { TooltipProvider } from "@radix-ui/react-tooltip";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/cliente";
import { ResumenRiesgo } from "../dominio/ResumenRiesgo";
import { TarjetaPropuesta, type PropuestaTarjeta } from "../dominio/TarjetaPropuesta";
import { textoRiesgoPlan } from "../funciones/riesgoPlan";
import { GraficoDispersion } from "../graficos";
import type { CostoPorBroker } from "../motor";
import { METRICAS_TEXTO } from "../textos/metricas";
import { MultiSelector } from "../ui";
import ArgentinaMundo from "./ArgentinaMundo";
import { CompararBrokers } from "./decidir/CompararBrokers";
import { procedenciaCorta, procedenciaTabla } from "./decidir/costosFormato";
import { Fundamentos } from "./decidir/Fundamentos";
import { LineaEstadoIA } from "./decidir/LineaEstadoIA";
import { ListaPropuestas } from "./decidir/ListaPropuestas";
import { textoPie } from "./decidir/textosDecision";
import type { EstadoLineaIA } from "./decidir/useEstadoIA";
import { EXPRESION_LINEA_PROCEDENCIA } from "../formato/procedencia";
import Planes from "./Planes";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function conProveedores(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <TooltipProvider>{ui}</TooltipProvider>
    </QueryClientProvider>,
  );
}

const PROPUESTA: PropuestaTarjeta = {
  id: 1,
  origen: "analisis",
  grupo: "",
  patas: [{ objetivo: "bonos_usd", tipo_objetivo: "clase", pedido_pp: 5, aplicable_pp: 5 }],
  motivo: "Motivo.",
  evidencia: [],
  estado: "aplicable",
  limite: null,
  aplicar_por_defecto: true,
};

function impactoDe(cvarPp: number, enPesosReales = true): string {
  const { container } = conProveedores(
    <TarjetaPropuesta
      propuesta={PROPUESTA}
      aplicada
      impacto={{ esperadoPp: 0.3, cvarPp, liquidezPp: 0, infracciones: [] }}
      enPesosReales={enPesosReales}
      alCambiar={vi.fn()}
      alAbrirEvidencia={vi.fn()}
    />,
  );
  const texto = container.textContent ?? "";
  cleanup();
  return texto;
}

describe("Impacto de una propuesta en el escenario muy malo (cvarPp positivo = más pérdida)", () => {
  it("cvarPp positivo dice que perderías más", () => {
    expect(impactoDe(1.2)).toContain("en el escenario muy malo perderías 1,2 pp más.");
  });

  it("cvarPp negativo dice que perderías menos", () => {
    expect(impactoDe(-0.8)).toContain("en el escenario muy malo perderías 0,8 pp menos.");
  });

  it("cvarPp cero (o que redondea a cero) dice «sin cambio»", () => {
    expect(impactoDe(0)).toContain("en el escenario muy malo, sin cambio.");
    expect(impactoDe(0.04)).toContain("en el escenario muy malo, sin cambio.");
    expect(impactoDe(-0.04)).toContain("en el escenario muy malo, sin cambio.");
  });

  it("con escenarios en dólares no dice «real»", () => {
    const texto = impactoDe(1.2, false);
    expect(texto).toContain("el rendimiento esperado en dólares cambia +0,3 pp");
    expect(texto).not.toMatch(/\breal\b/);
    expect(impactoDe(1.2, true)).toContain("el rendimiento real esperado cambia +0,3 pp");
  });
});

const INFORME = {
  fecha: "2026-12-21",
  series: {},
  tablero: {
    argentina: [
      fila("inflacion", "Inflación mensual", 2.1, "2026-11-30", "pct100"),
      fila("rem", "Inflación esperada 12m (REM)", 20, null, "pct100"),
      fila("ccl", "Dólar CCL", 1500, "2026-12-18", "pesos"),
      fila("riesgo", "Riesgo país", 700, "2026-12-17", "pb"),
      fila("acciones", "Acciones argentinas en US$ (ARGT)", 80, "2026-12-18", "usd2"),
      fila("desconocido", "Indicador nuevo", 1, "2026-12-18", "num"),
    ],
    mundo: [fila("t10", "Tesoro EE.UU. 10 años", 4.2, "2026-12-18", "pct100")],
  },
  ccl: {
    valor: "1500",
    procedencia: {
      fuente: "dolar:ccl",
      referencia: "Último dólar CCL guardado",
      fecha_dato: "2026-12-21",
      obtenido: null,
      metodo: "directo",
    },
  },
};

function fila(clave: string, nombre: string, valor: number, fecha: string | null, formato: string) {
  return { clave, nombre, valor, fecha, formato, tipo: "rel", mes: null };
}

function lineas(): Map<string, string> {
  const salida = new Map<string, string>();
  for (const t of Array.from(document.querySelectorAll<HTMLElement>("[data-metrica-card]"))) {
    const nombre = t.querySelector("span")?.textContent ?? "";
    const linea = t.querySelector("[data-procedencia-linea]")?.textContent ?? "";
    salida.set(nombre, linea.replace(/^Fuente:\s*/, ""));
  }
  return salida;
}

async function montarRegion(region: "argentina" | "mundo") {
  vi.spyOn(api, "GET").mockImplementation(
    async () => ({ data: INFORME, response: new Response(null, { status: 200 }) }) as never,
  );
  conProveedores(<ArgentinaMundo region={region} />);
  await screen.findAllByText(region === "argentina" ? "Riesgo país" : "Tesoro EE.UU. 10 años");
  return lineas();
}

describe("Mercados: cada indicador con la fuente de su serie y la fecha de su dato", () => {
  it("Argentina", async () => {
    const l = await montarRegion("argentina");
    expect(l.get("Inflación mensual")).toBe("BCRA · 30 nov");
    expect(l.get("Inflación esperada 12m (REM)")).toBe("BCRA");
    expect(l.get("Dólar CCL")).toBe("fuente sin dato · 18 dic");
    expect(l.get("Riesgo país")).toBe("ArgentinaDatos · 17 dic");
    expect(l.get("Acciones argentinas en US$ (ARGT)")).toBe("Yahoo Finance · 18 dic");
    expect(l.get("Indicador nuevo")).toBe("fuente sin dato · 18 dic");
    for (const linea of l.values()) expect(linea).toMatch(EXPRESION_LINEA_PROCEDENCIA);
  });

  it("Mundo: las series son de Yahoo", async () => {
    const l = await montarRegion("mundo");
    expect(l.get("Tesoro EE.UU. 10 años")).toBe("Yahoo Finance · 18 dic");
  });
});

describe("Fundamentos: sin dato, sin fecha de la corrida", () => {
  it("el CCL lleva la fecha de su dato y no el texto largo de la referencia", () => {
    conProveedores(<Fundamentos inf={INFORME as never} tesis={null} />);
    expect(lineas().get("Dólar CCL")).toBe("fuente sin dato · 18 dic");
  });

  it("un indicador faltante dice «sin dato» sin fecha; los que están, su fuente", () => {
    conProveedores(<Fundamentos inf={INFORME as never} tesis={null} />);
    const l = lineas();
    expect(l.get("S&P 500 (ETF SPY, US$)")).toBe("sin dato");
    expect(l.get("Inflación mensual")).toBe("BCRA · 30 nov");
    expect(l.get("Riesgo país")).toBe("ArgentinaDatos · 17 dic");
  });
});

function costo(broker: string, totalArs: string | null, fechaTarifa: string | null = null) {
  return {
    broker,
    nombre: broker,
    plan: "estandar",
    totalArs,
    pctAporte: totalArs ? "0.002" : null,
    incierto: false,
    motivoSd: null,
    procedencia: totalArs ? "tarifario" : null,
    fechaTarifa,
    procedenciaTexto: null,
    soloComisionesArs: null,
    lineas: [],
    avisos: [],
  } as CostoPorBroker;
}

describe("Comparar brokers y tarifarios", () => {
  it("un tarifario sin fecha dice «fecha sin dato»", () => {
    const linea = procedenciaCorta(costo("A", "1500"), "IOL");
    expect(linea).toBe("tarifario de IOL · fecha sin dato");
    expect(linea).toMatch(EXPRESION_LINEA_PROCEDENCIA);
    expect(procedenciaTabla(costo("A", "1500"), "IOL").fecha).toBe("fecha sin dato");
  });

  it("los que no tienen costo dicen «No podemos calcular el costo en …» y se marca el principal", () => {
    conProveedores(
      <CompararBrokers
        filas={[costo("A", "1500", "2026-12-19"), costo("B", null), costo("C", null)]}
        modo="entre_los_que_tienen_tarifa"
        empatados={[]}
        principal="B"
        nombres={{ A: "Alfa", B: "Beta", C: "Gama" }}
        comisiones={null as never}
        hoy="2026-12-19"
      />,
    );
    const linea = screen.getByTestId("comparar-brokers-sin-costo");
    expect(linea.textContent).toContain("No podemos calcular el costo en Beta (Principal), Gama.");
    expect(linea.textContent).not.toContain("Sin costo para comparar");
  });
});

describe("Seguimiento: la dispersión usa el margen mínimo de 0,03 para rendimientos", () => {
  it("con rendimientos en fracción el eje no se abre a ±50 %", () => {
    const { container } = conProveedores(
      <GraficoDispersion
        titulo="Recomendada contra fija"
        etiquetaX="Fija"
        etiquetaY="Recomendada"
        puntos={[{ etiqueta: "a", x: 0.041, y: 0.082, serie: "local" }]}
        formatearX={(v) => String(v)}
        formatearY={(v) => String(v)}
        diagonal
      />,
    );
    const marcas = Array.from(container.querySelectorAll("svg text"))
      .map((t) => Number(t.textContent))
      .filter((n) => Number.isFinite(n));
    expect(marcas.length).toBeGreaterThan(0);
    expect(Math.min(...marcas)).toBeGreaterThanOrEqual(0);
    expect(Math.max(...marcas)).toBeLessThanOrEqual(0.12);
  });
});

describe("Los promedios se dicen como promedios", () => {
  it("el CVaR no es «hasta»", () => {
    const texto = METRICAS_TEXTO.cvar95("$ 10", "1 %", 100, 6).principal;
    expect(texto).not.toContain("hasta");
    expect(texto).toContain("en promedio");
    const plan = textoRiesgoPlan(
      { esperado: 0, prob_perder: 0.2, inflacion: 0.1, p10: -0.1, p90: 0.1, cvar: 0.1 },
      null,
      1000,
    );
    expect(plan).not.toContain("hasta");
    expect(plan).toContain("en promedio");
    const dolares = textoRiesgoPlan(null, { esperado: 0, p10: -0.1, p90: 0.1, cvar: 0.1 }, 1000);
    expect(dolares).not.toContain("hasta");
    expect(dolares).toContain("en promedio");
  });

  it("ResumenRiesgo dice «promedio»", () => {
    const { container } = conProveedores(<ResumenRiesgo cvarArs={-10} cvarUsd={-1} />);
    expect(container.textContent).toContain("Pérdida promedio en los escenarios más malos");
    expect(container.textContent).toContain("en promedio en el 5% de los escenarios más malos");
  });
});

describe("Planes: un resultado no es un dato faltante y el VaR no se llama como el CVaR", () => {
  async function montar() {
    vi.spyOn(api, "GET").mockImplementation(
      async (url) =>
        ({
          data: String(url).includes("planes")
            ? {
                planes: [],
                acierto: { total: { cerrados: 10, dentro_del_rango: 8, supero_var: 1 } },
              }
            : null,
          response: new Response(null, { status: 200 }),
        }) as never,
    );
    vi.spyOn(api, "POST").mockImplementation(
      async () =>
        ({
          data: { estado: "sin_plan", motivo: "Hoy no hay un reparto que cumpla el riesgo" },
          response: new Response(null, { status: 200 }),
        }) as never,
    );
    conProveedores(<Planes />);
    await screen.findAllByText("Hoy no hay un reparto que cumpla el riesgo");
  }

  it("sin_plan no muestra «Sin dato»", async () => {
    await montar();
    expect(screen.queryByText("Sin dato")).toBeNull();
    expect(screen.getAllByText("Sin plan para este plazo")).toHaveLength(4);
  });

  it("el acierto no habla de «escenario muy malo»", async () => {
    await montar();
    const texto = document.body.textContent ?? "";
    expect(texto).not.toMatch(/escenario muy malo/i);
    expect(texto).toContain(
      "1 pasaron el límite de pérdida previsto (esperábamos que lo pasara 1 de cada 20)",
    );
  });
});

function lista(estado: EstadoLineaIA) {
  return conProveedores(
    <ListaPropuestas
      estado={estado}
      aplicables={[]}
      contradicen={[]}
      noAplicables={[]}
      seleccion={{}}
      impactos={new Map()}
      enPesosReales
      alCambiarSeleccion={vi.fn()}
      alAbrirEvidencia={vi.fn()}
      alPedirAnalisis={vi.fn()}
      alReintentar={vi.fn()}
    />,
  );
}

describe("Panel de IA sin propuestas", () => {
  it("con el análisis hecho dice que la IA no propuso cambios", () => {
    lista({ tipo: "listo", propuestas: 0, aplicadas: 0 });
    expect(screen.getByText("La IA no propuso cambios")).toBeTruthy();
    expect(screen.queryByText("Todavía no hay análisis de IA")).toBeNull();
  });

  it("sin análisis sigue diciendo que todavía no hay", () => {
    lista({ tipo: "sin_analisis" });
    expect(screen.getByText("Todavía no hay análisis de IA")).toBeTruthy();
  });
});

describe("Línea de estado de la IA (UX 3 y 12)", () => {
  function linea(estado: EstadoLineaIA) {
    return conProveedores(
      <LineaEstadoIA
        estado={estado}
        variante="linea"
        alVer={vi.fn()}
        alPedir={vi.fn()}
        alReintentar={vi.fn()}
      />,
    );
  }

  it("no corta el texto con puntos suspensivos y las acciones pueden bajar de renglón", () => {
    const { container } = linea({ tipo: "sin_analisis" });
    expect(container.querySelectorAll(".truncate, .line-clamp-2")).toHaveLength(0);
    expect(container.textContent).toContain("Las compras salen solo de las reglas.");
    expect(container.querySelector(".flex-wrap")).toBeTruthy();
  });

  it("mientras carga no ofrece «Ver»", () => {
    linea({ tipo: "cargando" });
    expect(screen.queryByRole("button", { name: "Ver el análisis de IA" })).toBeNull();
  });
});

describe("Selector de brokers en la barra (UX 4)", () => {
  const opciones = [
    { id: "a", etiqueta: "Invertir Online", etiquetaCorta: "Invertir Online" },
    { id: "b", etiqueta: "Portfolio Personal", etiquetaCorta: "Portfolio Personal" },
    { id: "c", etiqueta: "Bull Market", etiquetaCorta: "Bull Market" },
    { id: "d", etiqueta: "Balanz", etiquetaCorta: "Balanz" },
  ];

  it("compacto: con 3 elegidos muestra a lo sumo uno y «+N», y la lista completa se sigue leyendo", () => {
    conProveedores(
      <MultiSelector
        etiqueta="Brokers"
        opciones={opciones}
        valor={["a", "b", "c"]}
        alCambiar={vi.fn()}
        compacto
      />,
    );
    const boton = screen.getByRole("button");
    expect(within(boton).getByText("Invertir Online")).toBeTruthy();
    expect(within(boton).getByText("+2")).toBeTruthy();
    expect(within(boton).queryByText("Bull Market")).toBeNull();
    expect(document.body.textContent).toContain(
      "Invertir Online, Portfolio Personal y Bull Market",
    );
  });
});

describe("Pie de aprobación (UX 9)", () => {
  it("sin propuestas muestra solo el objetivo", () => {
    expect(textoPie({ aplicadas: 0, elegibles: 0, objetivo: "largo", riesgo: "prudente" })).toBe(
      "Largo plazo",
    );
  });
});
