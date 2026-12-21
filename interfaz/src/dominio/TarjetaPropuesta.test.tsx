import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TooltipProvider } from "@radix-ui/react-tooltip";
import { TarjetaPropuesta, type PropuestaTarjeta } from "./TarjetaPropuesta";

function envolver(ui: React.ReactNode) {
  return <TooltipProvider>{ui}</TooltipProvider>;
}

const PROPUESTA_BASE: PropuestaTarjeta = {
  id: 1,
  origen: "analisis",
  grupo: "",
  patas: [{ objetivo: "bonos_usd", tipo_objetivo: "clase", pedido_pp: 5, aplicable_pp: 5 }],
  motivo: "El riesgo país bajó y mejora la relación riesgo/retorno.",
  evidencia: [{ id: "AR-MON", tipo: "eje", titulo: "Política monetaria" }],
  estado: "aplicable",
  limite: null,
  aplicar_por_defecto: true,
};

describe("TarjetaPropuesta (5 estados)", () => {
  it("renderiza estado aplicable con etiqueta humana, chip de evidencia y switch Aplicar/Ignorar", () => {
    const alCambiar = vi.fn();
    const alAbrirEvidencia = vi.fn();
    render(
      envolver(
        <TarjetaPropuesta
          propuesta={PROPUESTA_BASE}
          aplicada={true}
          enPesosReales
          impacto={{ esperadoPp: 0.4, cvarPp: -0.1, liquidezPp: -5, infracciones: [] }}
          alCambiar={alCambiar}
          alAbrirEvidencia={alAbrirEvidencia}
        />,
      ),
    );

    expect(screen.getByText("Bonos en dólares")).toBeTruthy();
    expect(screen.queryByText("bonos_usd")).toBeNull();
    expect(screen.getByText("AR-MON")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "AR-MON" }));
    expect(alAbrirEvidencia).toHaveBeenCalledWith(PROPUESTA_BASE.evidencia[0]);

    fireEvent.click(screen.getByRole("radio", { name: "Ignorar" }));
    expect(alCambiar).toHaveBeenCalledWith(1, false);
  });

  it("renderiza estado acotada con barra de acotamiento y mensaje humano de límite", () => {
    render(
      envolver(
        <TarjetaPropuesta
          propuesta={{
            ...PROPUESTA_BASE,
            id: 2,
            patas: [
              { objetivo: "SPY", tipo_objetivo: "instrumento", pedido_pp: 12, aplicable_pp: 5 },
            ],
            estado: "acotada",
            limite: { tipo: "banda_instrumento", valor: 5 },
          }}
          aplicada={true}
          impacto={null}
          alCambiar={vi.fn()}
          alAbrirEvidencia={vi.fn()}
          enPesosReales
        />,
      ),
    );

    expect(screen.getByText(/La IA sugirió \+12,0 pp; tu límite permite \+5,0 pp/)).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/recortado de|descartado/i);
  });

  it("renderiza estado contradice_tesis con chip de cautela", () => {
    render(
      envolver(
        <TarjetaPropuesta
          propuesta={{ ...PROPUESTA_BASE, id: 3, estado: "contradice_tesis" }}
          aplicada={false}
          impacto={null}
          alCambiar={vi.fn()}
          alAbrirEvidencia={vi.fn()}
          enPesosReales
        />,
      ),
    );
    expect(screen.getByText("Va contra la visión del Observatorio")).toBeTruthy();
  });

  it("renderiza estados no aplicables sin_respaldo y fuera_de_cartera sin switch activo", () => {
    const { rerender } = render(
      envolver(
        <TarjetaPropuesta
          propuesta={{ ...PROPUESTA_BASE, id: 4, estado: "sin_respaldo" }}
          aplicada={false}
          impacto={null}
          alCambiar={vi.fn()}
          alAbrirEvidencia={vi.fn()}
          enPesosReales
        />,
      ),
    );
    expect(screen.getByText("La IA no citó un dato verificable que lo respalde")).toBeTruthy();
    expect(screen.queryByRole("radio", { name: "Aplicar" })).toBeNull();

    rerender(
      envolver(
        <TarjetaPropuesta
          propuesta={{
            ...PROPUESTA_BASE,
            id: 5,
            patas: [
              { objetivo: "AO27", tipo_objetivo: "desconocido", pedido_pp: 4, aplicable_pp: 0 },
            ],
            estado: "fuera_de_cartera",
            limite: { tipo: "fuera_de_cartera", valor: null },
          }}
          aplicada={false}
          impacto={null}
          alCambiar={vi.fn()}
          alAbrirEvidencia={vi.fn()}
          enPesosReales
        />,
      ),
    );
    expect(
      screen.getByText("AO27 no está en tu reparto; agregalo al universo en Configuración"),
    ).toBeTruthy();
  });
});
