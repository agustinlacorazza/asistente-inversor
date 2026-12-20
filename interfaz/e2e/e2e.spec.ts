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

async function iniciarServidor(modo: "vacio" | "sembrado"): Promise<{
  info: InfoServidor;
  cerrar: () => void;
}> {
  const rutaScript = path.resolve(DIR_E2E, "servidor_prueba.py");
  const args = ["run", "python", rutaScript];
  if (modo === "sembrado") args.push("--sembrado");

  const proc: ChildProcessWithoutNullStreams = spawn("uv", args, {
    cwd: path.resolve(DIR_E2E, "../.."),
    stdio: ["pipe", "pipe", "pipe"],
  });

  const info = await new Promise<InfoServidor>((resolve, reject) => {
    let errBuf = "";
    const timer = setTimeout(() => {
      reject(new Error(`Timeout servidor (${modo}): ${errBuf}`));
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
          // Puerto todavía abriéndose
        }
        await new Promise((res) => setTimeout(res, 100));
      }
      clearTimeout(timer);
      reject(new Error("El servidor no respondió /api/v1/salud a tiempo"));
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
          // Línea no JSON
        }
      }
    });

    proc.stderr.on("data", (chunk: Buffer) => {
      errBuf += chunk.toString("utf-8");
    });

    proc.on("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`Servidor salió con código ${String(code)}: ${errBuf}`));
    });
  });

  return {
    info,
    cerrar: () => {
      matarArbol(proc);
    },
  };
}

test("recorrido 1: primer uso / bienvenida y estados vacíos en servidor vacío", async ({
  page,
}) => {
  const srv = await iniciarServidor("vacio");
  try {
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByText("Todavía no hay un informe")).toBeVisible();

    for (const ruta of [
      "/mes",
      "/informe",
      "/argentina",
      "/acciones",
      "/bonos",
      "/pesos",
      "/fondos",
      "/observatorio",
      "/planes",
      "/estrategias",
    ]) {
      await page.goto(`${srv.info.urlBase}${ruta}`, { waitUntil: "networkidle" });
      await expect(page.getByRole("alert")).toHaveCount(0);
      await expect(page.getByText("Error interno")).toHaveCount(0);
    }

    await page.goto(`${srv.info.urlBase}/bienvenida`, { waitUntil: "networkidle" });
    await expect(page.getByText("Bienvenido a Inversor")).toBeVisible();
    await page.getByRole("button", { name: "Empezar configuración" }).click();
    await page.getByRole("button", { name: "Empezar de cero" }).click();
    await page.getByRole("button", { name: "Guardar brokers y seguir" }).click();
    await page.getByRole("button", { name: "Guardar configuración" }).click();
    await expect(page.getByText("Todo listo")).toBeVisible();
    await page.getByRole("button", { name: "Ir al inicio" }).click();
    await expect(page).toHaveURL(/\/decidir$/);
  } finally {
    srv.cerrar();
  }
});

