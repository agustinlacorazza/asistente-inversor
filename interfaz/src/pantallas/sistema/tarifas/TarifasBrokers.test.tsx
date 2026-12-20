import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { delay, http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../../../pruebas/msw";
import {
  BULL_ORIENTATIVA,
  IOL_USADA,
  PPI_VIEJA_RETENIDA,
  RESPUESTA_TARIFARIOS,
} from "./fixturesTarifas";
import { TarifasBrokers } from "./TarifasBrokers";
import type { RespuestaTarifarios } from "./tipos";

const URL_ESTADO = "*/api/v1/costos/tarifarios";
const URL_ACTUALIZAR = "*/api/v1/costos/tarifarios/actualizar";
const URL_CONFIRMAR = "*/api/v1/costos/tarifarios/:broker/confirmacion";

function montar(estado: RespuestaTarifarios = RESPUESTA_TARIFARIOS) {
  servidorMsw.use(http.get(URL_ESTADO, () => HttpResponse.json(estado)));
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const invalidar = vi.spyOn(qc, "invalidateQueries");
  render(
    <QueryClientProvider client={qc}>
      <TarifasBrokers />
    </QueryClientProvider>,
  );
  return { invalidar };
}

const fila = async (id: string) =>
  (await screen.findByRole("list", { name: "Tarifas por broker" })).querySelector(
    `[data-broker='${id}']`,
  ) as HTMLElement;

describe("Tarifas de brokers: el estado de cada uno", () => {
  it("cada estado lleva ícono y texto, no solo color", async () => {
    montar();
    const esperado: Array<[string, string]> = [
      ["iol", "Usada"],
      ["ppi", "Vieja"],
      ["bull", "Usada"],
      ["balanz", "No legible"],
      ["cocos", "No legible"],
      ["ieb", "No legible"],
    ];
    for (const [id, texto] of esperado) {
      const chip = within(await fila(id))
        .getAllByText(texto)[0]
        ?.closest("span.inline-flex") as HTMLElement;
      expect(chip, `${id}: ${texto}`).toBeTruthy();
      expect(chip.querySelector("svg"), `${id} lleva ícono`).toBeTruthy();
    }
  });

  it("sin lectura y vencida llevan su propio chip y el motivo, y nunca dicen «s/d»", async () => {
    montar({
      hoy: "2026-12-19",
      brokers: [
        {
          ...IOL_USADA,
          estado: "sin_lectura",
          tarifa: null,
          ultima_lectura: null,
          motivo: "todavía no se bajó ninguna tarifa",
        },
        {
          ...BULL_ORIENTATIVA,
          estado: "vencida",
          tarifa: null,
          motivo: "tarifa de hace 7 meses, volvé a bajarla",
        },
      ],
    });
    const iol = within(await fila("iol"));
    expect(iol.getByText("Sin lectura")).toBeTruthy();
    expect(iol.getByText(/Todavía no se bajó ninguna tarifa/)).toBeTruthy();
    const bull = within(await fila("bull"));
    expect(bull.getByText("Vencida")).toBeTruthy();
    expect(bull.getByText(/Sin dato: tarifa de hace 7 meses, volvé a bajarla/)).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/s\/d/);
  });

  it("muestra la fecha de la tarifa en dd/mm/aaaa y desde cuándo rige", async () => {
    montar();
    const iol = within(await fila("iol"));
    expect(iol.getByText(/Tarifa del 19\/12\/2026/)).toBeTruthy();
    expect(iol.getByText(/rige desde el 01\/11\/2026/)).toBeTruthy();
  });

  it("una tarifa vieja dice hace cuántos días y que puede haber cambiado, con sus avisos", async () => {
    montar();
    const ppi = within(await fila("ppi"));
    expect(ppi.getByText("Hace 45 días: puede haber cambiado.")).toBeTruthy();
    expect(ppi.getByText("La tarifa que se usa es de hace 45 días.")).toBeTruthy();
  });

  it("Bull dice que es orientativo", async () => {
    montar();
    expect(within(await fila("bull")).getByText(/Orientativo/)).toBeTruthy();
  });

  it("Balanz, Cocos e IEB dicen «Sin dato» con su motivo y no ofrecen nada para actualizar", async () => {
    montar();
    const casos: Array<[string, RegExp]> = [
      ["balanz", /no muestra sus tarifas de forma que podamos leerlas/],
      ["cocos", /no deja que un programa lea sus tarifas/],
      ["ieb", /están en un archivo PDF/],
    ];
    for (const [id, motivo] of casos) {
      const f = within(await fila(id));
      expect(f.getByText(/^Sin dato/)).toBeTruthy();
      expect(f.getByText(motivo)).toBeTruthy();
    }
  });
});

