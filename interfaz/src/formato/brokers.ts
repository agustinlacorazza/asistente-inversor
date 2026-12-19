/** Nombres cortos por id de broker (G24 §2.2); un id que no está usa la primera palabra del nombre. */
const NOMBRES_CORTOS: Readonly<Record<string, string>> = {
  balanz: "Balanz",
  cocos: "Cocos",
  iol: "IOL",
  bull: "Bull",
  ppi: "PPI",
  ieb: "IEB",
};

export function nombreCortoBroker(id: string, nombreCompleto?: string | null): string {
  const conocido = NOMBRES_CORTOS[id];
  if (conocido) return conocido;
  const primera = nombreCompleto?.trim().split(/\s+/)[0];
  return primera ? primera : id;
}
