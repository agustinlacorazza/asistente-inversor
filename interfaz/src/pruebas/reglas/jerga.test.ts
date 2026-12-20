import { describe, expect, it } from "vitest";
import { archivosDe, esPrueba, leer, literalesDeTexto, RAIZ_SRC, relativo } from "./archivosFuente";

/**
 * DS12: nada de jerga estadística en lo que se muestra. Se miran los literales de cadena de `src/textos/**` y de
 * `src/**\/*.tsx`. El término técnico vive en `textos/glosario.ts` (lista blanca), que lo explica.
 */
const JERGA_SENSIBLE = /\b(CVaR|VaR|P(?:10|25|50|75|90))\b/;
// «no es el peor caso» es una aclaración que ayuda (explica que la pérdida mostrada no es la máxima posible).
const JERGA_LIBRE = /\b(percentil(?:es)?|ex ante|ex post)\b|(?<!no es el )\bpeor caso\b/i;
const SIN_DATO_CRUDO = /\bs\/d\b/;

const LISTA_BLANCA = ["textos/glosario.ts", "api/esquema.d.ts"];

export function jergaEn(texto: string): string | null {
  return (
    JERGA_SENSIBLE.exec(texto)?.[0] ??
    JERGA_LIBRE.exec(texto)?.[0] ??
    SIN_DATO_CRUDO.exec(texto)?.[0] ??
    null
  );
}

describe("jerga estadística en los textos (DS12)", () => {
  it("la regla encuentra los términos prohibidos (prueba negativa)", () => {
    expect(jergaEn("CVaR 95 %")).toBe("CVaR");
    expect(jergaEn("Banda amplia (P10–P90)")).toBe("P10");
    expect(jergaEn("Percentiles 10 y 90")).toBe("Percentiles");
    expect(jergaEn("tasa real ex ante")).toBe("ex ante");
    expect(jergaEn("rinde esperado · peor caso")).toBe("peor caso");
    expect(jergaEn("Precio: s/d")).toBe("s/d");
    expect(jergaEn("No es el peor caso posible.")).toBeNull();
    expect(jergaEn("El escenario muy malo, 1 de cada 20.")).toBeNull();
  });

  it("detecta el literal en un archivo temporal que la rompe", () => {
    const encontrados = literalesDeTexto(
      'export const a = "VaR 95 %"; export const b = <p>peor caso</p>;',
    )
      .map((l) => jergaEn(l.texto))
      .filter(Boolean);
    expect(encontrados).toEqual(["VaR", "peor caso"]);
  });

  it("ningún texto de la interfaz usa la jerga ni «s/d»", () => {
    const archivos = [
      ...archivosDe(`${RAIZ_SRC}/textos`, [".ts"]),
      ...archivosDe(RAIZ_SRC, [".tsx"]),
    ]
      .filter((r, i, todos) => todos.indexOf(r) === i)
      .filter((r) => !esPrueba(r) && !relativo(r).startsWith("motor/"))
      .filter((r) => !LISTA_BLANCA.includes(relativo(r)));
    const problemas: string[] = [];
    for (const ruta of archivos) {
      for (const { texto, linea } of literalesDeTexto(leer(ruta), ruta)) {
        const hallado = jergaEn(texto);
        if (hallado)
          problemas.push(`${relativo(ruta)}:${linea}: «${hallado}» en «${texto.slice(0, 60)}»`);
      }
    }
    expect(problemas).toEqual([]);
  });
});
