import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { SinDato, conDato } from "./SinDato";

describe("SinDato (G26 §5.2)", () => {
  it("dice «Sin dato» con el mismo peso (400) y color (texto-2) en todos los tamaños", () => {
    for (const tamano of ["etiqueta", "cuerpo", "cifra"] as const) {
      const { container, unmount } = render(<SinDato tamano={tamano} />);
      const raiz = container.firstElementChild as HTMLElement;
      expect(raiz.textContent).toBe("Sin dato");
      expect(raiz.className).toContain("font-normal");
      // N1: aunque la columna de la tabla sea monoespaciada, «Sin dato» va siempre en la tipografía del texto.
      expect(raiz.className).toContain("font-sans");
      expect(raiz.className).toContain("text-texto-2");
      expect(raiz.className).not.toMatch(/font-(medium|semibold|bold)/);
      expect(raiz.className).not.toContain("text-texto-3");
      unmount();
    }
  });

  it("lleva ícono en etiqueta y cuerpo, y ninguno en la cifra", () => {
    const { container, rerender } = render(<SinDato />);
    expect(container.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
    rerender(<SinDato tamano="cuerpo" />);
    expect(container.querySelector("svg")).not.toBeNull();
    rerender(<SinDato tamano="cifra" />);
    expect(container.querySelector("svg")).toBeNull();
  });

  it("el tamaño de la cifra usa la escala de la métrica", () => {
    const { container } = render(<SinDato tamano="cifra" />);
    expect((container.firstElementChild as HTMLElement).className).toContain("text-kpi");
  });

  it("con motivo lo expone en aria-describedby y en un globo, y sin motivo no", async () => {
    const usuario = userEvent.setup();
    const { container, rerender } = render(<SinDato />);
    expect(container.querySelector("[aria-describedby]")).toBeNull();
    rerender(<SinDato motivo="La fuente no informó este dato." />);
    const raiz = container.querySelector("[aria-describedby]") as HTMLElement;
    const id = raiz.getAttribute("aria-describedby") ?? "";
    expect(document.getElementById(id)?.textContent).toBe("La fuente no informó este dato.");
    expect(document.getElementById(id)?.className).toContain("sr-only");
    await usuario.hover(raiz);
    expect((await screen.findByRole("tooltip")).textContent).toContain(
      "La fuente no informó este dato.",
    );
  });

  it("conDato muestra el número formateado, y «Sin dato» (nunca «s/d») cuando falta", () => {
    const { container, rerender } = render(<>{conDato(1.5, (v) => `US$ ${v}`)}</>);
    expect(container.textContent).toBe("US$ 1.5");
    for (const faltante of [null, undefined, Number.NaN]) {
      rerender(<>{conDato(faltante, (v) => `US$ ${v}`)}</>);
      expect(container.textContent).toBe("Sin dato");
      expect(container.textContent).not.toContain("s/d");
    }
    rerender(<>{conDato(0, (v) => `US$ ${v}`)}</>);
    expect(container.textContent).toBe("US$ 0");
  });
});
