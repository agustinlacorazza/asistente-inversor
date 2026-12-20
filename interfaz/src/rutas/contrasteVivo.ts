/**
 * Contrastes leídos del CSS en vivo (`getComputedStyle`), para que el muestrario pruebe a la vista que los tokens
 * que se ven son los que dice la spec (G26 §1.4, K1 a K19).
 */

type Rgb = [number, number, number];

/** Resuelve un token (`--texto`, `--gris-8`...) a sus canales sRGB 0-255, tal como lo ve el navegador. */
export function leerColor(token: string): Rgb | null {
  const sonda = document.createElement("span");
  sonda.style.color = `var(${token})`;
  sonda.style.display = "none";
  document.documentElement.appendChild(sonda);
  const crudo = getComputedStyle(sonda).color;
  sonda.remove();
  const numeros = crudo.match(/-?\d*\.?\d+/g);
  if (!crudo.startsWith("rgb") || !numeros || numeros.length < 3) return null;
  return [Number(numeros[0]), Number(numeros[1]), Number(numeros[2])];
}

function luminancia([r, g, b]: Rgb): number {
  const lin = (c: number) => {
    const v = c / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

export function razonContraste(a: Rgb, b: Rgb): number {
  const [claro, oscuro] = [luminancia(a), luminancia(b)].sort((x, y) => y - x);
  return ((claro ?? 0) + 0.05) / ((oscuro ?? 0) + 0.05);
}

const SUPERFICIES = ["--plano", "--superficie", "--elevado", "--hundido"] as const;

export interface FilaContraste {
  id: string;
  par: string;
  minimo: number;
  /** El peor caso de los fondos de la fila, o `null` si el navegador no resolvió algún color. */
  medido: number | null;
  /** `true` para «contra X ≥ mínimo», `false` si el criterio es un tope (no se usa hoy). */
  cumple: boolean;
}

function peor(
  texto: string,
  fondos: readonly string[],
  contraste: (a: Rgb, b: Rgb) => number = razonContraste,
): number | null {
  const t = leerColor(texto);
  if (!t) return null;
  let min = Infinity;
  for (const f of fondos) {
    const c = leerColor(f);
    if (!c) return null;
    min = Math.min(min, contraste(t, c));
  }
  return Number.isFinite(min) ? min : null;
}

/** Las filas K1 a K19 de la spec, calculadas sobre los colores que el navegador resuelve ahora. */
export function contrastesVivos(): FilaContraste[] {
  const blanco: Rgb = [255, 255, 255];
  const conBlanco = (token: string): number | null => {
    const c = leerColor(token);
    return c ? razonContraste(blanco, c) : null;
  };
  const filas: Array<[string, string, number, number | null]> = [
    ["K1", "--texto sobre las 4 superficies", 7, peor("--texto", SUPERFICIES)],
    ["K2", "--texto-2 sobre las 4 superficies", 4.5, peor("--texto-2", SUPERFICIES)],
    ["K3", "--texto-3 sobre las 4 superficies", 4.5, peor("--texto-3", SUPERFICIES)],
    ["K4", "--texto-2 en el lugar de la cifra («Sin dato»)", 7, peor("--texto-2", SUPERFICIES)],
    ["K5", "--borde-campo contra las 4 superficies", 3, peor("--borde-campo", SUPERFICIES)],
    ["K6", "--acento sobre las 4 superficies", 4.5, peor("--acento", SUPERFICIES)],
    ["K7", "Blanco sobre --primario-fondo", 4.5, conBlanco("--primario-fondo")],
    ["K8", "Blanco sobre --primario-hover", 4.5, conBlanco("--primario-hover")],
    ["K9", "--primario-fondo contra --superficie", 3, peor("--primario-fondo", ["--superficie"])],
    ...(["positivo", "cautela", "negativo", "info", "neutral"] as const).map(
      (t, i): [string, string, number, number | null] => [
        `K${10 + i}`,
        `--${t} sobre su fondo y las 4 superficies`,
        4.5,
        peor(`--${t}`, [`--${t}-fondo`, ...SUPERFICIES]),
      ],
    ),
    ["K15", "--gris1 (serie «otros») sobre --superficie", 3, peor("--gris1", ["--superficie"])],
    [
      "K16",
      "--superficie contra --plano (solo oscuro ≥ 1,12)",
      1,
      peor("--superficie", ["--plano"]),
    ],
    [
      "K17",
      "--elevado contra --superficie (solo oscuro ≥ 1,12)",
      1,
      peor("--elevado", ["--superficie"]),
    ],
    ["K18", "--borde contra --superficie (decorativo)", 1.3, peor("--borde", ["--superficie"])],
    ["K19", "--hover contra --superficie", 1.15, peor("--hover", ["--superficie"])],
  ];
  return filas.map(([id, par, minimo, medido]) => ({
    id,
    par,
    minimo,
    medido,
    cumple: medido !== null && medido + 0.005 >= minimo,
  }));
}
