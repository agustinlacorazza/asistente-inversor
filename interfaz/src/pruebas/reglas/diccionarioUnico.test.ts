import { describe, expect, it } from "vitest";
import { archivosDe, esPrueba, leer, RAIZ_SRC, relativo } from "./archivosFuente";

/**
 * DS9: las etiquetas de las clases de activo viven en `textos/etiquetas.ts`. Un archivo con 3 o más propiedades de
 * clase con un texto que empieza en mayúscula (una etiqueta, no una clave técnica como `"cedear"`) es un segundo
 * diccionario, y tarde o temprano dice otra cosa.
 */
const PROPIEDAD_CLASE =
  /\b(mercado_amplio|tecnologia_ia|energia|refugio|bonos_usd|acciones_ar|cripto|dolares|pesos|liquidez)\s*:\s*"[A-ZÁÉÍÓÚÑ][^"]*"/g;

/**
 * El motor espeja mensajes del motor de Python que los vectores de paridad comparan palabra por palabra
 * (`planes.json`: «Letras y bonos CER 45%: el máximo es 40%», `decision_plazo.json`: «Refugio 20,0% no tiene
 * instrumento…»). Esos dos archivos no pueden cambiar de nombre sin regenerar los vectores; la pantalla nunca los usa.
 */
const EXCEPCIONES_POR_PARIDAD = ["motor/planes.ts", "motor/decisionPlazo.ts"];

export function clasesConTexto(codigo: string): string[] {
  return [...new Set([...codigo.matchAll(PROPIEDAD_CLASE)].map((m) => m[1] as string))];
}

describe("un solo diccionario de etiquetas (DS9)", () => {
  it("detecta un mapa de clase a texto (prueba negativa)", () => {
    const falso =
      'const M = { pesos: "Pesos", liquidez: "Liquidez en pesos", refugio: "Refugio" };';
    expect(clasesConTexto(falso)).toEqual(["pesos", "liquidez", "refugio"]);
    expect(clasesConTexto("const A = { pesos: 0.1, liquidez: 0.2, refugio: 0.3 };")).toEqual([]);
  });

  it("ningún archivo fuera de textos/etiquetas.ts arma su propio mapa de clases", () => {
    const sospechosos = archivosDe(RAIZ_SRC, [".ts", ".tsx"])
      .filter((r) => !esPrueba(r))
      .filter(
        (r) =>
          !["textos/etiquetas.ts", "api/esquema.d.ts", ...EXCEPCIONES_POR_PARIDAD].includes(
            relativo(r),
          ),
      )
      .map((r) => ({ archivo: relativo(r), clases: clasesConTexto(leer(r)) }))
      .filter((x) => x.clases.length >= 3);
    expect(sospechosos).toEqual([]);
  });

  it("los dos archivos de motor excepcionados siguen existiendo (si no, sacalos de la lista)", () => {
    for (const rel of EXCEPCIONES_POR_PARIDAD) {
      expect(clasesConTexto(leer(`${RAIZ_SRC}/${rel}`)).length, rel).toBeGreaterThanOrEqual(3);
    }
  });
});
