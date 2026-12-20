import { spawn, spawnSync, type ChildProcessWithoutNullStreams } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test, type Page } from "@playwright/test";

const DIR_E2E = path.dirname(fileURLToPath(import.meta.url));

function matarArbol(proc: ChildProcessWithoutNullStreams): void {
  // uv envuelve a python en un proceso hijo: proc.kill() en Windows no lo alcanza y lo deja huérfano.
  if (proc.killed || proc.exitCode !== null || !proc.pid) return;
  if (process.platform === "win32") {
    spawnSync("taskkill", ["/pid", String(proc.pid), "/t", "/f"]);
  } else {
    proc.kill();
  }
}

interface InfoServidor {
  puerto: number;
  urlBase: string;
  urlArranque: string;
}

async function iniciarServidorSembrado(): Promise<{
  info: InfoServidor;
  cerrar: () => void;
}> {
  const rutaScript = path.resolve(DIR_E2E, "servidor_prueba.py");
  const proc: ChildProcessWithoutNullStreams = spawn(
    "uv",
    ["run", "python", rutaScript, "--sembrado"],
    {
      cwd: path.resolve(DIR_E2E, "../.."),
      stdio: ["pipe", "pipe", "pipe"],
    },
  );

  const info = await new Promise<InfoServidor>((resolve, reject) => {
    let errBuf = "";
    const timer = setTimeout(() => {
      reject(new Error(`Timeout servidor visual: ${errBuf}`));
    }, 45_000);

    const esperarListo = async (parsed: InfoServidor) => {
      const limite = Date.now() + 15_000;
      while (Date.now() < limite) {
        try {
          const r = await fetch(`${parsed.urlBase}/api/v1/salud`);
          if (r.ok) {
            clearTimeout(timer);
            resolve(parsed);
            return;
          }
        } catch {
          // Puerto iniciando
        }
        await new Promise((res) => setTimeout(res, 100));
      }
      clearTimeout(timer);
      reject(new Error("Servidor visual no respondió /api/v1/salud"));
    };

    proc.stdout.on("data", (chunk: Buffer) => {
      for (const linea of chunk.toString("utf-8").split(/\r?\n/)) {
        if (!linea.trim()) continue;
        try {
          const parsed = JSON.parse(linea) as InfoServidor;
          if (parsed.urlBase && parsed.urlArranque) {
            void esperarListo(parsed);
            return;
          }
        } catch {
          // Ignorar líneas no JSON
        }
      }
    });

    proc.stderr.on("data", (chunk: Buffer) => {
      errBuf += chunk.toString("utf-8");
    });

    proc.on("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`Servidor visual salió con código ${String(code)}: ${errBuf}`));
    });
  });

  return {
    info,
    cerrar: () => {
      matarArbol(proc);
    },
  };
}

/**
 * Saca el foco del elemento activo antes de capturar: la base no puede depender del anillo de foco (si no, claro y
 * oscuro difieren según la pestaña que se haya clicado último).
 */
async function sinFoco(page: Page) {
  await page.evaluate(() => {
    const activo = document.activeElement;
    if (activo instanceof HTMLElement && activo !== document.body) activo.blur();
  });
  await page.mouse.move(0, 0);
  await page.waitForTimeout(100);
}

async function asegurarTema(page: Page, tema: "claro" | "oscuro") {
  for (let i = 0; i < 3; i++) {
    const actual = await page.evaluate(() => document.documentElement.getAttribute("data-tema"));
    if (tema === "claro" && actual !== "oscuro") return;
    if (tema === "oscuro" && actual === "oscuro") return;
    await page.getByRole("button", { name: /Tema/ }).click();
    await page.waitForTimeout(150);
  }
  if (tema === "oscuro") {
    await expect(page.locator("html")).toHaveAttribute("data-tema", "oscuro");
  } else {
    await expect(page.locator("html")).not.toHaveAttribute("data-tema", "oscuro");
  }
}