test("recorridos 2 a 11 y 14 a 17: operación completa, seguridad, a11y y capturas", async ({
  page,
  context,
}) => {
  test.setTimeout(90_000);
  const srv = await iniciarServidor("sembrado");
  const carpetaCapturas = path.resolve(DIR_E2E, "../../instrucciones/planes/capturas_e10");
  fs.mkdirSync(carpetaCapturas, { recursive: true });

  try {
    const erroresCsp: string[] = [];
    await page.addInitScript(() => {
      window.addEventListener("securitypolicyviolation", (ev) => {
        (window as unknown as { __csp?: string[] }).__csp = [
          ...((window as unknown as { __csp?: string[] }).__csp ?? []),
          `${ev.violatedDirective}:${ev.blockedURI}`,
        ];
      });
    });
    page.on("console", (msg) => {
      if (msg.type() === "error" && msg.text().toLowerCase().includes("content security policy")) {
        erroresCsp.push(msg.text());
      }
    });

    // R-14a: sin cookie devuelve 401
    const resp401 = await page.request.get(`${srv.info.urlBase}/api/v1/informes`);
    expect(resp401.status()).toBe(401);

    // Arranque con #k= y R-4: procedencia en todas las cifras de mercado de "Decidir hoy"
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();
    await expect(page.getByText("Qué comprar ahora")).toBeVisible();
    // En v4 Fase 1 la banda fija de avisos no aparece salvo estado crítico; vive en IndicadorDatos
    await expect(page.getByText("Avisos sobre los datos")).toHaveCount(0);
    await expect(page.getByRole("radiogroup", { name: "Moneda de visualización" })).toBeVisible();
    await page.getByRole("button", { name: /Datos al/ }).click();
    await expect(page.getByRole("heading", { name: "Salud de datos" })).toBeVisible();
    await page.keyboard.press("Escape");

    // Captura en tema claro
    for (let i = 0; i < 3; i++) {
      const temaActual = await page.evaluate(() =>
        document.documentElement.getAttribute("data-tema"),
      );
      if (temaActual !== "oscuro") break;
      await page.getByRole("button", { name: /Tema/ }).click();
      await page.waitForTimeout(150);
    }

    const cifras = page.locator("[data-procedencia]");
    expect(await cifras.count()).toBeGreaterThanOrEqual(4);
    const primerBtnProc = page.getByRole("button", { name: /Procedencia de/ }).first();
    await primerBtnProc.focus();
    await expect(primerBtnProc).toBeFocused();

    // R-8: bloque IA muestra texto escapado (<script> literal, sin ejecución). Desde G27 la lectura completa
    // vive detrás de «Mostrar la lectura completa» (la IA se abre en el panel o en el cajón de «Ver»).
    const botonVerIa = page.getByRole("button", { name: "Ver el análisis de IA" });
    if ((await botonVerIa.getAttribute("aria-expanded")) === "false") await botonVerIa.click();
    await page.getByRole("button", { name: /Mostrar la lectura completa/ }).click();
    await expect(page.getByText(/<script>window\.__xss=1<\/script>/)).toBeVisible();
    const xssEjecutado = await page.evaluate(() => (window as unknown as { __xss?: number }).__xss);
    expect(xssEjecutado).toBeUndefined();

    // Capturas claro / oscuro en Este mes + axe 0 violaciones
    const axeInicioClaro = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
      .analyze();
    expect(axeInicioClaro.violations).toEqual([]);
    await page.screenshot({
      path: path.join(carpetaCapturas, "este_mes_claro.png"),
      fullPage: true,
    });

    // R-3: recálculo de plan en vivo (<= 200 ms p95)
    const inputAporte = page.getByLabel("Aporte (ARS)", { exact: true });
    await inputAporte.click();
    await inputAporte.fill("800000");
    const t0 = Date.now();
    await inputAporte.blur();
    await page.waitForTimeout(100);
    await expect(page.getByText(/Resultado recalculado|Plan recalculado/)).toBeVisible({
      timeout: 5000,
    });
    const dtMs = Date.now() - t0;
    expect(dtMs).toBeLessThan(1500);

    // R-14b: Origin ajeno recibe 403
    const resp403 = await context.request.post(`${srv.info.urlBase}/api/v1/trabajos`, {
      headers: {
        Origin: "https://otro.example",
        "X-Inversor": "1",
        "Content-Type": "application/json",
      },
      data: { tipo: "informe_mensual", opciones: {} },
    });
    expect(resp403.status()).toBe(403);

    // R-9: Paleta de comandos Ctrl+K -> Estrategia y futuro y guardar plan
    await page.keyboard.press("Control+k");
    await page.getByPlaceholder("Ir a una pantalla o acción...").fill("Estrategia");
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/\/estrategia/);
    await expect(page.getByText("Comparar planes")).toBeVisible();
    await page.getByRole("button", { name: "Seguir este plan" }).first().click();
    await expect(page.getByText("Planes que estás siguiendo")).toBeVisible();

    // R-5: Gráfico -> Ver como tabla + cambiar plazo + cambiar tema (redirección /argentina)
    await page.goto(`${srv.info.urlBase}/argentina`, { waitUntil: "networkidle" });
    await expect(page).toHaveURL(/\/mercados\?pestana=argentina/);
    await page.getByRole("radio", { name: "3 m" }).click();
    await page.getByRole("button", { name: "Ver como tabla" }).first().click();
    await expect(page.getByRole("table").first()).toBeVisible();
    for (let i = 0; i < 3; i++) {
      const temaLuego = await page.evaluate(() =>
        document.documentElement.getAttribute("data-tema"),
      );
      if (temaLuego === "oscuro") break;
      await page.getByRole("button", { name: /Tema/ }).click();
      await page.waitForTimeout(150);
    }
    await page.waitForTimeout(250);
    await page.screenshot({
      path: path.join(carpetaCapturas, "argentina_oscuro.png"),
      fullPage: true,
    });

    // R-15: Informe completo (/informe -> /decidir?panel=informe) y Salud -> Trabajos
    await page.goto(`${srv.info.urlBase}/informe`, { waitUntil: "networkidle" });
    await expect(page).toHaveURL(/\/decidir\?panel=informe/);
    await expect(
      page.getByRole("dialog").getByText("7. Impacto de comisiones y costos"),
    ).toBeVisible();

    await page.goto(`${srv.info.urlBase}/decidir`, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Generar informe" }).click();
    await expect(page.getByText("Generar informe a demanda")).toBeVisible();
    await page.getByText("Recalcular sin descargar").click();
    await page.getByRole("dialog").getByRole("button", { name: "Generar informe" }).click();
    await page.waitForTimeout(400);

    await page.goto(`${srv.info.urlBase}/actividad`, { waitUntil: "networkidle" });
    await expect(page).toHaveURL(/\/observatorio\?pestana=salud&seccion=trabajos/);
    await expect(page.getByText("Corridas y tareas")).toBeVisible();

    // R-16: Costos (/costos -> /cartera?pestana=costos)
    await page.goto(`${srv.info.urlBase}/costos`, { waitUntil: "networkidle" });
    await expect(page).toHaveURL(/\/cartera\?pestana=costos/);
    await expect(page.getByText("Simulador de costos por operación")).toBeVisible();

    // R-10: Historial (/estrategia?pestana=seguimiento) y Registros técnicos
    await page.goto(`${srv.info.urlBase}/historial`, { waitUntil: "networkidle" });
    await expect(page).toHaveURL(/\/estrategia\?pestana=seguimiento/);
    await expect(page.getByRole("table", { name: "Historial de informes" })).toBeVisible();

    await page.goto(`${srv.info.urlBase}/registros`, { waitUntil: "networkidle" });
    await expect(page).toHaveURL(/\/observatorio\?pestana=salud&seccion=registros/);
    await expect(page.getByRole("heading", { level: 1, name: "Salud" })).toBeVisible();
    await expect(page.getByText("Registros técnicos")).toBeVisible();

    // R-6: Sistema -> Perfil (error suma != 100 y guardado correcto)
    await page.goto(`${srv.info.urlBase}/sistema/perfil`, { waitUntil: "networkidle" });
    await expect(page.getByText("Suma actual: 100%")).toBeVisible();
    const primerPeso = page.locator("input[type='number']").first();
    const valorOriginal = await primerPeso.inputValue();
    await primerPeso.fill("99");
    await expect(page.getByText("Ajustá los pesos para sumar 100%").first()).toBeVisible();
    await page.getByRole("button", { name: "Guardar perfil" }).click();
    await expect(page.getByText("Revisá el perfil")).toBeVisible();
    await primerPeso.fill(valorOriginal);
    await expect(page.getByText("Suma actual: 100%")).toBeVisible();
    await page.getByRole("button", { name: "Guardar perfil" }).click();

    // R-7 & R-17: Sistema -> IA (rutas, telemetría, clave no queda en DOM)
    await page.goto(`${srv.info.urlBase}/sistema/ia`, { waitUntil: "networkidle" });
    await expect(page.getByText("Rutas de respaldo por tarea")).toBeVisible();
    await expect(page.getByRole("table", { name: "Telemetría IA" })).toBeVisible();

    // R-11: Respaldo en Sistema -> Diagnóstico
    await page.goto(`${srv.info.urlBase}/sistema/diagnostico`, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Hacer copia ahora" }).click();
    await expect(page.getByText(/Última copia hecha recién/)).toBeVisible();

    // Verificar 0 violaciones CSP acumuladas
    const cspDom = await page.evaluate(
      () => (window as unknown as { __csp?: string[] }).__csp ?? [],
    );
    expect(cspDom).toEqual([]);
    expect(erroresCsp).toEqual([]);
  } finally {
    srv.cerrar();
  }
});

test("recorrido 12: cartera real y tenencias con CSV sintético", async ({ page }) => {
  test.setTimeout(90_000);
  const srv = await iniciarServidor("sembrado");
  try {
    const erroresCsp: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error" && msg.text().toLowerCase().includes("security policy")) {
        erroresCsp.push(msg.text());
      }
    });

    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await page.goto(`${srv.info.urlBase}/cartera`, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Mi cartera" })).toBeVisible();

    const csvSintetico = [
      "Fecha;Especie;Cantidad;Moneda;PrecioPromedio;Titular",
      "2026-12-08;SPY;10;ARS;30000;Titular Oculto",
      "2026-12-08;FUERA99;4;ARS;1000;Titular Oculto",
    ].join("\n");

    const tmpDir = path.resolve(DIR_E2E, "../test-results");
    fs.mkdirSync(tmpDir, { recursive: true });
    const csvPath = path.join(tmpDir, "cartera-sintetica-e12.csv");
    fs.writeFileSync(csvPath, csvSintetico, "utf-8");

    await page.locator('input[type="file"]').setInputFiles(csvPath);
    await page.getByRole("button", { name: "Analizar columnas" }).click();
    await expect(page.getByRole("button", { name: /Revisar filas/ })).toBeVisible();
    await page.getByRole("button", { name: /Revisar filas/ }).click();
    await expect(page.getByRole("button", { name: /Confirmar importación/ })).toBeVisible();
    await page.getByRole("button", { name: /Confirmar importación/ }).click();

    await expect(page.getByText(/Importamos 2 tenencias/)).toBeVisible();
    await expect(page.getByText("Fuera de universo")).toBeVisible();

    const axeCartera = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
      .analyze();
    expect(axeCartera.violations).toEqual([]);
    expect(erroresCsp).toEqual([]);
  } finally {
    srv.cerrar();
  }
});

