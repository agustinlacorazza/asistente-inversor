import {
  createMemoryHistory,
  createRootRoute,
  createRouter,
  RouterProvider,
} from "@tanstack/react-router";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { GraficoLineas } from "../graficos";
import {
  BarraAsignacion,
  Cifra,
  EstadoProveedorIA,
  KpiCard,
  LineaTiempoIA,
  RegistroActividad,
  SeccionInforme,
  TarjetaProgreso,
  type LineaActividad,
} from "./index";

describe("componentes de dominio y gráficos D3", () => {
  it("RegistroActividad virtualiza 10.000 líneas y filtra por texto", async () => {
    const user = userEvent.setup();
    const lineas: LineaActividad[] = Array.from({ length: 10_000 }, (_, i) => ({
      id: `ev-${i}`,
      hora: "12:00:00",
      nivel: i % 50 === 0 ? "aviso" : "info",
      paso: i % 2 === 0 ? "descarga" : "calculo",
      mensaje: `Evento sintético número ${i}`,
    }));

    const { container } = render(<RegistroActividad lineas={lineas} />);
    expect(screen.getByText("Mostrando 10000 de 10000 eventos")).toBeTruthy();
    const nodosRenderizados = container.querySelectorAll("[role='log'] > div > div");
    expect(nodosRenderizados.length).toBeLessThan(60);

    await user.type(screen.getByLabelText("Filtrar mensajes"), "9999");
    expect(screen.getByText("Mostrando 1 de 10000 eventos")).toBeTruthy();
  });

  it("EstadoProveedorIA nunca conserva la clave en el DOM luego de enviarla", async () => {
    const user = userEvent.setup();
    const alGuardarClave = vi.fn().mockResolvedValue(undefined);

    render(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "gemini",
          activo: true,
          nivel: "free_tier",
          estado: "sin_clave",
          texto: "Sin clave",
          origen_clave: null,
          modelo_principal: "gemini-2.5-flash",
          modelo_economico: "gemini-2.5-flash-lite",
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        alGuardarConfig={vi.fn().mockResolvedValue(undefined)}
        alGuardarClave={alGuardarClave}
        alProbarConexion={vi.fn().mockResolvedValue(undefined)}
        alProbarGeneracion={vi.fn().mockResolvedValue(undefined)}
        alBorrarClave={vi.fn().mockResolvedValue(undefined)}
      />,
    );

    const input = screen.getByLabelText("Pegar clave de API (Google Gemini)") as HTMLInputElement;
    await user.type(input, "AIza-secreto-de-prueba-12345");
    await user.click(screen.getByRole("button", { name: "Probar y guardar" }));

    expect(alGuardarClave).toHaveBeenCalledWith("AIza-secreto-de-prueba-12345");
    expect(input.value).toBe("");
    expect(document.body.textContent ?? "").not.toContain("AIza-secreto-de-prueba-12345");
    expect(input.getAttribute("value")).toBe("");
  });

  it("EstadoProveedorIA expone botón Actualizar modelos cuando tiene callback y clave", async () => {
    const user = userEvent.setup();
    const alActualizarModelos = vi.fn().mockResolvedValue(undefined);

    render(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "gemini",
          activo: true,
          nivel: "paid_tier",
          estado: "listo",
          texto: "Listo",
          origen_clave: "almacen",
          modelo_principal: "gemini-3.8-flash",
          modelo_economico: null,
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        modelosDisponibles={["gemini-3.8-flash", "gemini-3.5-flash"]}
        alGuardarConfig={vi.fn().mockResolvedValue(undefined)}
        alGuardarClave={vi.fn().mockResolvedValue(undefined)}
        alProbarConexion={vi.fn().mockResolvedValue(undefined)}
        alProbarGeneracion={vi.fn().mockResolvedValue(undefined)}
        alBorrarClave={vi.fn().mockResolvedValue(undefined)}
        alActualizarModelos={alActualizarModelos}
      />,
    );

    await user.click(screen.getByRole("button", { name: "Actualizar modelos" }));
    expect(alActualizarModelos).toHaveBeenCalledTimes(1);
  });

  it("EstadoProveedorIA muestra el aviso de contexto de Ollama solo con el proveedor local activo", () => {
    const props = {
      alGuardarConfig: vi.fn().mockResolvedValue(undefined),
      alGuardarClave: vi.fn().mockResolvedValue(undefined),
      alProbarConexion: vi.fn().mockResolvedValue(undefined),
      alProbarGeneracion: vi.fn().mockResolvedValue(undefined),
      alBorrarClave: vi.fn().mockResolvedValue(undefined),
    };

    const { rerender } = render(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "local",
          activo: true,
          nivel: "free_tier",
          estado: "listo",
          texto: "Listo",
          origen_clave: null,
          modelo_principal: "qwen3:14b",
          modelo_economico: null,
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        {...props}
      />,
    );
    expect(screen.getByText(/OLLAMA_CONTEXT_LENGTH/)).toBeTruthy();

    rerender(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "local",
          activo: false,
          nivel: "free_tier",
          estado: "desactivado",
          texto: "Desactivado",
          origen_clave: null,
          modelo_principal: "qwen3:14b",
          modelo_economico: null,
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        {...props}
      />,
    );
    expect(screen.queryByText(/OLLAMA_CONTEXT_LENGTH/)).toBeNull();

    rerender(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "gemini",
          activo: true,
          nivel: "free_tier",
          estado: "sin_clave",
          texto: "Sin clave",
          origen_clave: null,
          modelo_principal: "gemini-2.5-flash",
          modelo_economico: null,
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        {...props}
      />,
    );
    expect(screen.queryByText(/OLLAMA_CONTEXT_LENGTH/)).toBeNull();
  });

  it("Cifra expone procedencia accesible y BarraAsignacion muestra pesos", () => {
    render(
      <>
        <Cifra
          etiqueta="Dólar CCL"
          valor={1200}
          formato="pesos"
          procedencia={{
            fuente: "dolarapi",
            referencia: "ccl",
            fecha_dato: "2026-12-08",
            obtenido: null,
            metodo: "directo",
          }}
        />
        <BarraAsignacion
          segmentos={[
            { clase: "mercado_amplio", peso: 0.6 },
            { clase: "dolares", peso: 0.4 },
          ]}
        />
      </>,
    );

    expect(screen.getByText("$ 1.200")).toBeTruthy();
    expect(screen.getByRole("button", { name: /Procedencia de Dólar CCL/ })).toBeTruthy();
    expect(screen.getByText("60%")).toBeTruthy();
  });

  it("GraficoLineas alterna a Ver como tabla", async () => {
    const user = userEvent.setup();
    render(
      <GraficoLineas
        titulo="Serie de prueba"
        series={[
          {
            id: "ccl",
            etiqueta: "CCL",
            puntos: [
              { fecha: "2026-12-01", valor: 1180 },
              { fecha: "2026-12-08", valor: 1200 },
            ],
          },
        ]}
      />,
    );

    await user.click(screen.getByRole("button", { name: "Ver como tabla" }));
    expect(screen.getByRole("table", { name: "Serie de prueba" })).toBeTruthy();
  });

  it("SeccionInforme renderiza visión parcial y propuesta con ajustes y contradice_tesis", () => {
    render(
      <>
        <SeccionInforme
          seccion={{
            seccion: "vision",
            estado: "parcial",
            intento: 1,
            contenido: {
              tesis: {
                panorama: {
                  nacional: "Panorama local resumido.",
                  internacional: "Contexto global calmo.",
                },
                ejes: [
                  {
                    eje: "AR-MON",
                    estado: "mejora",
                    conviccion: "alta",
                    lectura: "Menos tensión.",
                  },
                ],
                escenarios: [{ nombre: "base", verosimilitud: "mas_probable" }],
                autocritica: "Ajuste respecto al mes previo.",
              },
              revision: null,
            },
            fuentes: {},
            quitadas: 0,
          }}
        />
        <SeccionInforme
          seccion={{
            seccion: "propuesta",
            estado: "lista",
            intento: 1,
            contenido: {
              ajustes: [
                {
                  objetivo: "bonos_usd",
                  delta_pp_pedido: 0.02,
                  delta_pp_aplicado: 0.02,
                  motivo: "Spread atractivo.",
                  contradice_tesis: true,
                },
              ],
              razonamiento: ["Diversificación prudente."],
              riesgos: ["Volatilidad externa."],
              veredicto: "observar",
              objeciones: ["Revisar duración."],
              recortes: [],
            },
            fuentes: {},
            quitadas: 0,
          }}
        />
      </>,
    );

    expect(screen.getByText("Parcial")).toBeTruthy();
    expect(screen.getByText(/Panorama local resumido/)).toBeTruthy();
    expect(screen.getByRole("link", { name: /Ver detalle completo en Observatorio/ })).toBeTruthy();
    expect(screen.getByText("bonos_usd")).toBeTruthy();
    expect(screen.getByText("Contradice la tesis")).toBeTruthy();
    expect(screen.getByText("Observada")).toBeTruthy();
  });

  it("SeccionInforme incrustada no es una caja: sin borde ni fondo propios, con divisor y encabezado de nivel 3", () => {
    const { container } = render(
      <SeccionInforme
        incrustada
        seccion={{
          seccion: "que_vigilar",
          estado: "lista",
          intento: 1,
          contenido: { que_vigilar: ["Inflación de enero."] },
          fuentes: {},
          quitadas: 0,
        }}
      />,
    );
    const raiz = container.firstElementChild as HTMLElement;
    expect(raiz.className).toContain("border-t");
    expect(raiz.className).not.toMatch(/(^|\s)border(\s|$)/);
    expect(raiz.className).not.toContain("bg-superficie");
    expect(
      screen.getByRole("heading", { level: 3, name: "6. Qué vigilar el próximo mes" }),
    ).toBeTruthy();
  });

  it("KpiCard muestra Cifra, sparkline aria-hidden, s/d y edición inline con Enter/Escape", async () => {
    const user = userEvent.setup();
    const alConfirmar = vi.fn();

    const { container } = render(
      <>
        <KpiCard
          etiqueta="Aporte a invertir"
          valor={500_000}
          formato="pesos"
          decimales={0}
          contexto="Base mensual"
          serie={[100, 120, 140]}
          editable={{ alConfirmar }}
          procedencia={null}
        />
        <KpiCard etiqueta="Sin dato demo" valor={null} formato="porcentaje" procedencia={null} />
      </>,
    );

    expect(screen.getByText("$ 500.000")).toBeTruthy();
    expect(screen.getByText("Sin dato")).toBeTruthy();
    const svg = container.querySelector("svg");
    expect(svg?.getAttribute("aria-hidden")).toBe("true");

    await user.click(screen.getByRole("button", { name: /Editar Aporte a invertir/ }));
    const input = screen.getByLabelText("Aporte a invertir") as HTMLInputElement;
    await user.clear(input);
    await user.type(input, "750000{Enter}");
    expect(alConfirmar).toHaveBeenCalledWith(750_000);

    await user.click(screen.getByRole("button", { name: /Editar Aporte a invertir/ }));
    const input2 = screen.getByLabelText("Aporte a invertir");
    await user.clear(input2);
    await user.type(input2, "0{Escape}");
    expect(alConfirmar).toHaveBeenCalledTimes(1);
  });

  it("TarjetaProgreso permite minimizar a píldora y expandir", async () => {
    const user = userEvent.setup();
    const renderConRouter = (nodo: ReactNode) => {
      const rutaRaiz = createRootRoute({ component: () => <>{nodo}</> });
      const router = createRouter({
        routeTree: rutaRaiz,
        history: createMemoryHistory({ initialEntries: ["/"] }),
      });
      return render(<RouterProvider router={router} />);
    };
    renderConRouter(
      <TarjetaProgreso
        estado={{
          trabajoId: "t-1",
          titulo: "Generando informe",
          pasoActual: "descarga",
          hechos: 3,
          total: 8,
          ultimaLinea: "Bajando BCRA",
          ultimoLatidoMs: Date.now(),
          enCurso: true,
        }}
      />,
    );

    expect(await screen.findByText("Generando informe")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Minimizar progreso" }));
    expect(screen.getByText("Generando informe")).toBeTruthy();
    expect(screen.getByText("· 3 de 8")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Expandir progreso" }));
    expect(screen.getByText("Bajando BCRA")).toBeTruthy();
  });

  it("LineaTiempoIA muestra etapas ordenadas con duración real o estimada y progreso ponderado", () => {
    render(
      <LineaTiempoIA
        progresoPonderado={0.42}
        etiquetaEta="~5–7 min restantes"
        etiquetaRango="8 a 11 minutos"
        origen="calibrado"
        enCurso
        notaTransparencia="Calibrado con 12 ejecuciones previas."
        etapas={[
          {
            id: "observatorio_lectores",
            etiqueta: "Lectura del Observatorio",
            orden: 2,
            estado: "en_curso",
            pasos_hechos: 4,
            pasos_totales: 17,
            duracion_estimada_s: 340,
            duracion_real_ms: null,
          },
          {
            id: "planes",
            etiqueta: "Explicación de planes",
            orden: 1,
            estado: "hecha",
            pasos_hechos: 1,
            pasos_totales: 1,
            duracion_estimada_s: 28,
            duracion_real_ms: 24000,
          },
        ]}
      />,
    );

    expect(screen.getByText("Calibrado en tu equipo")).toBeTruthy();
    expect(screen.getByText("42%")).toBeTruthy();
    expect(screen.getByText("~5–7 min restantes")).toBeTruthy();
    expect(screen.getByText("1. Explicación de planes")).toBeTruthy();
    expect(screen.getByText("24 s real")).toBeTruthy();
    expect(screen.getByText("2. Lectura del Observatorio")).toBeTruthy();
    expect(screen.getByText("(4/17)")).toBeTruthy();
  });
});
