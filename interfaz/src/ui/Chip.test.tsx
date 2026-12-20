import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Chip } from "./Chip";

/** Los íconos de lucide dejan una clase `lucide-<nombre>` en el SVG. */
function claseIcono(contenedor: HTMLElement): string {
  return contenedor.querySelector("svg")?.getAttribute("class") ?? "";
}

describe("Chip (G26 §5.1)", () => {
  it("los tres tonos de estado siempre dibujan su ícono, sin pedirlo", () => {
    const { container: ok } = render(<Chip tono="positivo">Listo</Chip>);
    const { container: aviso } = render(<Chip tono="cautela">Estimado</Chip>);
    const { container: error } = render(<Chip tono="negativo">Falló</Chip>);
    expect(claseIcono(ok)).toContain("circle-check");
    expect(claseIcono(aviso)).toContain("triangle-alert");
    expect(claseIcono(error)).toContain("circle-x");
  });

  it("el negativo usa CircleX y no el octógono de antes", () => {
    const { container } = render(<Chip tono="negativo">Falló</Chip>);
    expect(claseIcono(container)).not.toContain("octagon");
  });

  it("info y neutral no llevan ícono salvo que se pida, y entonces sí", () => {
    const { container, rerender } = render(<Chip tono="info">Principal</Chip>);
    expect(container.querySelector("svg")).toBeNull();
    rerender(
      <Chip tono="info" conIcono>
        Principal
      </Chip>,
    );
    expect(claseIcono(container)).toContain("info");
    rerender(
      <Chip tono="neutral" conIcono>
        Costo
      </Chip>,
    );
    expect(claseIcono(container)).toContain("circle-minus");
    rerender(<Chip>Sin tono</Chip>);
    expect(container.querySelector("svg")).toBeNull();
  });

  it("el tipo impide pedir `conIcono` en los tonos de estado", () => {
    // El `@ts-expect-error` es la prueba: si el tipo lo aceptara, `tsc` fallaría por directiva sin uso.
    const chips = [
      // @ts-expect-error `conIcono` no se acepta en un tono de estado: el ícono es obligatorio
      <Chip key="1" tono="positivo" conIcono>
        x
      </Chip>,
      // @ts-expect-error idem en cautela
      <Chip key="2" tono="cautela" conIcono={false}>
        x
      </Chip>,
      // @ts-expect-error idem en negativo
      <Chip key="3" tono="negativo" conIcono>
        x
      </Chip>,
    ];
    expect(chips).toHaveLength(3);
  });

  it("el ícono va oculto para el lector y el prefijo `lector` se antepone solo si se pasa", () => {
    const { container, rerender } = render(<Chip tono="cautela">Estimado</Chip>);
    expect(container.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
    expect(container.querySelector(".sr-only")).toBeNull();
    rerender(
      <Chip tono="cautela" lector="Atención: ">
        3
      </Chip>,
    );
    expect(container.querySelector(".sr-only")?.textContent).toBe("Atención: ");
    expect(container.textContent).toBe("Atención: 3");
  });

  it("no se corta en dos renglones y el texto largo se corta con puntos suspensivos", () => {
    const { container } = render(
      <Chip tono="info">Un texto larguísimo que no entra en la fila</Chip>,
    );
    const raiz = container.firstElementChild as HTMLElement;
    expect(raiz.className).toContain("whitespace-nowrap");
    expect(raiz.className).toContain("max-w-full");
    expect(container.querySelector(".truncate")?.textContent).toContain("Un texto larguísimo");
  });

  it("no es un control: no se enfoca ni tiene rol interactivo", () => {
    const { container } = render(<Chip tono="positivo">Listo</Chip>);
    const raiz = container.firstElementChild as HTMLElement;
    expect(raiz.getAttribute("tabindex")).toBeNull();
    expect(raiz.className).not.toContain("hover:");
    expect(raiz.className).not.toContain("cursor-pointer");
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("conPunto dibuja el punto de «en curso» junto al texto", () => {
    const { container } = render(
      <Chip tono="info" conPunto puntoPulsante>
        Redactando
      </Chip>,
    );
    expect(container.querySelector(".anim-pulso-estado")).not.toBeNull();
  });
});
