import { describe, expect, it } from "vitest";
import clavesJson from "./__claves__.json";
import { ETIQUETA_CLASE, ETIQUETA_INSTRUMENTO_TIPO, etiquetaClase } from "./etiquetas";

describe("etiquetas y paridad con dominio Python", () => {
  it("cubre todas las claves de CLASES exportadas desde Python", () => {
    for (const clave of clavesJson.clases) {
      expect(Object.keys(ETIQUETA_CLASE)).toContain(clave);
      expect(etiquetaClase(clave)).not.toBe("Otra clase");
    }
  });

  it("cubre todos los tipos canónicos de instrumentos", () => {
    for (const tipo of clavesJson.tipos_instrumento) {
      expect(Object.keys(ETIQUETA_INSTRUMENTO_TIPO)).toContain(tipo);
    }
  });
});
