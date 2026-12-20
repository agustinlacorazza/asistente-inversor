import { expect, test } from "@playwright/test";
import { abrirPantalla, PANTALLAS_E10, prepararEntorno } from "./pantallasE10";

// DS6 y DS7: ningún texto menor a 12 px y los espacios de las superficies y los chips, en la grilla de 4 px.

const entorno = prepararEntorno();

for (const pantalla of PANTALLAS_E10) {
  for (const tema of ["claro", "oscuro"] as const) {
    test(`DS6/DS7: ${pantalla.slug} en ${tema}: texto de 12 px o más y espaciado en la grilla de 4`, async ({
      page,
    }) => {
      await abrirPantalla(page, entorno, pantalla.ruta, tema);
      const hallazgos = await page.evaluate(() => {
        const problemas: string[] = [];
        const visible = (el: Element): boolean => {
          const r = el.getBoundingClientRect();
          const s = getComputedStyle(el);
          return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none";
        };
        // DS6: todo elemento HTML con texto propio mide 12 px o más (el texto de los SVG se escala con el dibujo).
        for (const el of Array.from(document.body.querySelectorAll("*"))) {
          if (el instanceof SVGElement || !visible(el)) continue;
          if (el.closest(".sr-only")) continue;
          const propio = Array.from(el.childNodes).some(
            (n) => n.nodeType === Node.TEXT_NODE && (n.textContent ?? "").trim().length > 0,
          );
          if (!propio) continue;
          const tam = parseFloat(getComputedStyle(el).fontSize);
          if (tam < 12) {
            problemas.push(
              `${el.tagName.toLowerCase()} ${tam}px «${(el.textContent ?? "").trim().slice(0, 30)}»`,
            );
          }
        }
        // DS7: el padding de cada superficie y el alto de cada chip son múltiplos de 4.
        const mult4 = (px: number) => Math.abs(px / 4 - Math.round(px / 4)) < 0.01;
        for (const el of Array.from(document.querySelectorAll("[data-superficie]"))) {
          if (!visible(el)) continue;
          const s = getComputedStyle(el);
          for (const lado of [
            "paddingTop",
            "paddingRight",
            "paddingBottom",
            "paddingLeft",
          ] as const) {
            const v = parseFloat(s[lado]);
            if (!mult4(v))
              problemas.push(`superficie ${el.getAttribute("data-superficie")} ${lado}=${v}`);
          }
        }
        for (const el of Array.from(document.querySelectorAll("[data-chip]"))) {
          if (!visible(el)) continue;
          const alto = el.getBoundingClientRect().height;
          if (!mult4(alto)) problemas.push(`chip alto=${alto} «${(el.textContent ?? "").trim()}»`);
        }
        return problemas;
      });
      expect(hallazgos).toEqual([]);
    });
  }
}
