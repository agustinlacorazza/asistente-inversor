import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../../../pruebas/msw";
import { avisar } from "../../../ui";
import { TabFuentes } from "./TabFuentes";
import { AHORA, FUENTES, montar, problema } from "./ayudasPruebaFuentes";

function listaDe(nombre: string): HTMLElement {
  return screen.getByRole("list", { name: nombre });
}

describe("lista de fuentes", () => {
  it("agrupa en Nacional, Internacional y Propias con su resumen", async () => {
    montar();
    await screen.findByRole("heading", { level: 3, name: "Nacional" });
    const titulos = screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent);
    expect(titulos).toEqual(["Nacional", "Internacional", "Propias"]);
    expect(screen.getByText("7 fuentes · 4 activas")).toBeTruthy();
    expect(screen.getByText("2 fuentes · 1 activa")).toBeTruthy();
    expect(screen.getByText("1 fuente · 0 activas")).toBeTruthy();
    expect(screen.getByText(/Hoy hay 5 activas de 10\./)).toBeTruthy();
    expect(within(listaDe("Nacional")).getAllByRole("listitem")).toHaveLength(7);
    expect(within(listaDe("Propias")).getAllByRole("listitem")).toHaveLength(1);
  });

  it("dentro de cada grupo las activas van antes que las inactivas, alfabéticas", async () => {
    montar();
    await screen.findByRole("heading", { level: 3, name: "Nacional" });
    const nombres = within(listaDe("Nacional"))
      .getAllByTestId("fila-fuente")
      .map((fila) => within(fila).getAllByText(/^[A-ZÁ]/)[0]?.textContent);
    expect(nombres).toEqual([
      "Banco Noticias",
      "Diario de Ayer",
      "Heredada Activa",
      "Zeta Diario",
      "Álamo Economía",
      "Recién Llegada",
      "Sin Dirección",
    ]);
    const estados = within(listaDe("Nacional"))
      .getAllByTestId("fila-fuente")
      .map((fila) => (/Inactiva/.test(fila.textContent ?? "") ? "inactiva" : "activa"));
    expect(estados).toEqual([
      "activa",
      "activa",
      "activa",
      "activa",
      "inactiva",
      "inactiva",
      "inactiva",
    ]);
  });

  it("en «Propias» la línea de datos incluye el ámbito; en los otros grupos no", async () => {
    montar();
    await screen.findByRole("heading", { level: 3, name: "Propias" });
    expect(within(listaDe("Propias")).getByText(/Inactiva · Internacional/)).toBeTruthy();
    expect(within(listaDe("Nacional")).queryByText(/Nacional ·/)).toBeNull();
  });

  it("cada estado de lectura tiene ícono distinto y texto, no solo color", async () => {
    montar();
    await screen.findByRole("heading", { level: 3, name: "Nacional" });
    const fila = (nombre: string) =>
      screen
        .getAllByTestId("fila-fuente")
        .find((f) => within(f).queryByText(nombre)) as HTMLElement;
    const icono = (nombre: string, clase: string) => fila(nombre).querySelector(`svg.${clase}`);

    expect(within(fila("Zeta Diario")).getByText("Leída hoy")).toBeTruthy();
    expect(icono("Zeta Diario", "lucide-circle-check")).not.toBeNull();
    expect(within(fila("Diario de Ayer")).getByText("Leída ayer")).toBeTruthy();
    expect(within(fila("Álamo Economía")).getByText("Leída el 17 dic")).toBeTruthy();
    expect(within(fila("Banco Noticias")).getByText("Error: no respondió")).toBeTruthy();
    expect(icono("Banco Noticias", "lucide-triangle-alert")).not.toBeNull();
    expect(within(fila("Recién Llegada")).getByText("Sin leer todavía")).toBeTruthy();
    expect(icono("Recién Llegada", "lucide-circle-minus")).not.toBeNull();
  });

  it("el chip de error se enfoca con Tab, abre un globo con el detalle y expone el texto a lectores", async () => {
    const { usuario } = montar();
    const chip = await screen.findByTestId("estado-fuente-error");
    expect(chip.getAttribute("tabindex")).toBe("0");
    expect(chip.textContent).toContain("Tiempo de espera agotado al leer el sitio.");
    expect(chip.textContent).toContain("Último intento: 19 dic, 14:30.");
    chip.focus();
    const globo = await screen.findByRole("tooltip");
    expect(globo.textContent).toContain("Tiempo de espera agotado al leer el sitio.");
    await usuario.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("tooltip")).toBeNull());
    expect(document.activeElement).toBe(chip);
  });

  it("muestra «Sin dirección verificada» y no ofrece probar ni activar si está inactiva", async () => {
    montar();
    await screen.findByRole("heading", { level: 3, name: "Nacional" });
    expect(screen.getAllByText("Sin dirección verificada")).toHaveLength(2);
    expect(screen.queryByRole("button", { name: "Activar Sin Dirección" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Probar ahora Sin Dirección" })).toBeNull();
    // La heredada activa sin dirección se puede apagar, pero no probar.
    expect(screen.getByRole("button", { name: "Desactivar Heredada Activa" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Probar ahora Heredada Activa" })).toBeNull();
  });

  it("los botones de fila tienen nombre accesible único con el nombre de la fuente", async () => {
    montar();
    await screen.findByRole("heading", { level: 3, name: "Nacional" });
    expect(screen.getByRole("button", { name: "Probar ahora Zeta Diario" }).textContent).toContain(
      "Probar ahora",
    );
    expect(screen.getByRole("button", { name: "Activar Álamo Economía" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Desactivar Zeta Diario" })).toBeTruthy();
  });

  it("muestra el estado de carga y el de error con «Reintentar»", async () => {
    servidorMsw.use(
      http.get("*/api/v1/observatorio/fuentes", () =>
        problema("interno", 500, "Falló el servidor."),
      ),
    );
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <TabFuentes ahora={AHORA} />
      </QueryClientProvider>,
    );
    expect(screen.getByTestId("fuentes-cargando")).toBeTruthy();
    expect(await screen.findByText("No pudimos cargar las fuentes.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Reintentar" })).toBeTruthy();
  });

  it("sin fuentes muestra el estado vacío", async () => {
    montar({ fuentes: [] });
    expect(await screen.findByText("No hay fuentes cargadas")).toBeTruthy();
    expect(screen.getByText("Agregá una abajo.")).toBeTruthy();
  });
});

describe("«Probar ahora»", () => {
  it("prueba la fuente, muestra el resultado y actualiza el estado de lectura", async () => {
    const { usuario, probas } = montar();
    await usuario.click(await screen.findByRole("button", { name: "Probar ahora Banco Noticias" }));
    expect(await screen.findByText("Probada ahora: leímos 20 notas.")).toBeTruthy();
    expect(probas).toEqual(["banco"]);
    await waitFor(() => expect(screen.queryByTestId("estado-fuente-error")).toBeNull());
    // Probar no cambia la activación.
    expect(screen.getByRole("button", { name: "Desactivar Banco Noticias" })).toBeTruthy();
  });

  it("mientras prueba, «Activar/Desactivar» de esa fila queda deshabilitado con motivo", async () => {
    let liberar: () => void = () => undefined;
    const espera = new Promise<void>((r) => {
      liberar = r;
    });
    const { usuario } = montar();
    servidorMsw.use(
      http.post("*/api/v1/observatorio/fuentes/:id/probar", async () => {
        await espera;
        return HttpResponse.json({
          fuente: FUENTES[2],
          es_feed: false,
          items: 0,
          titulo: null,
          motivo: "Tiempo de espera agotado.",
          candidatos: [],
        });
      }),
    );
    await usuario.click(await screen.findByRole("button", { name: "Probar ahora Zeta Diario" }));
    const probando = await screen.findByRole("button", { name: "Probando Zeta Diario" });
    expect((probando as HTMLButtonElement).disabled).toBe(true);
    expect(probando.getAttribute("aria-busy")).toBe("true");
    const desactivar = screen.getByRole("button", { name: "Desactivar Zeta Diario" });
    expect(desactivar.getAttribute("aria-disabled")).toBe("true");
    expect(desactivar.getAttribute("aria-describedby")).toBeTruthy();
    // Las otras filas siguen libres.
    expect(
      screen
        .getByRole("button", { name: "Desactivar Diario de Ayer" })
        .getAttribute("aria-disabled"),
    ).toBeNull();
    liberar();
    expect(await screen.findByText("Probada ahora: no se pudo leer. No respondió.")).toBeTruthy();
    await waitFor(() =>
      expect(
        screen
          .getByRole("button", { name: "Desactivar Zeta Diario" })
          .getAttribute("aria-disabled"),
      ).toBeNull(),
    );
  });

  it("si falla la app (no el sitio) lo dice sin mensajes técnicos", async () => {
    const { usuario } = montar();
    servidorMsw.use(
      http.post("*/api/v1/observatorio/fuentes/:id/probar", () =>
        problema("interno", 500, "Traceback (most recent call last)"),
      ),
    );
    await usuario.click(await screen.findByRole("button", { name: "Probar ahora Zeta Diario" }));
    expect(await screen.findByText("No pudimos hacer la prueba. Probá de nuevo.")).toBeTruthy();
    expect(screen.queryByText(/Traceback/)).toBeNull();
  });
});

describe("activar y desactivar", () => {
  afterEach(() => vi.restoreAllMocks());

  it("cambia la activación, reubica la fila, anuncia el cambio y deja el foco en el mismo botón", async () => {
    const { usuario, patches } = montar();
    const boton = await screen.findByRole("button", { name: "Activar Álamo Economía" });
    await usuario.click(boton);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Desactivar Álamo Economía" })).toBeTruthy(),
    );
    expect(patches).toEqual([{ id: "alamo", activa: true }]);
    expect(screen.getByText("Álamo Economía quedó activa.")).toBeTruthy();
    await waitFor(() =>
      expect(document.activeElement).toBe(
        screen.getByRole("button", { name: "Desactivar Álamo Economía" }),
      ),
    );
    // Ahora está entre las activas: antes que «Zeta Diario»... y antes que las inactivas.
    const filas = within(listaDe("Nacional")).getAllByTestId("fila-fuente");
    const posicion = (n: string) => filas.findIndex((f) => within(f).queryByText(n));
    expect(posicion("Álamo Economía")).toBeLessThan(posicion("Recién Llegada"));
  });

  it("si el servidor dice que no tiene dirección verificada, avisa con el texto de la especificación", async () => {
    const error = vi.spyOn(avisar, "error").mockReturnValue("t");
    const { usuario } = montar();
    servidorMsw.use(
      http.patch("*/api/v1/observatorio/fuentes/:id", () =>
        problema("observatorio_fuente_sin_url", 409, "Técnico en inglés"),
      ),
    );
    await usuario.click(await screen.findByRole("button", { name: "Activar Álamo Economía" }));
    await waitFor(() =>
      expect(error).toHaveBeenCalledWith("Esta fuente no tiene dirección verificada."),
    );
    expect(screen.getByRole("button", { name: "Activar Álamo Economía" })).toBeTruthy();
  });

  it("ante cualquier otro error muestra el mensaje general", async () => {
    const error = vi.spyOn(avisar, "error").mockReturnValue("t");
    const { usuario } = montar();
    servidorMsw.use(
      http.patch("*/api/v1/observatorio/fuentes/:id", () => problema("interno", 500, "Boom")),
    );
    await usuario.click(await screen.findByRole("button", { name: "Activar Álamo Economía" }));
    await waitFor(() =>
      expect(error).toHaveBeenCalledWith("No pudimos cambiar la fuente. Probá de nuevo."),
    );
    expect(error).not.toHaveBeenCalledWith(expect.stringContaining("Boom"));
  });
});
