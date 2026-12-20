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
import { EncabezadoPagina } from "../ui";
import { MonedaVistaProvider } from "./moneda";
import { GRUPOS_NAVEGACION, ITEMS_PIE_NAVEGACION } from "./navegacion";
import { aplicarPreferenciasIniciales } from "./preferencias";
import { TrabajoEnCursoProvider } from "./trabajos";

function crearEnrutadorPrueba(rutaInicial: string) {
  const root = createRootRoute({ component: MarcoAplicacion });
  const rutas = ["/decidir", "/cartera", "/mercados", "/estrategia", "/observatorio"].map((p) =>
    createRoute({
      getParentRoute: () => root,
      path: p,
      // «Decidir hoy» dibuja su propio encabezado (G27): el marco ya no lo pone por ella.
      component: () => (
        <div>
          {p === "/decidir" ? <EncabezadoPagina titulo="Decidir hoy" /> : null}
          {`Contenido ${p}`}
        </div>
      ),
    }),
  );
  return createRouter({
    routeTree: root.addChildren(rutas),
    history: createMemoryHistory({ initialEntries: [rutaInicial] }),
  });
}

describe("Navegación y MarcoAplicacion (v4 Fase 1)", () => {
  it("estructura exactamente 5 hubs principales + pie con Configuración y oscuro por defecto", () => {
    const visiblesPrincipales = GRUPOS_NAVEGACION.flatMap((g) => g.items);
    const visiblesPie = ITEMS_PIE_NAVEGACION.filter((it) => !it.soloDepuracion);

    expect(GRUPOS_NAVEGACION).toHaveLength(1);
    expect(visiblesPrincipales).toHaveLength(5);
    expect(visiblesPrincipales.map((i) => i.ruta)).toEqual([
      "/decidir",
      "/cartera",
      "/mercados",
      "/estrategia",
      "/observatorio",
    ]);
    expect(visiblesPie.map((i) => i.id)).toEqual(["configuracion"]);

    window.localStorage.removeItem("inversor.tema");
    expect(aplicarPreferenciasIniciales().tema).toBe("oscuro");
  });

  it("marca el ítem activo con aria-current='page', muestra moneda e indicador de datos y colapsa con globos", async () => {
    const user = userEvent.setup();
    window.localStorage.setItem("inversor.barraLateral", "expandida");
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const router = crearEnrutadorPrueba("/decidir");

    render(
      <QueryClientProvider client={qc}>
        <MonedaVistaProvider>
          <TrabajoEnCursoProvider>
            <RouterProvider router={router} />
          </TrabajoEnCursoProvider>
        </MonedaVistaProvider>
      </QueryClientProvider>,
    );

    const h1 = await screen.findByRole("heading", { level: 1, name: "Decidir hoy" });
    expect(h1).toBeTruthy();

    // Selector global de moneda e indicador de salud de datos en barra superior
    expect(screen.getByRole("radiogroup", { name: "Moneda de visualización" })).toBeTruthy();
    expect(screen.getByRole("button", { name: /Sin corrida reciente/ })).toBeTruthy();

    const linkActivo = screen.getByRole("link", { name: "Decidir hoy" });
    expect(linkActivo.getAttribute("aria-current")).toBe("page");

    const btnColapsar = screen.getByRole("button", { name: "Colapsar menú" });
    await user.click(btnColapsar);
    expect(screen.getByRole("button", { name: "Expandir menú" })).toBeTruthy();

    const linkColapsado = screen.getByRole("link", { name: "Observatorio y sistema" });
    expect(linkColapsado.getAttribute("aria-label")).toBe("Observatorio y sistema");

    // Sin respuesta de /api/v1/salud no se muestra versión fija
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
