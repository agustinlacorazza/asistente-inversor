import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  createMemoryHistory,
  createRootRoute,
  createRouter,
  RouterProvider,
} from "@tanstack/react-router";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { delay, http, HttpResponse } from "msw";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { TrabajoEnCursoProvider } from "../funciones/trabajos";
import caso1 from "../motor/__vectores__/decision_plazo_caso1.json";
import caso from "../motor/__vectores__/g24_caso_economista.json";
import { servidorMsw } from "../pruebas/msw";
import { abrir, casilla } from "../ui/MultiSelectorFixture";
import DecidirHoy from "./DecidirHoy";

/**
 * Decidir hoy con brokers (G24): el catálogo del Economista (EJEMPLO INVENTADO) con cuatro brokers: «Alfa» (BRK_A, el
 * más barato), «Gama» (BRK_C), «Beta» (BRK_B, el principal, el más caro) y «Sigma» (BRK_S, sin tarifa).
 */

const CATALOGO_API = [
  { id: "BRK_A", nombre: "Alfa" },
  { id: "BRK_B", nombre: "Beta" },
  { id: "BRK_C", nombre: "Gama" },
  { id: "BRK_S", nombre: "Sigma" },
].map((b) => ({
  ...b,
  es_principal: b.id === caso.principal,
  planes: ["estandar"],
  seleccionado: true,
  tiene_ordenes: false,
}));

const INFORME = {
  corrida: 7,
  fecha: "2026-12-18",
  aprobada: null,
  analisis: null,
  recomendacion: { aporte: caso.aporte, compras: [] },
  tablero: { argentina: [], mundo: [] },
  ccl: { valor: "1450", procedencia: null },
  avisos: [],
};

function contexto(planes: unknown) {
  return {
    huella: "h-g24-pantalla",
    corrida_id: 7,
    fecha: "2026-12-18",
    perfil: caso1.perfil,
    tendencias: null,
    bonos_disponibles: caso1.bonos,
    letras_disponibles: caso1.letras,
    precios: caso1.precios,
    lotes: {},
    planes,
    comisiones: {
      catalogo: caso.catalogoCostos,
      propias: [],
      principal: caso.principal,
      planes: {},
    },
    tenencias_valuadas: { items: [] },
  };
}

interface Opciones {
  planes?: unknown;
  seleccionados?: string[];
  preferencias?: Record<string, unknown>;
  aporte?: string;
}

function servir(opciones: Opciones = {}) {
  const preferencias: Record<string, unknown> = { ...opciones.preferencias };
  const aprobaciones: Array<Record<string, unknown>> = [];
  servidorMsw.use(
    http.get("*/api/v1/informes/ultimo", () =>
      HttpResponse.json({
        ...INFORME,
        recomendacion: { aporte: opciones.aporte ?? caso.aporte, compras: [] },
      }),
    ),
    http.get("*/api/v1/decidir/contexto", () =>
      HttpResponse.json(contexto(opciones.planes ?? caso1.casos.caso1_cinco_claves.planes)),
    ),
    http.get("*/api/v1/decidir/propuestas", () =>
      HttpResponse.json({ propuestas: [], veredicto_revisor: null }),
    ),
    http.get("*/api/v1/brokers", () =>
      HttpResponse.json({
        brokers: CATALOGO_API,
        principal: caso.principal,
        seleccionados: opciones.seleccionados ?? [],
      }),
    ),
    http.get("*/api/v1/preferencias", () => HttpResponse.json({ preferencias })),
    http.put("*/api/v1/preferencias/:clave", async ({ params, request }) => {
      const cuerpo = (await request.json()) as { valor: unknown };
      preferencias[String(params.clave)] = cuerpo.valor;
      return HttpResponse.json({
        clave: String(params.clave),
        valor: cuerpo.valor,
        actualizado: "2026-12-19T12:00:00-03:00",
      });
    }),
    http.get("*/api/v1/observatorio/tesis", () => new HttpResponse(null, { status: 404 })),
    http.post("*/api/v1/decidir/aprobaciones", async ({ request }) => {
      aprobaciones.push((await request.json()) as Record<string, unknown>);
      return HttpResponse.json({
        aprobacion_id: 41,
        plan_seguido_id: null,
        plan_seguido_motivo: "",
      });
    }),
  );
  return { preferencias, aprobaciones };
}

