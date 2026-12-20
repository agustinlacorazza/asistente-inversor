import { expect, test } from "@playwright/test";
import { abrirPantalla, PANTALLAS_E10, prepararEntorno } from "./pantallasE10";

// DS12: ninguna pantalla muestra la jerga estadística; el término técnico, si existe, vive en el globo de ayuda.

const entorno = prepararEntorno();
const JERGA = /\b(CVaR|VaR|P10|P25|P50|P75|P90|percentil(es)?|ex ante|ex post)\b/i;

for (const pantalla of PANTALLAS_E10) {
  test(`DS12: ${pantalla.slug} no muestra CVaR, percentiles ni «ex ante»`, async ({ page }) => {
    await abrirPantalla(page, entorno, pantalla.ruta);
    const visible = await page.evaluate(() => document.body.innerText);
    expect(visible).not.toMatch(JERGA);
  });
}
