import { resolve } from "node:path";
import { ESLint } from "eslint";
import { describe, expect, it } from "vitest";
import { GRUPOS_G27, IDS_REGLAS, leerBaseline } from "../../../eslint.reglas.mjs";

/**
 * Las reglas automáticas de E10 (DS6 a DS13) y su trinquete. Cada regla tiene una prueba negativa: un archivo
 * temporal (en memoria) que la rompe y tiene que fallar; y el baseline (`scripts/baseline_reglas.json`) solo puede
 * encogerse: un archivo listado que ya no rompe la regla hace fallar la prueba («sacalo del baseline»).
 */
// Vitest corre desde `interfaz/` (donde está `eslint.config.mjs`).
const RAIZ = `${resolve(process.cwd())}/`.replace(/\\/g, "/");

function crearEslint(): ESLint {
  return new ESLint({
    cwd: RAIZ,
    overrideConfigFile: `${RAIZ}eslint.sin-baseline.config.mjs`,
  });
}

async function mensajes(codigo: string, archivo: string): Promise<string[]> {
  const [r] = await crearEslint().lintText(codigo, { filePath: `${RAIZ}${archivo}` });
  return (r?.messages ?? []).map((m) => m.message);
}

const PRUEBAS_NEGATIVAS: {
  grupo: string;
  caso: string;
  archivo: string;
  codigo: string;
  mensaje: RegExp;
}[] = [
  {
    grupo: "DS6",
    caso: "texto de 11 px",
    archivo: "src/pantallas/Falso.tsx",
    // Partido a propósito: `validar_paleta.py` no debe leer esta prueba como un uso real de 11 px.
    codigo: `export const a = "text-[${"11"}px] p-4";`,
    mensaje: /fuera de la escala/,
  },
  {
    grupo: "DS6",
    caso: "texto-micro",
    archivo: "src/pantallas/Falso.tsx",
    codigo: 'export const a = "text-[length:var(' + '--texto-micro)]";',
    mensaje: /texto-micro/,
  },
  {
    grupo: "DS6",
    caso: "fontSize de 11 en un SVG",
    archivo: "src/graficos/Falso.tsx",
    codigo: "export const a = <text fontSize={11} />;",
    mensaje: /fuera de la escala/,
  },
  {
    grupo: "DS7",
    caso: "interlineado de 22 px",
    archivo: "src/pantallas/Falso.tsx",
    codigo: 'export const a = "leading-[22px]";',
    mensaje: /grilla de 4 px/,
  },
  {
    grupo: "DS7",
    caso: "posición de 3 px",
    archivo: "src/pantallas/Falso.tsx",
    codigo: 'export const a = "absolute top-[3px]";',
    mensaje: /grilla de 4 px/,
  },
  {
    grupo: "DS8",
    caso: "JSX con «Sin dato»",
    archivo: "src/pantallas/Falso.tsx",
    codigo: "export const a = <p>Sin dato</p>;",
    mensaje: /SinDato/,
  },
  {
    grupo: "DS8",
    caso: "literal «s/d»",
    archivo: "src/pantallas/Falso.tsx",
    codigo: 'export const a = x ?? "s/d";',
    mensaje: /SinDato/,
  },
  {
    grupo: "DS8",
    caso: "plantilla con «Sin dato»",
    archivo: "src/pantallas/Falso.tsx",
    codigo: "export const a = `Versión ${v ?? 'x'}: Sin dato`;",
    mensaje: /SinDato/,
  },
  {
    grupo: "DS9",
    caso: "mapa de clase a texto",
    archivo: "src/pantallas/Falso.tsx",
    codigo: 'export const m = { mercado_amplio: "Mercado amplio" };',
    mensaje: /un solo diccionario/,
  },
  {
    grupo: "DS10",
    caso: "svg fuera de graficos",
    archivo: "src/pantallas/Falso.tsx",
    codigo: "export const a = <svg />;",
    mensaje: /MarcoGrafico/,
  },
  {
    grupo: "DS13",
    caso: "clave por índice",
    archivo: "src/pantallas/Falso.tsx",
    codigo: "export const a = xs.map((x, i) => <li key={i}>{x}</li>);",
    mensaje: /posición/,
  },
  {
    grupo: "DS13",
    caso: "clave con índice en plantilla",
    archivo: "src/pantallas/Falso.tsx",
    codigo: "export const a = xs.map((x, idx) => <li key={`${x}-${idx}`}>{x}</li>);",
    mensaje: /posición/,
  },
  {
    grupo: "DS13",
    caso: "Math.random",
    archivo: "src/pantallas/Falso.ts",
    codigo: "export const a = Math.random();",
    mensaje: /sin azar/,
  },
];

async function archivosQueYaCumplen(baseline: Record<string, string[]>): Promise<string[]> {
  const eslint = crearEslint();
  const limpios: string[] = [];
  for (const [grupo, archivos] of Object.entries(baseline)) {
    const mensajesGrupo = new Set((GRUPOS_G27[grupo] ?? []).map((s) => s.message));
    expect(mensajesGrupo.size, `grupo desconocido en el baseline: ${grupo}`).toBeGreaterThan(0);
    for (const archivo of archivos) {
      const [r] = await eslint.lintFiles([`${RAIZ}${archivo}`]);
      if (!(r?.messages ?? []).some((m) => mensajesGrupo.has(m.message))) {
        limpios.push(`${grupo}: ${archivo}`);
      }
    }
  }
  return limpios;
}

describe("reglas de ESLint de E10 (DS6 a DS13)", () => {
  it("cada grupo de reglas tiene al menos una prueba negativa", () => {
    for (const grupo of IDS_REGLAS) {
      expect(
        PRUEBAS_NEGATIVAS.some((p) => p.grupo === grupo),
        grupo,
      ).toBe(true);
    }
  });

  for (const p of PRUEBAS_NEGATIVAS) {
    it(`${p.grupo}: falla con ${p.caso}`, async () => {
      const msgs = await mensajes(p.codigo, p.archivo);
      expect(
        msgs.some((m) => p.mensaje.test(m)),
        msgs.join(" | "),
      ).toBe(true);
    }, 30_000);
  }

  it("las excepciones permanentes están: gráficos con svg, textos con «Sin dato» y pruebas con claves libres", async () => {
    expect(await mensajes("export const a = <svg />;", "src/graficos/Falso.tsx")).toEqual([]);
    expect(await mensajes('export const a = "Sin dato";', "src/textos/falso.ts")).toEqual([]);
    expect(await mensajes('export const a = "s/d";', "src/formato/falso.ts")).toEqual([]);
    expect(
      await mensajes("export const a = Math.random();", "src/pantallas/Falso.test.ts"),
    ).toEqual([]);
  }, 30_000);

  it("lo permitido pasa: clave de contenido, escala de letra y grilla", async () => {
    const codigo =
      'export const a = xs.map((x) => <li key={x.id} className="text-[12px] leading-[24px] top-[4px]">{x.t}</li>);';
    expect(await mensajes(codigo, "src/pantallas/Falso.tsx")).toEqual([]);
  }, 30_000);

  it("trinquete: todo archivo del baseline sigue rompiendo su regla (si no, sacalo del baseline)", async () => {
    expect(await archivosQueYaCumplen(leerBaseline())).toEqual([]);
  }, 120_000);

  it("trinquete (prueba negativa): un archivo limpio listado en el baseline se detecta", async () => {
    expect(await archivosQueYaCumplen({ DS8: ["src/ui/Boton.tsx"] })).toEqual([
      "DS8: src/ui/Boton.tsx",
    ]);
  }, 30_000);
});