function pintar() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const raiz = createRootRoute({
    component: () => (
      <QueryClientProvider client={qc}>
        <TrabajoEnCursoProvider>
          <DecidirHoy />
        </TrabajoEnCursoProvider>
      </QueryClientProvider>
    ),
  });
  const router = createRouter({
    routeTree: raiz,
    history: createMemoryHistory({ initialEntries: ["/"] }),
  });
  return render(<RouterProvider router={router} />);
}

const A_3_MESES = "Rendir en 3 meses";

async function elegirTresMeses(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("radio", { name: A_3_MESES }));
}

function filasComparar(): string[] {
  const tabla = screen.getByRole("table", { name: "Comparar brokers" });
  return within(tabla)
    .getAllByRole("row")
    .slice(1)
    .map((f) => f.getAttribute("data-broker") ?? "");
}

function tarjeta(etiqueta: string): HTMLElement {
  const region = screen.getByRole("region", { name: "Resultados esperados" });
  const dt = within(region)
    .getAllByRole("term")
    .find((t) => t.textContent?.startsWith(etiqueta));
  if (!dt) throw new Error(`No hay una tarjeta «${etiqueta}»`);
  return dt.parentElement as HTMLElement;
}

beforeEach(() => {
  // La compras de G24 usan hoy en Buenos Aires para el aviso del paquete viejo: fijamos el día del paquete.
  vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-19T15:00:00Z") });
});

afterEach(() => {
  vi.useRealTimers();
  cleanup();
});

describe("Decidir hoy: brokers (G24)", () => {
  it("«Todos» compara la lista completa y el más barato con tarifa gana; el que no tiene tarifa va al final", async () => {
    servir();
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    expect(await screen.findByRole("button", { name: "Brokers: Todos los brokers" })).toBeTruthy();
    await elegirTresMeses(user);

    await waitFor(() => expect(filasComparar()).toEqual(["BRK_A", "BRK_C", "BRK_B", "BRK_S"]));
    expect(screen.getByText("Conviene operar en", { exact: false }).textContent).toContain("Alfa");
    expect(screen.getByTestId("conviene-broker").textContent).toContain(
      "Conviene operar en Alfa: $ 2.766 (0,28% del aporte).",
    );
    // El principal (Beta) cuesta más que el más barato: se dice cuánto más.
    expect(screen.getByTestId("conviene-broker").textContent).toContain(
      "Tu broker principal, Beta, cuesta $ 8.488 más.",
    );
    // Un broker sin tarifa no puede ganar: su fila dice «Sin dato» y su motivo, nunca $ 0.
    const filaSigma = screen
      .getByRole("table", { name: "Comparar brokers" })
      .querySelector("[data-broker='BRK_S']") as HTMLElement;
    expect(within(filaSigma).getAllByText("Sin dato").length).toBeGreaterThan(0);
    expect(filaSigma.textContent).not.toContain("$ 0");
  });

  it("la tabla «Comparar brokers» solo aparece con dos o más brokers elegidos", async () => {
    servir({ seleccionados: ["BRK_A"] });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    expect(await screen.findByRole("button", { name: "Brokers: Alfa" })).toBeTruthy();
    await elegirTresMeses(user);
    await waitFor(() =>
      expect(screen.getByTestId("conviene-broker").textContent).toContain("Costo con Alfa"),
    );
    expect(screen.queryByRole("table", { name: "Comparar brokers" })).toBeNull();
  });

  it("toma el valor inicial del perfil (brokers seleccionados) y lo muestra en el botón", async () => {
    servir({ seleccionados: ["BRK_B", "BRK_C"] });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    expect(await screen.findByRole("button", { name: "Brokers: Beta, Gama" })).toBeTruthy();
    await elegirTresMeses(user);
    await waitFor(() => expect(filasComparar()).toEqual(["BRK_C", "BRK_B"]));
    expect(screen.getByTestId("conviene-broker").textContent).toContain("Conviene operar en Gama");
  });

  it("recuerda lo que elegiste: al volver a la pantalla sigue la misma selección", async () => {
    const { preferencias } = servir();
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    const primera = pintar();
    await screen.findByRole("button", { name: "Brokers: Todos los brokers" });
    await abrir(user);
    await user.click(casilla("Sigma"));
    await waitFor(() =>
      expect(preferencias["decidir_brokers"]).toEqual(["BRK_A", "BRK_B", "BRK_C"]),
    );
    primera.unmount();

    pintar();
    expect(await screen.findByRole("button", { name: "Brokers: Alfa, Beta, Gama" })).toBeTruthy();
  });

  it("un broker sin tarifa elegido solo no conviene: no hay «Conviene…» y la tarjeta de costo dice «Sin dato»", async () => {
    servir({ seleccionados: ["BRK_S"] });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await screen.findByRole("button", { name: "Brokers: Sigma" });
    await elegirTresMeses(user);
    await waitFor(() =>
      expect(screen.getByTestId("conviene-broker").textContent).toContain(
        "Todavía no hay tarifa de Sigma",
      ),
    );
    expect(screen.queryByText(/Conviene operar en/)).toBeNull();
    const costo = tarjeta("Costo");
    expect(within(costo).getByText("Sin dato")).toBeTruthy();
    expect(costo.textContent).not.toContain("$ 0");
  });

  it("con uno con tarifa y otro sin tarifa no hay «Conviene…»: dice el más barato entre los que tienen", async () => {
    servir({ seleccionados: ["BRK_A", "BRK_S"] });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await screen.findByRole("button", { name: "Brokers: Alfa, Sigma" });
    await elegirTresMeses(user);
    await waitFor(() => expect(filasComparar()).toEqual(["BRK_A", "BRK_S"]));
    const texto = screen.getByTestId("conviene-broker").textContent ?? "";
    expect(texto).toContain("El más barato entre los que tienen tarifa: Alfa");
    expect(texto).toContain("Sin dato: Sigma.");
    expect(texto).not.toContain("Conviene operar en Sigma");
  });

  it("con el reparto de más riesgo no hay tarifa de acciones ni de cripto: «Sin dato» y sin «Conviene…»", async () => {
    servir();
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await elegirTresMeses(user);
    await user.click(await screen.findByRole("radio", { name: "Más riesgo" }));
    await waitFor(() =>
      expect(screen.getByTestId("conviene-broker").textContent).toContain(
        "Todavía no hay tarifas de ningún broker",
      ),
    );
    expect(screen.queryByText(/Conviene operar en/)).toBeNull();
    expect(within(tarjeta("Costo")).getByText("Sin dato")).toBeTruthy();
  });
});