const PANTALLAS_PRINCIPALES: ReadonlyArray<{ slug: string; ruta: string; titulo: string }> = [
  { slug: "este-mes", ruta: "/decidir", titulo: "Decidir hoy" },
  { slug: "bonos", ruta: "/mercados?pestana=bonos", titulo: "Bonos en dólares" },
  { slug: "observatorio", ruta: "/observatorio", titulo: "Observatorio y sistema" },
  { slug: "planes", ruta: "/estrategia?pestana=planes", titulo: "Planes" },
  { slug: "proyecciones", ruta: "/estrategia?pestana=proyecciones", titulo: "Proyecciones" },
  { slug: "estrategias", ruta: "/estrategia?pestana=reglas", titulo: "Reglas" },
  {
    slug: "sistema-perfil",
    ruta: "/observatorio?pestana=configuracion&seccion=perfil",
    titulo: "Configuración",
  },
  {
    slug: "sistema-ia",
    ruta: "/observatorio?pestana=configuracion&seccion=ia",
    titulo: "Configuración",
  },
];

const PANTALLAS_COMPACTAS: ReadonlyArray<{ slug: string; ruta: string; titulo: string }> = [
  { slug: "este-mes", ruta: "/decidir", titulo: "Decidir hoy" },
  { slug: "planes", ruta: "/estrategia?pestana=planes", titulo: "Planes" },
  {
    slug: "sistema-ia",
    ruta: "/observatorio?pestana=configuracion&seccion=ia",
    titulo: "Configuración",
  },
];

test("regresión visual: pantallas clave en 1280x820 y 1024x680 claro y oscuro", async ({
  page,
}) => {
  test.setTimeout(120_000);
  const srv = await iniciarServidorSembrado();
  try {
    await page.setViewportSize({ width: 1280, height: 820 });
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();

    for (const tema of ["claro", "oscuro"] as const) {
      await asegurarTema(page, tema);
      await page.waitForTimeout(300);
      for (const pantalla of PANTALLAS_PRINCIPALES) {
        await page.goto(`${srv.info.urlBase}${pantalla.ruta}`, { waitUntil: "networkidle" });
        await expect(page.getByRole("heading", { level: 1, name: pantalla.titulo })).toBeVisible();
        await page.waitForTimeout(250);
        await sinFoco(page);
        await expect(page).toHaveScreenshot(`${pantalla.slug}-1280x820-${tema}.png`, {
          maxDiffPixelRatio: 0.01,
          fullPage: true,
          animations: "disabled",
        });
      }
    }

    await page.setViewportSize({ width: 1024, height: 680 });
    for (const tema of ["claro", "oscuro"] as const) {
      await asegurarTema(page, tema);
      await page.waitForTimeout(300);
      for (const pantalla of PANTALLAS_COMPACTAS) {
        await page.goto(`${srv.info.urlBase}${pantalla.ruta}`, { waitUntil: "networkidle" });
        await expect(page.getByRole("heading", { level: 1, name: pantalla.titulo })).toBeVisible();
        await page.waitForTimeout(250);
        await sinFoco(page);
        await expect(page).toHaveScreenshot(`${pantalla.slug}-1024x680-${tema}.png`, {
          maxDiffPixelRatio: 0.01,
          fullPage: true,
          animations: "disabled",
        });
      }
    }
  } finally {
    srv.cerrar();
  }
});

const PESTANAS_OBSERVATORIO: ReadonlyArray<{ slug: string; nombre: string }> = [
  { slug: "hoy", nombre: "Hoy" },
  { slug: "vision", nombre: "Visión" },
  { slug: "escenarios", nombre: "Señales" },
  { slug: "historial", nombre: "Fuentes" },
];

test("regresión visual: pestañas del Observatorio en 1280x820 y 1024x680", async ({ page }) => {
  test.setTimeout(60_000);
  const srv = await iniciarServidorSembrado();
  try {
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await asegurarTema(page, "claro");
    for (const tamano of [
      { ancho: 1280, alto: 820 },
      { ancho: 1024, alto: 680 },
    ] as const) {
      await page.setViewportSize({ width: tamano.ancho, height: tamano.alto });
      await page.goto(`${srv.info.urlBase}/observatorio`, { waitUntil: "networkidle" });
      await expect(
        page.getByRole("heading", { level: 1, name: "Observatorio y sistema" }),
      ).toBeVisible();

      for (const pestana of PESTANAS_OBSERVATORIO) {
        await page.getByRole("tab", { name: pestana.nombre }).click();
        await page.waitForTimeout(250);
        await sinFoco(page);
        await expect(page).toHaveScreenshot(
          `observatorio-${pestana.slug}-${tamano.ancho}x${tamano.alto}-claro.png`,
          { maxDiffPixelRatio: 0.01, fullPage: true, animations: "disabled" },
        );
      }
    }
  } finally {
    srv.cerrar();
  }
});
