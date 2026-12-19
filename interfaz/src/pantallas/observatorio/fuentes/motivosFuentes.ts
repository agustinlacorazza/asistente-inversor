/**
 * Motivo corto (hasta 40 caracteres) que se muestra en el chip de error.
 * El servidor todavía no manda `motivo_corto`: se deriva acá del `detalle` que sí manda,
 * con la tabla de la especificación G22 §3.3. Si no se reconoce la causa, devuelve `null`
 * y la pantalla dice «Error al leer» (no se inventa un motivo).
 */

const REGLAS: ReadonlyArray<readonly [RegExp, string]> = [
  [/robots|no lo permite|no permite/i, "el sitio no lo permite"],
  [
    /no permitida|bloquead|no es p[uú]blic|privad|loopback|localhost|127\.0\.0/i,
    "dirección no permitida",
  ],
  [/no es un feed v[aá]lido|feed inv[aá]lido|xml|no es rss/i, "no es un feed válido"],
  [/sin notas|no trajo notas|sin [ií]tems|0 [ií]tems/i, "sin notas"],
  [/respondi[oó] vac[ií]a|vac[ií]a/i, "sin notas"],
  [/tiempo|timeout|timed out|no respondi[oó]/i, "no respondió"],
  [/\b(401|403)\b|rechaz/i, "el sitio lo rechazó"],
  [/\b(404|410)\b|no existe/i, "la dirección no existe"],
  [/\b5\d\d\b|falla del sitio/i, "falla del sitio"],
  [/conexi[oó]n|dns|resolver|network|connect|ssl|certificad|tls/i, "sin conexión con el sitio"],
];

export function motivoCorto(detalle: string | null | undefined): string | null {
  const texto = (detalle ?? "").trim();
  if (!texto) return null;
  for (const [regla, motivo] of REGLAS) {
    if (regla.test(texto)) return motivo;
  }
  return null;
}