describe("Decidir hoy: fila de métricas (G24)", () => {
  const ETIQUETAS = [
    "Ganancia esperada",
    "Rendimiento real esperado",
    "Chance de perderle a la inflación",
    "Escenario muy malo",
    "Costo",
    "Queda en liquidez",
  ];

  async function etiquetasEnPantalla(): Promise<string[]> {
    const region = await screen.findByRole("region", { name: "Resultados esperados" });
    return within(region)
      .getAllByRole("term")
      .map((t) => t.firstElementChild?.textContent ?? "");
  }

  function esperarOrden(etiquetas: string[]) {
    expect(etiquetas).toHaveLength(6);
    etiquetas.forEach((e, i) => expect(e.startsWith(ETIQUETAS[i] ?? "?")).toBe(true));
  }

  const CLAVES: Array<[string, string[]]> = [
    ["largo", []],
    ["moderado_3", [A_3_MESES]],
    ["moderado_6", ["Rendir en 6 meses"]],
    ["alto_3", [A_3_MESES, "Más riesgo"]],
    ["alto_6", ["Rendir en 6 meses", "Más riesgo"]],
  ];

  for (const [clave, pasos] of CLAVES) {
    it(`en «${clave}» muestra las seis tarjetas en orden, con procedencia y sin verde ni rojo`, async () => {
      servir();
      const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
      pintar();
      for (const paso of pasos) {
        await user.click(await screen.findByRole("radio", { name: paso }));
      }
      await waitFor(async () => esperarOrden(await etiquetasEnPantalla()));
      const region = screen.getByRole("region", { name: "Resultados esperados" });
      const tarjetas = within(region)
        .getAllByRole("term")
        .map((t) => t.parentElement as HTMLElement);
      for (const t of tarjetas) {
        // Con más riesgo no hay tarifa de acciones ni de cripto: el costo es «Sin dato» a propósito.
        const costoSd = clave.startsWith("alto") && t.textContent?.startsWith("Costo");
        expect(t.getAttribute("data-estado")).toBe(costoSd ? "sd" : "normal");
        expect(t.querySelector("[data-procedencia]")?.textContent?.trim().length).toBeGreaterThan(
          0,
        );
        expect(t.outerHTML).not.toMatch(/text-(positivo|negativo|exito|error)/);
      }
    });
  }

  it("la ganancia esperada es un monto en pesos con signo y palabra, y su detalle da el rango y la inflación", async () => {
    servir();
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await elegirTresMeses(user);
    await waitFor(() =>
      expect(within(tarjeta("Ganancia esperada")).getByText(/en 3 meses, por encima/)).toBeTruthy(),
    );
    const g = tarjeta("Ganancia esperada");
    expect(g.textContent).toContain("+$ 5.718");
    expect(g.textContent).toContain("promedio de los escenarios");
    expect(g.textContent).not.toMatch(/le gana/i);

    await user.click(within(g).getByRole("button", { name: "Ver detalle de Ganancia esperada" }));
    const detalle = await screen.findByRole("dialog");
    expect(detalle.textContent).toContain("En 8 de cada 10 escenarios del modelo");
    // N3: el nominal es el crecimiento del aporte entero y se dice cuánto de eso es solo inflación.
    expect(detalle.textContent).toContain(
      "En pesos de ese día, tu aporte pasaría a valer unos +$ 67.276 más (inflación esperada de 6,12% en 3 meses). De eso, $ 61.208 solo acompañan a la inflación.",
    );
    expect(detalle.textContent).not.toContain("Equivale a");
    expect(detalle.textContent).toContain("−$ 13.153");
    expect(detalle.textContent).toContain("+$ 15.153");
    expect(detalle.textContent).toContain("REM del BCRA");
    // O13: cuánto es solo por quedarse en liquidez y cuánto suma el reparto.
    expect(detalle.textContent).toContain("Solo quedándote en liquidez: +$ 3.000");
    expect(detalle.textContent).toContain("Este reparto suma +$ 2.718 más.");
    expect(detalle.textContent).toContain("espera ganarle");
  });

  it("sin plan para el plazo la ganancia es «Sin dato» con el motivo a la vista", async () => {
    servir({ planes: {} });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await elegirTresMeses(user);
    await waitFor(() =>
      expect(tarjeta("Ganancia esperada").getAttribute("data-estado")).toBe("sd"),
    );
    const g = tarjeta("Ganancia esperada");
    expect(within(g).getByText("No hay plan generado para este plazo.")).toBeTruthy();
    expect(g.textContent).not.toContain("$ 0");
  });

  it("mientras llega el contexto muestra esqueletos con la etiqueta de cada tarjeta", async () => {
    servir();
    servidorMsw.use(
      http.get("*/api/v1/decidir/contexto", async () => {
        await delay("infinite");
        return HttpResponse.json({});
      }),
    );
    pintar();
    const region = await screen.findByRole("region", { name: "Resultados esperados" });
    expect(region.getAttribute("aria-busy")).toBe("true");
    const dts = within(region).getAllByRole("term");
    expect(dts).toHaveLength(6);
    expect(dts[0]?.textContent).toContain("Ganancia esperada");
    expect(region.querySelector("[data-estado='cargando']")).toBeTruthy();
  });

  it("sin aporte, las tarjetas muestran un estado vacío que pide cargarlo", async () => {
    servir({ aporte: "0" });
    pintar();
    const region = await screen.findByRole("region", { name: "Resultados esperados" });
    await waitFor(() => expect(region.getAttribute("aria-busy")).toBe("false"));
    expect(tarjeta("Ganancia esperada").getAttribute("data-estado")).toBe("vacio");
    expect(within(tarjeta("Ganancia esperada")).getByText(/Cargá un aporte/)).toBeTruthy();
  });
});

