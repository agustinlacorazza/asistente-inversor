import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import { Pestanas } from "./Pestanas";

afterEach(cleanup);

function Contador() {
  return <input aria-label="Borrador" />;
}

describe("Pestanas con montarSiempre (G27 §1.4)", () => {
  const pestanas = [
    { valor: "a", etiqueta: "Propuestas", contenido: <p>Lista</p> },
    { valor: "b", etiqueta: "Preguntale", contenido: <Contador /> },
  ];

  it("la pestaña inactiva sigue montada, oculta, y conserva lo escrito al volver", async () => {
    const user = userEvent.setup();
    render(<Pestanas pestanas={pestanas} montarSiempre />);
    // Montada pero oculta: existe en el DOM dentro de un panel con `hidden`.
    const oculto = screen.getByLabelText("Borrador");
    expect(oculto.closest("[role='tabpanel']")?.hasAttribute("hidden")).toBe(true);

    await user.click(screen.getByRole("tab", { name: "Preguntale" }));
    await user.type(screen.getByLabelText("Borrador"), "hola");
    await user.click(screen.getByRole("tab", { name: "Propuestas" }));
    expect(
      screen.getByLabelText("Borrador").closest("[role='tabpanel']")?.hasAttribute("hidden"),
    ).toBe(true);
    await user.click(screen.getByRole("tab", { name: "Preguntale" }));
    expect((screen.getByLabelText("Borrador") as HTMLInputElement).value).toBe("hola");
  });

  it("sin montarSiempre la pestaña inactiva se desmonta, como antes", () => {
    render(<Pestanas pestanas={pestanas} />);
    expect(screen.queryByLabelText("Borrador")).toBeNull();
    expect(screen.getByText("Lista")).toBeTruthy();
    // La pestaña inactiva sigue oculta (un div vacío visible metería un hueco entre las secciones).
    const paneles = screen.getAllByRole("tabpanel", { hidden: true });
    expect(paneles.filter((p) => !p.hasAttribute("hidden"))).toHaveLength(1);
  });
});
