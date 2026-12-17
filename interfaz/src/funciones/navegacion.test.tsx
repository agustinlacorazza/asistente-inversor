import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  createMemoryHistory,
  createRootRoute,
  createRoute,
  createRouter,
  RouterProvider,
} from "@tanstack/react-router";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { MarcoAplicacion } from "../rutas/__raiz";
import { GRUPOS_NAVEGACION, ITEMS_PIE_NAVEGACION } from "./navegacion";
import { TrabajoEnCursoProvider } from "./trabajos";

function crearEnrutadorPrueba(rutaInicial: string) {
  const root = createRootRoute({ component: MarcoAplicacion });
  const rutas = ["/mes", "/observatorio", "/sistema", "/registros", "/cartera", "/costos"].map(
    (p) =>
      createRoute({
        getParentRoute: () => root,
        path: p,
        component: () => <div>{`Contenido ${p}`}</div>,
      }),
  );
  return createRouter({
    routeTree: root.addChildren(rutas),
    history: createMemoryHistory({ initialEntries: [rutaInicial] }),
  });
}

describe("Navegación y MarcoAplicacion (E31)", () => {
  it("estructura 18 ítems en 4 grupos + pie fijo sin incluir 'Órdenes'", () => {
    const visiblesPrincipales = GRUPOS_NAVEGACION.flatMap((g) => g.items);
    const visiblesPie = ITEMS_PIE_NAVEGACION.filter((it) => !it.soloDepuracion);
    const todos = [...visiblesPrincipales, ...visiblesPie];

    expect(GRUPOS_NAVEGACION).toHaveLength(4);
    expect(todos).toHaveLength(18);
    expect(todos.some((it) => it.etiqueta.includes("Órdenes") || it.ruta === "/ordenes")).toBe(
      false,
    );
  });

  it("marca el ítem activo con aria-current='page', oculta 'Órdenes' y colapsa mostrando globos", async () => {
    const user = userEvent.setup();
    window.localStorage.setItem("inversor.barraLateral", "expandida");
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const router = crearEnrutadorPrueba("/mes");

    render(
      <QueryClientProvider client={qc}>
        <TrabajoEnCursoProvider>
          <RouterProvider router={router} />
        </TrabajoEnCursoProvider>
      </QueryClientProvider>,
    );

    const h1 = await screen.findByRole("heading", { level: 1, name: "Resumen actual" });
    expect(h1).toBeTruthy();
    expect(screen.queryByText("Órdenes")).toBeNull();

    const linkActivo = screen.getByRole("link", { name: "Resumen actual" });
    expect(linkActivo.getAttribute("aria-current")).toBe("page");

    const btnColapsar = screen.getByRole("button", { name: "Colapsar menú" });
    await user.click(btnColapsar);
    expect(screen.getByRole("button", { name: "Expandir menú" })).toBeTruthy();

    // En modo colapsado los ítems conservan aria-label accesible y Globo envolviendo el enlace
    const linkColapsado = screen.getByRole("link", { name: "Observatorio" });
    expect(linkColapsado.getAttribute("aria-label")).toBe("Observatorio");

    // Sin respuesta de /api/v1/salud no se muestra "v3.1.0" hardcodeado
    expect(screen.queryByText("v3.1.0")).toBeNull();

    // Colapsar desde la paleta persiste en localStorage
    await user.keyboard("{Control>}k{/Control}");
    await user.click(await screen.findByText("Expandir menú"));
    expect(window.localStorage.getItem("inversor.barraLateral")).toBe("expandida");

    // Atajo N abre el panel Generar informe a demanda
    await user.keyboard("n");
    expect(await screen.findByText("Generar informe a demanda")).toBeTruthy();
  });
});
