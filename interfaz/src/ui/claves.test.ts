import { describe, expect, it } from "vitest";
import { claveDeTexto, clavesFijas, conClaves } from "./claves";

describe("claves estables (DS13)", () => {
  it("devuelve texto#ocurrencia y distingue los repetidos", () => {
    expect(claveDeTexto(["a", "b", "a", "a"]).map((x) => x.clave)).toEqual([
      "a#1",
      "b#1",
      "a#2",
      "a#3",
    ]);
  });

  it("al reordenar, cada texto conserva su clave", () => {
    const antes = Object.fromEntries(
      claveDeTexto(["uno", "dos", "tres"]).map((x) => [x.item, x.clave]),
    );
    const despues = Object.fromEntries(
      claveDeTexto(["tres", "uno", "dos"]).map((x) => [x.item, x.clave]),
    );
    expect(despues).toEqual(antes);
  });

  it("no depende de la posición ni del azar: mismas entradas, mismas claves", () => {
    const x = ["z", "z"];
    expect(claveDeTexto(x)).toEqual(claveDeTexto(x));
  });

  it("conClaves usa el texto que extrae la función", () => {
    const r = conClaves([{ id: "a" }, { id: "a" }, { id: "b" }], (o) => o.id);
    expect(r.map((x) => x.clave)).toEqual(["a#1", "a#2", "b#1"]);
  });

  it("clavesFijas arma prefijo-1…prefijo-n y tolera n negativo", () => {
    expect(clavesFijas("fila", 3)).toEqual(["fila-1", "fila-2", "fila-3"]);
    expect(clavesFijas("fila", -1)).toEqual([]);
  });
});