describe("Tarifas de brokers: lectura retenida y confirmar", () => {
  it("avisa que está retenida, muestra qué cambió y explica en una línea qué es confirmar", async () => {
    montar();
    const ppi = within(await fila("ppi"));
    expect(ppi.getByText("Retenida")).toBeTruthy();
    expect(ppi.getByText(/pasó de 0,5 % a 1,2 %/)).toBeTruthy();
    expect(ppi.getByText(/antes 0.5, ahora 1.2/)).toBeTruthy();
    expect(ppi.getByText(/Confirmar significa que revisaste la página del broker/)).toBeTruthy();
    expect(
      ppi.getByRole("button", {
        name: "Confirmar la tarifa retenida de Portfolio Personal Inversiones",
      }),
    ).toBeTruthy();
  });

  it("«Confirmar» manda el POST, avisa en línea y deja de mostrar lo retenido", async () => {
    const user = userEvent.setup();
    const pedidos: string[] = [];
    const { invalidar } = montar();
    const sinRetenida: RespuestaTarifarios = {
      ...RESPUESTA_TARIFARIOS,
      brokers: RESPUESTA_TARIFARIOS.brokers.map((b) =>
        b.broker === "ppi" ? { ...PPI_VIEJA_RETENIDA, retenida: null, estado: "usada" } : b,
      ),
    };
    servidorMsw.use(
      http.post(URL_CONFIRMAR, ({ params }) => {
        pedidos.push(String(params.broker));
        return HttpResponse.json({ broker: "ppi", confirmada: true, estado: sinRetenida });
      }),
    );
    await user.click(
      await screen.findByRole("button", {
        name: "Confirmar la tarifa retenida de Portfolio Personal Inversiones",
      }),
    );
    expect(
      await screen.findByText(
        "Confirmaste la tarifa de Portfolio Personal Inversiones: desde ahora se usa.",
      ),
    ).toBeTruthy();
    expect(pedidos).toEqual(["ppi"]);
    expect(within(await fila("ppi")).queryByText("Retenida")).toBeNull();
    expect(invalidar).toHaveBeenCalledWith({ queryKey: ["decidir", "contexto"] });
  });

  it("si ya no hay nada para confirmar (409) lo dice y vuelve a leer el estado", async () => {
    const user = userEvent.setup();
    montar();
    servidorMsw.use(
      http.post(URL_CONFIRMAR, () =>
        HttpResponse.json(
          {
            type: "about:blank",
            title: "No hay una tarifa retenida para confirmar",
            status: 409,
            detail: "Este broker no tiene una tarifa retenida.",
            codigo: "estado_invalido",
          },
          { status: 409 },
        ),
      ),
    );
    await user.click(
      await screen.findByRole("button", {
        name: "Confirmar la tarifa retenida de Portfolio Personal Inversiones",
      }),
    );
    expect(
      await screen.findByText(
        "Portfolio Personal Inversiones ya no tiene una tarifa pendiente de confirmar.",
      ),
    ).toBeTruthy();
  });

  it("si falla el pedido muestra el error en una alerta", async () => {
    const user = userEvent.setup();
    montar();
    servidorMsw.use(
      http.post(URL_CONFIRMAR, () =>
        HttpResponse.json(
          { codigo: "interno", title: "Falló", detail: "x", status: 500 },
          { status: 500 },
        ),
      ),
    );
    await user.click(
      await screen.findByRole("button", {
        name: "Confirmar la tarifa retenida de Portfolio Personal Inversiones",
      }),
    );
    const alerta = await screen.findByRole("alert");
    expect(alerta.textContent).toContain(
      "No pudimos confirmar la tarifa de Portfolio Personal Inversiones",
    );
  });

  it("una lectura que no se puede confirmar deja el botón deshabilitado con su motivo", async () => {
    const estado: RespuestaTarifarios = {
      ...RESPUESTA_TARIFARIOS,
      brokers: RESPUESTA_TARIFARIOS.brokers.map((b) =>
        b.broker === "ppi" && b.retenida
          ? { ...b, retenida: { ...b.retenida, confirmable: false } }
          : b,
      ),
    };
    montar(estado);
    const boton = await screen.findByRole("button", {
      name: "Confirmar la tarifa retenida de Portfolio Personal Inversiones",
    });
    expect(boton.getAttribute("aria-disabled")).toBe("true");
    expect(
      screen.getByText("Esta lectura no se puede confirmar. Volvé a buscar las tarifas más tarde."),
    ).toBeTruthy();
  });
});