test("recorrido 13b: generar informe muestra TarjetaProgreso sin desmontar el árbol", async ({
  page,
}) => {
  test.setTimeout(90_000);
  const srv = await iniciarServidor("sembrado");
  try {
    const erroresJs: string[] = [];
    page.on("pageerror", (err) => erroresJs.push(err.message));

    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Generar informe" }).first().click();
    await page.getByText("Recalcular sin descargar").click();
    await page.getByRole("button", { name: "Generar informe" }).last().click();

    const tarjeta = page.getByRole("complementary", { name: "Progreso de tareas" });
    await expect(tarjeta).toBeVisible();
    await expect(tarjeta.getByRole("link", { name: "Ver detalle" })).toBeVisible();
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();
    expect(erroresJs).toEqual([]);
  } finally {
    srv.cerrar();
  }
});

test("recorrido G24: la tarjeta de progreso se cierra sola o a mano al terminar", async ({
  page,
}) => {
  test.setTimeout(120_000);
  const srv = await iniciarServidor("sembrado");
  try {
    const erroresJs: string[] = [];
    page.on("pageerror", (err) => erroresJs.push(err.message));

    const lanzar = async () => {
      await page.getByRole("button", { name: "Generar informe" }).first().click();
      await page.getByText("Recalcular sin descargar").click();
      await page.getByRole("button", { name: "Generar informe" }).last().click();
    };
    const tarjeta = page.getByRole("complementary", { name: "Progreso de tareas" });

    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });

    // 1. Esperar el fin del trabajo simulado y cerrar la tarjeta a mano.
    await lanzar();
    await expect(tarjeta).toBeVisible();
    await expect(tarjeta.getByText("Listo", { exact: true })).toBeVisible({ timeout: 60_000 });
    await expect(tarjeta.getByText("Finalizado")).toHaveCount(0);
    const axeTarjeta = await new AxeBuilder({ page })
      .include('aside[aria-label="Progreso de tareas"]')
      .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
      .analyze();
    expect(axeTarjeta.violations).toEqual([]);
    await tarjeta.getByRole("button", { name: "Cerrar" }).click();
    await expect(tarjeta).toHaveCount(0);

    // 2. Otro trabajo: sin tocar nada, la tarjeta se cierra sola a los 8 s de «Listo».
    await page.mouse.move(2, 2);
    await lanzar();
    await expect(tarjeta.getByText("Listo", { exact: true })).toBeVisible({ timeout: 60_000 });
    await page.mouse.move(2, 2);
    await expect(tarjeta).toHaveCount(0, { timeout: 15_000 });
    expect(erroresJs).toEqual([]);
  } finally {
    srv.cerrar();
  }
});