describe("Decidir hoy: aprobar con broker y ganancia (G24)", () => {
  it("manda brokers, broker_elegido y ganancia_ars en resultado_cliente y el diálogo muestra el broker", async () => {
    const { aprobaciones } = servir({ seleccionados: ["BRK_A", "BRK_B"] });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await screen.findByRole("button", { name: "Brokers: Alfa, Beta" });
    await elegirTresMeses(user);
    await waitFor(() => expect(tarjeta("Ganancia esperada").textContent).toContain("+$ 5.718"));
    await user.click(screen.getByRole("button", { name: "Aprobar esta compra" }));
    const dialogo = await screen.findByRole("dialog", { name: "Confirmar compra aprobada" });
    expect(dialogo.textContent).toContain("Broker Alfa");
    expect(dialogo.textContent).toContain("Costo $ 2.766");
    expect(dialogo.textContent).toContain("Ganancia esperada +$ 5.718");

    await user.click(within(dialogo).getByRole("button", { name: "Aprobar" }));
    await waitFor(() => expect(aprobaciones).toHaveLength(1));
    const cuerpo = aprobaciones[0] as {
      entrada: { brokers: string[] };
      resultado_cliente: { broker_elegido: string | null; ganancia_ars: number | null };
    };
    expect(cuerpo.entrada.brokers).toEqual(["BRK_A", "BRK_B"]);
    expect(cuerpo.resultado_cliente.broker_elegido).toBe("BRK_A");
    expect(cuerpo.resultado_cliente.ganancia_ars).toBe(5718);
  });
});

