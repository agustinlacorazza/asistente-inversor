import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EventoTrabajo, OpcionesSuscripcionSSE } from "../api/eventos";
import { TrabajoEnCursoProvider, useTrabajoEnCurso } from "./trabajos";

let opcionesCapturadas: OpcionesSuscripcionSSE | null = null;

vi.mock("../api/eventos", () => ({
  suscribirEventosTrabajo: (_id: string, opciones: OpcionesSuscripcionSSE) => {
    opcionesCapturadas = opciones;
    return () => {
      opcionesCapturadas = null;
    };
  },
}));

function emitir(evento: EventoTrabajo) {
  opcionesCapturadas?.alEvento(evento);
}

function Sonda() {
  const { estado, seguirTrabajo, tarjetaOculta, ocultarTarjeta, mostrarTarjeta, descartar } =
    useTrabajoEnCurso();
  return (
    <div>
      <button onClick={ocultarTarjeta}>ocultar</button>
      <button onClick={mostrarTarjeta}>mostrar</button>
      <button onClick={descartar}>descartar</button>
      <p data-testid="oculta">{String(tarjetaOculta)}</p>
      <p data-testid="resultado">{estado?.resultado ?? ""}</p>
      <p data-testid="motivo">{estado?.motivo ?? ""}</p>
      <p data-testid="hay-estado">{String(estado !== null)}</p>
      <p data-testid="en-curso">{String(estado?.enCurso ?? false)}</p>
      <button onClick={() => seguirTrabajo("t1", { titulo: "Actualizando noticias" })}>
        seguir
      </button>
      <p data-testid="titulo">{estado?.titulo ?? ""}</p>
      <p data-testid="hechos">{estado?.hechos ?? -1}</p>
      <p data-testid="linea">{estado?.ultimaLinea ?? ""}</p>
      <p data-testid="ponderado">{estado?.progresoPonderado ?? -1}</p>
      <p data-testid="eta">{estado?.etiquetaEta ?? ""}</p>
    </div>
  );
}

function renderSonda() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return {
    qc,
    ...render(
      <QueryClientProvider client={qc}>
        <TrabajoEnCursoProvider>
          <Sonda />
        </TrabajoEnCursoProvider>
      </QueryClientProvider>,
    ),
  };
}

