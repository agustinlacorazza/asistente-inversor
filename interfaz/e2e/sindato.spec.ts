import { expect, test } from "@playwright/test";
import { abrirPantalla, PANTALLAS_E10, prepararEntorno } from "./pantallasE10";

// DS8: nunca «s/d» a la vista; «Sin dato» siempre con la misma forma (texto llano, peso 400, sin fondo ni borde).

const entorno = prepararEntorno();

for (const pantalla of PANTALLAS_E10) {
  test(`DS8: ${pantalla.slug} no muestra «s/d» y todo «Sin dato» tiene la misma forma`, async ({
    page,
  }) => {
    await abrirPantalla(page, entorno, pantalla.ruta);
    const visible = await page.evaluate(() => document.body.innerText);
    expect(visible).not.toMatch(/(^|[^\p{L}])s\/d([^\p{L}]|$)/iu);

    const formas = await page.evaluate(() =>
      Array.from(document.querySelectorAll<HTMLElement>("span"))
        .filter(
          (el) =>
            el.childElementCount <= 1 &&
            (el.textContent ?? "").trim() === "Sin dato" &&
            el.getBoundingClientRect().width > 0 &&
            !el.closest(".sr-only"),
        )
        .map((el) => {
          const s = getComputedStyle(el);
          return {
            donde: el.outerHTML.slice(0, 160),
            peso: s.fontWeight,
            fondo: s.backgroundColor,
            borde: s.borderTopWidth,
            familia: s.fontFamily.split(",")[0]?.replace(/["']/g, "").trim() ?? "",
          };
        }),
    );
    for (const forma of formas) {
      expect(forma.peso, forma.donde).toBe("400");
      // Transparente: cuatro componentes y la opacidad en 0.
      const componentes = forma.fondo.split(",").map((c) => c.replace(/[^\d.]/g, ""));
      expect(componentes.length === 4 && Number(componentes[3]) === 0, forma.fondo).toBe(true);
      expect(forma.borde).toBe("0px");
      expect(forma.familia).not.toMatch(/mono/i);
    }
  });
}