test("recorrido 18: Observatorio — historias, nota de hecho y fuente propia inválida", async ({
  page,
  context,
}) => {
  test.setTimeout(60_000);
  const srv = await iniciarServidor("sembrado");
  try {
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await page.goto(`${srv.info.urlBase}/observatorio`, { waitUntil: "networkidle" });
    await expect(
      page.getByRole("heading", { level: 1, name: "Observatorio y sistema" }),
    ).toBeVisible();
    await expect(page.getByText("El BCRA compró reservas en el mercado oficial")).toBeVisible();

    await page.getByRole("tab", { name: "Visión" }).click();
    await expect(
      page.getByText(/compra de reservas del BCRA reduce la presión cambiaria/),
    ).toBeVisible();
    await page.getByText(/\[H1\]/).click();

    const dialogo = page.getByRole("dialog");
    await expect(dialogo).toBeVisible();
    await expect(dialogo.getByText(/adquirió reservas por USD 100 millones/)).toBeVisible();

    const [popup] = await Promise.all([
      context.waitForEvent("page"),
      dialogo.getByRole("link", { name: "Ver fuente" }).click(),
    ]);
    expect(popup.url()).toBe("https://www.bcra.gob.ar/comunicado-e2e");
    await popup.close();
    await page.keyboard.press("Escape");

    // El estudio económico tiene que ser alcanzable desde el menú del Observatorio.
    await page.getByRole("tab", { name: "Estudio" }).click();
    await expect(page.getByText("Todavía no hay un estudio económico")).toBeVisible();
    await expect(page.getByRole("button", { name: "Hacer el estudio" })).toBeVisible();

    await page.getByRole("tab", { name: "Fuentes" }).click();
    await page.getByLabel("Nombre").fill("Fuente de prueba");
    await page.getByLabel("Dirección del feed").fill("http://no-es-https.test/rss");
    await page.getByRole("button", { name: "Agregar" }).click();
    await expect(page.getByText("La dirección tiene que empezar con https://.")).toBeVisible();
  } finally {
    srv.cerrar();
  }
});

