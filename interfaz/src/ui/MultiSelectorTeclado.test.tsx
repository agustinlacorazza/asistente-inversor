import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { MultiSelector, TEXTOS_MULTISELECTOR_BROKERS as TEXTOS_PRUEBA } from "./index";
import { Montaje, abrir, casilla, disparador } from "./MultiSelectorFixture";

describe("MultiSelector abierto: teclado y foco", () => {
  it("tiene una sola parada de Tab en la lista y el orden es buscador, fila activa, «Listo»", async () => {
    const user = userEvent.setup();
    render(<Montaje inicial={["ppi", "bull"]} />);
    await abrir(user);
    const conTab = screen.getAllByRole("checkbox").filter((c) => c.tabIndex === 0);
    expect(conTab).toHaveLength(1);
    // La fila activa es la primera tildada (y no «Todos»: está mixta).
    expect(conTab[0]).toBe(casilla("Portfolio Personal Inversiones"));
    expect(document.activeElement).toBe(screen.getByRole("searchbox"));
    await user.tab();
    expect(document.activeElement).toBe(casilla("Portfolio Personal Inversiones"));
    await user.tab();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Listo" }));
  });

  it("con todo elegido la parada de Tab es la fila «Todos»", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    await user.tab();
    expect(document.activeElement).toBe(casilla("Todos los brokers"));
  });

  it("flechas, Inicio, Fin, Espacio y Enter recorren y tildan; ↑ desde la primera vuelve al buscador", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje alCambiar={alCambiar} />);
    await abrir(user);
    await user.keyboard("{ArrowDown}");
    expect(document.activeElement).toBe(casilla("Todos los brokers"));
    await user.keyboard("{ArrowDown}");
    expect(document.activeElement).toBe(casilla("InvertirOnline, principal"));
    await user.keyboard("{ArrowDown}{ArrowDown}");
    expect(document.activeElement).toBe(casilla("Balanz"));
    await user.keyboard(" ");
    expect(alCambiar).toHaveBeenLastCalledWith(["iol", "ppi", "bull", "cocos", "ieb"]);
    await user.keyboard("{Enter}");
    expect(alCambiar).toHaveBeenLastCalledWith("todos");
    await user.keyboard("{End}");
    expect(document.activeElement).toBe(casilla("Invertir en Bolsa"));
    await user.keyboard("{ArrowDown}");
    expect(document.activeElement).toBe(casilla("Invertir en Bolsa"));
    await user.keyboard("{Home}");
    expect(document.activeElement).toBe(casilla("Todos los brokers"));
    await user.keyboard("{ArrowUp}");
    expect(document.activeElement).toBe(screen.getByRole("searchbox"));
    // Después de moverse, la parada de Tab es la última fila enfocada.
    await user.keyboard("{ArrowDown}{ArrowDown}");
    expect(screen.getAllByRole("checkbox").filter((c) => c.tabIndex === 0)).toEqual([
      casilla("InvertirOnline, principal"),
    ]);
  });

  it("un carácter imprimible en una fila sigue escribiendo en el buscador", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    await user.keyboard("{ArrowDown}{ArrowDown}");
    await user.keyboard("b");
    expect(document.activeElement).toBe(screen.getByRole("searchbox"));
    expect((screen.getByRole("searchbox") as HTMLInputElement).value).toBe("b");
    expect(screen.getAllByRole("checkbox").length).toBeLessThan(7);
  });

  it("Enter en el buscador no cierra ni envía nada", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje alCambiar={alCambiar} />);
    await abrir(user);
    await user.keyboard("{Enter}");
    expect(screen.getByRole("dialog", { name: "Elegir brokers" })).toBeTruthy();
    expect(alCambiar).not.toHaveBeenCalled();
  });

  it("Esc con texto lo borra; sin texto cierra y el foco vuelve al botón", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    await user.type(screen.getByRole("searchbox"), "ppi");
    await user.keyboard("{Escape}");
    expect((screen.getByRole("searchbox") as HTMLInputElement).value).toBe("");
    expect(screen.getByRole("dialog", { name: "Elegir brokers" })).toBeTruthy();
    await user.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(disparador(/^Brokers:/));
  });

  it("Esc desde una fila cierra aunque haya texto y devuelve el foco al botón", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    await user.type(screen.getByRole("searchbox"), "o");
    await user.keyboard("{ArrowDown}");
    await user.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(disparador(/^Brokers:/));
  });

  it("«Listo» solo cierra (los cambios ya se aplicaron) y devuelve el foco al botón", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje alCambiar={alCambiar} />);
    await abrir(user);
    await user.click(screen.getByRole("button", { name: "Listo" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(alCambiar).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(disparador(/^Brokers:/));
  });

  it("Tab desde «Listo» cierra y sigue al próximo control; Shift+Tab desde el buscador cierra", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    await user.tab();
    await user.tab();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Listo" }));
    await user.tab();
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(screen.getByRole("textbox", { name: "Aporte" }));

    await abrir(user);
    expect(document.activeElement).toBe(screen.getByRole("searchbox"));
    await user.tab({ shift: true });
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(screen.getByRole("textbox", { name: "Antes" }));
  });

  it("un clic afuera cierra sin robar el foco al control que se tocó", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    await user.click(screen.getByRole("textbox", { name: "Aporte" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(document.activeElement).toBe(screen.getByRole("textbox", { name: "Aporte" }));
  });

  it("se puede abrir ya abierto y con búsqueda para el muestrario", () => {
    render(<Montaje extra={{ abiertoInicial: true, busquedaInicial: "bull" }} />);
    expect(screen.getByRole("dialog", { name: "Elegir brokers" })).toBeTruthy();
    expect(screen.getAllByRole("checkbox")).toHaveLength(1);
  });
});

