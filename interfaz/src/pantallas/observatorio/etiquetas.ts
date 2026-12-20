const ORDEN_ESCENARIOS = ["base", "favorable", "adverso"];

/** El diccionario vive en `textos/etiquetas.ts` (DS9); se reexporta acá para no cambiar a los que ya lo importan. */
export { etiquetaVerosimilitud } from "../../textos/etiquetas";

export function ordenarEscenarios<T extends { nombre: string }>(escenarios: T[]): T[] {
  const posicion = (n: string) => {
    const i = ORDEN_ESCENARIOS.indexOf(n);
    return i === -1 ? ORDEN_ESCENARIOS.length : i;
  };
  return [...escenarios].sort((a, b) => posicion(a.nombre) - posicion(b.nombre));
}
