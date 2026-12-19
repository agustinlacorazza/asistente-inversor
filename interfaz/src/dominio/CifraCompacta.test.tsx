import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import { Cifra } from "./index";

describe("Cifra compacta (G24 §1.3)", () => {
  it("con compacta=si muestra el formato compacto, el valor completo en sr-only y nombre para el lector", () => {
    const { container } = render(
      <Cifra etiqueta="Escenario muy malo" valor={-1_124_444} formato="pesos" compacta="si" />,
    );
    const visible = container.querySelector("[data-compacta='si']");
    expect(visible?.textContent).toBe("−$ 1,12 M");
    expect(visible?.getAttribute("aria-hidden")).toBe("true");
    expect(container.querySelector(".sr-only")?.textContent).toBe(
      "Escenario muy malo: menos 1.124.444 pesos",
    );
    expect(container.querySelector("[data-compacta='si']")?.className).toContain(
      "whitespace-nowrap",
    );
  });

  it("el globo sobre la cifra compacta muestra el valor completo", async () => {
    const user = userEvent.setup();
    const { container } = render(<Cifra valor={1_124_444} formato="pesos" compacta="si" />);
    await user.hover(container.querySelector("[data-compacta='si']") as Element);
    const globo = await screen.findByRole("tooltip", {}, { timeout: 2000 });
    expect(globo.textContent).toBe("$ 1.124.444");
  });

  it("la cifra compacta no suma paradas de Tab", () => {
    const { container } = render(<Cifra valor={1_124_444} formato="pesos" compacta="si" />);
    expect(container.querySelectorAll("button, [tabindex]")).toHaveLength(0);
  });

  it("con compacta=no muestra el monto completo aunque sea grande", () => {
    render(<Cifra valor={999_999_999} formato="pesos" compacta="no" />);
    expect(screen.getByText("$ 999.999.999")).toBeTruthy();
  });

  it("si el entorno no puede medir (jsdom) deja la cifra completa en modo auto", () => {
    const { container } = render(<Cifra valor={999_999_999} formato="pesos" />);
    expect(screen.getByText("$ 999.999.999")).toBeTruthy();
    expect(container.querySelector("[data-compacta]")).toBeNull();
  });

  it("con signo escribe el «+» y también lo compacta", () => {
    const { rerender, container } = render(<Cifra valor={25_000} formato="pesos" signo />);
    expect(screen.getByText("+$ 25.000")).toBeTruthy();
    rerender(<Cifra valor={1_250_000} formato="pesos" signo compacta="si" />);
    expect(container.querySelector("[data-compacta='si']")?.textContent).toBe("+$ 1,25 M");
    expect(container.querySelector(".sr-only")?.textContent).toBe("más 1.250.000 pesos");
    rerender(<Cifra valor={0} formato="pesos" signo />);
    expect(screen.getByText("$ 0")).toBeTruthy();
  });

  it("no compacta porcentajes ni «s/d», ni montos por debajo de mil", () => {
    const { container, rerender } = render(
      <Cifra valor={0.32} formato="porcentaje" compacta="si" />,
    );
    expect(screen.getByText("32,00%")).toBeTruthy();
    expect(container.querySelector("[data-compacta]")).toBeNull();
    rerender(<Cifra valor={null} formato="pesos" compacta="si" />);
    expect(screen.getByText("Sin dato")).toBeTruthy();
    rerender(<Cifra valor={750} formato="pesos" compacta="si" />);
    expect(container.querySelector("[data-compacta='si']")?.textContent).toBe("$ 750");
  });

  it("conserva el botón de procedencia y data-procedencia", () => {
    const { container } = render(
      <Cifra
        etiqueta="Costo"
        valor={4_200}
        formato="pesos"
        compacta="si"
        procedencia={{
          fuente: "tarifario",
          referencia: "iol",
          fecha_dato: "2026-12-19",
          obtenido: null,
          metodo: "directo",
        }}
      />,
    );
    expect(screen.getByRole("button", { name: /Procedencia de Costo/ })).toBeTruthy();
    expect(
      container.querySelector("[data-procedencia]")?.getAttribute("data-procedencia"),
    ).toContain("Fuente: tarifario");
  });
});

