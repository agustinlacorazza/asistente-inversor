const ORDEN_ESCENARIOS = ["base", "favorable", "adverso"];

export function etiquetaVerosimilitud(v: string): string {
  const mapa: Record<string, string> = {
    mas_probable: "Más probable",
    posible: "Posible",
    poco_probable: "Poco probable",
  };
  return mapa[v] ?? v;
}

export function ordenarEscenarios<T extends { nombre: string }>(escenarios: T[]): T[] {
  const posicion = (n: string) => {
    const i = ORDEN_ESCENARIOS.indexOf(n);
    return i === -1 ? ORDEN_ESCENARIOS.length : i;
  };
  return [...escenarios].sort((a, b) => posicion(a.nombre) - posicion(b.nombre));
}
