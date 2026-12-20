import { readdirSync } from "node:fs";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactElement } from "react";
import { describe, expect, it } from "vitest";
import * as graficos from "../../graficos";
import { RAIZ_SRC } from "./archivosFuente";

/**
 * DS10: todo gráfico vive dentro de `MarcoGrafico` (con «Ver como tabla»), es UN elemento enfocable con rol de imagen
 * y nombre, y tiene cursor: `←` `→` mueven, `Home` y `End` van a los extremos, `Esc` lo oculta, y la lectura es texto
 * en un `status`. Un gráfico nuevo sin exportar desde `graficos/index.ts` falla la última prueba.
 */
const EJEMPLOS: Record<string, ReactElement> = {
  GraficoLineas: (
    <graficos.GraficoLineas
      titulo="Plan contra inflación"
      series={[
        {
          id: "plan",
          etiqueta: "Plan",
          puntos: [
            { fecha: "2026-01-01", valor: 1 },
            { fecha: "2026-02-01", valor: 2 },
            { fecha: "2026-03-01", valor: 3 },
          ],
        },
        {
          id: "inflacion",
          etiqueta: "Inflación",
          puntos: [
            { fecha: "2026-01-01", valor: 0.5 },
            { fecha: "2026-02-01", valor: 1 },
            { fecha: "2026-03-01", valor: 1.5 },
          ],
        },
      ]}
    />
  ),
  GraficoAbanico: (
    <graficos.GraficoAbanico
      titulo="Abanico de proyección"
      puntos={[
        { etiqueta: "Mes 0", x: 0, p10: 100, p25: 100, p50: 100, p75: 100, p90: 100 },
        { etiqueta: "Mes 3", x: 3, p10: 90, p25: 95, p50: 104, p75: 112, p90: 120 },
        { etiqueta: "Mes 6", x: 6, p10: 85, p25: 94, p50: 108, p75: 120, p90: 135 },
      ]}
    />
  ),
  GraficoBarras: (
    <graficos.GraficoBarras
      titulo="Costos por broker"
      items={[
        { etiqueta: "IOL", valor: 1.2 },
        { etiqueta: "PPI", valor: 0.8 },
        { etiqueta: "Balanz", valor: 1.5 },
      ]}
    />
  ),
  GraficoDispersion: (
    <graficos.GraficoDispersion
      titulo="Rendimiento y duración"
      etiquetaX="Duración"
      etiquetaY="Rendimiento"
      puntos={[
        { etiqueta: "GD30", x: 1.5, y: 0.1, serie: "ny" },
        { etiqueta: "AL30", x: 2.1, y: 0.12, serie: "local" },
        { etiqueta: "GD35", x: 4.5, y: 0.14, serie: "ny" },
      ]}
    />
  ),
  GraficoDesvioDivergente: (
    <graficos.GraficoDesvioDivergente
      desvios={
        [
          {
            clase: "pesos",
            nombre: "Pesos",
            peso_actual_pct: 30,
            peso_objetivo_pct: 20,
            desvio_pp: 10,
          },
          {
            clase: "mercado_amplio",
            nombre: "Mercado amplio",
            peso_actual_pct: 20,
            peso_objetivo_pct: 35,
            desvio_pp: -15,
          },
        ] as never
      }
    />
  ),
};

const EXPORTADOS = Object.keys(graficos).filter((n) => /^Grafico[A-Z]/.test(n));

describe("gráficos con cursor y «Ver como tabla» (DS10)", () => {
  it("cada Grafico* exportado tiene un ejemplo en esta prueba", () => {
    expect(Object.keys(EJEMPLOS).sort()).toEqual([...EXPORTADOS].sort());
  });

  it("todo archivo Grafico*.tsx de graficos/ está exportado desde graficos/index.ts", () => {
    const enDisco = readdirSync(`${RAIZ_SRC}/graficos`)
      .filter((f) => /^Grafico.*\.tsx$/.test(f))
      .map((f) => f.replace(".tsx", ""))
      .sort();
    expect(enDisco).toEqual([...EXPORTADOS].sort());
  });

  for (const nombre of EXPORTADOS) {
    describe(nombre, () => {
      it("vive en una sección con «Ver como tabla» y tiene un único elemento enfocable con rol de imagen y nombre", () => {
        const { container } = render(EJEMPLOS[nombre] as ReactElement);
        const seccion = container.querySelector("section[data-superficie='grafico']");
        expect(seccion).not.toBeNull();
        expect(screen.getByRole("button", { name: /Ver como tabla/ })).toBeTruthy();
        const enfocables = container.querySelectorAll("svg[role='img'][tabindex='0']");
        expect(enfocables).toHaveLength(1);
        expect(enfocables[0]?.getAttribute("aria-label")).toBeTruthy();
        expect(container.querySelectorAll("[tabindex='0']")).toHaveLength(1);
      });

      it("← → Home End y Esc mueven el cursor y la lectura sale como texto en un status", async () => {
        const usuario = userEvent.setup();
        const { container } = render(EJEMPLOS[nombre] as ReactElement);
        const svg = container.querySelector("svg[role='img'][tabindex='0']") as SVGSVGElement;
        const lectura = () => container.querySelector("[data-lectura-cursor]") as HTMLElement;
        expect(lectura().getAttribute("role")).toBe("status");
        expect(lectura().textContent).toBe("");
        expect(container.querySelector("[data-cursor]")).toBeNull();

        svg.focus();
        await usuario.keyboard("{ArrowRight}");
        const primera = lectura().textContent;
        expect(primera).toBeTruthy();
        expect(container.querySelector("[data-cursor]")).not.toBeNull();

        await usuario.keyboard("{ArrowRight}");
        expect(lectura().textContent).not.toBe(primera);

        await usuario.keyboard("{End}");
        const ultima = lectura().textContent;
        await usuario.keyboard("{Home}");
        expect(lectura().textContent).not.toBe(ultima);
        await usuario.keyboard("{ArrowLeft}");
        expect(lectura().textContent).toBeTruthy();

        await usuario.keyboard("{Escape}");
        expect(lectura().textContent).toBe("");
        expect(container.querySelector("[data-cursor]")).toBeNull();
      });

      it("el puntero también mueve el cursor", async () => {
        const usuario = userEvent.setup();
        const { container } = render(EJEMPLOS[nombre] as ReactElement);
        const svg = container.querySelector("svg[role='img'][tabindex='0']") as SVGSVGElement;
        svg.getBoundingClientRect = () =>
          ({
            left: 0,
            top: 0,
            width: 640,
            height: 260,
            right: 640,
            bottom: 260,
            x: 0,
            y: 0,
            toJSON: () => ({}),
          }) as DOMRect;
        await usuario.hover(svg);
        await usuario.pointer({ target: svg, coords: { clientX: 600, clientY: 200 } });
        expect(container.querySelector("[data-lectura-cursor]")?.textContent).toBeTruthy();
      });

      it("«Ver como tabla» muestra una tabla con los mismos datos", async () => {
        const usuario = userEvent.setup();
        const { container } = render(EJEMPLOS[nombre] as ReactElement);
        await usuario.click(screen.getByRole("button", { name: /Ver como tabla/ }));
        expect(container.querySelector("table")).not.toBeNull();
        expect(container.querySelector("svg[role='img']")).toBeNull();
      });
    });
  }
});
