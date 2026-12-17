import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { TrabajoEnCursoProvider } from "../funciones/trabajos";
import { servidorMsw } from "../pruebas/msw";
import Observatorio from "./Observatorio";

vi.mock("../api/eventos", () => ({
  suscribirEventosTrabajo: () => () => {},
}));

function renderObservatorio() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <TrabajoEnCursoProvider>
        <Observatorio />
      </TrabajoEnCursoProvider>
    </QueryClientProvider>,
  );
}

const ESTADO_VACIO = {
  ultima_ingesta: null,
  ingesta_en_curso: false,
  fuentes_activas: 7,
  documentos_del_periodo: 0,
  tamano_mb: null,
  salud: {},
};

const TESIS_BASE = {
  id: 1,
  analisis_id: 1,
  corrida_id: 10,
  fecha: "2026-12-10T00:00:00-03:00",
  estado: "completa",
  panorama: {
    nacional: "Panorama nacional de prueba.",
    internacional: "Panorama mundial de prueba.",
  },
  ejes: [
    {
      eje: "dolar",
      estado: "mejora",
      conviccion: "alta",
      lectura: "El dólar financiero se estabilizó.",
      a_favor: [],
      en_contra: [],
      cambiaria_mi_vision: "Un salto del CCL.",
    },
  ],
  escenarios: [
    {
      nombre: "base",
      verosimilitud: "mas_probable",
      narrativa: "Continúa la desinflación gradual.",
      disparadores: [],
      implicancias: [],
    },
  ],
  senales: [],
  cambios_vs_anterior: [],
  incertidumbres: [],
  autocritica: "La lectura anterior subestimó la volatilidad.",
  hechos: [
    {
      codigo: "H1",
      eje: "dolar",
      afirmacion: "El BCRA compró dólares en el mercado oficial.",
      tipo: "dato",
      actores: ["BCRA"],
      efecto: { direccion: "positivo", sobre: "reservas" },
      confianza: "alta",
      fuentes_distintas: 2,
      citas: [
        {
          doc: "D0000000001",
          fuente: "BCRA",
          oficial: true,
          fecha: "2026-12-09",
          titulo: "Comunicado del BCRA",
          url: "https://www.bcra.gob.ar/comunicado",
          texto: "El Banco Central adquirió reservas por USD 100 millones.",
        },
      ],
    },
  ],
};

describe("pantalla Observatorio", () => {
  it("pestaña Hoy: estado vacío de noticias y Sin dato en última actualización", async () => {
    servidorMsw.use(
      http.get("*/api/v1/observatorio/estado", () => HttpResponse.json(ESTADO_VACIO)),
      http.get("*/api/v1/observatorio/historias", () => HttpResponse.json([])),
    );

    renderObservatorio();

    expect(await screen.findByText("Todavía no hay noticias")).toBeTruthy();
    expect(screen.getAllByText("Sin dato").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText("7")).toBeTruthy();
  });

  it("pestaña Visión de la IA: sin tesis todavía muestra el estado vacío", async () => {
    servidorMsw.use(
      http.get("*/api/v1/observatorio/estado", () => HttpResponse.json(ESTADO_VACIO)),
      http.get("*/api/v1/observatorio/historias", () => HttpResponse.json([])),
      http.get("*/api/v1/observatorio/tesis", () =>
        HttpResponse.json(
          {
            type: "about:blank",
            title: "Sin tesis",
            status: 404,
            codigo: "observatorio_sin_tesis",
          },
          { status: 404, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );

    renderObservatorio();
    await userEvent.click(screen.getByRole("tab", { name: "Visión de la IA" }));

    expect(await screen.findByText("Todavía no hay una lectura de la IA")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Generar análisis con IA" })).toBeTruthy();
  });

  it("pestaña Hoy: ante enfriamiento 429 ofrece Forzar actualización y envía completo=true", async () => {
    let completoEnviado: boolean | null = null;
    servidorMsw.use(
      http.get("*/api/v1/observatorio/estado", () => HttpResponse.json(ESTADO_VACIO)),
      http.get("*/api/v1/observatorio/historias", () => HttpResponse.json([])),
      http.post("*/api/v1/observatorio/ingesta", async ({ request }) => {
        const body = (await request.json()) as { completo?: boolean };
        if (!body.completo) {
          return HttpResponse.json(
            {
              type: "about:blank",
              title: "Actualización reciente",
              status: 429,
              detail: "Las noticias se actualizaron hace menos de 30 minutos.",
              codigo: "observatorio_ingesta_reciente",
            },
            { status: 429, headers: { "Content-Type": "application/problem+json" } },
          );
        }
        completoEnviado = true;
        return HttpResponse.json({ trabajo_id: "t-obs-forzado" }, { status: 202 });
      }),
    );

    renderObservatorio();
    await userEvent.click(await screen.findByRole("button", { name: "Actualizar noticias" }));
    const btnForzar = await screen.findByRole("button", { name: "Forzar actualización" });
    await userEvent.click(btnForzar);
    expect(completoEnviado).toBe(true);
  });

  it("pestaña Visión de la IA: abre la nota de hecho con su cita, fuente y enlace externo", async () => {
    servidorMsw.use(
      http.get("*/api/v1/observatorio/estado", () => HttpResponse.json(ESTADO_VACIO)),
      http.get("*/api/v1/observatorio/historias", () => HttpResponse.json([])),
      http.get("*/api/v1/observatorio/tesis", () => HttpResponse.json(TESIS_BASE)),
    );

    renderObservatorio();
    await userEvent.click(screen.getByRole("tab", { name: "Visión de la IA" }));

    expect(await screen.findByText(/El dólar financiero se estabilizó/)).toBeTruthy();
    expect(screen.getByText(/La lectura anterior subestimó la volatilidad/)).toBeTruthy();

    await userEvent.click(screen.getByText(/\[H1\]/));

    const dialogo = await screen.findByRole("dialog");
    expect(within(dialogo).getByText(/adquirió reservas por USD 100 millones/)).toBeTruthy();
    const enlace = within(dialogo).getByRole("link", { name: /Ver fuente/ });
    expect(enlace.getAttribute("href")).toBe("https://www.bcra.gob.ar/comunicado");
    expect(enlace.getAttribute("target")).toBe("_blank");
    expect(enlace.getAttribute("rel")).toBe("noopener noreferrer");
  });
});