describe("MultiSelector: otros estados", () => {
  it("deshabilitado es enfocable, no abre y explica el motivo", async () => {
    const user = userEvent.setup();
    render(
      <Montaje extra={{ deshabilitado: true, motivoDeshabilitado: "Se calcula con todos." }} />,
    );
    const boton = screen.getByRole("button", { name: /Brokers/ });
    expect(boton.getAttribute("aria-disabled")).toBe("true");
    expect(boton.getAttribute("aria-haspopup")).toBeNull();
    expect(boton.className).toContain("border-dashed");
    expect(boton.className).not.toContain("opacity");
    expect(document.getElementById(boton.getAttribute("aria-describedby") ?? "")?.textContent).toBe(
      "Se calcula con todos.",
    );
    boton.focus();
    expect(document.activeElement).toBe(boton);
    await user.click(boton);
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("catálogo vacío: texto «No hay brokers para elegir» y botón deshabilitado con motivo", () => {
    render(
      <MultiSelector etiqueta="Brokers" opciones={[]} valor="todos" alCambiar={() => undefined} />,
    );
    const boton = screen.getByRole("button", { name: /No hay brokers para elegir/ });
    expect(boton.getAttribute("aria-disabled")).toBe("true");
    expect(document.getElementById(boton.getAttribute("aria-describedby") ?? "")?.textContent).toBe(
      "No hay brokers para elegir.",
    );
  });

  it("cargando: esqueleto, etiqueta visible y aria-busy", () => {
    const { container } = render(
      <MultiSelector
        etiqueta="Brokers"
        opciones={[]}
        valor="todos"
        estado="cargando"
        alCambiar={() => undefined}
      />,
    );
    expect(container.querySelector("[aria-busy='true']")).toBeTruthy();
    expect(screen.getByText("Brokers")).toBeTruthy();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("error de catálogo: mensaje y «Reintentar»", async () => {
    const user = userEvent.setup();
    const alReintentar = vi.fn();
    render(
      <MultiSelector
        etiqueta="Brokers"
        opciones={[]}
        valor="todos"
        estado="error"
        alReintentar={alReintentar}
        alCambiar={() => undefined}
      />,
    );
    expect(screen.getByText("No pudimos cargar los brokers.")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(alReintentar).toHaveBeenCalledTimes(1);
  });

  it("acepta textos propios: no está atado a los brokers", async () => {
    const user = userEvent.setup();
    render(
      <MultiSelector
        etiqueta="Clases"
        opciones={[{ id: "a", etiqueta: "Acciones" }]}
        valor="todos"
        alCambiar={() => undefined}
        textos={{
          ...TEXTOS_PRUEBA,
          todos: "Todas las clases",
          popoverNombre: "Elegir clases",
          disparadorNombre: (r) => `Clases: ${r}`,
        }}
      />,
    );
    await user.click(screen.getByRole("button", { name: "Clases: Todas las clases" }));
    expect(await screen.findByRole("dialog", { name: "Elegir clases" })).toBeTruthy();
  });
});
