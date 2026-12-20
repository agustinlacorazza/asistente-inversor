import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EstadoError, EstadoVacio, EsqueletoTabla, Hundido, Tabla, Tarjeta } from "./index";

describe("Tarjeta (G26 §5.5)", () => {
  it("el título es un h2 por defecto y un h3 con nivelTitulo=3", () => {
    const { rerender } = render(<Tarjeta titulo="Resumen">x</Tarjeta>);
    expect(screen.getByRole("heading", { level: 2, name: "Resumen" })).toBeTruthy();
    rerender(
      <Tarjeta titulo="Resumen" nivelTitulo={3}>
        x
      </Tarjeta>,
    );
    expect(screen.getByRole("heading", { level: 3, name: "Resumen" })).toBeTruthy();
    expect(screen.queryByRole("heading", { level: 2 })).toBeNull();
  });

  it("es una sola superficie: borde de tarjeta, sin sombra, sin hover ni cursor", () => {
    const { container } = render(<Tarjeta titulo="Resumen">x</Tarjeta>);
    const raiz = container.firstElementChild as HTMLElement;
    expect(raiz.className).toContain("border-borde-tarjeta");
    expect(raiz.className).toContain("bg-superficie");
    expect(raiz.className).not.toMatch(/shadow|hover:|cursor-pointer/);
    expect(raiz.getAttribute("tabindex")).toBeNull();
  });

  it("el padding sale de los tokens de densidad", () => {
    const { container, rerender } = render(<Tarjeta>x</Tarjeta>);
    expect((container.firstElementChild as HTMLElement).className).toContain(
      "p-[var(--esp-tarjeta)]",
    );
    rerender(<Tarjeta compacta>x</Tarjeta>);
    expect((container.firstElementChild as HTMLElement).className).toContain(
      "p-[var(--esp-tarjeta-metrica)]",
    );
  });

  it("cargando marca la sección como ocupada", () => {
    const { container } = render(<Tarjeta cargando>x</Tarjeta>);
    expect(container.firstElementChild?.getAttribute("aria-busy")).toBe("true");
  });

  it("el pie se separa con un divisor", () => {
    render(<Tarjeta pie="Fuente: BCRA">x</Tarjeta>);
    expect(screen.getByText("Fuente: BCRA").className).toContain("border-t");
  });

  it("Hundido no lleva borde y sí fondo hundido", () => {
    const { container } = render(<Hundido>código</Hundido>);
    const clases = (container.firstElementChild as HTMLElement).className;
    expect(clases).toContain("bg-hundido");
    expect(clases).not.toContain("border");
  });

  it("una tabla incrustada no dibuja borde, fondo ni radio propios", () => {
    const columnas = [{ clave: "a", titulo: "A", renderizar: (f: { a: string }) => f.a }];
    const { container } = render(
      <Tarjeta titulo="Con tabla">
        <Tabla incrustada filas={[{ a: "uno" }]} columnas={columnas} claveFila={(f) => f.a} />
      </Tarjeta>,
    );
    const tabla = container.querySelector("section section") as HTMLElement;
    expect(tabla.className).not.toMatch(/border-borde|bg-superficie|rounded-/);
  });

  it("vacío, error y esqueleto incrustados no dibujan caja propia", () => {
    const { container } = render(
      <Tarjeta titulo="Estados">
        <EstadoVacio incrustada titulo="Sin nada" descripcion="No hay registros." />
        <EstadoError incrustada error={new Error("falló")} alReintentar={() => undefined} />
        <EsqueletoTabla incrustada retardoMs={0} />
      </Tarjeta>,
    );
    const interiores = container.querySelectorAll(
      ":not(button)[class*='border-borde-tarjeta'], :not(button)[class*='bg-superficie'], [class*='border-negativo-borde'], [class*='bg-negativo-fondo']",
    );
    // Solo la tarjeta de afuera tiene superficie y borde.
    expect(interiores).toHaveLength(1);
    expect(screen.getByRole("alert")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Reintentar" })).toBeTruthy();
  });

  it("vacío y error sueltos en la página siguen siendo su propia superficie", () => {
    const { container } = render(<EstadoVacio titulo="Sin nada" descripcion="No hay registros." />);
    expect((container.firstElementChild as HTMLElement).className).toContain("bg-superficie");
  });
});
