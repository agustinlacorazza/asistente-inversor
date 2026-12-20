/**
 * Claves estables para las listas de React (DS13): salen del contenido o de un id, nunca de la posición.
 * Si dos elementos tienen el mismo texto, el segundo lleva `#2`, y así sigue: reordenar la lista conserva la
 * clave de cada texto (la primera ocurrencia sigue siendo `#1`).
 */

export interface ConClave<T> {
  clave: string;
  item: T;
}

/** Un elemento por cada ítem, con la clave `texto#ocurrencia` (la ocurrencia empieza en 1). */
export function conClaves<T>(items: readonly T[], texto: (item: T) => string): ConClave<T>[] {
  const vistos = new Map<string, number>();
  return items.map((item) => {
    const base = texto(item);
    const n = (vistos.get(base) ?? 0) + 1;
    vistos.set(base, n);
    return { clave: `${base}#${n}`, item };
  });
}

/** Para listas de textos que pueden repetirse. */
export function claveDeTexto(items: readonly string[]): ConClave<string>[] {
  return conClaves(items, (t) => t);
}

/** `n` claves fijas (`prefijo-1`…`prefijo-n`) para esqueletos y rellenos que no tienen contenido propio. */
export function clavesFijas(prefijo: string, n: number): string[] {
  return Array.from({ length: Math.max(0, n) }, (_, k) => `${prefijo}-${k + 1}`);
}