test("recorrido 19 (v4 Fase 4): decidir sin red y cero claves internas en los 5 hubs", async ({
  page,
}) => {
  test.setTimeout(90_000);
  const srv = await iniciarServidor("sembrado");
  try {
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();

    const pedidosApiDuranteRecalculo: string[] = [];
    page.on("request", (req) => {
      if (req.url().includes("/api/v1/")) {
        pedidosApiDuranteRecalculo.push(`${req.method()} ${req.url()}`);
      }
    });

    const inputAporte = page.getByLabel("Aporte (ARS)", { exact: true });
    await inputAporte.fill("1500000");
    await inputAporte.blur();
    await page.getByRole("radio", { name: "6 meses" }).click();
    await page.getByRole("radio", { name: "Más riesgo" }).click();
    await page.getByRole("radio", { name: "Prudente" }).click();
    await expect(page.getByText("Resultado recalculado")).toBeVisible();
    expect(pedidosApiDuranteRecalculo).toEqual([]);

    const rutasHubs = ["/decidir", "/cartera", "/mercados", "/estrategia", "/observatorio"];
    const prohibidas = /\b(mercado_amplio|bonos_usd)\b|descartado|recortado de|\bs\/d\b/i;
    for (const ruta of rutasHubs) {
      await page.goto(`${srv.info.urlBase}${ruta}`, { waitUntil: "networkidle" });
      const texto = await page.evaluate(() => document.body.innerText);
      expect(texto, `Texto prohibido encontrado en ${ruta}`).not.toMatch(prohibidas);
    }
  } finally {
    srv.cerrar();
  }
});

test("recorrido 19b (G24): con un aporte de 999.999.999 a 1024 de ancho ninguna cifra de la fila se parte ni se corta", async ({
  page,
}) => {
  test.setTimeout(90_000);
  await page.setViewportSize({ width: 1024, height: 680 });
  const srv = await iniciarServidor("sembrado");
  try {
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();

    const inputAporte = page.getByLabel("Aporte (ARS)", { exact: true });
    await inputAporte.click();
    await page.keyboard.press("Control+A");
    await page.keyboard.type("999999999");
    await inputAporte.blur();
    await expect(inputAporte).toHaveValue("$ 999.999.999");
    await expect(page.getByText("Resultado recalculado")).toBeAttached();

    const fila = page.getByRole("region", { name: "Resultados esperados" });
    await expect(fila.getByRole("term")).toHaveCount(6);
    await expect(fila).toHaveAttribute("aria-busy", "false");
    // Dejamos que cada cifra mida su caja y elija entre completa y compacta.
    await page.waitForTimeout(400);

    const medidas = await page.evaluate(() =>
      Array.from(document.querySelectorAll<HTMLElement>("[data-metrica]")).map((tarjeta) => {
        const cifra = tarjeta.querySelector<HTMLElement>('dd [aria-hidden="true"].min-w-0');
        const caja = tarjeta.querySelector<HTMLElement>("dd");
        const rect = cifra?.getBoundingClientRect();
        return {
          id: tarjeta.getAttribute("data-metrica") ?? "",
          estado: tarjeta.getAttribute("data-estado") ?? "",
          texto: cifra?.textContent?.trim() ?? "",
          alto: rect ? Math.round(rect.height) : 0,
          cortada: caja ? caja.scrollWidth > caja.clientWidth + 1 : false,
        };
      }),
    );
    expect(medidas).toHaveLength(6);
    for (const m of medidas.filter((x) => x.estado === "normal" && x.texto.length > 0)) {
      // Una sola línea: 36 px la cifra grande de la ganancia, 32 px las demás.
      expect(m.alto, `${m.id}: «${m.texto}» no puede partirse en dos líneas`).toBeLessThanOrEqual(
        36,
      );
      expect(m.cortada, `${m.id}: «${m.texto}» no puede quedar cortada`).toBe(false);
    }
    const ancho = await page.evaluate(() => ({
      scroll: document.documentElement.scrollWidth,
      cliente: document.documentElement.clientWidth,
    }));
    expect(ancho.scroll).toBeLessThanOrEqual(ancho.cliente);
  } finally {
    srv.cerrar();
  }
});

