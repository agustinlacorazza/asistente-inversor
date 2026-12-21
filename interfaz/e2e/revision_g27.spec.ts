import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { iniciarServidor, type InfoServidor } from "./servidorDePrueba";

// Revisión de G27: lo que solo se puede comprobar midiendo en el navegador (texto cortado).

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

async function abrir(page: Page, ancho: number, alto: number): Promise<void> {
  await page.setViewportSize({ width: ancho, height: alto });
  await page.addInitScript(() => {
    window.localStorage.setItem("inversor.barraLateral", "colapsada");
  });
  await page.context().addCookies(cookies);
  await page.goto(`${servidor.info.urlBase}/decidir`, { waitUntil: "networkidle" });
  await expect(page.getByRole("region", { name: "Resultados esperados" })).toHaveAttribute(
    "aria-busy",
    "false",
  );
}

const barra = (page: Page) => page.getByTestId("barra-decision");

for (const ancho of [1280, 1024]) {
  test(`UX1: «Ctrl K» queda en el renglón del buscador, a la derecha, a ${ancho} px`, async ({
    page,
  }) => {
    await abrir(page, ancho, 800);
    const medidas = await page.evaluate(() => {
      const kbd = document.querySelector("header kbd") as HTMLElement;
      const boton = kbd.closest("button") as HTMLButtonElement;
      const texto = kbd.previousElementSibling as HTMLElement;
      const caja = (el: Element) => el.getBoundingClientRect();
      return {
        desfaseVertical: Math.abs(
          caja(kbd).top + caja(kbd).height / 2 - (caja(texto).top + caja(texto).height / 2),
        ),
        separacionDerecha: caja(boton).right - caja(kbd).right,
        dentro: caja(kbd).top >= caja(boton).top && caja(kbd).bottom <= caja(boton).bottom,
      };
    });
    expect(medidas.dentro).toBe(true);
    expect(medidas.desfaseVertical).toBeLessThanOrEqual(3);
    expect(medidas.separacionDerecha).toBeLessThanOrEqual(16);
  });

  test(`UX2: ninguna línea de procedencia queda cortada a ${ancho} px`, async ({ page }) => {
    await abrir(page, ancho, 800);
    const cortadas = await page.evaluate(() =>
      Array.from(document.querySelectorAll<HTMLElement>("[data-procedencia-linea]"))
        .filter((l) => l.getBoundingClientRect().width > 0)
        .filter((l) => l.scrollWidth > l.clientWidth + 1)
        .map((l) => l.textContent ?? ""),
    );
    expect(cortadas).toEqual([]);
    const ccl = page.locator("[data-metrica-card]", { hasText: "Dólar CCL" }).first();
    await expect(ccl.locator("[data-procedencia-linea]")).not.toContainText("Último");
  });
}

test("UX3: la línea de estado de la IA no corta el texto a 1024 px", async ({ page }) => {
  await abrir(page, 1024, 800);
  const cortados = await page.evaluate(() =>
    Array.from(document.querySelectorAll<HTMLElement>("[data-estado-ia] p span"))
      .filter((s) => s.scrollWidth > s.clientWidth + 1)
      .map((s) => s.textContent ?? ""),
  );
  expect(cortados).toEqual([]);
});

/** Deja elegidos solo los brokers cuya fila contiene esos nombres (el selector arranca con todos). */
async function elegirBrokers(page: Page, nombres: readonly string[]): Promise<void> {
  const boton = barra(page).getByRole("button", { name: /Brokers/ });
  await boton.click();
  const panel = page.getByRole("dialog", { name: /[Bb]rokers/ });
  await expect(panel).toBeVisible();
  const casillas = panel.getByRole("checkbox");
  const total = await casillas.count();
  // La primera casilla es «Todos». Se recorren dos veces: la primera destilda, así nunca queda la lista vacía.
  for (let pasada = 0; pasada < 2; pasada++) {
    for (let i = 1; i < total; i++) {
      const fila = await casillas
        .nth(i)
        .evaluate((e) => e.closest("label,li,div")?.textContent ?? "");
      const quiero = nombres.some((n) => fila.includes(n));
      const marcada = (await casillas.nth(i).getAttribute("aria-checked")) === "true";
      if (quiero !== marcada && (pasada === 1 || marcada)) await casillas.nth(i).click();
    }
  }
  await page.keyboard.press("Escape");
}

async function chipsCortados(page: Page): Promise<string[]> {
  return barra(page)
    .getByRole("button", { name: /Brokers/ })
    .evaluate((boton) => {
      const limite = boton.getBoundingClientRect();
      const flecha = boton.querySelector("svg:last-of-type")?.getBoundingClientRect();
      const derecha = flecha && flecha.width > 0 ? flecha.left : limite.right;
      return Array.from(boton.querySelectorAll<HTMLElement>("[data-chip]"))
        .filter((chip) => {
          const c = chip.getBoundingClientRect();
          const texto = chip.querySelector<HTMLElement>(":scope > span:last-child");
          const recortadoPorDentro = texto ? texto.scrollWidth > texto.clientWidth + 1 : false;
          return recortadoPorDentro || c.right > derecha + 0.5 || c.left < limite.left - 0.5;
        })
        .map((chip) => chip.textContent ?? "");
    });
}

// Los nombres cortos más anchos del catálogo, de a dos y de a tres.
for (const nombres of [
  ["Balanz", "Cocos"],
  ["Balanz", "Cocos", "Bull"],
]) {
  test(`UX4: con ${nombres.join(", ")} elegidos ningún chip queda cortado`, async ({ page }) => {
    await abrir(page, 1280, 800);
    await elegirBrokers(page, nombres);
    await expect(barra(page).getByRole("button", { name: /Brokers/ })).toHaveAccessibleName(
      new RegExp(nombres[0] ?? ""),
    );
    await expect(barra(page).locator("[data-chip]").first()).toBeVisible();
    expect(await chipsCortados(page)).toEqual([]);
  });
}

test("UX8: a 1024 px, con 6 meses, riesgo y «Más opciones (1)», la barra no se sale", async ({
  page,
}) => {
  await abrir(page, 1024, 800);
  await expect(barra(page)).toHaveAttribute("data-modo", "linea");
  await barra(page).getByRole("radio", { name: "6 meses" }).click();
  await elegirBrokers(page, ["Balanz", "Cocos", "Bull"]);
  // Los datos sembrados no tienen tenencias, así que la opción no se puede activar: se escribe su rótulo más largo.
  await barra(page)
    .getByRole("button", { name: /Más opciones/ })
    .evaluate((boton) => {
      const rotulo = boton.querySelector(":scope > span");
      if (rotulo) rotulo.textContent = "Más opciones (1)";
    });
  await expect(barra(page).getByRole("button", { name: "Más opciones (1)" })).toBeVisible();
  const medidas = await barra(page).evaluate((el) => {
    const limite = el.getBoundingClientRect();
    const boton = Array.from(el.querySelectorAll("button")).at(-1) as HTMLElement;
    return {
      sobra: el.scrollWidth - el.clientWidth,
      margen: limite.right - boton.getBoundingClientRect().right,
    };
  });
  expect(medidas.sobra).toBeLessThanOrEqual(0);
  expect(medidas.margen).toBeGreaterThanOrEqual(0);
});
