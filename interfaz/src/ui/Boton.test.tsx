import { render, screen } from "@testing-library/react";
import { useState } from "react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Boton } from "./Boton";

describe("Boton deshabilitado con motivo", () => {
  it("usa aria-disabled, sigue enfocable y no ejecuta el clic", async () => {
    const alClic = vi.fn();
    const usuario = userEvent.setup();
    render(
      <Boton motivoDeshabilitado="Esperá a que termine la prueba." onClick={alClic}>
        Activar
      </Boton>,
    );
    const boton = screen.getByRole("button", { name: "Activar" });
    expect(boton.getAttribute("aria-disabled")).toBe("true");
    expect((boton as HTMLButtonElement).disabled).toBe(false);
    await usuario.tab();
    expect(document.activeElement).toBe(boton);
    await usuario.click(boton);
    await usuario.keyboard("{Enter}");
    await usuario.keyboard(" ");
    expect(alClic).not.toHaveBeenCalled();
  });

  it("expone el motivo en aria-describedby y lo muestra en un globo al enfocar", async () => {
    const usuario = userEvent.setup();
    render(
      <Boton variante="primario" motivoDeshabilitado="Esperá a que termine la prueba.">
        Activar
      </Boton>,
    );
    const boton = screen.getByRole("button");
    const idMotivo = boton.getAttribute("aria-describedby");
    expect(idMotivo).toBeTruthy();
    expect(document.getElementById(idMotivo ?? "")?.textContent).toBe(
      "Esperá a que termine la prueba.",
    );
    await usuario.tab();
    expect(await screen.findByRole("tooltip")).toBeTruthy();
  });

  it("no usa opacidad y el relleno azul se reemplaza por borde punteado", () => {
    render(
      <>
        <Boton variante="primario" motivoDeshabilitado="Motivo">
          Primario
        </Boton>
        <Boton variante="primario" disabled>
          Común
        </Boton>
      </>,
    );
    for (const boton of screen.getAllByRole("button")) {
      expect(boton.className).not.toMatch(/opacity-50/);
      expect(boton.className).toMatch(/border-dashed/);
    }
  });

  it("un botón habilitado sigue ejecutando el clic", async () => {
    const alClic = vi.fn();
    render(<Boton onClick={alClic}>Probar</Boton>);
    await userEvent.setup().click(screen.getByRole("button", { name: "Probar" }));
    expect(alClic).toHaveBeenCalledTimes(1);
  });

  it("en carga queda ocupado, bloquea el clic y NO se deshabilita (R1)", async () => {
    const alClic = vi.fn();
    render(
      <Boton cargando onClick={alClic}>
        Guardando
      </Boton>,
    );
    const boton = screen.getByRole("button", { name: "Guardando" }) as HTMLButtonElement;
    expect(boton.disabled).toBe(false);
    expect(boton.getAttribute("aria-disabled")).toBe("true");
    expect(boton.getAttribute("aria-busy")).toBe("true");
    await userEvent.setup().click(boton);
    expect(alClic).not.toHaveBeenCalled();
  });

  it("al pasar a cargando el botón conserva el foco del teclado (B2)", async () => {
    const usuario = userEvent.setup();
    function Prueba() {
      const [cargando, setCargando] = useState(false);
      return (
        <Boton variante="primario" cargando={cargando} onClick={() => setCargando(true)}>
          Enviar
        </Boton>
      );
    }
    render(<Prueba />);
    await usuario.tab();
    const boton = screen.getByRole("button", { name: "Enviar" });
    expect(document.activeElement).toBe(boton);
    await usuario.keyboard("{Enter}");
    expect(boton.getAttribute("aria-busy")).toBe("true");
    expect(document.activeElement).toBe(boton);
    expect(document.activeElement).not.toBe(document.body);
  });

  it("fantasma y enlace deshabilitados no dibujan borde punteado; primario, secundario y peligro sí (B3)", () => {
    render(
      <>
        {(["primario", "secundario", "peligro", "fantasma", "enlace"] as const).map((v) => (
          <Boton key={v} variante={v} motivoDeshabilitado="Motivo">
            {v}
          </Boton>
        ))}
      </>,
    );
    for (const v of ["primario", "secundario", "peligro"]) {
      expect(screen.getByRole("button", { name: v }).className).toContain(
        "aria-disabled:border-dashed",
      );
    }
    for (const v of ["fantasma", "enlace"]) {
      const clases = screen.getByRole("button", { name: v }).className;
      expect(clases).not.toContain("border-dashed");
      expect(clases).not.toContain("aria-disabled:border");
      expect(clases).toContain("aria-disabled:text-texto-3");
    }
    expect(screen.getByRole("button", { name: "enlace" }).className).toContain(
      "aria-disabled:hover:no-underline",
    );
  });

  it("el hover del secundario y del fantasma usa --hover, no --elevado (R3)", () => {
    render(
      <>
        <Boton variante="secundario">sec</Boton>
        <Boton variante="fantasma">fan</Boton>
        <Boton variante="peligro">pel</Boton>
      </>,
    );
    expect(screen.getByRole("button", { name: "sec" }).className).toContain("hover:bg-hover");
    expect(screen.getByRole("button", { name: "fan" }).className).toContain("hover:bg-hover");
    expect(screen.getByRole("button", { name: "pel" }).className).toContain(
      "hover:bg-negativo-fondo",
    );
    for (const nombre of ["sec", "fan"]) {
      expect(screen.getByRole("button", { name: nombre }).className).not.toContain(
        "hover:bg-elevado",
      );
    }
  });

  it("con motivoVisible el motivo también se lee como texto debajo, y es la descripción del botón (R5)", () => {
    render(
      <Boton motivoDeshabilitado="Elegí al menos un broker." motivoVisible>
        Comparar
      </Boton>,
    );
    const boton = screen.getByRole("button", { name: "Comparar" });
    const motivo = document.getElementById(boton.getAttribute("aria-describedby") ?? "");
    expect(motivo?.textContent).toBe("Elegí al menos un broker.");
    expect(motivo?.className).not.toContain("sr-only");
  });

  it("ninguna variante baja de 24 px de alto (R7)", () => {
    render(
      <>
        <Boton tamano="sm">chico</Boton>
        <Boton tamano="md">medio</Boton>
        <Boton tamano="lg">grande</Boton>
      </>,
    );
    expect(screen.getByRole("button", { name: "chico" }).className).toContain("h-7");
    expect(screen.getByRole("button", { name: "medio" }).className).toContain("h-8");
    expect(screen.getByRole("button", { name: "grande" }).className).toContain("h-9");
  });
});
