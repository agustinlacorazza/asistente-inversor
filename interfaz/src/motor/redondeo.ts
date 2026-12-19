/**
 * Redondeo exacto en BigInt, igual que `Decimal` con `ROUND_HALF_EVEN` de Python (G24, contrato sección 1).
 * Todo lo de pesos enteros (ganancia, rango, nominal) y los porcentajes de costos pasan por acá.
 */

import { Dec } from "./decimal";

/** `numerador / denominador` redondeado a entero, mitad al par (2,5 → 2; 3,5 → 4; −2,5 → −2). */
export function divMitadPar(numerador: bigint, denominador: bigint): bigint {
  if (denominador === 0n) throw new RangeError("Division por cero");
  const negativo = numerador < 0n !== denominador < 0n;
  const num = numerador < 0n ? -numerador : numerador;
  const den = denominador < 0n ? -denominador : denominador;
  let q = num / den;
  const doble = (num % den) * 2n;
  if (doble > den || (doble === den && (q & 1n) === 1n)) q += 1n;
  return negativo ? -q : q;
}

/** Un `number` finito (no `NaN`, no infinito); `bigint` y `boolean` no cuentan. */
export function esFinito(x: unknown): x is number {
  return typeof x === "number" && Number.isFinite(x);
}

/**
 * Una fracción (`number`) con 8 decimales, como `Decimal(f"{x:.8f}")` de Python: se redondea el valor binario exacto
 * y, en el único caso de empate exacto (por ejemplo 1/512 = 0,001953125), mitad al par (`toFixed` de JS sube).
 */
export function fraccionACadena8(x: number): string {
  const negativo = x < 0;
  const abs = Math.abs(x);
  const nueve = abs.toFixed(9);
  const empate = nueve.endsWith("5") && abs.toFixed(40) === nueve + "0".repeat(31);
  let texto = abs.toFixed(8);
  if (empate) {
    const truncado = nueve.slice(0, -1);
    const ultimo = Number(truncado.charAt(truncado.length - 1));
    texto = ultimo % 2 === 0 ? truncado : abs.toFixed(8);
  }
  return negativo && /[1-9]/.test(texto) ? `-${texto}` : texto;
}

/** La fracción a 8 decimales como entero escalado por 10^8 (`0,0057` → `570000n`). */
export function fraccionAEntero8(x: number): bigint {
  return BigInt(fraccionACadena8(x).replace(".", ""));
}

/** Un monto (`Dec`, escala 10^12) por un entero escalado 10^8, a pesos enteros mitad al par. Nunca `-0`. */
export function pesosDeProducto(monto: Dec, entero8: bigint): number {
  return Number(divMitadPar(monto.raw * entero8, 10n ** 20n));
}

/** Un monto por `((1 + x) × (1 + i) − 1)`, con `x` e `i` enteros escalados 10^8, a pesos enteros. Exacto. */
export function pesosNominales(monto: Dec, x8: bigint, i8: bigint): number {
  const uno = 10n ** 8n;
  const factor = (uno + x8) * (uno + i8) - uno * uno;
  return Number(divMitadPar(monto.raw * factor, 10n ** 28n));
}

/** `parte / total × 100` con `decimales` decimales, mitad al par (cadena). `null` si `total <= 0`. */
export function porcentajeDe(parte: Dec, total: Dec, decimales: number): string | null {
  if (total.raw <= 0n) return null;
  const escala = 10n ** BigInt(decimales);
  const n = divMitadPar(parte.raw * 100n * escala, total.raw);
  const negativo = n < 0n;
  const abs = negativo ? -n : n;
  const entera = (abs / escala).toString();
  const resto = (abs % escala).toString().padStart(decimales, "0");
  const cuerpo = decimales === 0 ? entera : `${entera}.${resto}`;
  return negativo && abs !== 0n ? `-${cuerpo}` : cuerpo;
}