describe("Cifra compacta por medición del contenedor", () => {
  const originales = {
    clientWidth: Object.getOwnPropertyDescriptor(HTMLElement.prototype, "clientWidth"),
    rect: HTMLElement.prototype.getBoundingClientRect,
    observer: globalThis.ResizeObserver,
  };
  let ancho = 300;
  let alRedimensionar: (() => void) | null = null;

  function simularMedicion(anchoCompleto: number) {
    Object.defineProperty(HTMLElement.prototype, "clientWidth", {
      configurable: true,
      get: () => ancho,
    });
    HTMLElement.prototype.getBoundingClientRect = function (this: HTMLElement) {
      const esMedidor = this.hasAttribute("data-medidor");
      return { width: esMedidor ? anchoCompleto : 0 } as DOMRect;
    };
    globalThis.ResizeObserver = class {
      constructor(cb: ResizeObserverCallback) {
        alRedimensionar = () => cb([], this as unknown as ResizeObserver);
      }
      observe() {}
      unobserve() {}
      disconnect() {
        alRedimensionar = null;
      }
    };
  }

  afterEach(() => {
    if (originales.clientWidth) {
      Object.defineProperty(HTMLElement.prototype, "clientWidth", originales.clientWidth);
    }
    HTMLElement.prototype.getBoundingClientRect = originales.rect;
    globalThis.ResizeObserver = originales.observer;
    alRedimensionar = null;
    ancho = 300;
  });

  it("pasa a compacta cuando el texto completo no entra y vuelve a completa si el contenedor crece", () => {
    ancho = 100;
    simularMedicion(140);
    const { container } = render(
      <div>
        <Cifra valor={999_999_999} formato="pesos" />
      </div>,
    );
    expect(container.querySelector("[data-compacta='si']")?.textContent).toBe("$ 1.000 M");
    expect(screen.queryByText("$ 999.999.999")).toBeNull();

    ancho = 200;
    act(() => alRedimensionar?.());
    expect(container.querySelector("[data-compacta]")).toBeNull();
    expect(screen.getByText("$ 999.999.999")).toBeTruthy();

    ancho = 139;
    act(() => alRedimensionar?.());
    expect(container.querySelector("[data-compacta='si']")).toBeTruthy();
  });

  it("cada cifra decide por sí sola en la misma fila", () => {
    ancho = 100;
    simularMedicion(140);
    const { container } = render(
      <div>
        <div>
          <Cifra valor={999_999_999} formato="pesos" />
        </div>
        <div>
          <Cifra valor={1_000_000} formato="pesos" compacta="no" />
        </div>
      </div>,
    );
    expect(container.querySelectorAll("[data-compacta='si']")).toHaveLength(1);
    expect(screen.getByText("$ 1.000.000")).toBeTruthy();
  });

  it("descuenta el botón de procedencia del ancho útil", () => {
    ancho = 150;
    simularMedicion(140);
    const proc = {
      fuente: "x",
      referencia: "x",
      fecha_dato: null,
      obtenido: null,
      metodo: "directo" as const,
    };
    const { container, rerender } = render(
      <div>
        <Cifra valor={999_999_999} formato="pesos" />
      </div>,
    );
    expect(container.querySelector("[data-compacta]")).toBeNull();
    rerender(
      <div>
        <Cifra valor={999_999_999} formato="pesos" procedencia={proc} />
      </div>,
    );
    expect(container.querySelector("[data-compacta='si']")).toBeTruthy();
  });

  it("el medidor repite el texto con CSS y no lo duplica en el DOM", () => {
    ancho = 300;
    simularMedicion(140);
    const { container } = render(
      <div>
        <Cifra valor={999_999_999} formato="pesos" />
      </div>,
    );
    const medidor = container.querySelector("[data-medidor]");
    expect(medidor?.textContent).toBe("");
    expect(medidor?.getAttribute("data-texto")).toBe("$ 999.999.999");
    expect(medidor?.getAttribute("aria-hidden")).toBe("true");
  });
});
