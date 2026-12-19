const ZONA = "America/Argentina/Buenos_Aires";

/** La fecha de hoy en Buenos Aires (`AAAA-MM-DD`), nunca la del navegador. `ahora` se inyecta en las pruebas. */
export function hoyBuenosAires(ahora: Date = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: ZONA,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(ahora);
}

function aUtc(iso: string): number | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!m) return null;
  return Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
}

/** Días calendario entre dos fechas ISO (`hasta − desde`); `null` si alguna no se entiende. */
export function diasEntre(desde: string | null | undefined, hasta: string): number | null {
  if (!desde) return null;
  const a = aUtc(desde);
  const b = aUtc(hasta);
  if (a === null || b === null) return null;
  return Math.round((b - a) / 86_400_000);
}
