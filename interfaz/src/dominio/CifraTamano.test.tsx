import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ANCHO_AVISO_PROCEDENCIA, Cifra } from "./index";

describe("Cifra: tamaño, sin dato y color (G26 §5.4)", () => {
  it("cada `tamano` usa su escala y no deja medidas sueltas", () => {
    const { container, rerender } = render(<Cifra valor={1500} formato="pesos" tamano="metrica" />);
    const raiz = () => container.firstElementChild as HTMLElement;
    expect(raiz().className).toContain("text-metrica");
    rerender(<Cifra valor={1500} formato="pesos" tamano="kpi" />);
    expect(raiz().className).toContain("text-kpi");
    rerender(<Cifra valor={1500} formato="pesos" tamano="cuerpo" />);
    expect(raiz().className).toContain("text-cuerpo");
    expect(raiz().className).not.toMatch(/text-\[(?:28|24|length)/);
  });

  it("nunca pone color de signo: un negativo y un positivo van en --texto", () => {
    const { container, rerender } = render(<Cifra valor={-25_000} formato="pesos" signo />);
    const clases = () => (container.firstElementChild as HTMLElement).className;
    expect(clases()).toContain("text-texto");
    expect(clases()).not.toMatch(/text-(positivo|negativo)/);
    rerender(<Cifra valor={25_000} formato="pesos" signo />);
    expect(clases()).toContain("text-texto");
    expect(clases()).not.toMatch(/text-(positivo|negativo)/);
  });

  it("sin dato usa SinDato (peso 400, --texto-2) y nunca un chip ni «s/d»", () => {
    const { container } = render(<Cifra valor={null} formato="pesos" tamano="metrica" />);
    const sinDato = screen.getByText("Sin dato");
    expect(sinDato.className).toContain("font-normal");
    expect(sinDato.className).toContain("text-texto-2");
    expect(sinDato.className).toContain("text-metrica");
    expect(container.textContent).not.toContain("s/d");
    expect(container.querySelector("[data-chip]")).toBeNull();
  });

  it("sin dato de cuerpo conserva el ícono y el de cifra no", () => {
    const { container, rerender } = render(<Cifra valor={null} tamano="cuerpo" />);
    expect(container.querySelector("svg")).not.toBeNull();
    rerender(<Cifra valor={null} tamano="kpi" />);
    expect(container.querySelector("svg")).toBeNull();
  });

  it("cargando dibuja un esqueleto de la altura del tamaño y no el número", () => {
    const { container, rerender } = render(<Cifra valor={10} cargando tamano="metrica" />);
    expect(container.firstElementChild?.className).toContain("h-9");
    rerender(<Cifra valor={10} cargando tamano="kpi" />);
    expect(container.firstElementChild?.className).toContain("h-8");
    rerender(<Cifra valor={10} cargando tamano="cuerpo" />);
    expect(container.firstElementChild?.className).toContain("h-5");
    expect(container.textContent).toBe("");
  });

  it("el ancho reservado al aviso de procedencia es el del botón (24 px) más su separación (4 px)", () => {
    expect(ANCHO_AVISO_PROCEDENCIA).toBe(28);
  });

  it("el botón de procedencia mide 24 × 24 y va en --texto-3", () => {
    const { container } = render(
      <Cifra
        valor={10}
        formato="pesos"
        procedencia={{ fuente: "BCRA", referencia: "serie A", fecha_dato: null, metodo: "directo" }}
      />,
    );
    const boton = container.querySelector("button") as HTMLElement;
    expect(boton.className).toContain("h-6");
    expect(boton.className).toContain("w-6");
    expect(boton.className).toContain("text-texto-3");
  });
});
