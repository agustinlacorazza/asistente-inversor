import { render, screen } from "@testing-library/react";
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

  it("en carga queda ocupado y deshabilitado", () => {
    render(<Boton cargando>Guardando</Boton>);
    const boton = screen.getByRole("button", { name: "Guardando" }) as HTMLButtonElement;
    expect(boton.disabled).toBe(true);
    expect(boton.getAttribute("aria-busy")).toBe("true");
  });
});
