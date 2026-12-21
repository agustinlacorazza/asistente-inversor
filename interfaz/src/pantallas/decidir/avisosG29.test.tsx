import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { PlanContexto, ResultadoDecision } from "../../motor";
import { calcularAvisos } from "./avisos";
import { AvisosResultado } from "./AvisosResultado";

const plan = (extra: Partial<PlanContexto> = {}) =>
  ({
    justificado: true,
    mundo: "pesos_reales",
    prob_max: 0.3,
    tenencia_costo_meses: 24,
    calendario: {},
    procedencia: { fecha_paquete: "2026-12-21" },
    ...extra,
  }) as unknown as PlanContexto;

const resultado = (probPerder: number) =>
  ({
    compras: { compras: [] },
    filas: [],
    pesosPorClase: [0, 0, 0, 0, 0, 0, 0, 0, 0, 100],
    infracciones: [],
    contraInflacion: { probPerder },
  }) as unknown as ResultadoDecision;

describe("avisos de la chance máxima y del costo repartido (G29)", () => {
  it("avisa cuando la chance de perderle a la inflación pasa el máximo del perfil", () => {
    const a = calcularAvisos(resultado(0.48), plan(), 6, "2026-12-21");
    expect(a.chanceSobreMaximo).toEqual({ chance: 0.48, maximo: 0.3 });
    render(<AvisosResultado avisos={a} />);
    expect(screen.getByTestId("aviso-chance-maxima").textContent).toContain("48");
    expect(screen.getByTestId("aviso-chance-maxima").textContent).toContain("30");
  });

  it("no avisa si cumple el máximo, si el plan no está justificado o si no hay máximo", () => {
    expect(calcularAvisos(resultado(0.3), plan(), 6, "2026-12-21").chanceSobreMaximo).toBeNull();
    expect(
      calcularAvisos(resultado(0.48), plan({ justificado: false }), 6, "2026-12-21")
        .chanceSobreMaximo,
    ).toBeNull();
    expect(
      calcularAvisos(resultado(0.48), plan({ prob_max: null }), 6, "2026-12-21").chanceSobreMaximo,
    ).toBeNull();
  });

  it("dice que el costo está repartido y que vendiendo antes queda menos", () => {
    const a = calcularAvisos(resultado(0.2), plan(), 6, "2026-12-21");
    expect(a.costoRepartidoMeses).toBe(24);
    render(<AvisosResultado avisos={a} />);
    expect(screen.getByTestId("aviso-costo-repartido").textContent).toContain("24 meses");
  });

  it("sin reparto del costo, o con un plazo igual o más largo, no lo dice", () => {
    const sin = plan({ tenencia_costo_meses: null });
    expect(calcularAvisos(resultado(0.2), sin, 6, "2026-12-21").costoRepartidoMeses).toBeNull();
    const corto = plan({ tenencia_costo_meses: 6 });
    expect(calcularAvisos(resultado(0.2), corto, 6, "2026-12-21").costoRepartidoMeses).toBeNull();
  });
});
