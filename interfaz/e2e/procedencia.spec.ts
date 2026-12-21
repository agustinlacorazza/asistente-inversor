import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { iniciarServidor, type InfoServidor } from "./servidorDePrueba";

// G27 Parte 2: toda cifra de las pantallas con tarjetas de métrica lleva su línea de procedencia con
// la gramática única `<fuente>[ · <fecha corta>][ · <calificativo>]`.

const GRAMATICA =
  /^((cálculo propio|cargado por vos|sin dato|fuente sin dato|tarifario de [\p{L}\d .&-]+|[A-ZÁÉÍÓÚÑ][\p{L}\d .&/-]*)( · \d{1,2} [a-z]{3}( \d{4})?)?|tarifario de [\p{L}\d .&-]+ · fecha sin dato)( · (hace \d+ días|orientativo|supuesto))?$/u;

let servidor: { info: InfoServidor; cerrar: () => void };
let cookies: Awaited<ReturnType<BrowserContext["cookies"]>> = [];

test.beforeAll(async ({ browser }) => {
  servidor = await iniciarServidor("sembrado");
  const contexto = await browser.newContext();
  const pagina = await contexto.newPage();
  await pagina.goto(servidor.info.urlArranque, { waitUntil: "networkidle" });
  cookies = await contexto.cookies();
  await contexto.close();
});

test.afterAll(() => {
  servidor.cerrar();
});

async function lineasDe(page: Page): Promise<{ tarjetas: number; lineas: string[] }> {
  return page.evaluate(() => {
    const tarjetas = Array.from(document.querySelectorAll<HTMLElement>("[data-metrica-card]"));
    const lineas = tarjetas.map((t) => {
      const linea = t.querySelector<HTMLElement>("[data-procedencia-linea]");
      if (!linea) return "";
      const r = linea.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) return "";
      return (linea.textContent ?? "").replace(/^Fuente:\s*/, "").trim();
    });
    return { tarjetas: tarjetas.length, lineas };
  });
}

for (const [nombre, ruta] of [
  ["Decidir hoy", "/decidir"],
  ["Mercados, Argentina y mundo", "/mercados?pestana=argentina"],
  ["Sistema, IA", "/observatorio?pestana=configuracion&seccion=ia"],
] as const) {
  test(`PR1: cada tarjeta de métrica de ${nombre} muestra su línea de procedencia`, async ({
    page,
  }) => {
    await page.context().addCookies(cookies);
    await page.goto(`${servidor.info.urlBase}${ruta}`, { waitUntil: "networkidle" });
    await page.waitForTimeout(400);
    const { tarjetas, lineas } = await lineasDe(page);
    expect(tarjetas, `${nombre}: no hay tarjetas de métrica`).toBeGreaterThan(0);
    for (const linea of lineas) {
      expect(linea, `${nombre}: una tarjeta quedó sin línea de procedencia`).not.toBe("");
      expect(linea, linea).toMatch(GRAMATICA);
      expect(linea).not.toMatch(/s\/d/i);
    }
  });
}

test("PR2: la línea de procedencia se anuncia como «Fuente: …» para el lector de pantalla", async ({
  page,
}) => {
  await page.context().addCookies(cookies);
  await page.goto(`${servidor.info.urlBase}/decidir`, { waitUntil: "networkidle" });
  const primera = page.locator("[data-metrica-card] [data-procedencia-linea]").first();
  await expect(primera).toBeVisible();
  expect(((await primera.textContent()) ?? "").startsWith("Fuente:")).toBe(true);
  // El prefijo no se ve: solo lo lee el lector de pantalla (queda recortado a 1 px).
  const caja = await primera.locator("span.sr-only").evaluate((el) => el.getBoundingClientRect());
  expect(caja.width).toBeLessThanOrEqual(1);
});
