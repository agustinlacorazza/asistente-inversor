import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { MarcoGrafico } from "./MarcoGrafico";

interface Fila {
  id: string;
  nombre: string;
}

const COLUMNAS = [
  {
    clave: "nombre",
    titulo: "Nombre",
    renderizar: (f: Fila) => f.nombre,
    textoCsv: (f: Fila) => f.nombre,
  },
];

function Marco({ filas }: { filas: Fila[] }) {
  return (
    <MarcoGrafico
      titulo="Prueba"
      filasTabla={filas}
      columnasTabla={COLUMNAS}
      claveFila={(f) => f.id}
    >
      <p>gráfico</p>
    </MarcoGrafico>
  );
}

describe("MarcoGrafico", () => {
  it("al reordenar las filas de «Ver como tabla», el DOM conserva el nodo de cada fila (claves estables, DS13)", async () => {
    const usuario = userEvent.setup();
    const a = { id: "a", nombre: "Alfa" };
    const b = { id: "b", nombre: "Beta" };
    const c = { id: "c", nombre: "Gama" };
    const { rerender } = render(<Marco filas={[a, b, c]} />);
    await usuario.click(screen.getByRole("button", { name: /Ver como tabla/ }));
    const antes = ["Alfa", "Beta", "Gama"].map((t) => screen.getByText(t).closest("tr"));
    expect(antes.every(Boolean)).toBe(true);

    rerender(<Marco filas={[c, a, b]} />);
    const despues = ["Alfa", "Beta", "Gama"].map((t) => screen.getByText(t).closest("tr"));
    despues.forEach((nodo, k) => expect(nodo).toBe(antes[k]));
  });

  it("sin datos no repite el título del gráfico en el estado vacío", () => {
    render(
      <MarcoGrafico
        titulo="Abanico de proyección"
        vacio
        filasTabla={[]}
        columnasTabla={COLUMNAS}
        claveFila={() => "x"}
      >
        <p>gráfico</p>
      </MarcoGrafico>,
    );
    expect(screen.getAllByText("Abanico de proyección")).toHaveLength(1);
    expect(screen.getByText("Todavía no hay datos para este gráfico")).toBeTruthy();
  });
});