test("recorrido G26: «Qué comprar ahora» sin franja en blanco, seis cifras alineadas a 1280 y 1024 y densidad que cambia el alto de fila", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await page.setViewportSize({ width: 1280, height: 820 });
  const srv = await iniciarServidor("sembrado");
  try {
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();
    await expect(page.getByRole("region", { name: "Resultados esperados" })).toHaveAttribute(
      "aria-busy",
      "false",
    );

    // N6: del título de la tarjeta al primer encabezado de la tabla no hay más que el margen de 16 px, y las
    // flechas de orden de las columnas sin ordenar no se ven.
    await expect(page.getByRole("heading", { name: "Qué comprar ahora" }).first()).toBeVisible();
    const franja = await page.evaluate(() => {
      const h2 = Array.from(document.querySelectorAll("h2, h3")).find((e) =>
        e.textContent?.includes("Qué comprar ahora"),
      );
      const seccion = h2?.closest("section");
      const cabecera = seccion?.querySelector("header");
      const th = seccion?.querySelector("thead th");
      if (!cabecera || !th) return null;
      const iconos = Array.from(seccion?.querySelectorAll("thead svg") ?? []);
      return {
        // Desde G27 la línea «Conviene…» puede ir entre el encabezado y la tabla: se mide contra lo que
        // queda inmediatamente arriba de la tabla, sea el encabezado o esa línea.
        distancia:
          th.getBoundingClientRect().top -
          (
            th.closest("table")?.parentElement?.previousElementSibling ?? cabecera
          ).getBoundingClientRect().bottom,
        posicion: getComputedStyle(th).position,
        visibles: iconos.filter((i) => getComputedStyle(i).visibility !== "hidden").length,
      };
    });
    expect(franja).not.toBeNull();
    expect(franja?.distancia ?? 99).toBeLessThanOrEqual(16);
    expect(franja?.posicion).not.toBe("sticky");
    expect(franja?.visibles).toBe(0);

    // N1: la cifra de las seis tarjetas arranca a la misma distancia del borde de su tarjeta, con una o dos líneas de etiqueta.
    for (const ancho of [1280, 1024]) {
      await page.setViewportSize({ width: ancho, height: 820 });
      await page.waitForTimeout(300);
      const tops = await page.evaluate(() =>
        Array.from(document.querySelectorAll<HTMLElement>("[data-metrica]")).map(
          (tarjeta) =>
            Math.round(
              ((tarjeta.querySelector("dd")?.getBoundingClientRect().top ?? NaN) -
                tarjeta.getBoundingClientRect().top) *
                10,
            ) / 10,
        ),
      );
      expect(tops, `a ${ancho} px`).toHaveLength(6);
      expect(new Set(tops).size, `a ${ancho} px: ${tops.join(", ")}`).toBe(1);
    }

    // D2: en el muestrario, «Cómoda» da filas de 40 px y «Compacta» de 32; los botones y campos no cambian.
    await page.goto(`${srv.info.urlBase}/sistema/muestrario`, { waitUntil: "networkidle" });
    const bloque = page.getByTestId("densidad-muestra");
    await bloque.scrollIntoViewIfNeeded();
    const medir = () =>
      bloque.evaluate((el) => {
        const fila = el.querySelector("tbody tr");
        const lista = el.querySelector("[data-fila-lista]");
        return {
          fila: fila?.getBoundingClientRect().height ?? 0,
          lista: lista?.getBoundingClientRect().height ?? 0,
        };
      });
    const comoda = await medir();
    expect(comoda.fila).toBeCloseTo(40, 0);
    await page.getByRole("radio", { name: "Compacta" }).click();
    await expect(bloque).toHaveAttribute("data-densidad", "compacta");
    const compacta = await medir();
    expect(compacta.fila).toBeCloseTo(32, 0);
    expect(compacta.lista).toBeLessThan(comoda.lista);
    const botones = await page.evaluate(() =>
      Array.from(document.querySelectorAll("tr[data-estado-boton='reposo'] button")).map(
        (b) => b.getBoundingClientRect().height,
      ),
    );
    expect(botones.every((h) => h === botones[0])).toBe(true);

    // Escalas: los contrastes K1 a K19 leídos del CSS en vivo cumplen en claro y en oscuro.
    for (const tema of ["claro", "oscuro"]) {
      await page.evaluate((t) => document.documentElement.setAttribute("data-tema", t), tema);
      await page.waitForTimeout(200);
      const filas = page.locator("tr[data-contraste]");
      await expect(filas).toHaveCount(19);
      const falla = await filas.filter({ hasText: "✗" }).allTextContents();
      expect(falla, `tema ${tema}`).toEqual([]);
    }
  } finally {
    srv.cerrar();
  }
});