describe("useTrabajoEnCurso · seguirTrabajo", () => {
  it("engancha un trabajo ya lanzado por otra pantalla (p. ej. la ingesta del Observatorio)", async () => {
    const { user } = { user: (await import("@testing-library/user-event")).default.setup() };
    renderSonda();
    await user.click(screen.getByRole("button", { name: "seguir" }));
    expect(screen.getByTestId("titulo").textContent).toBe("Actualizando noticias");
    expect(screen.getByTestId("hechos").textContent).toBe("0");
  });

  it("un evento 'detalle' con avance actualiza el progreso en vivo, con el texto de la fuente actual", async () => {
    const user = (await import("@testing-library/user-event")).default.setup();
    renderSonda();
    await user.click(screen.getByRole("button", { name: "seguir" }));

    act(() => {
      emitir({
        trabajo_id: "t1",
        orden: null,
        momento: "2026-12-10T00:00:00Z",
        tipo: "detalle",
        paso: "noticias",
        datos: { texto: "Noticias: 3 de 7 (bcra_comunicaciones_a)", avance: 3 / 7, metricas: {} },
      } as EventoTrabajo);
    });

    expect(screen.getByTestId("linea").textContent).toBe(
      "Noticias: 3 de 7 (bcra_comunicaciones_a)",
    );
    expect(screen.getByTestId("hechos").textContent).toBe(String(Math.round((3 / 7) * 100)));
  });

  it("el evento 'fin' invalida las consultas del Observatorio e informes", async () => {
    const user = (await import("@testing-library/user-event")).default.setup();
    const { qc } = renderSonda();
    const spy = vi.spyOn(qc, "invalidateQueries");
    await user.click(screen.getByRole("button", { name: "seguir" }));

    act(() => {
      emitir({
        trabajo_id: "t1",
        orden: 1,
        momento: "2026-12-10T00:00:05Z",
        tipo: "fin",
        paso: "fin",
        datos: { estado: "terminado", resumen: "Completado." },
      } as EventoTrabajo);
    });

    expect(spy).toHaveBeenCalledWith({ queryKey: ["observatorio"] });
    expect(spy).toHaveBeenCalledWith({ queryKey: ["informe"] });
  });

  it("ia_avance actualiza progreso ponderado de forma monótona, ETA humano y subpaso vivo", async () => {
    const user = (await import("@testing-library/user-event")).default.setup();
    renderSonda();
    await user.click(screen.getByRole("button", { name: "seguir" }));

    act(() => {
      emitir({
        trabajo_id: "t1",
        orden: null,
        momento: "2026-12-16T12:00:00Z",
        tipo: "ia_avance",
        paso: "lector_noticias",
        datos: {
          tarea: "lector_noticias",
          proveedor: "local",
          modelo: "qwen3:14b",
          tokens_salida: 1200,
          palabras: 800,
          transcurrido_ms: 25000,
          progreso_ponderado: 0.45,
          etiqueta_eta: "~5–7 min restantes",
          detalle_subpaso: "Observatorio: eje 7/17 (AR-FIS)",
        },
      } as EventoTrabajo);
    });

    expect(screen.getByTestId("ponderado").textContent).toBe("0.45");
    expect(screen.getByTestId("eta").textContent).toBe("~5–7 min restantes");
    expect(screen.getByTestId("linea").textContent).toBe("Observatorio: eje 7/17 (AR-FIS)");

    // Nunca retrocede aunque llegue un valor menor
    act(() => {
      emitir({
        trabajo_id: "t1",
        orden: null,
        momento: "2026-12-16T12:00:10Z",
        tipo: "ia_avance",
        paso: "lector_noticias",
        datos: {
          tarea: "lector_noticias",
          proveedor: "local",
          modelo: "qwen3:14b",
          tokens_salida: 800,
          palabras: 500,
          transcurrido_ms: 18000,
          progreso_ponderado: 0.2,
          etiqueta_eta: "~4–6 min restantes",
          detalle_subpaso: "Observatorio: eje 8/17 (AR-INF)",
        },
      } as EventoTrabajo);
    });

    expect(screen.getByTestId("ponderado").textContent).toBe("0.45");
    expect(screen.getByTestId("eta").textContent).toBe("~4–6 min restantes");
  });
});

function fin(datos: Record<string, unknown>): EventoTrabajo {
  return {
    trabajo_id: "t1",
    orden: 9,
    momento: "2026-12-19T10:00:00Z",
    tipo: "fin",
    paso: "fin",
    datos,
  } as EventoTrabajo;
}

async function arrancar() {
  const user = (await import("@testing-library/user-event")).default.setup();
  renderSonda();
  await user.click(screen.getByRole("button", { name: "seguir" }));
  return user;
}

