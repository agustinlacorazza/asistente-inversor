import { describe, expect, it } from "vitest";
import casos from "../../../codigo/tests/datos_sinteticos/formato_casos.json";
import {
  dolares,
  fechaCorta,
  fechaNumerica,
  grande,
  mes,
  numero,
  parsearMontoArs,
  pesos,
  porcentaje,
  pp,
  sinDato,
  variacion,
} from "./index";

describe("formato es-AR compartido con Python", () => {
  it("formatea numero_es igual que formato_casos.json", () => {
    for (const c of casos.numero_es) {
      expect(numero(c.valor, c.dec)).toBe(c.esperado);
    }
  });

  it("formatea pesos igual que formato_casos.json", () => {
    for (const c of casos.pesos) {
      expect(pesos(c.valor)).toBe(c.esperado);
    }
  });

  it("formatea dolares igual que formato_casos.json", () => {
    for (const c of casos.dolares) {
      expect(dolares(c.valor)).toBe(c.esperado);
    }
  });

  it("formatea pct igual que formato_casos.json", () => {
    for (const c of casos.pct) {
      expect(porcentaje(c.valor, c.dec)).toBe(c.esperado);
    }
  });

  it("formatea variacion_pct igual que formato_casos.json", () => {
    for (const c of casos.variacion_pct) {
      expect(variacion(c.valor, c.dec)).toBe(c.esperado);
    }
  });

  it("formatea puntos_porcentuales igual que formato_casos.json", () => {
    for (const c of casos.puntos_porcentuales) {
      expect(pp(c.valor)).toBe(c.esperado);
    }
  });

  it("formatea grande igual que formato_casos.json", () => {
    for (const c of casos.grande) {
      expect(grande(c.valor)).toBe(c.esperado);
    }
  });

  it("formatea fechas y mes igual que formato_casos.json", () => {
    for (const c of casos.fecha_corta) {
      expect(fechaCorta(c.valor)).toBe(c.esperado);
    }
    for (const c of casos.fecha_numerica) {
      expect(fechaNumerica(c.valor)).toBe(c.esperado);
    }
    for (const c of casos.mes_anio) {
      expect(mes(c.valor)).toBe(c.esperado);
    }
  });

  it("parsea montos argentinos y devuelve s/d ante faltantes", () => {
    expect(parsearMontoArs("$ 1.250.000,50")).toBe(1250000.5);
    expect(parsearMontoArs("500000")).toBe(500000);
    expect(parsearMontoArs("   ")).toBeNull();
    expect(sinDato(null)).toBe("s/d");
    expect(sinDato(undefined)).toBe("s/d");
    expect(sinDato("")).toBe("s/d");
  });
});
