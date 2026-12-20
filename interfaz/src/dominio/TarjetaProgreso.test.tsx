import {
  createMemoryHistory,
  createRootRoute,
  createRouter,
  RouterProvider,
} from "@tanstack/react-router";
import { act, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState, type ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { IndicadorTareaOculta } from "./IndicadorTareaOculta";
import {
  ID_INDICADOR_TAREA,
  MS_CIERRE_SOLO,
  TarjetaProgreso,
  type EstadoProgresoTrabajo,
} from "./TarjetaProgreso";

const BASE: EstadoProgresoTrabajo = {
  trabajoId: "t-1",
  titulo: "Análisis con IA",
  pasoActual: "ia",
  hechos: 3,
  total: 8,
  ultimaLinea: "Redactando secciones",
  ultimoLatidoMs: Date.now(),
  enCurso: true,
};
const EN_CURSO = BASE;
const LISTO: EstadoProgresoTrabajo = { ...BASE, enCurso: false, resultado: "ok" };
const FALLIDO: EstadoProgresoTrabajo = {
  ...BASE,
  enCurso: false,
  resultado: "error",
  motivo: "El proveedor no respondió",
};
const CANCELADO: EstadoProgresoTrabajo = { ...BASE, enCurso: false, resultado: "cancelado" };

async function montar(nodo: ReactNode) {
  const raiz = createRootRoute({ component: () => <>{nodo}</> });
  const router = createRouter({
    routeTree: raiz,
    history: createMemoryHistory({ initialEntries: ["/"] }),
  });
  const resultado = render(<RouterProvider router={router} />);
  await screen.findByRole("complementary");
  return resultado;
}

/** Réplica mínima del contexto: la tarjeta con su estado, como la usa la barra de la aplicación. */
function Marco({
  inicial,
  alCancelar,
  espiaDescartar,
}: {
  inicial: EstadoProgresoTrabajo;
  alCancelar?: (id: string) => void;
  espiaDescartar?: () => void;
}) {
  const [estado, setEstado] = useState<EstadoProgresoTrabajo | null>(inicial);
  const [oculta, setOculta] = useState(false);
  return (
    <div>
      <button type="button">antes</button>
      <main id="contenido-principal" tabIndex={-1}>
        contenido
      </main>
      <IndicadorTareaOculta estado={oculta ? estado : null} alMostrar={() => setOculta(false)} />
      <TarjetaProgreso
        estado={estado}
        oculta={oculta}
        alCancelar={alCancelar}
        alOcultar={() => setOculta(true)}
        alDescartar={() => {
          espiaDescartar?.();
          setEstado(null);
          setOculta(false);
        }}
      />
    </div>
  );
}

describe("TarjetaProgreso · botón de cierre", () => {
  it("existe en la versión expandida y en la minimizada", async () => {
    const user = userEvent.setup();
    await montar(<TarjetaProgreso estado={LISTO} alDescartar={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Cerrar" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Minimizar progreso" }));
    expect(screen.getByRole("button", { name: "Cerrar" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Expandir progreso" })).toBeTruthy();
  });

  it("con el trabajo en curso se llama «Cerrar sin cancelar la tarea» en los dos tamaños", async () => {
    const user = userEvent.setup();
    await montar(<TarjetaProgreso estado={EN_CURSO} alOcultar={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Cerrar sin cancelar la tarea" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Minimizar progreso" }));
    expect(screen.getByRole("button", { name: "Cerrar sin cancelar la tarea" })).toBeTruthy();
  });

  it("cerrar un trabajo terminado deja la tarjeta fuera del DOM", async () => {
    const user = userEvent.setup();
    await montar(<Marco inicial={FALLIDO} />);
    await user.click(screen.getByRole("button", { name: "Cerrar" }));
    expect(screen.queryByRole("complementary")).toBeNull();
  });

  it("cerrar un trabajo en curso no cancela, deja el trabajo vivo y muestra el indicador", async () => {
    const user = userEvent.setup();
    const alCancelar = vi.fn();
    await montar(<Marco inicial={EN_CURSO} alCancelar={alCancelar} />);
    await user.click(screen.getByRole("button", { name: "Cerrar sin cancelar la tarea" }));
    expect(alCancelar).not.toHaveBeenCalled();
    expect(screen.queryByRole("complementary")).toBeNull();
    const indicador = screen.getByRole("button", {
      name: "1 tarea en curso: mostrar el progreso de Análisis con IA",
    });
    expect(indicador.textContent).toContain("1 tarea en curso");
    // El foco pasa al indicador (existe en ese momento) y no queda en body.
    expect(document.activeElement).toBe(indicador);
  });

  it("el indicador reabre la tarjeta y le pasa el foco", async () => {
    const user = userEvent.setup();
    await montar(<Marco inicial={EN_CURSO} />);
    await user.click(screen.getByRole("button", { name: "Cerrar sin cancelar la tarea" }));
    await user.click(document.getElementById(ID_INDICADOR_TAREA) as HTMLElement);
    const tarjeta = screen.getByRole("complementary", { name: "Progreso de tareas" });
    expect(document.activeElement).toBe(tarjeta);
  });

  it("Cancelar es un botón aparte y es el único que cancela", async () => {
    const user = userEvent.setup();
    const alCancelar = vi.fn();
    await montar(<Marco inicial={EN_CURSO} alCancelar={alCancelar} />);
    await user.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(alCancelar).toHaveBeenCalledWith("t-1");
  });

  it("al cerrar un trabajo terminado el foco vuelve a donde estaba, y si no está, a main", async () => {
    const user = userEvent.setup();
    await montar(<Marco inicial={LISTO} />);
    const antes = screen.getByRole("button", { name: "antes" });
    act(() => antes.focus());
    await user.click(screen.getByRole("button", { name: "Cerrar" }));
    expect(document.activeElement).toBe(antes);
  });

  it("si el elemento anterior ya no existe, el foco va a main y nunca a body", async () => {
    const user = userEvent.setup();
    await montar(<Marco inicial={LISTO} />);
    // Sin foco previo registrado dentro de la tarjeta: el foco entra por el teclado al botón.
    act(() => screen.getByRole("button", { name: "Cerrar" }).focus());
    await user.click(screen.getByRole("button", { name: "Cerrar" }));
    expect(document.activeElement).toBe(document.getElementById("contenido-principal"));
  });
});

describe("TarjetaProgreso · Escape", () => {
  it("con el foco dentro cierra un trabajo terminado", async () => {
    const user = userEvent.setup();
    await montar(<Marco inicial={LISTO} />);
    act(() => screen.getByRole("button", { name: "Minimizar progreso" }).focus());
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("complementary")).toBeNull();
  });

  it("con el foco dentro oculta un trabajo en curso sin cancelar", async () => {
    const user = userEvent.setup();
    const alCancelar = vi.fn();
    await montar(<Marco inicial={EN_CURSO} alCancelar={alCancelar} />);
    act(() => screen.getByRole("button", { name: "Minimizar progreso" }).focus());
    await user.keyboard("{Escape}");
    expect(alCancelar).not.toHaveBeenCalled();
    expect(screen.queryByRole("complementary")).toBeNull();
    expect(screen.getByRole("button", { name: /1 tarea en curso/ })).toBeTruthy();
  });

  it("con el foco fuera no hace nada", async () => {
    const user = userEvent.setup();
    await montar(<Marco inicial={LISTO} />);
    act(() => screen.getByRole("button", { name: "antes" }).focus());
    await user.keyboard("{Escape}");
    expect(screen.getByRole("complementary")).toBeTruthy();
  });

  it("ignora el Escape que ya manejó un globo o popover de adentro", async () => {
    const alDescartar = vi.fn();
    await montar(<TarjetaProgreso estado={LISTO} alDescartar={alDescartar} />);
    const boton = screen.getByRole("button", { name: "Minimizar progreso" });
    boton.addEventListener("keydown", (e) => e.preventDefault());
    fireEvent.keyDown(boton, { key: "Escape" });
    expect(alDescartar).not.toHaveBeenCalled();
  });
});

describe("TarjetaProgreso · estados finales", () => {
  it("listo: ✓ y «Listo», con «Ver detalle» y sin barra ni «Finalizado»", async () => {
    const { container } = await montar(<TarjetaProgreso estado={LISTO} />);
    expect(screen.getByText("Listo")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Ver detalle" })).toBeTruthy();
    expect(container.querySelector(".lucide-circle-check")).not.toBeNull();
    expect(screen.queryByRole("progressbar")).toBeNull();
    expect(screen.queryByText("Finalizado")).toBeNull();
  });

  it("fallido: ✕, «No se pudo completar» y el motivo; ya no muestra ✓ ni «Finalizado» (regresión)", async () => {
    const { container } = await montar(<TarjetaProgreso estado={FALLIDO} />);
    expect(screen.getByText("No se pudo completar")).toBeTruthy();
    expect(screen.getByText("El proveedor no respondió")).toBeTruthy();
    expect(container.querySelector(".lucide-circle-x")).not.toBeNull();
    expect(container.querySelector(".lucide-circle-check")).toBeNull();
    expect(screen.queryByText("Finalizado")).toBeNull();
    expect(screen.queryByText("Listo")).toBeNull();
  });

  it("fallido sin motivo muestra el texto de «sin motivo»", async () => {
    await montar(<TarjetaProgreso estado={{ ...FALLIDO, motivo: undefined }} />);
    expect(screen.getByText("No tenemos más detalle. Revisá Actividad.")).toBeTruthy();
  });

  it("cancelado: — y «Cancelado»", async () => {
    const { container } = await montar(<TarjetaProgreso estado={CANCELADO} />);
    expect(screen.getByText("Cancelado")).toBeTruthy();
    expect(container.querySelector(".lucide-circle-minus")).not.toBeNull();
    expect(container.querySelector(".lucide-circle-check")).toBeNull();
  });

  it("la versión minimizada dice el estado final en texto", async () => {
    const user = userEvent.setup();
    await montar(<TarjetaProgreso estado={FALLIDO} />);
    await user.click(screen.getByRole("button", { name: "Minimizar progreso" }));
    expect(screen.getByText("· No se pudo completar")).toBeTruthy();
    expect(screen.getByText("Análisis con IA")).toBeTruthy();
  });

  it("en curso: barra con rol, valores y nombre; sin aria-live propio", async () => {
    const { container } = await montar(
      <TarjetaProgreso estado={{ ...EN_CURSO, progresoPonderado: 0.4 }} alCancelar={vi.fn()} />,
    );
    const barra = screen.getByRole("progressbar", { name: "Avance de Análisis con IA" });
    expect(barra.getAttribute("aria-valuenow")).toBe("40");
    expect(barra.getAttribute("aria-valuemin")).toBe("0");
    expect(barra.getAttribute("aria-valuemax")).toBe("100");
    expect(container.querySelector("[aria-live]")).toBeNull();
    expect(screen.getByRole("complementary", { name: "Progreso de tareas" })).toBeTruthy();
  });

  it("el indicador de error dice «Una tarea no se completó»", () => {
    render(<IndicadorTareaOculta estado={FALLIDO} alMostrar={vi.fn()} />);
    const boton = screen.getByRole("button", {
      name: "Una tarea no se completó: mostrar el progreso de Análisis con IA",
    });
    expect(boton.textContent).toContain("Una tarea no se completó");
  });

  it("no hay indicador para un trabajo que terminó bien o cancelado", () => {
    const { container, rerender } = render(
      <IndicadorTareaOculta estado={LISTO} alMostrar={vi.fn()} />,
    );
    expect(container.childElementCount).toBe(0);
    rerender(<IndicadorTareaOculta estado={CANCELADO} alMostrar={vi.fn()} />);
    expect(container.childElementCount).toBe(0);
  });
});

describe("TarjetaProgreso · cierre solo a los 8 s", () => {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: false });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  function montarSimple(estado: EstadoProgresoTrabajo, alDescartar: () => void) {
    const raiz = createRootRoute({
      component: () => <TarjetaProgreso estado={estado} alDescartar={alDescartar} />,
    });
    const router = createRouter({
      routeTree: raiz,
      history: createMemoryHistory({ initialEntries: ["/"] }),
    });
    return render(<RouterProvider router={router} />);
  }

  async function esperarTarjeta() {
    // El enrutador resuelve con promesas: se las deja correr sin avanzar el reloj de la tarjeta.
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
  }

  it("un trabajo terminado bien se cierra a los 8 s, y no antes", async () => {
    const alDescartar = vi.fn();
    montarSimple(LISTO, alDescartar);
    await esperarTarjeta();
    expect(MS_CIERRE_SOLO).toBe(8000);
    act(() => {
      vi.advanceTimersByTime(7999);
    });
    expect(alDescartar).not.toHaveBeenCalled();
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(alDescartar).toHaveBeenCalledTimes(1);
  });

  it("con error o cancelado no se cierra sola", async () => {
    const alDescartar = vi.fn();
    const { unmount } = montarSimple(FALLIDO, alDescartar);
    await esperarTarjeta();
    act(() => {
      vi.advanceTimersByTime(60_000);
    });
    unmount();
    montarSimple(CANCELADO, alDescartar);
    await esperarTarjeta();
    act(() => {
      vi.advanceTimersByTime(60_000);
    });
    expect(alDescartar).not.toHaveBeenCalled();
  });

  it("con el trabajo en curso no corre la cuenta", async () => {
    const alDescartar = vi.fn();
    montarSimple(EN_CURSO, alDescartar);
    await esperarTarjeta();
    act(() => {
      vi.advanceTimersByTime(60_000);
    });
    expect(alDescartar).not.toHaveBeenCalled();
  });

  it("se pausa con el mouse encima y reinicia en 8 s completos al soltarlo", async () => {
    const alDescartar = vi.fn();
    montarSimple(LISTO, alDescartar);
    await esperarTarjeta();
    const tarjeta = screen.getByRole("complementary");
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    fireEvent.pointerEnter(tarjeta);
    act(() => {
      vi.advanceTimersByTime(60_000);
    });
    expect(alDescartar).not.toHaveBeenCalled();
    fireEvent.pointerLeave(tarjeta);
    act(() => {
      vi.advanceTimersByTime(7999);
    });
    expect(alDescartar).not.toHaveBeenCalled();
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(alDescartar).toHaveBeenCalledTimes(1);
  });

  it("se pausa con el foco adentro y reinicia al salir el foco", async () => {
    const alDescartar = vi.fn();
    montarSimple(LISTO, alDescartar);
    await esperarTarjeta();
    const boton = screen.getByRole("button", { name: "Minimizar progreso" });
    act(() => {
      boton.focus();
    });
    act(() => {
      vi.advanceTimersByTime(60_000);
    });
    expect(alDescartar).not.toHaveBeenCalled();
    act(() => {
      boton.blur();
    });
    act(() => {
      vi.advanceTimersByTime(7999);
    });
    expect(alDescartar).not.toHaveBeenCalled();
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(alDescartar).toHaveBeenCalledTimes(1);
  });

  it("si la tarjeta se cierra con el mouse encima, la pausa no queda pegada para el trabajo siguiente", async () => {
    const alDescartar = vi.fn();
    const raiz = createRootRoute({
      component: function Sonda() {
        const [estado, setEstado] = useState<EstadoProgresoTrabajo | null>(LISTO);
        return (
          <>
            <button type="button" onClick={() => setEstado({ ...LISTO, trabajoId: "t-2" })}>
              otro
            </button>
            <TarjetaProgreso
              estado={estado}
              alDescartar={() => {
                alDescartar();
                setEstado(null);
              }}
            />
          </>
        );
      },
    });
    const router = createRouter({
      routeTree: raiz,
      history: createMemoryHistory({ initialEntries: ["/"] }),
    });
    render(<RouterProvider router={router} />);
    await esperarTarjeta();
    // El mouse entra y la tarjeta se va (cierre con el mouse encima): no llega ningún pointerleave.
    fireEvent.pointerEnter(screen.getByRole("complementary"));
    fireEvent.click(screen.getByRole("button", { name: "Cerrar" }));
    expect(screen.queryByRole("complementary")).toBeNull();
    alDescartar.mockClear();
    fireEvent.click(screen.getByRole("button", { name: "otro" }));
    act(() => {
      vi.advanceTimersByTime(8000);
    });
    expect(alDescartar).toHaveBeenCalledTimes(1);
  });

  it("también corre con la tarjeta minimizada", async () => {
    const alDescartar = vi.fn();
    montarSimple(LISTO, alDescartar);
    await esperarTarjeta();
    fireEvent.click(screen.getByRole("button", { name: "Minimizar progreso" }));
    act(() => {
      vi.advanceTimersByTime(8000);
    });
    expect(alDescartar).toHaveBeenCalledTimes(1);
  });
});

describe("TarjetaProgreso · panel de IA acoplado (G27 O3)", () => {
  it("con el panel abierto y el trabajo de IA arranca minimizada, para no taparlo", async () => {
    await montar(<TarjetaProgreso estado={EN_CURSO} minimizadaPorPanel />);
    expect(screen.queryByRole("button", { name: "Minimizar progreso" })).toBeNull();
    expect(screen.getByRole("button", { name: /Expandir progreso|Mostrar progreso/ })).toBeTruthy();
  });

  it("sin el panel arranca expandida como siempre", async () => {
    await montar(<TarjetaProgreso estado={EN_CURSO} />);
    expect(screen.getByRole("button", { name: "Minimizar progreso" })).toBeTruthy();
  });
});