describe("useTrabajoEnCurso · resultado y motivo (G24 F3)", () => {
  it("un trabajo fallido queda con resultado «error» y el motivo corto", async () => {
    await arrancar();
    expect(screen.getByTestId("resultado").textContent).toBe("");
    act(() => emitir(fin({ estado: "fallido", error: "El proveedor no respondió" })));
    expect(screen.getByTestId("resultado").textContent).toBe("error");
    expect(screen.getByTestId("motivo").textContent).toBe("El proveedor no respondió");
    expect(screen.getByTestId("en-curso").textContent).toBe("false");
  });

  it("el motivo sale del resumen si no hay error, y se corta a 120 caracteres", async () => {
    await arrancar();
    act(() => emitir(fin({ estado: "fallido", resumen: "x".repeat(300) })));
    const motivo = screen.getByTestId("motivo").textContent ?? "";
    expect(motivo.length).toBe(120);
    expect(motivo.endsWith("…")).toBe(true);
  });

  it("sin error ni resumen no hay motivo", async () => {
    await arrancar();
    act(() => emitir(fin({ estado: "fallido" })));
    expect(screen.getByTestId("motivo").textContent).toBe("");
  });

  it("terminado bien queda «ok» y cancelado queda «cancelado», sin motivo", async () => {
    await arrancar();
    act(() => emitir(fin({ estado: "terminado", resumen: "Completado." })));
    expect(screen.getByTestId("resultado").textContent).toBe("ok");
    expect(screen.getByTestId("motivo").textContent).toBe("");
  });

  it("cancelado queda «cancelado»", async () => {
    await arrancar();
    act(() => emitir(fin({ estado: "cancelado", resumen: "Cancelado por la persona" })));
    expect(screen.getByTestId("resultado").textContent).toBe("cancelado");
    expect(screen.getByTestId("motivo").textContent).toBe("");
  });
});

describe("useTrabajoEnCurso · tarjeta oculta y descartar (G24 F1)", () => {
  it("descartar pone el estado en null y borra la marca de oculta", async () => {
    const user = await arrancar();
    act(() => emitir(fin({ estado: "terminado" })));
    await user.click(screen.getByRole("button", { name: "descartar" }));
    expect(screen.getByTestId("hay-estado").textContent).toBe("false");
    expect(screen.getByTestId("oculta").textContent).toBe("false");
  });

  it("ocultar con el trabajo en curso lo deja vivo; mostrar lo vuelve a abrir", async () => {
    const user = await arrancar();
    await user.click(screen.getByRole("button", { name: "ocultar" }));
    expect(screen.getByTestId("oculta").textContent).toBe("true");
    expect(screen.getByTestId("en-curso").textContent).toBe("true");
    await user.click(screen.getByRole("button", { name: "mostrar" }));
    expect(screen.getByTestId("oculta").textContent).toBe("false");
  });

  it("con la tarjeta oculta, un trabajo que termina bien se descarta solo", async () => {
    const user = await arrancar();
    await user.click(screen.getByRole("button", { name: "ocultar" }));
    act(() => emitir(fin({ estado: "terminado" })));
    expect(screen.getByTestId("hay-estado").textContent).toBe("false");
    expect(screen.getByTestId("oculta").textContent).toBe("false");
  });

  it("con la tarjeta oculta, uno cancelado también se descarta solo", async () => {
    const user = await arrancar();
    await user.click(screen.getByRole("button", { name: "ocultar" }));
    act(() => emitir(fin({ estado: "cancelado" })));
    expect(screen.getByTestId("hay-estado").textContent).toBe("false");
  });

  it("con la tarjeta oculta, uno con error queda para el indicador «Una tarea no se completó»", async () => {
    const user = await arrancar();
    await user.click(screen.getByRole("button", { name: "ocultar" }));
    act(() => emitir(fin({ estado: "fallido", error: "Sin respuesta" })));
    expect(screen.getByTestId("hay-estado").textContent).toBe("true");
    expect(screen.getByTestId("oculta").textContent).toBe("true");
    expect(screen.getByTestId("resultado").textContent).toBe("error");
  });

  it("un trabajo nuevo con la tarjeta oculta la vuelve a mostrar", async () => {
    const user = await arrancar();
    await user.click(screen.getByRole("button", { name: "ocultar" }));
    expect(screen.getByTestId("oculta").textContent).toBe("true");
    await user.click(screen.getByRole("button", { name: "seguir" }));
    expect(screen.getByTestId("oculta").textContent).toBe("false");
  });

  it("con la tarjeta visible, un trabajo que termina bien no se descarta desde el contexto", async () => {
    await arrancar();
    act(() => emitir(fin({ estado: "terminado" })));
    expect(screen.getByTestId("hay-estado").textContent).toBe("true");
  });
});