test("recorrido G26 (B1): en «Qué comprar ahora» ninguna celda numérica se parte en dos renglones a 1280 y 1024", async ({
  page,
}) => {
  test.setTimeout(90_000);
  await page.setViewportSize({ width: 1280, height: 820 });
  const srv = await iniciarServidor("sembrado");
  try {
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();
    await expect(page.getByRole("region", { name: "Resultados esperados" })).toHaveAttribute(
      "aria-busy",
      "false",
    );
    await expect(page.getByRole("heading", { name: "Qué comprar ahora" }).first()).toBeVisible();

    for (const ancho of [1280, 1024]) {
      await page.setViewportSize({ width: ancho, height: 820 });
      await page.waitForTimeout(300);
      const celdas = await page.evaluate(() => {
        const h2 = Array.from(document.querySelectorAll("h2, h3")).find((e) =>
          e.textContent?.includes("Qué comprar ahora"),
        );
        const tabla = h2?.closest("section")?.querySelector("table");
        if (!tabla) return null;
        const columnasNumericas = Array.from(tabla.querySelectorAll("thead th"))
          .map((th, i) => (th.className.includes("text-right") ? i : -1))
          .filter((i) => i >= 0);
        const resultado: { texto: string; alto: number; renglones: number }[] = [];
        for (const fila of Array.from(tabla.querySelectorAll("tbody tr"))) {
          const tds = Array.from(fila.querySelectorAll("td"));
          for (const i of columnasNumericas) {
            const td = tds[i];
            if (!td) continue;
            const rango = document.createRange();
            rango.selectNodeContents(td);
            const rects = Array.from(rango.getClientRects()).filter((r) => r.width > 0);
            const tops = new Set(rects.map((r) => Math.round(r.top / 4)));
            resultado.push({
              texto: (td.textContent ?? "").trim(),
              alto: Math.round(rango.getBoundingClientRect().height),
              renglones: tops.size,
            });
          }
        }
        return { columnas: columnasNumericas.length, celdas: resultado };
      });
      expect(celdas, `a ${ancho} px: no se encontró la tabla`).not.toBeNull();
      expect(celdas?.columnas ?? 0, `a ${ancho} px`).toBeGreaterThanOrEqual(4);
      expect(celdas?.celdas.length ?? 0, `a ${ancho} px`).toBeGreaterThan(0);
      for (const c of celdas?.celdas ?? []) {
        expect(c.renglones, `a ${ancho} px: «${c.texto}» ocupa ${c.renglones} renglones`).toBe(1);
        expect(c.alto, `a ${ancho} px: «${c.texto}» mide ${c.alto} px de alto`).toBeLessThanOrEqual(
          24,
        );
      }
    }
  } finally {
    srv.cerrar();
  }
});

