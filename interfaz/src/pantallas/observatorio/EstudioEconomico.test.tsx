import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../../pruebas/msw";
import { EstudioEconomico } from "./EstudioEconomico";

const mecanismo = {
  causa: "La tasa real positiva encarece el crédito.",
  efecto: "Se enfría la demanda y cede la presión sobre los precios.",
  canal: "tasas",
  evidencia: ["BADLAR 52,3 % TNA"],
};

const contenido = {
  fecha: "2026-12-18",
  estado: "ok",
  modulos: [
    {
      id: "M3",
      nombre: "Monetario y tasas",
      estado: "ok",
      contenido: {
        modulo: "M3",
        titulo: "Monetario y tasas",
        tendencia: "mejora",
        conviccion: "media",
        diagnostico: "La BADLAR está en 52,3 % TNA y la tasa real es positiva.",
        mecanismos: [mecanismo, mecanismo],
        riesgos: ["Un salto del dólar licuaría el rendimiento real."],
        que_cambiaria_el_cuadro: ["Una aceleración de la inflación mensual."],
        brechas_de_datos: ["No hay datos fiscales."],
      },
      controles: { marcas_citadas: 7, frases_vacias: 0, avisos: [] },
    },
    {
      id: "M5",
      nombre: "Fiscal y deuda soberana",
      estado: "fallido",
      contenido: null,
      controles: null,
    },
  ],
  sintesis: {
    tesis_central: "La desinflación avanza con actividad frágil.",
    interacciones: [mecanismo, mecanismo],
    escenarios: [
      {
        nombre: "adverso",
        verosimilitud: "poco_probable",
        narrativa: "Un salto cambiario.",
        disparadores: ["Brecha"],
      },
      {
        nombre: "base",
        verosimilitud: "mas_probable",
        narrativa: "Desinflación gradual.",
        disparadores: ["REM"],
      },
      {
        nombre: "favorable",
        verosimilitud: "posible",
        narrativa: "Entran capitales.",
        disparadores: ["Riesgo país"],
      },
    ],
    por_clase: [
      {
        clase: "pesos",
        h3: "favorece",
        h6: "neutral",
        h12: "incierto",
        motivo: "Tasa real positiva.",
      },
    ],
    que_vigilar: ["Reservas"],
    limites: ["Faltan datos fiscales."],
  },
  revision: {
    veredicto: "observar",
    objeciones: [{ modulo: "M2", tipo: "evidencia", detalle: "Falta el REM." }],
  },
  avisos: ["M5 (Fiscal): no se pudo completar."],
  metricas: {
    modulos_ok: 7,
    marcas_citadas: 40,
    marcas_por_modulo: 5.7,
    frases_vacias: 0,
    avisos: 1,
  },
  proveedores: [{ proveedor: "local", modelo: "qwen3:14b" }],
};

function montar(estudio: unknown) {
  servidorMsw.use(http.get("*/api/v1/observatorio/estudio", () => HttpResponse.json({ estudio })));
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const alRehacer = vi.fn();
  render(
    <QueryClientProvider client={qc}>
      <EstudioEconomico alHacerEstudio={alRehacer} />
    </QueryClientProvider>,
  );
  return { alRehacer };
}

describe("EstudioEconomico", () => {
  it("sin estudio invita a hacerlo", async () => {
    const { alRehacer } = montar(null);
    fireEvent.click(await screen.findByRole("button", { name: "Hacer el estudio" }));
    expect(alRehacer).toHaveBeenCalled();
  });

  it("muestra la tesis, los escenarios en orden y las clases", async () => {
    montar({
      id: 3,
      fecha: "2026-12-18",
      estado: "ok",
      version: "1",
      costo_usd: "0",
      creado: "x",
      contenido,
    });
    expect(await screen.findByText(/La desinflación avanza con actividad frágil/)).toBeTruthy();
    const nombres = screen.getAllByTestId("escenario").map((n) => n.getAttribute("data-nombre"));
    expect(nombres).toEqual(["base", "favorable", "adverso"]);
    expect(screen.getAllByText("Más probable")).toHaveLength(1);
    expect(screen.getByText(/Tasa real positiva/)).toBeTruthy();
  });

  it("muestra cada módulo, marca el que falló y los avisos de calidad", async () => {
    montar({
      id: 3,
      fecha: "2026-12-18",
      estado: "parcial",
      version: "1",
      costo_usd: "0",
      creado: "x",
      contenido,
    });
    expect(await screen.findByText(/Monetario y tasas/)).toBeTruthy();
    expect(screen.getByText(/La BADLAR está en 52,3 % TNA/)).toBeTruthy();
    expect(screen.getAllByText(/no se pudo completar/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Falta el REM/)).toBeTruthy();
    expect(screen.getByText(/qwen3:14b/)).toBeTruthy();
  });

  it("no usa HTML crudo para mostrar el texto de la IA", async () => {
    const malo = structuredClone(contenido);
    malo.sintesis.tesis_central = "<img src=x onerror=alert(1)> tesis";
    montar({
      id: 1,
      fecha: "2026-12-18",
      estado: "ok",
      version: "1",
      costo_usd: "0",
      creado: "x",
      contenido: malo,
    });
    await waitFor(() => expect(screen.getByText(/<img src=x/)).toBeTruthy());
    expect(document.querySelector("img[src='x']")).toBeNull();
  });
});
