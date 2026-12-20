import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { iniciarServidor, type InfoServidor } from "./servidorDePrueba";

/** Las pantallas que las reglas de E10 miran (las mismas ocho de las capturas visuales). */
export const PANTALLAS_E10: ReadonlyArray<{ slug: string; ruta: string; titulo: string }> = [
  { slug: "decidir", ruta: "/decidir", titulo: "Decidir hoy" },
  { slug: "bonos", ruta: "/mercados?pestana=bonos", titulo: "Bonos en dólares" },
  { slug: "observatorio", ruta: "/observatorio", titulo: "Observatorio y sistema" },
  { slug: "planes", ruta: "/estrategia?pestana=planes", titulo: "Planes" },
  { slug: "proyecciones", ruta: "/estrategia?pestana=proyecciones", titulo: "Proyecciones" },
  { slug: "reglas", ruta: "/estrategia?pestana=reglas", titulo: "Reglas" },
  {
    slug: "sistema-perfil",
    ruta: "/observatorio?pestana=configuracion&seccion=perfil",
    titulo: "Observatorio y sistema",
  },
  {
    slug: "sistema-ia",
    ruta: "/observatorio?pestana=configuracion&seccion=ia",
    titulo: "Observatorio y sistema",
  },
];

export interface Entorno {
  servidor: () => { info: InfoServidor; cerrar: () => void };
  cookies: () => Awaited<ReturnType<BrowserContext["cookies"]>>;
}

/** Levanta el servidor sembrado una vez por archivo y reutiliza la cookie de sesión. */
export function prepararEntorno(): Entorno {
  let servidor: { info: InfoServidor; cerrar: () => void } | null = null;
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
    servidor?.cerrar();
  });
  return {
    servidor: () => {
      if (!servidor) throw new Error("servidor sin iniciar");
      return servidor;
    },
    cookies: () => cookies,
  };
}

export async function abrirPantalla(
  page: Page,
  entorno: Entorno,
  ruta: string,
  tema: "claro" | "oscuro" = "claro",
): Promise<void> {
  await page.setViewportSize({ width: 1280, height: 820 });
  await page.context().addCookies(entorno.cookies());
  await page.goto(`${entorno.servidor().info.urlBase}${ruta}`, { waitUntil: "networkidle" });
  for (let i = 0; i < 3; i++) {
    const actual = await page.evaluate(() => document.documentElement.getAttribute("data-tema"));
    if ((actual === "oscuro") === (tema === "oscuro")) break;
    await page.getByRole("button", { name: /Tema/ }).click();
    await page.waitForTimeout(150);
  }
  await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
  await page.waitForTimeout(300);
}