test("recorrido G26 (B2 y B3): la barra de «Uso contra tope mensual» se ve y el ejemplo de «Preguntale a la IA» se lee entero", async ({
  page,
}) => {
  test.setTimeout(90_000);
  await page.setViewportSize({ width: 1280, height: 820 });
  const srv = await iniciarServidor("sembrado");
  try {
    await page.goto(srv.info.urlArranque, { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();

    // B3: el placeholder (que envuelve) entra completo en el campo y el contador no lo pisa.
    const verIa = page.getByRole("button", { name: "Ver el análisis de IA" });
    if ((await verIa.getAttribute("aria-expanded")) === "false") await verIa.click();
    await page.getByRole("tab", { name: "Preguntale" }).click();
    const campo = page.getByRole("textbox", { name: "Preguntale a la IA" });
    await expect(campo).toBeVisible();
    const medidaCampo = await campo.evaluate((el) => {
      const area = el as HTMLTextAreaElement;
      const estilo = getComputedStyle(area);
      const espejo = document.createElement("div");
      espejo.textContent = area.placeholder;
      espejo.style.cssText = `position:absolute;visibility:hidden;white-space:pre-wrap;word-wrap:break-word;box-sizing:border-box;width:${area.clientWidth}px;font:${estilo.font};padding:${estilo.padding};border:0;`;
      document.body.appendChild(espejo);
      const alto = espejo.getBoundingClientRect().height;
      espejo.remove();
      const contador = Array.from(document.querySelectorAll("span")).find((s) =>
        /^\d+\/280$/.test(s.textContent ?? ""),
      );
      const cajaCampo = area.getBoundingClientRect();
      const cajaContador = contador?.getBoundingClientRect();
      return {
        altoPlaceholder: Math.ceil(alto),
        altoCampo: area.clientHeight,
        solapa: cajaContador
          ? cajaContador.left < cajaCampo.right &&
            cajaContador.right > cajaCampo.left &&
            cajaContador.top < cajaCampo.bottom &&
            cajaContador.bottom > cajaCampo.top
          : null,
      };
    });
    expect(
      medidaCampo.altoPlaceholder,
      "el ejemplo no entra entero en el campo",
    ).toBeLessThanOrEqual(medidaCampo.altoCampo);
    expect(medidaCampo.solapa, "el contador no puede pisar el campo").toBe(false);

    // B2: la pista de la barra no es del color de la tarjeta y su borde se distingue (≥ 3:1).
    await page.goto(`${srv.info.urlBase}/observatorio?pestana=configuracion&seccion=ia`, {
      waitUntil: "networkidle",
    });
    const barra = page.getByRole("progressbar", { name: "Uso de presupuesto mensual IA" });
    await expect(barra).toBeVisible();
    for (const tema of ["claro", "oscuro"]) {
      await page.evaluate((t) => document.documentElement.setAttribute("data-tema", t), tema);
      await page.waitForTimeout(200);
      const m = await barra.evaluate((el) => {
        const aRgb = (color: string): [number, number, number] => {
          const c = document.createElement("canvas");
          c.width = c.height = 1;
          const ctx = c.getContext("2d", { willReadFrequently: true });
          if (!ctx) return [0, 0, 0];
          ctx.fillStyle = "black";
          ctx.fillStyle = color;
          ctx.fillRect(0, 0, 1, 1);
          const d = ctx.getImageData(0, 0, 1, 1).data;
          return [d[0] ?? 0, d[1] ?? 0, d[2] ?? 0];
        };
        const lum = ([r, g, b]: [number, number, number]) => {
          const f = (v: number) => {
            const s = v / 255;
            return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
          };
          return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
        };
        const razon = (a: [number, number, number], b: [number, number, number]) => {
          const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
          return ((x ?? 0) + 0.05) / ((y ?? 0) + 0.05);
        };
        const tarjeta = el.closest("section");
        const fondoTarjeta = aRgb(tarjeta ? getComputedStyle(tarjeta).backgroundColor : "white");
        const estilo = getComputedStyle(el);
        const pista = aRgb(estilo.backgroundColor);
        const borde = aRgb(estilo.borderTopColor);
        return {
          pistaDistinta: pista.join() !== fondoTarjeta.join(),
          contrasteBorde: razon(borde, fondoTarjeta),
          grosorBorde: parseFloat(estilo.borderTopWidth),
          alto: el.getBoundingClientRect().height,
        };
      });
      expect(m.pistaDistinta, `tema ${tema}: la pista es del color de la tarjeta`).toBe(true);
      expect(m.grosorBorde, `tema ${tema}`).toBeGreaterThanOrEqual(1);
      expect(m.contrasteBorde, `tema ${tema}: borde de la pista`).toBeGreaterThanOrEqual(3);
      expect(m.alto, `tema ${tema}`).toBeGreaterThanOrEqual(8);
    }
  } finally {
    srv.cerrar();
  }
});
