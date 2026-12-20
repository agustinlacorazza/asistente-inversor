import { describe, expect, it } from "vitest";
import { BALANZ_NO_LEGIBLE, COCOS_NO_LEGIBLE, IEB_NO_LEGIBLE } from "./fixturesTarifas";
import { lineasDeBroker, motivoLegible } from "./estadoTarifa";

const JERGA = /HTML simple|JavaScript|HTTP \d{3}|\bADR\b|dependencia/i;

describe("Tarifas de brokers: sin jerga técnica (G27-7)", () => {
  it("el motivo que manda la API con «HTML simple», «HTTP 403» o «ADR» se muestra en lenguaje llano", () => {
    const crudos = [
      {
        ...BALANZ_NO_LEGIBLE,
        motivo_no_legible:
          "Balanz no tiene una página de tarifas en HTML simple (probablemente se arma con JavaScript): no se baja.",
      },
      {
        ...COCOS_NO_LEGIBLE,
        motivo_no_legible:
          "El sitio de Cocos rechaza a los clientes automáticos (HTTP 403): no se baja.",
      },
      {
        ...IEB_NO_LEGIBLE,
        motivo_no_legible:
          "IEB publica su tarifario en un PDF y leer PDF necesita una dependencia que no está aprobada (hace falta un ADR).",
      },
    ];
    for (const b of crudos) {
      expect(b.motivo_no_legible).toMatch(JERGA);
      expect(lineasDeBroker(b).join(" ")).not.toMatch(JERGA);
    }
    expect(motivoLegible(crudos[0] ?? BALANZ_NO_LEGIBLE)).toMatch(
      /no muestra sus tarifas de forma que podamos leerlas/,
    );
    expect(motivoLegible(crudos[1] ?? COCOS_NO_LEGIBLE)).toMatch(
      /no deja que un programa lea sus tarifas/,
    );
    expect(motivoLegible(crudos[2] ?? IEB_NO_LEGIBLE)).toMatch(/archivo PDF/);
  });

  it("un motivo que ya viene en llano se muestra tal cual, y sin motivo se usa el genérico", () => {
    const llano = { ...BALANZ_NO_LEGIBLE, motivo_no_legible: "La página cambió de dirección." };
    expect(motivoLegible(llano)).toBe("La página cambió de dirección.");
    expect(motivoLegible({ ...BALANZ_NO_LEGIBLE, motivo_no_legible: null })).toMatch(
      /No se puede leer/,
    );
  });
});
