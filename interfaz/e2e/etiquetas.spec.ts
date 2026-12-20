import { expect, test } from "@playwright/test";
import { abrirPantalla, prepararEntorno } from "./pantallasE10";

// DS9: una clase de activo tiene un solo nombre corto en toda la aplicación; el nombre largo vive en el globo.

const entorno = prepararEntorno();

const PANTALLAS = [
  ["Decidir hoy", "/decidir"],
  ["Planes", "/estrategia?pestana=planes"],
  ["Cartera", "/cartera"],
] as const;

for (const [nombre, ruta] of PANTALLAS) {
  test(`DS9: ${nombre} usa «Pesos» para la clase pesos y no los nombres largos como etiqueta`, async ({
    page,
  }) => {
    await abrirPantalla(page, entorno, ruta);
    const visible = await page.evaluate(() => document.body.innerText);
    expect(visible).not.toMatch(/Letras y bonos CER en pesos/);
    expect(visible).not.toMatch(/Liquidez en pesos/);
    expect(visible).not.toMatch(/Renta fija en pesos/);
  });
}

test("DS9: en Planes y en Decidir hoy la clase pesos se llama igual", async ({ page }) => {
  const nombres: string[] = [];
  for (const [, ruta] of PANTALLAS.slice(0, 2)) {
    await abrirPantalla(page, entorno, ruta);
    const hay = await page.getByText(/^Pesos(\s|$)/).count();
    nombres.push(hay > 0 ? "Pesos" : "(no aparece)");
  }
  expect(nombres).toEqual(["Pesos", "Pesos"]);
});
