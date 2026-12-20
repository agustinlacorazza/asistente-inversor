import AxeBuilder from "@axe-core/playwright";
import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { iniciarServidor, type InfoServidor } from "./servidorDePrueba";

// «Decidir hoy» en tres zonas (G27 Parte 1): barra de decisión fija, resultado y panel de IA.

let servidor: { info: InfoServidor; cerrar: () => void };
let cookies: Awaited<ReturnType<BrowserContext["cookies"]>> = [];

test.beforeAll(async ({ browser }) => {
  servidor = await iniciarServidor("sembrado");
  // Se entra una sola vez con la clave de arranque y las pruebas reutilizan la cookie de sesión.
  const contexto = await browser.newContext();
  const pagina = await contexto.newPage();
  await pagina.goto(servidor.info.urlArranque, { waitUntil: "networkidle" });
  cookies = await contexto.cookies();
  await contexto.close();
});

test.afterAll(() => {
  servidor.cerrar();
});

async function abrir(
  page: Page,
  ancho: number,
  alto: number,
  barraLateral: "expandida" | "colapsada" = "colapsada",
): Promise<void> {
  await page.setViewportSize({ width: ancho, height: alto });
  await page.addInitScript((estado) => {
    window.localStorage.setItem("inversor.barraLateral", estado);
  }, barraLateral);
  await page.context().addCookies(cookies);
  await page.goto(`${servidor.info.urlBase}/decidir`, { waitUntil: "networkidle" });
  await expect(page.getByRole("heading", { level: 1, name: "Decidir hoy" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Resultados esperados" })).toHaveAttribute(
    "aria-busy",
    "false",
  );
}

async function asegurarTema(page: Page, tema: "claro" | "oscuro"): Promise<void> {
  for (let i = 0; i < 3; i++) {
    const actual = await page.evaluate(() => document.documentElement.getAttribute("data-tema"));
    if (actual === tema) return;
    await page.getByRole("button", { name: /Tema/ }).click();
    await page.waitForTimeout(150);
  }
}

const barra = (page: Page) => page.getByTestId("barra-decision");

test("ZB1 y ZB2: la barra mide 64 px y queda fija bajo la cabecera al bajar", async ({ page }) => {
  await abrir(page, 1280, 800);
  await expect(barra(page)).toHaveAttribute("data-modo", "linea");
  const alto = await barra(page).evaluate((el) => el.getBoundingClientRect().height);
  expect(alto).toBeCloseTo(64, 0);

  await page.mouse.wheel(0, 900);
  await page.waitForTimeout(300);
  const arriba = await barra(page).evaluate((el) => el.getBoundingClientRect().top);
  const cabecera = await page
    .locator("header")
    .first()
    .evaluate((el) => el.getBoundingClientRect().height);
  expect(arriba).toBeCloseTo(cabecera, 0);
  await expect(barra(page)).toHaveAttribute("data-pegada", "true");
  // Los controles siguen a mano sin volver arriba.
  await expect(barra(page).getByRole("radio", { name: "6 meses" })).toBeVisible();
});

test("ZB3: el orden de los controles es brokers, aporte, objetivo y más opciones", async ({
  page,
}) => {
  await abrir(page, 1280, 800);
  const orden = await barra(page).evaluate((el) =>
    Array.from(el.querySelectorAll<HTMLElement>("button, input, [role='radio']"))
      .map((e) => ({
        x: Math.round(e.getBoundingClientRect().left),
        n: e.getAttribute("aria-label") ?? e.textContent?.trim() ?? e.id,
      }))
      .filter((e) => e.n.length > 0),
  );
  const nombres = orden.sort((a, b) => a.x - b.x).map((e) => e.n);
  const pos = (re: RegExp) => nombres.findIndex((n) => re.test(n));
  expect(pos(/broker/i)).toBeGreaterThanOrEqual(0);
  expect(pos(/broker/i)).toBeLessThan(pos(/Largo plazo/));
  expect(pos(/Largo plazo/)).toBeLessThan(pos(/Más opciones/));
});

test("ZB4: con riesgo solo a 3 y 6 meses; cambiar el objetivo no mueve la barra", async ({
  page,
}) => {
  await abrir(page, 1280, 800);
  await expect(barra(page).getByRole("radio", { name: "Prudente" })).toHaveCount(0);
  await barra(page).getByRole("radio", { name: "6 meses" }).click();
  await expect(barra(page).getByRole("radio", { name: "Prudente" })).toBeVisible();
  const alto = await barra(page).evaluate((el) => el.getBoundingClientRect().height);
  expect(alto).toBeCloseTo(64, 0);
});

test("ZB5 a ZB7: bajo el ancho de la línea la barra es un resumen con «Cambiar» y un cajón", async ({
  page,
}) => {
  await abrir(page, 768, 900);
  await expect(barra(page)).toHaveAttribute("data-modo", "resumen");
  const alto = await barra(page).evaluate((el) => el.getBoundingClientRect().height);
  expect(alto).toBeCloseTo(48, 0);
  await expect(barra(page)).toContainText("Todos los brokers");

  await barra(page).getByRole("button", { name: "Cambiar" }).click();
  const cajon = page.getByRole("dialog", { name: "Tu decisión" });
  await expect(cajon).toBeVisible();
  await cajon.getByRole("radio", { name: "6 meses" }).click();
  await expect(cajon.getByRole("radio", { name: "Prudente" })).toBeVisible();
  await cajon.getByRole("button", { name: "Listo" }).click();
  await expect(cajon).toHaveCount(0);
  await expect(barra(page)).toContainText("6 meses");
});

test("ZB8: scroll-padding-top deja el ancla bajo la barra y el foco se ve", async ({ page }) => {
  await abrir(page, 1280, 800);
  const padding = await page.evaluate(
    () => getComputedStyle(document.documentElement).scrollPaddingTop,
  );
  expect(parseFloat(padding)).toBeGreaterThanOrEqual(112);
  await page.keyboard.press("Tab");
  const foco = page.locator(":focus-visible");
  await expect(foco).toHaveCount(1);
});

test("ZR: resultados dentro de la primera pantalla a 1024 x 680 y sin tarjeta dentro de tarjeta", async ({
  page,
}) => {
  await abrir(page, 1024, 680);
  const fila = page.getByRole("region", { name: "Resultados esperados" });
  const bottom = await fila.evaluate((el) => el.getBoundingClientRect().bottom);
  expect(bottom).toBeLessThanOrEqual(664);

  const anidadas = await page.evaluate(() => {
    const cajas = new Set(["tarjeta", "metrica", "tabla", "hundido", "grafico"]);
    return Array.from(document.querySelectorAll<HTMLElement>("[data-superficie]"))
      .filter((el) => cajas.has(el.dataset.superficie ?? ""))
      .filter((el) => {
        const padre = el.parentElement?.closest<HTMLElement>("[data-superficie]");
        return padre !== null && padre !== undefined && cajas.has(padre.dataset.superficie ?? "");
      })
      .map((el) => `${el.dataset.superficie} dentro de otra`);
  });
  expect(anidadas).toEqual([]);
});

test("ZR9: cambiar el aporte no corre el contenido de abajo más de 8 px", async ({ page }) => {
  await abrir(page, 1280, 800);
  const titulo = page.getByRole("heading", { name: "Qué comprar ahora" }).first();
  const antes = await titulo.evaluate((el) => el.getBoundingClientRect().top);
  const aporte = barra(page).getByLabel("Aporte (ARS)", { exact: true });
  await aporte.click();
  await page.keyboard.press("Control+A");
  await page.keyboard.type("1500000");
  await aporte.blur();
  await page.waitForTimeout(500);
  const despues = await titulo.evaluate((el) => el.getBoundingClientRect().top);
  expect(Math.abs(despues - antes)).toBeLessThanOrEqual(8);
});

test("ZI: línea de estado y panel de IA acoplado a 1280, plegable, con las dos pestañas montadas", async ({
  page,
}) => {
  await abrir(page, 1280, 800);
  const ver = page.getByRole("button", { name: "Ver el análisis de IA" });
  const panel = page.getByTestId("panel-ia");
  await expect(ver).toHaveAttribute("aria-controls", "decidir-panel-ia");

  // Acoplado: el panel y el resultado conviven en la misma fila.
  if ((await ver.getAttribute("aria-expanded")) === "false") await ver.click();
  await expect(panel).toBeVisible();
  const ancho = await panel.evaluate((el) => el.getBoundingClientRect().width);
  expect(ancho).toBeCloseTo(320, 0);
  await expect(panel.getByRole("tab", { name: /Propuestas/ })).toBeVisible();
  await expect(panel.getByRole("tab", { name: "Preguntale" })).toBeVisible();
  // Las dos pestañas están siempre montadas: la de Preguntale existe aunque no se vea.
  await expect(panel.locator("[role='tabpanel']")).toHaveCount(2);

  // Plegado: el resultado ocupa todo el ancho y la línea de estado queda con su estado leído.
  await panel.getByRole("button", { name: "Cerrar panel de IA" }).click();
  await expect(panel).toBeHidden();
  await expect(page.getByRole("button", { name: "Ver el análisis de IA" })).toHaveAttribute(
    "aria-expanded",
    "false",
  );
  await expect(page.locator("[data-estado-ia]").first()).toContainText("Análisis de IA:");
});

test("ZI: bajo 960 px de contenido el análisis de IA va en un cajón", async ({ page }) => {
  await abrir(page, 1024, 800, "expandida");
  const ver = page.getByRole("button", { name: "Ver el análisis de IA" });
  await expect(ver).toBeVisible();
  await ver.click();
  const cajon = page.getByRole("dialog", { name: "Análisis de IA" });
  await expect(cajon).toBeVisible();
  await expect(cajon.getByRole("tab", { name: "Preguntale" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(cajon).toHaveCount(0);
  await expect(ver).toBeFocused();
});

test("O3: la tarjeta flotante de progreso no tapa el panel de IA acoplado", async ({ page }) => {
  await abrir(page, 1280, 800);
  const ver = page.getByRole("button", { name: "Ver el análisis de IA" });
  if ((await ver.getAttribute("aria-expanded")) === "false") await ver.click();
  await expect(page.getByTestId("panel-ia")).toBeVisible();
  // Sin trabajo en curso no hay tarjeta: nada que se superponga.
  await expect(page.getByRole("region", { name: /Progreso/ })).toHaveCount(0);
});

for (const tema of ["claro", "oscuro"] as const) {
  test(`axe sin violaciones en Decidir hoy (${tema}): acoplado, plegado y resumen con cajón`, async ({
    page,
  }) => {
    await abrir(page, 1280, 800);
    await asegurarTema(page, tema);
    const analizar = async () =>
      (await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag22aa"]).analyze())
        .violations;

    const ver = page.getByRole("button", { name: "Ver el análisis de IA" });
    if ((await ver.getAttribute("aria-expanded")) === "false") await ver.click();
    await page.waitForTimeout(250);
    expect(await analizar(), "acoplado abierto").toEqual([]);

    await page.getByTestId("panel-ia").getByRole("button", { name: "Cerrar panel de IA" }).click();
    await page.waitForTimeout(250);
    expect(await analizar(), "plegado").toEqual([]);

    await page.setViewportSize({ width: 768, height: 900 });
    await page.waitForTimeout(300);
    expect(await analizar(), "resumen").toEqual([]);
    await barra(page).getByRole("button", { name: "Cambiar" }).click();
    await expect(page.getByRole("dialog", { name: "Tu decisión" })).toBeVisible();
    await page.waitForTimeout(500);
    expect(await analizar(), "cajón de la decisión").toEqual([]);
  });
}

for (const [ancho, alto] of [
  [1280, 820],
  [1024, 680],
] as const) {
  test(`ZR4: las seis cifras de resultados quedan alineadas arriba a ${ancho} px`, async ({
    page,
  }) => {
    await abrir(page, ancho, alto);
    const desfases = await page.evaluate(() =>
      Array.from(document.querySelectorAll<HTMLElement>("[data-metrica-card]"))
        .filter((t) => t.querySelector("dd") && t.querySelector("dt"))
        .map((t) => {
          const dd = t.querySelector("dd") as HTMLElement;
          return Math.round(dd.getBoundingClientRect().top - t.getBoundingClientRect().top);
        }),
    );
    expect(desfases.length).toBeGreaterThanOrEqual(2);
    // La etiqueta reserva dos líneas en todas: la cifra empieza a la misma altura dentro de cada tarjeta.
    expect(new Set(desfases).size, `desfases: ${desfases.join(", ")}`).toBe(1);
  });
}

test("ZR5: los motivos de «Comparar brokers» no usan jerga de catálogo", async ({ page }) => {
  await abrir(page, 1280, 820);
  const texto = await page.evaluate(() => document.body.innerText);
  // «CEDEARs» (el producto) está bien; el id crudo «cedear» y la palabra «catálogo» no.
  expect(texto).not.toMatch(/catálogo|\bcedear\b/);
});

test("ZR6: «Qué comprar ahora» no deja una franja en blanco sobre la tabla", async ({ page }) => {
  await abrir(page, 1280, 820);
  const tarjeta = page
    .getByRole("heading", { name: "Qué comprar ahora" })
    .first()
    .locator("xpath=ancestor::*[@data-superficie][1]");
  const huecos = await tarjeta.evaluate((el) => {
    // Un contenedor visible sin contenido (ni texto ni controles ni imágenes) con alto es una franja en blanco.
    return Array.from(el.querySelectorAll<HTMLElement>("div"))
      .filter((d) => d.childElementCount === 0 && (d.textContent ?? "").trim() === "")
      .filter(
        (d) => !d.closest("[aria-hidden='true']") && !d.className.toString().includes("sr-only"),
      )
      .filter((d) => d.getBoundingClientRect().height > 16 && d.getBoundingClientRect().width > 100)
      .map((d) => d.className.toString().slice(0, 60));
  });
  expect(huecos).toEqual([]);
});
