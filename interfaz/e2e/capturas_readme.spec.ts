import { spawn, spawnSync, type ChildProcessWithoutNullStreams } from "node:child_process";
import fs from "node:fs";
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
    ["run", "python", rutaScript, "--sembrado", "--con-estudio"],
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

const SALIDA = path.resolve(DIR_E2E, "../../docs/capturas");

const CAPTURAS: ReadonlyArray<{ archivo: string; ruta: string; titulo: string; tema?: "oscuro" }> =
  [
    { archivo: "decidir-hoy", ruta: "/decidir", titulo: "Decidir hoy" },
    { archivo: "planes", ruta: "/estrategia?pestana=planes", titulo: "Planes" },
    { archivo: "mercados", ruta: "/mercados?pestana=argentina", titulo: "Mercados" },
    {
      archivo: "estudio-economico",
      ruta: "/observatorio?pestana=estudio",
      titulo: "Observatorio y sistema",
    },
    {
      archivo: "configuracion-ia",
      ruta: "/observatorio?pestana=configuracion&seccion=ia",
      titulo: "Configuración",
    },
    { archivo: "decidir-hoy-oscuro", ruta: "/decidir", titulo: "Decidir hoy", tema: "oscuro" },
  ];

test("capturas del README (solo con CAPTURAS_README=1)", async ({ page }) => {
  test.skip(!process.env.CAPTURAS_README, "Solo se corre a mano para regenerar docs/capturas.");
  test.setTimeout(180_000);
  fs.mkdirSync(SALIDA, { recursive: true });
  const srv = await iniciarServidorSembrado();
  try {
    // El catálogo simulado de las pruebas usa un nombre de modelo inventado: acá se muestra uno real.
    await page.route("**/api/v1/**", async (route) => {
      const resp = await route.fetch();
      const texto = (await resp.text()).replaceAll("gemini-4-hydrogen", "gemini-2.5-flash");
      await route.fulfill({ response: resp, body: texto });
    });
    await page.setViewportSize({ width: 1360, height: 860 });
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();
    await asegurarTema(page, "claro");
    for (const c of CAPTURAS) {
      await asegurarTema(page, c.tema ?? "claro");
      await page.goto(`${srv.info.urlBase}${c.ruta}`, { waitUntil: "networkidle" });
      await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
      await page.waitForTimeout(400);
      await page.screenshot({
        path: path.join(SALIDA, `${c.archivo}.png`),
        animations: "disabled",
      });
      if (c.archivo === "estudio-economico") {
        await page.evaluate(() => window.scrollTo(0, 1250));
        await page.waitForTimeout(300);
        await page.screenshot({
          path: path.join(SALIDA, "estudio-economico-modulos.png"),
          animations: "disabled",
        });
      }
    }
    await asegurarTema(page, "claro");
    await page.goto(`${srv.info.urlBase}/observatorio?pestana=vision`, {
      waitUntil: "networkidle",
    });
    await page.getByRole("button", { name: "Actualizar lectura IA" }).click();
    await page.waitForTimeout(500);
    await page.screenshot({
      path: path.join(SALIDA, "selector-de-motor.png"),
      animations: "disabled",
    });
  } finally {
    srv.cerrar();
  }
});
