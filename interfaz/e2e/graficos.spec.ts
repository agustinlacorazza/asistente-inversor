import { expect, test } from "@playwright/test";
import { abrirPantalla, prepararEntorno } from "./pantallasE10";

// DS10: cada gráfico tiene cursor (mouse y teclado), una lectura en texto y «Ver como tabla».

const entorno = prepararEntorno();

// Con la base sembrada, Proyecciones y Reglas no tienen datos para dibujar (muestran su estado vacío): sus gráficos se
// prueban en Vitest (`pruebas/reglas/graficos.test.tsx`). Acá van las pantallas que sí dibujan.
const PANTALLAS_CON_GRAFICOS = [
  ["Cartera", "/cartera"],
  ["Mercados, bonos", "/mercados?pestana=bonos"],
] as const;

for (const [nombre, ruta] of PANTALLAS_CON_GRAFICOS) {
  test(`DS10: los gráficos de ${nombre} tienen cursor, lectura y «Ver como tabla»`, async ({
    page,
  }) => {
    await abrirPantalla(page, entorno, ruta);
    const graficos = page.locator("svg[role='img'][tabindex='0']:not([data-chispa])");
    const cantidad = await graficos.count();
    expect(cantidad, `${nombre}: no hay gráficos`).toBeGreaterThan(0);
    for (let i = 0; i < cantidad; i++) {
      const grafico = graficos.nth(i);
      const seccion = grafico.locator("xpath=ancestor::section[@data-superficie='grafico'][1]");
      await expect(seccion.getByRole("button", { name: /Ver como tabla/ })).toBeVisible();
      await grafico.focus();
      await page.keyboard.press("ArrowRight");
      const lectura = seccion.locator("[data-lectura-cursor]");
      await expect(lectura).not.toHaveText("");
      // Una línea horizontal (barras) mide 0 de alto: alcanza con que esté en la página.
      await expect(seccion.locator("[data-cursor]").first()).toBeAttached();
      await page.keyboard.press("Escape");
      await expect(lectura).toHaveText("");
      const caja = await grafico.boundingBox();
      if (caja) {
        await page.mouse.move(caja.x + caja.width * 0.6, caja.y + caja.height * 0.5);
        await expect(lectura).not.toHaveText("");
      }
    }
  });
}