describe("Tarifas de brokers: «Actualizar tarifas»", () => {
  const resultados = [
    {
      broker: "iol",
      nombre: "InvertirOnline",
      lectura: "ok",
      validacion: "valida",
      mensaje: null,
      se_usa: true,
    },
    {
      broker: "ppi",
      nombre: "Portfolio Personal Inversiones",
      lectura: "ok",
      validacion: "retenida_cambio",
      mensaje: null,
      se_usa: false,
    },
    {
      broker: "bull",
      nombre: "Bull Market Brokers",
      lectura: "sin_dato",
      validacion: "sin_dato",
      mensaje: "no pudimos leer la página",
      se_usa: false,
    },
  ];

  it("mientras busca el botón dice «Buscando…» y queda ocupado; después cuenta el resultado en línea", async () => {
    const user = userEvent.setup();
    const cuerpos: unknown[] = [];
    montar();
    servidorMsw.use(
      http.post(URL_ACTUALIZAR, async ({ request }) => {
        cuerpos.push(await request.text());
        await delay(150);
        return HttpResponse.json({ resultados, estado: RESPUESTA_TARIFARIOS });
      }),
    );
    await user.click(await screen.findByRole("button", { name: "Actualizar tarifas" }));
    const buscando = await screen.findByRole("button", { name: "Buscando…" });
    expect(buscando.getAttribute("aria-busy")).toBe("true");
    const estado = screen.getByRole("status", { name: "Resultado de la búsqueda de tarifas" });
    expect(estado.textContent).toContain("Buscando las tarifas de los brokers…");

    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Actualizar tarifas" })).toBeTruthy(),
    );
    const final = screen.getByRole("status", { name: "Resultado de la búsqueda de tarifas" });
    expect(within(final).getByText("InvertirOnline: tarifa al día.")).toBeTruthy();
    expect(
      within(final).getByText(
        /Portfolio Personal Inversiones: la lectura cambió mucho y quedó retenida/,
      ),
    ).toBeTruthy();
    expect(
      within(final).getByText(
        "Bull Market Brokers: no pudimos leer la página; se sigue usando la última tarifa guardada.",
      ),
    ).toBeTruthy();
    expect(cuerpos).toHaveLength(1);
  });

  it("refresca el estado con lo que devuelve el servidor y le avisa a «Decidir hoy»", async () => {
    const user = userEvent.setup();
    const { invalidar } = montar();
    const nuevo: RespuestaTarifarios = {
      ...RESPUESTA_TARIFARIOS,
      brokers: RESPUESTA_TARIFARIOS.brokers.map((b) =>
        b.broker === "iol" && b.tarifa
          ? { ...b, tarifa: { ...b.tarifa, fecha_lectura: "2026-12-20" } }
          : b,
      ),
    };
    servidorMsw.use(
      http.post(URL_ACTUALIZAR, () => HttpResponse.json({ resultados, estado: nuevo })),
    );
    await user.click(await screen.findByRole("button", { name: "Actualizar tarifas" }));
    expect(await within(await fila("iol")).findByText(/Tarifa del 20\/12\/2026/)).toBeTruthy();
    expect(invalidar).toHaveBeenCalledWith({ queryKey: ["decidir", "contexto"] });
  });

  it("si falla avisa con una alerta y deja volver a probar", async () => {
    const user = userEvent.setup();
    montar();
    servidorMsw.use(
      http.post(URL_ACTUALIZAR, () =>
        HttpResponse.json(
          { codigo: "interno", title: "Falló", detail: "x", status: 500 },
          { status: 500 },
        ),
      ),
    );
    await user.click(await screen.findByRole("button", { name: "Actualizar tarifas" }));
    const alerta = await screen.findByRole("alert");
    expect(alerta.textContent).toContain("No pudimos actualizar las tarifas");
    expect(
      screen.getByRole("button", { name: "Actualizar tarifas" }).hasAttribute("disabled"),
    ).toBe(false);
  });

  it("si ningún broker se puede leer, el botón está deshabilitado y dice por qué", async () => {
    montar({
      hoy: "2026-12-19",
      brokers: RESPUESTA_TARIFARIOS.brokers.filter((b) => !b.legible),
    });
    await screen.findByRole("button", { name: "Actualizar tarifas" });
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: "Actualizar tarifas" }).getAttribute("aria-disabled"),
      ).toBe("true"),
    );
    expect(screen.getByText("Ningún broker se puede leer de forma automática.")).toBeTruthy();
  });
});

describe("Tarifas de brokers: carga y errores", () => {
  it("si no carga muestra el error con «Reintentar»", async () => {
    const user = userEvent.setup();
    servidorMsw.use(
      http.get(URL_ESTADO, () =>
        HttpResponse.json(
          { codigo: "interno", title: "Falló", detail: "x", status: 500 },
          { status: 500 },
        ),
      ),
    );
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <TarifasBrokers />
      </QueryClientProvider>,
    );
    expect(await screen.findByText("No pudimos cargar las tarifas de los brokers.")).toBeTruthy();
    servidorMsw.use(http.get(URL_ESTADO, () => HttpResponse.json(RESPUESTA_TARIFARIOS)));
    await user.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await fila("iol")).toBeTruthy();
  });
});
