import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AYUDA_BROKERS_DECIDIR } from "./index";
import { Montaje, abrir, casilla, disparador } from "./MultiSelectorFixture";

describe("MultiSelector cerrado", () => {
  it("muestra «Todos los brokers» con el valor «todos» y con la lista vacía", () => {
    const { unmount } = render(<Montaje />);
    expect(disparador("Brokers: Todos los brokers").textContent).toContain("Todos los brokers");
    unmount();
    render(<Montaje inicial={[]} />);
    expect(disparador("Brokers: Todos los brokers")).toBeTruthy();
  });

  it("muestra uno, dos, tres y cuatro o más como chips, sin «+1» y en el orden del catálogo", () => {
    const casos: Array<[string[], string, string[]]> = [
      [["ppi"], "Brokers: PPI", ["PPI"]],
      [["ppi", "iol"], "Brokers: IOL, PPI", ["IOL", "PPI"]],
      [["bull", "ppi", "iol"], "Brokers: IOL, PPI, Bull", ["IOL", "PPI", "Bull"]],
      [["ieb", "bull", "ppi", "iol"], "Brokers: IOL, PPI, 2 más", ["IOL", "PPI", "+2"]],
      [["ieb", "bull", "ppi", "iol", "cocos"], "Brokers: IOL, PPI, 3 más", ["IOL", "PPI", "+3"]],
    ];
    for (const [ids, nombre, chips] of casos) {
      const { unmount, container } = render(<Montaje inicial={ids} />);
      const boton = disparador(nombre);
      // El texto de cada chip es texto real del DOM (no CSS) y está en el mismo orden que el nombre accesible.
      const visibles = Array.from(boton.querySelectorAll("span.truncate")).map(
        (n) => n.textContent,
      );
      expect(visibles).toEqual(chips);
      expect(boton.querySelector("[aria-hidden='true']:not(svg)")).toBeNull();
      expect(boton.textContent).not.toContain("+1");
      expect(container.textContent).not.toContain("+1");
      unmount();
    }
  });

  it("describe la lista completa de elegidos para el lector de pantalla", () => {
    render(<Montaje inicial={["ieb", "bull", "ppi", "iol"]} />);
    const boton = disparador("Brokers: IOL, PPI, 2 más");
    const descripcion = boton.getAttribute("aria-describedby");
    expect(document.getElementById(descripcion ?? "")?.textContent).toBe(
      "Elegidos: IOL, PPI, Bull y IEB.",
    );
    expect(boton.getAttribute("aria-haspopup")).toBe("dialog");
    expect(boton.getAttribute("aria-expanded")).toBe("false");
  });

  it("ignora sin avisar un id que ya no está en el catálogo; si no queda ninguno, es «todos»", () => {
    const { unmount } = render(<Montaje inicial={["fantasma", "ppi"]} />);
    expect(disparador("Brokers: PPI")).toBeTruthy();
    unmount();
    render(<Montaje inicial={["fantasma"]} />);
    expect(disparador("Brokers: Todos los brokers")).toBeTruthy();
  });

  it("escribe la ayuda según la selección", () => {
    const { unmount } = render(<Montaje extra={{ ayuda: AYUDA_BROKERS_DECIDIR }} />);
    expect(screen.getByText("Comparamos todos y te mostramos el más barato.")).toBeTruthy();
    unmount();
    const uno = render(<Montaje inicial={["ppi"]} extra={{ ayuda: AYUDA_BROKERS_DECIDIR }} />);
    expect(screen.getByText("Calculamos el costo en este broker.")).toBeTruthy();
    uno.unmount();
    render(<Montaje inicial={["ppi", "iol"]} extra={{ ayuda: AYUDA_BROKERS_DECIDIR }} />);
    expect(screen.getByText("Comparamos estos y te mostramos el más barato.")).toBeTruthy();
  });
});

