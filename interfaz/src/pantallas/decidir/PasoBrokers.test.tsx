import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { BrokerResumen } from "../../dominio";
import type { ContextoDecision } from "../../motor";
import { PasoBrokers } from "./PasoBrokers";

afterEach(cleanup);

const CATALOGO = [
  { id: "iol", nombre: "InvertirOnline", planes: ["estandar"] },
  { id: "ppi", nombre: "Portfolio Personal Inversiones", planes: ["estandar"] },
] as unknown as BrokerResumen[];

const SIN_TARIFA = {
  propias: [],
  tarifario: [],
  catalogo: { brokers: {} },
} as unknown as ContextoDecision["comisiones"];

const CON_TARIFA = {
  propias: [{ broker: "iol", valor: "0.5" }],
  tarifario: [],
  catalogo: { brokers: {} },
} as unknown as ContextoDecision["comisiones"];

function montar(comisiones: ContextoDecision["comisiones"], valor: string[] | "todos") {
  return render(
    <PasoBrokers
      catalogo={CATALOGO}
      principal="iol"
      comisiones={comisiones}
      valor={valor}
      estado="listo"
      alReintentar={() => undefined}
      alCambiar={() => undefined}
    />,
  );
}

describe("«Brokers que usás»: la ayuda no promete lo que no se puede cumplir (G24 N3)", () => {
  it("con ninguna tarifa entre los elegidos dice que se comparan los que tengan tarifa cargada", () => {
    montar(SIN_TARIFA, "todos");
    expect(screen.getByText("Comparamos los que tengan tarifa cargada.")).toBeTruthy();
    expect(screen.queryByText(/te mostramos el más barato/)).toBeNull();
  });

  it("con al menos una tarifa conserva el texto de siempre", () => {
    montar(CON_TARIFA, "todos");
    expect(screen.getByText("Comparamos todos y te mostramos el más barato.")).toBeTruthy();
  });

  it("si los elegidos son los que no tienen tarifa, también avisa", () => {
    montar(CON_TARIFA, ["ppi"]);
    expect(screen.getByText("Comparamos los que tengan tarifa cargada.")).toBeTruthy();
  });
});
