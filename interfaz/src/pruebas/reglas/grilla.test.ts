import { describe, expect, it } from "vitest";
import { archivosDe, esPrueba, leer, RAIZ_SRC, relativo } from "./archivosFuente";

/**
 * DS7: la grilla de 4 px también en lo que ESLint no mira: los tokens de espaciado del CSS y los `style={{…}}`.
 */
const TOKEN_ESPACIADO = /^\s*(--(?:esp|gap|alto)-[a-z0-9-]+)\s*:\s*(\d+(?:\.\d+)?)px\s*;/gm;
const ESTILO_EN_LINEA =
  /style=\{\{[^}]*\b(?:padding|margin|gap|width|height|minWidth|minHeight|maxWidth|maxHeight)[A-Za-z]*:\s*(\d+(?:\.\d+)?)\b/g;

export function tokensFueraDeGrilla(css: string): string[] {
  return [...css.matchAll(TOKEN_ESPACIADO)]
    .filter((m) => Number(m[2]) % 4 !== 0)
    .map((m) => `${m[1]}: ${m[2]}px`);
}

export function estilosFueraDeGrilla(codigo: string): string[] {
  return [...codigo.matchAll(ESTILO_EN_LINEA)]
    .filter((m) => Number(m[1]) % 4 !== 0)
    .map((m) => m[0]);
}

describe("grilla de 4 px (DS7)", () => {
  it("detecta un token y un estilo en línea fuera de la grilla (prueba negativa)", () => {
    expect(tokensFueraDeGrilla("  --esp-barra-y: 6px;\n  --esp-tarjeta: 20px;")).toEqual([
      "--esp-barra-y: 6px",
    ]);
    expect(estilosFueraDeGrilla("<div style={{ width: 170 }} />")).toHaveLength(1);
    expect(estilosFueraDeGrilla("<div style={{ width: 168, padding: 8 }} />")).toHaveLength(0);
  });

  it("todos los tokens --esp-*, --gap-* y --alto-* del CSS son múltiplos de 4", () => {
    const problemas = archivosDe(`${RAIZ_SRC}/estilos`, [".css"]).flatMap((r) =>
      tokensFueraDeGrilla(leer(r)).map((t) => `${relativo(r)}: ${t}`),
    );
    expect(problemas).toEqual([]);
  });

  it("ningún style={{…}} con medidas de espaciado fuera de la grilla", () => {
    const problemas = archivosDe(RAIZ_SRC, [".tsx"])
      .filter((r) => !esPrueba(r))
      .flatMap((r) => estilosFueraDeGrilla(leer(r)).map((e) => `${relativo(r)}: ${e}`));
    expect(problemas).toEqual([]);
  });
});

describe("estado deshabilitado (G27-9)", () => {
  it("ningún control se deshabilita con opacidad: se usa borde punteado y texto atenuado", () => {
    const problemas = archivosDe(RAIZ_SRC, [".tsx"])
      .filter((r) => !esPrueba(r))
      .filter((r) => /disabled:opacity|aria-disabled:opacity/.test(leer(r)))
      .map(relativo);
    expect(problemas).toEqual([]);
  });
});
