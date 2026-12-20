import { expect, test } from "@playwright/test";
import { abrirPantalla, PANTALLAS_E10, prepararEntorno } from "./pantallasE10";

// Parte 4.1: ninguna superficie dentro de otra. Un `Hundido` solo va dentro de una tarjeta o un panel y nunca dentro
// de otro `Hundido`. Se prueba en las ocho pantallas, en claro y en oscuro.

const entorno = prepararEntorno();

for (const pantalla of PANTALLAS_E10) {
  for (const tema of ["claro", "oscuro"] as const) {
    test(`cajas: ${pantalla.slug} en ${tema} no anida superficies`, async ({ page }) => {
      await abrirPantalla(page, entorno, pantalla.ruta, tema);
      const anidadas = await page.evaluate(() => {
        const problemas: string[] = [];
        for (const el of Array.from(document.querySelectorAll<HTMLElement>("[data-superficie]"))) {
          const tipo = el.getAttribute("data-superficie") ?? "";
          const padre = el.parentElement?.closest("[data-superficie]");
          if (!padre) continue;
          const tipoPadre = padre.getAttribute("data-superficie") ?? "";
          const permitido =
            tipo === "hundido" && (tipoPadre === "tarjeta" || tipoPadre === "panel");
          if (!permitido) problemas.push(`${tipo} dentro de ${tipoPadre}`);
        }
        return problemas;
      });
      expect(anidadas).toEqual([]);
    });
  }
}
