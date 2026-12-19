import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { BotonIcono, Popover, PopoverCerrar } from "./index";

function Detalle({ alEscape }: { alEscape?: (e: KeyboardEvent) => void }) {
  return (
    <div>
      <input aria-label="Antes" />
      <Popover
        idTitulo="titulo-detalle"
        alEscape={alEscape}
        disparador={<BotonIcono icono="Info" etiqueta="Ver detalle de Ganancia esperada" />}
      >
        <h4 id="titulo-detalle">Ganancia esperada</h4>
        <p>Valor exacto: +$ 25.000</p>
        <PopoverCerrar asChild>
          <button type="button">Cerrar detalle</button>
        </PopoverCerrar>
      </Popover>
      <input aria-label="Después" />
    </div>
  );
}

describe("Popover", () => {
  it("abre con Enter, es un diálogo con título asociado y manda el foco al contenedor", async () => {
    const user = userEvent.setup();
    render(<Detalle />);
    const boton = screen.getByRole("button", { name: "Ver detalle de Ganancia esperada" });
    expect(boton.getAttribute("aria-haspopup")).toBe("dialog");
    boton.focus();
    await user.keyboard("{Enter}");
    const dialogo = await screen.findByRole("dialog", { name: "Ganancia esperada" });
    expect(document.activeElement).toBe(dialogo);
    expect(dialogo.tabIndex).toBe(-1);
    expect(boton.getAttribute("aria-expanded")).toBe("true");
    expect(screen.getByText("Valor exacto: +$ 25.000")).toBeTruthy();
  });

  it("Esc cierra y el foco vuelve al disparador", async () => {
    const user = userEvent.setup();
    render(<Detalle />);
    const boton = screen.getByRole("button", { name: /Ver detalle/ });
    await user.click(boton);
    await screen.findByRole("dialog");
    await user.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(boton);
  });

  it("«Cerrar detalle» cierra y devuelve el foco al disparador", async () => {
    const user = userEvent.setup();
    render(<Detalle />);
    const boton = screen.getByRole("button", { name: /Ver detalle/ });
    await user.click(boton);
    await user.click(await screen.findByRole("button", { name: "Cerrar detalle" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(boton);
  });

  it("no es modal: Tab no queda atrapado y un clic afuera cierra sin robar el foco", async () => {
    const user = userEvent.setup();
    render(<Detalle />);
    await user.click(screen.getByRole("button", { name: /Ver detalle/ }));
    await screen.findByRole("dialog");
    await user.tab();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Cerrar detalle" }));
    await user.click(screen.getByRole("textbox", { name: "Después" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(screen.getByRole("textbox", { name: "Después" }));
  });

  it("alEscape puede evitar el cierre", async () => {
    const user = userEvent.setup();
    const alEscape = vi.fn((e: KeyboardEvent) => e.preventDefault());
    render(<Detalle alEscape={alEscape} />);
    await user.click(screen.getByRole("button", { name: /Ver detalle/ }));
    await screen.findByRole("dialog");
    await user.keyboard("{Escape}");
    expect(alEscape).toHaveBeenCalled();
    expect(screen.getByRole("dialog")).toBeTruthy();
  });

  it("controlado: abierto y alCambiar mandan; el nombre sale de `nombre` si no hay título", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    function Controlado() {
      const [abierto, setAbierto] = useState(true);
      return (
        <Popover
          abierto={abierto}
          alCambiar={(a) => {
            alCambiar(a);
            setAbierto(a);
          }}
          nombre="Elegir algo"
          disparador={<button type="button">Abrir</button>}
        >
          <p>Contenido</p>
        </Popover>
      );
    }
    render(<Controlado />);
    expect(await screen.findByRole("dialog", { name: "Elegir algo" })).toBeTruthy();
    await user.keyboard("{Escape}");
    expect(alCambiar).toHaveBeenCalledWith(false);
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });
});