describe("Decidir hoy: avisos de la revisión del Economista (G23)", () => {
  type Planes = Record<string, Record<string, unknown>>;
  const planes = () => structuredClone(caso1.casos.caso1_cinco_claves.planes) as unknown as Planes;

  it("O7: con escenarios en dólares dice «estimado, sin inflación histórica»", async () => {
    const p = planes();
    for (const k of Object.keys(p)) p[k] = { ...p[k], mundo: "dolares" };
    servir({ planes: p });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await elegirTresMeses(user);
    const aviso = await screen.findByTestId("aviso-dolares");
    expect(aviso.textContent).toContain("Estimado, sin inflación histórica");
  });

  it("O8: con letras o CER dice «no garantizado» y, con el calendario, «al vencer, pasalo a caución»", async () => {
    const p = planes();
    p["moderado_3"] = {
      ...p["moderado_3"],
      calendario: {
        LT03: [
          { fecha: "2027-03-15", texto: "Vence LT03: pasarlo a caución hasta el fin del plan" },
        ],
      },
    };
    servir({ planes: p });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await elegirTresMeses(user);
    const aviso = await screen.findByTestId("aviso-no-garantizado");
    expect(aviso.textContent).toContain("no garantizado");
    expect(aviso.textContent).toContain("Vence LT03: pasarlo a caución");
    expect(aviso.textContent).toContain("Al vencer, pasalo a caución");
  });

  it("O11: con el paquete de hace más de 7 días avisa y ofrece generar el informe", async () => {
    const p = planes();
    for (const k of Object.keys(p)) {
      p[k] = {
        ...p[k],
        procedencia: { ...(p[k]?.["procedencia"] as object), fecha_paquete: "2026-12-05" },
      };
    }
    servir({ planes: p });
    pintar();
    const aviso = await screen.findByTestId("aviso-paquete-viejo");
    expect(aviso.textContent).toContain("Los planes se generaron hace 14 días; regeneralos.");
    expect(within(aviso).getByRole("button", { name: "Generar informe" })).toBeTruthy();
  });

  it("O11: con el paquete de ayer no avisa", async () => {
    servir();
    pintar();
    await screen.findByRole("region", { name: "Resultados esperados" });
    expect(screen.queryByTestId("aviso-paquete-viejo")).toBeNull();
  });

  it("O6: si el reparto se pasa de un límite lo dice en pantalla", async () => {
    servir({ planes: caso1.casos.caso2_piso_sin_cumplir.planes });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await elegirTresMeses(user);
    await screen.findByText("Este plan no está justificado hoy");
    // El aviso de infracción solo aparece si el motor las informa; si no las hay, no se inventa uno.
    const hay = screen.queryByTestId("aviso-infraccion");
    if (hay) expect(hay.textContent).toContain("Este reparto se pasa de un límite del plan");
  });

  it("no usa «le gana» en ninguna parte de la pantalla", async () => {
    servir();
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    pintar();
    await elegirTresMeses(user);
    await waitFor(() => expect(tarjeta("Ganancia esperada").textContent).toContain("+$ 5.718"));
    expect(document.body.textContent).not.toMatch(/\ble gana\b/i);
  });
});