describe("MultiSelector abierto: selección", () => {
  it("abre con Enter, manda el foco al buscador y expone el diálogo con nombre", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    disparador("Brokers: Todos los brokers").focus();
    await user.keyboard("{Enter}");
    const dialogo = await screen.findByRole("dialog", { name: "Elegir brokers" });
    expect(document.activeElement).toBe(within(dialogo).getByRole("searchbox"));
    expect(within(dialogo).getByRole("group", { name: "Brokers" })).toBeTruthy();
    expect(disparador(/^Brokers:/).getAttribute("aria-expanded")).toBe("true");
  });

  it("abre también con la flecha hacia abajo y con Espacio", async () => {
    const user = userEvent.setup();
    const { unmount } = render(<Montaje />);
    disparador(/^Brokers:/).focus();
    await user.keyboard("{ArrowDown}");
    expect(await screen.findByRole("dialog", { name: "Elegir brokers" })).toBeTruthy();
    unmount();
    render(<Montaje />);
    disparador(/^Brokers:/).focus();
    await user.keyboard(" ");
    expect(await screen.findByRole("dialog", { name: "Elegir brokers" })).toBeTruthy();
  });

  it("con «todos» están tildados «Todos» y los seis, cada fila con nombre y descripción", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    expect(casilla("Todos los brokers").getAttribute("aria-checked")).toBe("true");
    expect(screen.getAllByRole("checkbox")).toHaveLength(7);
    for (const c of screen.getAllByRole("checkbox")) {
      expect(c.getAttribute("aria-checked")).toBe("true");
    }
    const principal = casilla("InvertirOnline, principal");
    expect(
      document.getElementById(principal.getAttribute("aria-describedby") ?? "")?.textContent,
    ).toBe("Tarifa del 19 dic 2026");
    expect(screen.getByText("6 de 6")).toBeTruthy();
    expect(screen.getByText("Elegidos: 6 de 6")).toBeTruthy();
  });

  it("destildar un broker con «Todos» activo deja los otros cinco y «Todos» queda mixta", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje alCambiar={alCambiar} />);
    await abrir(user);
    await user.click(casilla("Balanz"));
    expect(alCambiar).toHaveBeenLastCalledWith(["iol", "ppi", "bull", "cocos", "ieb"]);
    await waitFor(() =>
      expect(casilla("Todos los brokers").getAttribute("aria-checked")).toBe("mixed"),
    );
    expect(screen.getByText("Elegidos: 5 de 6")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toBe("Elegidos: 5 de 6.");
    expect(disparador(/^Brokers:/).textContent).toBe("IOL PPI +3");
  });

  it("al tildar el sexto vuelve a «todos»; «Todos» mixta elige todos", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje inicial={["iol", "ppi", "balanz", "bull", "cocos"]} alCambiar={alCambiar} />);
    await abrir(user);
    await user.click(casilla("Invertir en Bolsa"));
    expect(alCambiar).toHaveBeenLastCalledWith("todos");
    await user.click(casilla("Cocos Capital"));
    expect(alCambiar).toHaveBeenLastCalledWith(["iol", "ppi", "balanz", "bull", "ieb"]);
    await user.click(casilla("Todos los brokers"));
    expect(alCambiar).toHaveBeenLastCalledWith("todos");
  });

  it("el orden de los elegidos es el del catálogo y no el de los clics", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje inicial={["ieb"]} alCambiar={alCambiar} />);
    await abrir(user);
    await user.click(casilla("Balanz"));
    await user.click(casilla("InvertirOnline, principal"));
    expect(alCambiar).toHaveBeenLastCalledWith(["iol", "balanz", "ieb"]);
  });

  it("«Todos» tocada con todos elegidos no hace nada y lo explica", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje alCambiar={alCambiar} />);
    await abrir(user);
    await user.click(casilla("Todos los brokers"));
    expect(alCambiar).not.toHaveBeenCalled();
    expect(screen.getByRole("status").textContent).toBe(
      "Ya están todos elegidos. Para elegir solo algunos, destildá los que no quieras.",
    );
  });

  it("destildar el último elegido vuelve a «todos» y lo anuncia", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje inicial={["ppi"]} alCambiar={alCambiar} />);
    await abrir(user);
    await user.click(casilla("Portfolio Personal Inversiones"));
    expect(alCambiar).toHaveBeenCalledWith("todos");
    expect(screen.getByRole("status").textContent).toBe(
      "No puede quedar ninguno sin elegir: se consideran todos los brokers.",
    );
  });

  it("tocar el texto de la fila también tilda (toda la fila es el objetivo)", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje inicial={["iol"]} alCambiar={alCambiar} />);
    await abrir(user);
    await user.click(screen.getByText("Comisiones cargadas por vos"));
    expect(alCambiar).toHaveBeenLastCalledWith(["iol", "ppi"]);
  });
});

describe("MultiSelector abierto: buscador", () => {
  it("filtra por nombre completo, corto e id sin distinguir tildes ni mayúsculas, y oculta «Todos»", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    const buscador = screen.getByRole("searchbox", { name: "Buscar broker" });
    await user.type(buscador, "PPI");
    expect(screen.getAllByRole("checkbox")).toHaveLength(1);
    expect(casilla("Portfolio Personal Inversiones")).toBeTruthy();
    expect(screen.queryByRole("checkbox", { name: "Todos los brokers" })).toBeNull();
    expect(screen.getByRole("status").textContent).toBe("1 resultado.");

    await user.clear(buscador);
    await user.type(buscador, "PORTFÓLIO");
    expect(casilla("Portfolio Personal Inversiones")).toBeTruthy();

    await user.clear(buscador);
    await user.type(buscador, "invertir");
    expect(screen.getAllByRole("checkbox")).toHaveLength(2);
    expect(screen.getByRole("status").textContent).toBe("2 resultados.");

    await user.clear(buscador);
    await user.type(buscador, "iol");
    expect(casilla("InvertirOnline, principal")).toBeTruthy();
  });

  it("sin resultados muestra el texto y «Limpiar búsqueda» la deshace", async () => {
    const user = userEvent.setup();
    render(<Montaje />);
    await abrir(user);
    await user.type(screen.getByRole("searchbox"), "zzz");
    expect(screen.getByText("Ningún broker coincide con «zzz».")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toBe("Ningún resultado.");
    expect(screen.queryAllByRole("checkbox")).toHaveLength(0);
    await user.click(screen.getByRole("button", { name: "Limpiar búsqueda" }));
    expect(screen.getAllByRole("checkbox")).toHaveLength(7);
    expect(document.activeElement).toBe(screen.getByRole("searchbox"));
  });

  it("tildar con la búsqueda aplicada suma a la selección (no la reemplaza)", async () => {
    const user = userEvent.setup();
    const alCambiar = vi.fn();
    render(<Montaje inicial={["iol"]} alCambiar={alCambiar} />);
    await abrir(user);
    await user.type(screen.getByRole("searchbox"), "bull");
    await user.click(casilla("Bull Market Brokers"));
    expect(alCambiar).toHaveBeenLastCalledWith(["iol", "bull"]);
  });
});
