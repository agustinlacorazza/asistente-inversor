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

const ESTADO_LOCAL_GPU = {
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
  perfil_hardware: "gpu_alta",
  etiqueta_perfil: "GPU NVIDIA 16 GB VRAM",
  ram_total_gb: 32,
  cpu_nucleos: 16,
  contexto_recomendado: 16384,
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
      perfil: "gpu_alta",
      ram_min_gb: 16,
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
      perfil: "gpu_alta",
      ram_min_gb: 16,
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
      perfil: "gpu_alta",
      ram_min_gb: 16,
    },
  ],
  catalogo_completo: [],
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
    etapa: "inactivo",
    paso_actual: 0,
    pasos_totales: 0,
    porcentaje: 0,
    bytes_descargados: 0,
    bytes_totales: 0,
    detalle: null,
    error: null,
  },
};

const ESTADO_LOCAL_CPU = {
  ollama_instalado: false,
  ollama_corriendo: false,
  ruta_ollama: null,
  carpeta_modelos: "C:\\Users\\test\\.ollama\\models",
  url_descarga_ollama: "https://ollama.com/download/windows",
  gpu: {
    tiene_nvidia: false,
    nombre: null,
    vram_mb: null,
    driver: null,
    usar_gpu_recomendado: false,
  },
  perfil_hardware: "cpu_estandar",
  etiqueta_perfil: "Modo CPU (12 hilos CPU · 16 GB RAM)",
  ram_total_gb: 16,
  cpu_nucleos: 12,
  contexto_recomendado: 8192,
  usar_gpu_configurado: false,
  contexto_tokens: 8192,
  modelo_configurado: null,
  modelo_listo: false,
  modelos_instalados: [],
  recomendados: [
    {
      id: "qwen3:8b",
      nombre: "Qwen 3 8B",
      orden: 1,
      tamano_gb: 5.2,
      contexto_tokens: 40960,
      vram_min_mb: 0,
      licencia: "Apache 2.0",
      descripcion: "Mejor calidad para notebooks i7 con 16 GB de RAM.",
      instalado: false,
      cabe_en_gpu: true,
      perfil: "cpu_estandar",
      ram_min_gb: 12,
    },
    {
      id: "gemma3:4b",
      nombre: "Gemma 3 4B",
      orden: 2,
      tamano_gb: 3.3,
      contexto_tokens: 131072,
      vram_min_mb: 0,
      licencia: "Gemma Open Weights",
      descripcion: "Rápido en CPU y liviano.",
      instalado: false,
      cabe_en_gpu: true,
      perfil: "cpu_estandar",
      ram_min_gb: 8,
    },
    {
      id: "qwen3:4b",
      nombre: "Qwen 3 4B",
      orden: 3,
      tamano_gb: 2.6,
      contexto_tokens: 40960,
      vram_min_mb: 0,
      licencia: "Apache 2.0",
      descripcion: "Ultraliviano para segundo plano.",
      instalado: false,
      cabe_en_gpu: true,
      perfil: "cpu_estandar",
      ram_min_gb: 6,
    },
  ],
  catalogo_completo: [],
  actualizacion: {
    disponible: false,
    modelo_actual: null,
    modelo_sugerido: "qwen3:8b",
    motivo: null,
  },
  descarga: {
    en_curso: false,
    modelo: null,
    estado: "inactivo",
    etapa: "inactivo",
    paso_actual: 0,
    pasos_totales: 0,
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
      http.get("*/api/v1/ia/local/estado", () => HttpResponse.json(ESTADO_LOCAL_GPU)),
      http.post("*/api/v1/ia/local/preparar", async ({ request }) => {
        payloadPreparar = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({
          ...ESTADO_LOCAL_GPU,
          descarga: {
            en_curso: true,
            modelo: String(payloadPreparar.modelo ?? "qwen3:14b"),
            estado: "descargando",
            etapa: "descargando_modelo",
            paso_actual: 1,
            pasos_totales: 2,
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

    await userEvent.click(screen.getByText(/Qwen 3 14B \(qwen3:14b\)/));
    const btnDesc = await screen.findByRole("button", { name: "Descargar y configurar qwen3:14b" });
    await userEvent.click(btnDesc);

    expect(payloadPreparar).toEqual({
      modelo: "qwen3:14b",
      usar_gpu: true,
      contexto_tokens: 16384,
      instalar_ollama_auto: true,
    });
  });

  it("detecta notebook sin GPU, ofrece modelos CPU 4B/8B e instala Ollama automático en 1 clic con barra por pasos", async () => {
    let payloadCpu: Record<string, unknown> | null = null;
    const estadoEnCurso = {
      ...ESTADO_LOCAL_CPU,
      descarga: {
        en_curso: true,
        modelo: "qwen3:8b",
        estado: "descargando",
        etapa: "descargando_ollama",
        paso_actual: 1,
        pasos_totales: 4,
        porcentaje: 18,
        bytes_descargados: 180 * 1024 * 1024,
        bytes_totales: 1000 * 1024 * 1024,
        detalle: "Descargando instalador oficial de Ollama...",
        error: null,
      },
    };
    let preparado = false;

    servidorMsw.use(
      http.get("*/api/v1/ia", () => HttpResponse.json(ESTADO_IA)),
      http.get("*/api/v1/ia/local/estado", () =>
        HttpResponse.json(preparado ? estadoEnCurso : ESTADO_LOCAL_CPU),
      ),
      http.post("*/api/v1/ia/local/preparar", async ({ request }) => {
        payloadCpu = (await request.json()) as Record<string, unknown>;
        preparado = true;
        return HttpResponse.json(estadoEnCurso);
      }),
    );

    renderPanel();

    await userEvent.click(await screen.findByText("Sumar análisis con IA"));
    await userEvent.click(await screen.findByText(/Servidor local \(Ollama\)/));

    expect(await screen.findByText("Modo CPU (12 hilos CPU · 16 GB RAM)")).toBeTruthy();
    expect(screen.getByText(/Qwen 3 8B \(qwen3:8b\)/)).toBeTruthy();
    expect(screen.getByText(/Gemma 3 4B \(gemma3:4b\)/)).toBeTruthy();
    expect(screen.getByText(/Qwen 3 4B \(qwen3:4b\)/)).toBeTruthy();

    const btnAuto = await screen.findByRole("button", {
      name: "Instalar Ollama y descargar qwen3:8b",
    });
    await userEvent.click(btnAuto);

    expect(payloadCpu).toEqual({
      modelo: "qwen3:8b",
      usar_gpu: false,
      contexto_tokens: 8192,
      instalar_ollama_auto: true,
    });
    expect(await screen.findByRole("progressbar")).toBeTruthy();
    expect(screen.getByText(/Paso 1 de 4 · Descargando instalador oficial de Ollama/)).toBeTruthy();
  });

  it("muestra banda estimada pre-corrida, advertencia sin GPU y nota de razonamiento al elegir IA", async () => {
    servidorMsw.use(
      http.get("*/api/v1/ia", () => HttpResponse.json(ESTADO_IA)),
      http.get("*/api/v1/ia/local/estado", () => HttpResponse.json(ESTADO_LOCAL_CPU)),
      http.get("*/api/v1/ia/estimacion", () =>
        HttpResponse.json({
          proveedor: "local",
          modelo: "qwen3:14b",
          perfil_hardware: "cpu_estandar",
          es_local: true,
          es_modelo_razonador: true,
          paralelismo: 1,
          p50_segundos: 1200,
          p85_segundos: 1800,
          etiqueta_rango: "20 a 30 minutos",
          origen: "prior_hardware",
          muestras_equipo: 0,
          tok_s_salida_estimado: 11.0,
          desglose: {
            llamadas_totales: 19,
            llamadas_cacheadas: 2,
            lectores_observatorio: 12,
            analistas_y_secciones: 7,
            incluye_carga_modelo: true,
          },
          advertencia_cpu: "Sin placa NVIDIA dedicada: puede demorar varios minutos.",
          nota_razonamiento: "qwen3:14b genera razonamiento interno antes de responder.",
          nota_transparencia: "Estimación inicial por perfil (CPU sin GPU, ~11 tok/s).",
          etapas: [],
        }),
      ),
    );

    renderPanel();
    await userEvent.click(await screen.findByText("Sumar análisis con IA"));
    await userEvent.click(await screen.findByText(/Servidor local \(Ollama\)/));

    expect(await screen.findByText("Tiempo estimado antes de empezar")).toBeTruthy();
    expect(screen.getByText("20 a 30 minutos")).toBeTruthy();
    expect(screen.getByText("Sin placa NVIDIA dedicada")).toBeTruthy();
    expect(screen.getByText(/qwen3:14b genera razonamiento interno/)).toBeTruthy();
    expect(
      screen.getByText(/19 llamadas pendientes \(12 ejes del Observatorio\) · 2 en caché/),
    ).toBeTruthy();
  });
});
