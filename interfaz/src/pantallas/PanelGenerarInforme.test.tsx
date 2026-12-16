import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { TrabajoEnCursoProvider } from "../funciones/trabajos";
import { servidorMsw } from "../pruebas/msw";
import { PanelGenerarInforme } from "./PanelGenerarInforme";

function renderPanel() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <TrabajoEnCursoProvider>
        <PanelGenerarInforme abierto alCerrar={() => {}} />
      </TrabajoEnCursoProvider>
    </QueryClientProvider>,
  );
}

const ESTADO_IA = {
  proveedores: [
    {
      proveedor: "gemini",
      activo: true,
      nivel: "free_tier",
      estado: "sin_clave",
      texto: "Falta clave",
      origen_clave: null,
      modelo_principal: "gemini-2.5-flash",
      modelo_economico: null,
    },
    {
      proveedor: "local",
      activo: false,
      nivel: "local",
      estado: "sin_conexion",
      texto: "Sin conexión",
      origen_clave: null,
      modelo_principal: null,
      modelo_economico: null,
    },
  ],
  rutas: {},
  respaldo_general: ["gemini", "local"],
  respaldo_puede_gastar: false,
  tope_mensual_usd: "10.00",
  gasto_mes_usd: "0.0000",
  boveda_vieja: "no_hay",
};

const ESTADO_LOCAL = {
  ollama_instalado: true,
  ollama_corriendo: true,
  ruta_ollama: "C:\\Ollama\\ollama.exe",
  carpeta_modelos: "C:\\Users\\test\\.ollama\\models",
  url_descarga_ollama: "https://ollama.com/download/windows",
  gpu: {
    tiene_nvidia: true,
    nombre: "NVIDIA GeForce RTX 4070 Ti SUPER",
    vram_mb: 16376,
    driver: "610.88",
    usar_gpu_recomendado: true,
  },
  usar_gpu_configurado: true,
  contexto_tokens: 16384,
  modelo_configurado: "llama3:8b",
  modelo_listo: false,
  modelos_instalados: ["llama3:8b", "gemma3:12b"],
  recomendados: [
    {
      id: "qwen3:14b",
      nombre: "Qwen 3 14B",
      orden: 1,
      tamano_gb: 9.3,
      contexto_tokens: 40960,
      vram_min_mb: 10240,
      licencia: "Apache 2.0",
      descripcion: "Mejor equilibrio para español y JSON.",
      instalado: false,
      cabe_en_gpu: true,
    },
    {
      id: "gemma3:12b",
      nombre: "Gemma 3 12B",
      orden: 2,
      tamano_gb: 8.1,
      contexto_tokens: 131072,
      vram_min_mb: 9216,
      licencia: "Gemma Open Weights",
      descripcion: "Rápido con 128K.",
      instalado: true,
      cabe_en_gpu: true,
    },
    {
      id: "deepseek-r1:14b",
      nombre: "DeepSeek-R1 14B",
      orden: 3,
      tamano_gb: 9.0,
      contexto_tokens: 131072,
      vram_min_mb: 10240,
      licencia: "MIT",
      descripcion: "Razonamiento paso a paso.",
      instalado: false,
      cabe_en_gpu: true,
    },
  ],
  actualizacion: {
    disponible: true,
    modelo_actual: "llama3:8b",
    modelo_sugerido: "qwen3:14b",
    motivo: "Tenés 'llama3:8b', podés actualizar gratis a 'qwen3:14b'.",
  },
  descarga: {
    en_curso: false,
    modelo: null,
    estado: "inactivo",
    porcentaje: 0,
    bytes_descargados: 0,
    bytes_totales: 0,
    detalle: null,
    error: null,
  },
};

describe("PanelGenerarInforme - IA Local", () => {
  it("muestra GPU NVIDIA, los 3 modelos gratuitos, aviso de actualización y dispara descarga/config", async () => {
    let payloadPreparar: Record<string, unknown> | null = null;
    servidorMsw.use(
      http.get("*/api/v1/ia", () => HttpResponse.json(ESTADO_IA)),
      http.get("*/api/v1/ia/local/estado", () => HttpResponse.json(ESTADO_LOCAL)),
      http.post("*/api/v1/ia/local/preparar", async ({ request }) => {
        payloadPreparar = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({
          ...ESTADO_LOCAL,
          descarga: {
            en_curso: true,
            modelo: String(payloadPreparar.modelo ?? "qwen3:14b"),
            estado: "descargando",
            porcentaje: 25,
            bytes_descargados: 250,
            bytes_totales: 1000,
            detalle: "downloading",
            error: null,
          },
        });
      }),
    );

    renderPanel();

    await userEvent.click(await screen.findByText("Sumar análisis con IA"));
    await userEvent.click(await screen.findByText(/Servidor local \(Ollama\)/));

    expect(await screen.findByText(/GPU NVIDIA: NVIDIA GeForce RTX 4070 Ti SUPER/)).toBeTruthy();
    expect(screen.getByText(/Qwen 3 14B \(qwen3:14b\)/)).toBeTruthy();
    expect(screen.getByText(/Gemma 3 12B \(gemma3:12b\)/)).toBeTruthy();
    expect(screen.getByText(/DeepSeek-R1 14B \(deepseek-r1:14b\)/)).toBeTruthy();
    expect(screen.getByText("Hay un modelo gratuito superior recomendado")).toBeTruthy();

    // Al estar gemma3:12b ya instalado, inicialmente queda preseleccionado o se puede elegir qwen3:14b
    await userEvent.click(screen.getByText(/Qwen 3 14B \(qwen3:14b\)/));
    const btnDesc = await screen.findByRole("button", { name: "Descargar y configurar qwen3:14b" });
    await userEvent.click(btnDesc);

    expect(payloadPreparar).toEqual({
      modelo: "qwen3:14b",
      usar_gpu: true,
      contexto_tokens: 16384,
    });
  });
});
