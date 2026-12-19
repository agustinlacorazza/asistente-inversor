import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../../../pruebas/msw";
import { fuente, montar, problema } from "./ayudasPruebaFuentes";

describe("formulario de alta", () => {
  async function abrir() {
    const ctx = montar();
    await screen.findByRole("heading", { level: 2, name: "Agregar una fuente propia" });
    return ctx;
  }

  it("valida al enviar con mensajes propios y manda el foco al primer campo con error", async () => {
    const { usuario } = await abrir();
    await usuario.click(screen.getByRole("button", { name: "Agregar" }));
    expect(await screen.findByText("Escribí un nombre para la fuente.")).toBeTruthy();
    expect(screen.getByText("Pegá la dirección del feed.")).toBeTruthy();
    expect(document.activeElement).toBe(screen.getByLabelText("Nombre"));
    expect(screen.getByLabelText("Nombre").getAttribute("aria-invalid")).toBe("true");

    await usuario.type(screen.getByLabelText("Nombre"), "Mi fuente");
    expect(screen.queryByText("Escribí un nombre para la fuente.")).toBeNull();
    await usuario.type(screen.getByLabelText("Dirección del feed"), "http://sitio.com/feed");
    await usuario.click(screen.getByRole("button", { name: "Agregar" }));
    expect(await screen.findByText("La dirección tiene que empezar con https://.")).toBeTruthy();
    expect(document.activeElement).toBe(screen.getByLabelText("Dirección del feed"));
  });

  it("muestra la ayuda de la dirección del feed", async () => {
    await abrir();
    expect(screen.getByText("Pegá la dirección del feed, no la de la página.")).toBeTruthy();
    expect(screen.getByLabelText("Dirección del feed").getAttribute("placeholder")).toBe(
      "https://ejemplo.com/feed",
    );
  });

  it("al agregar bien: vacía los campos y avisa en línea que queda inactiva", async () => {
    const { usuario } = await abrir();
    const posts: unknown[] = [];
    servidorMsw.use(
      http.post("*/api/v1/observatorio/fuentes", async ({ request }) => {
        posts.push(await request.json());
        return HttpResponse.json(fuente({ id: "nueva", nombre: "Mi fuente", propia: true }), {
          status: 201,
        });
      }),
    );
    await usuario.type(screen.getByLabelText("Nombre"), "Mi fuente");
    await usuario.type(screen.getByLabelText("Dirección del feed"), "https://sitio.com/feed.xml");
    await usuario.keyboard("{Enter}");
    expect(
      await screen.findByText(
        "Fuente agregada: Mi fuente. Leímos su feed y anda bien. Queda inactiva hasta que la actives.",
      ),
    ).toBeTruthy();
    expect(posts).toEqual([
      { nombre: "Mi fuente", url: "https://sitio.com/feed.xml", ambito: "nacional", idioma: "es" },
    ]);
    expect((screen.getByLabelText("Nombre") as HTMLInputElement).value).toBe("");
    expect((screen.getByLabelText("Dirección del feed") as HTMLInputElement).value).toBe("");
  });

  it("mientras revisa: botón «Revisando…», formulario ocupado y campos de solo lectura", async () => {
    const { usuario } = await abrir();
    let liberar: () => void = () => undefined;
    const espera = new Promise<void>((r) => {
      liberar = r;
    });
    servidorMsw.use(
      http.post("*/api/v1/observatorio/fuentes", async () => {
        await espera;
        return HttpResponse.json(fuente({ id: "n", nombre: "N" }), { status: 201 });
      }),
    );
    await usuario.type(screen.getByLabelText("Nombre"), "N");
    await usuario.type(screen.getByLabelText("Dirección del feed"), "https://a.com/feed");
    await usuario.click(screen.getByRole("button", { name: "Agregar" }));
    const boton = await screen.findByRole("button", { name: "Revisando…" });
    expect(boton.getAttribute("aria-busy")).toBe("true");
    expect(screen.getByText("Revisando que sea un feed. Puede tardar unos segundos.")).toBeTruthy();
    expect(screen.getByLabelText("Nombre").hasAttribute("readonly")).toBe(true);
    expect(boton.closest("form")?.getAttribute("aria-busy")).toBe("true");
    liberar();
    await screen.findByText(/Fuente agregada: N\./);
  });

  describe("cuando la dirección es una página, no un feed", () => {
    function candidatos(n: number) {
      return Array.from({ length: n }, (_, i) => ({
        url: `https://sitio.com/feeds/seccion${i}.xml`,
        titulo: i === 0 ? "Economía" : null,
      }));
    }

    async function enviarPagina(n: number) {
      const ctx = await abrir();
      const posts = vi.fn();
      servidorMsw.use(
        http.post("*/api/v1/observatorio/fuentes", () => {
          posts();
          return problema(
            "observatorio_fuente_no_es_feed",
            422,
            "Esa dirección es una página y no un feed.",
            { candidatos: candidatos(n) },
          );
        }),
      );
      await ctx.usuario.type(screen.getByLabelText("Nombre"), "Sitio");
      await ctx.usuario.type(screen.getByLabelText("Dirección del feed"), "https://sitio.com/");
      await ctx.usuario.click(screen.getByRole("button", { name: "Agregar" }));
      await screen.findByText("Esa dirección es una página, no un feed.");
      return { ...ctx, posts };
    }

    it("lista los candidatos con título o último tramo de la ruta", async () => {
      await enviarPagina(2);
      expect(
        screen.getByRole("heading", { level: 3, name: "Direcciones que parecen feeds" }),
      ).toBeTruthy();
      expect(screen.getByText("Economía")).toBeTruthy();
      expect(screen.getByText("seccion1.xml")).toBeTruthy();
      expect(screen.getByText("https://sitio.com/feeds/seccion1.xml")).toBeTruthy();
      expect(screen.getByRole("button", { name: "Usar este: Economía" }).textContent).toContain(
        "Usar este",
      );
    });

    it("«Usar este» carga la dirección, NO envía y deja el foco en «Agregar»", async () => {
      const { usuario, posts } = await enviarPagina(2);
      expect(posts).toHaveBeenCalledTimes(1);
      await usuario.click(screen.getByRole("button", { name: "Usar este: Economía" }));
      expect((screen.getByLabelText("Dirección del feed") as HTMLInputElement).value).toBe(
        "https://sitio.com/feeds/seccion0.xml",
      );
      expect(posts).toHaveBeenCalledTimes(1);
      expect(document.activeElement).toBe(screen.getByRole("button", { name: "Agregar" }));
      expect(screen.getByText("Dirección cargada. Tocá Agregar para revisarla.")).toBeTruthy();
      expect(screen.queryByText("Direcciones que parecen feeds")).toBeNull();
      expect(screen.queryByText("Esa dirección es una página, no un feed.")).toBeNull();
    });

    it("corta la lista en 10 aunque el servidor mande más", async () => {
      await enviarPagina(14);
      expect(screen.getAllByRole("button", { name: /^Usar este/ })).toHaveLength(10);
    });

    it("con cero candidatos explica qué buscar en el sitio", async () => {
      await enviarPagina(0);
      expect(
        screen.getByText(/No encontramos ninguna dirección de feed en esa página\./),
      ).toBeTruthy();
      expect(screen.queryByRole("button", { name: /^Usar este/ })).toBeNull();
    });

    it("si se edita la dirección, la lista de candidatos se borra", async () => {
      const { usuario } = await enviarPagina(2);
      await usuario.type(screen.getByLabelText("Dirección del feed"), "x");
      expect(screen.queryByText("Direcciones que parecen feeds")).toBeNull();
    });
  });

  it("si no se pudo leer, muestra el motivo del servidor y aclara que no se guardó nada", async () => {
    const { usuario } = await abrir();
    servidorMsw.use(
      http.post("*/api/v1/observatorio/fuentes", () =>
        problema("observatorio_fuente_no_legible", 422, "El sitio no respondió a tiempo."),
      ),
    );
    await usuario.type(screen.getByLabelText("Nombre"), "Sitio");
    await usuario.type(screen.getByLabelText("Dirección del feed"), "https://sitio.com/feed");
    await usuario.click(screen.getByRole("button", { name: "Agregar" }));
    const alerta = await screen.findByRole("alert");
    expect(within(alerta).getByText("No pudimos leer esa dirección")).toBeTruthy();
    expect(
      within(alerta).getByText("El sitio no respondió a tiempo. No se guardó nada."),
    ).toBeTruthy();
  });

  it("si la app no responde, ofrece «Reintentar» que vuelve a enviar", async () => {
    const { usuario } = await abrir();
    let intentos = 0;
    servidorMsw.use(
      http.post("*/api/v1/observatorio/fuentes", () => {
        intentos += 1;
        if (intentos === 1) return HttpResponse.error();
        return HttpResponse.json(fuente({ id: "n", nombre: "Sitio" }), { status: 201 });
      }),
    );
    await usuario.type(screen.getByLabelText("Nombre"), "Sitio");
    await usuario.type(screen.getByLabelText("Dirección del feed"), "https://sitio.com/feed");
    await usuario.click(screen.getByRole("button", { name: "Agregar" }));
    expect(await screen.findByText("No pudimos comunicarnos con Inversor")).toBeTruthy();
    await usuario.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByText(/Fuente agregada: Sitio\./)).toBeTruthy();
    expect(intentos).toBe(2);
  });

  it("ante una dirección duplicada o inválida usa el mensaje del servidor", async () => {
    const { usuario } = await abrir();
    servidorMsw.use(
      http.post("*/api/v1/observatorio/fuentes", () =>
        problema(
          "observatorio_fuente_invalida",
          422,
          "Esa dirección ya está en la lista de fuentes.",
        ),
      ),
    );
    await usuario.type(screen.getByLabelText("Nombre"), "Sitio");
    await usuario.type(screen.getByLabelText("Dirección del feed"), "https://sitio.com/feed");
    await usuario.click(screen.getByRole("button", { name: "Agregar" }));
    expect(
      await screen.findByText("Esa dirección ya está en la lista de fuentes. No se guardó nada."),
    ).toBeTruthy();
  });
});
