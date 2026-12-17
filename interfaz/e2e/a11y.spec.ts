import { spawn, spawnSync, type ChildProcessWithoutNullStreams } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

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

let proceso: ChildProcessWithoutNullStreams | null = null;
let servidor: InfoServidor;

async function iniciarServidorPrueba(): Promise<InfoServidor> {
  const rutaScript = path.resolve(DIR_E2E, "servidor_prueba.py");
  const comando = process.platform === "win32" ? "uv" : "uv";

  const proc = spawn(comando, ["run", "python", rutaScript], {
    cwd: path.resolve(DIR_E2E, "../.."),
    stdio: ["pipe", "pipe", "pipe"],
  });
  proceso = proc;

  return new Promise<InfoServidor>((resolve, reject) => {
    let buffer = "";
    const timer = setTimeout(() => {
      reject(new Error(`Timeout iniciando servidor de prueba. stderr=${buffer}`));
    }, 20_000);

    proc.stdout.on("data", (chunk: Buffer) => {
      const texto = chunk.toString("utf-8");
      for (const linea of texto.split(/\r?\n/)) {
        if (!linea.trim()) continue;
        try {
          const parsed = JSON.parse(linea) as InfoServidor;
          if (parsed.urlBase && parsed.urlArranque) {
            clearTimeout(timer);
            resolve(parsed);
            return;
          }
        } catch {
          // Línea no JSON
        }
      }
    });

    proc.stderr.on("data", (chunk: Buffer) => {
      buffer += chunk.toString("utf-8");
    });

    proc.on("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`El servidor salió prematuramente con código ${String(code)}: ${buffer}`));
    });
  });
}

test.beforeAll(async () => {
  servidor = await iniciarServidorPrueba();
});

test.afterAll(() => {
  if (proceso) {
    matarArbol(proceso);
  }
});

async function asegurarTema(page: import("@playwright/test").Page, tema: "claro" | "oscuro") {
  for (let i = 0; i < 3; i++) {
    const actual = await page.evaluate(() => document.documentElement.getAttribute("data-tema"));
    if (tema === "claro" && actual !== "oscuro") return;
    if (tema === "oscuro" && actual === "oscuro") return;
    await page.getByRole("button", { name: /Tema/ }).click();
    await page.waitForTimeout(150);
  }
}

test("accesibilidad WCAG 2.2 AA, teclado, CSP y capturas claro/oscuro", async ({ page }) => {
  const erroresCsp: string[] = [];
  await page.addInitScript(() => {
    window.addEventListener("securitypolicyviolation", (ev) => {
      (window as unknown as { __cspViolaciones?: string[] }).__cspViolaciones = [
        ...((window as unknown as { __cspViolaciones?: string[] }).__cspViolaciones ?? []),
        `${ev.violatedDirective}:${ev.blockedURI}`,
      ];
    });
  });

  page.on("console", (msg) => {
    if (msg.type() === "error" && msg.text().toLowerCase().includes("content security policy")) {
      erroresCsp.push(msg.text());
    }
  });

  await page.goto(servidor.urlArranque, { waitUntil: "networkidle" });
  await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();
  expect(page.url()).not.toContain("#k=");

  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Saltar al contenido" })).toBeFocused();

  await page.keyboard.press("Control+k");
  await expect(page.getByPlaceholder("Ir a una pantalla o acción...")).toBeVisible();
  await page.keyboard.press("Escape");

  const carpetaCapturas = path.resolve(DIR_E2E, "../../instrucciones/planes/capturas_e9");
  fs.mkdirSync(carpetaCapturas, { recursive: true });

  await page.goto(`${servidor.urlBase}/sistema/muestrario`, { waitUntil: "networkidle" });
  await expect(page.getByText("Acciones, campos y controles")).toBeVisible();
  await asegurarTema(page, "claro");
  await page.waitForTimeout(250);

  const axeClaro = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
    .analyze();
  expect(axeClaro.violations).toEqual([]);
  await page.screenshot({
    path: path.join(carpetaCapturas, "muestrario_claro.png"),
    fullPage: true,
  });

  await asegurarTema(page, "oscuro");
  await expect(page.locator("html")).toHaveAttribute("data-tema", "oscuro");
  await page.waitForTimeout(300);

  const axeOscuro = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
    .analyze();
  expect(axeOscuro.violations).toEqual([]);
  await page.screenshot({
    path: path.join(carpetaCapturas, "muestrario_oscuro.png"),
    fullPage: true,
  });

  const cspDom = await page.evaluate(
    () => (window as unknown as { __cspViolaciones?: string[] }).__cspViolaciones ?? [],
  );
  expect(cspDom).toEqual([]);
  expect(erroresCsp).toEqual([]);
});

test("accesibilidad WCAG 2.2 AA del Observatorio en claro y oscuro", async ({ page }) => {
  await page.goto(servidor.urlArranque, { waitUntil: "networkidle" });
  await page.goto(`${servidor.urlBase}/observatorio`, { waitUntil: "networkidle" });
  await expect(
    page.getByRole("heading", { level: 1, name: "Observatorio y sistema" }),
  ).toBeVisible();
  await asegurarTema(page, "claro");
  await page.waitForTimeout(250);

  const axeClaro = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
    .analyze();
  expect(axeClaro.violations).toEqual([]);

  for (const pestana of ["Visión", "Señales", "Agenda", "Fuentes"]) {
    await page.getByRole("tab", { name: pestana }).click();
    await page.waitForTimeout(150);
  }

  await asegurarTema(page, "oscuro");
  await expect(page.locator("html")).toHaveAttribute("data-tema", "oscuro");
  await page.waitForTimeout(300);

  const axeOscuro = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
    .analyze();
  expect(axeOscuro.violations).toEqual([]);
});
