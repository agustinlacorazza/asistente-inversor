/**
 * Aritmetica de punto fijo (BigInt) y huella SHA-256 determinista sin dependencias.
 * Reemplaza Decimal de Python para pesos, precios, cantidades y costos en ARS/USD.
 */

const DECIMALES_INTERNOS = 12;
const ESCALA = 10n ** BigInt(DECIMALES_INTERNOS);

function redondearDivBigInt(numerador: bigint, denominador: bigint): bigint {
  if (denominador === 0n) {
    throw new RangeError("Division por cero en punto fijo");
  }
  const negativo = numerador < 0n !== denominador < 0n;
  const absNum = numerador < 0n ? -numerador : numerador;
  const absDen = denominador < 0n ? -denominador : denominador;
  let q = absNum / absDen;
  const r = absNum % absDen;
  const dobleR = r * 2n;
  if (dobleR > absDen || (dobleR === absDen && (q & 1n) === 1n)) {
    q += 1n;
  }
  return negativo ? -q : q;
}

function parsearCadenaDecimal(texto: string): bigint {
  const limpio = texto.trim();
  if (limpio === "") {
    throw new SyntaxError("Cadena decimal vacia");
  }
  const match = /^([+-])?(?:(\d+)(?:\.(\d*))?|\.(\d+))(?:[eE]([+-]?\d+))?$/.exec(limpio);
  if (!match) {
    throw new SyntaxError(`Decimal invalido: ${texto}`);
  }
  const signo = match[1] === "-" ? -1n : 1n;
  const entera = match[2] ?? "0";
  const frac = match[3] ?? match[4] ?? "";
  const exp = match[5] ? Number.parseInt(match[5], 10) : 0;

  const digitos = (entera + frac).replace(/^0+(?=\d)/, "") || "0";
  if (digitos === "0") {
    return 0n;
  }
  const desplazamiento = exp - frac.length + DECIMALES_INTERNOS;
  const valor = BigInt(digitos);
  if (desplazamiento >= 0) {
    return signo * valor * 10n ** BigInt(desplazamiento);
  }
  const factorDiv = 10n ** BigInt(-desplazamiento);
  return signo * redondearDivBigInt(valor, factorDiv);
}

export class Dec {
  readonly raw: bigint;

  private constructor(raw: bigint) {
    this.raw = raw;
  }

  static readonly CERO = new Dec(0n);
  static readonly UNO = new Dec(ESCALA);
  static readonly CIEN = new Dec(100n * ESCALA);

  static from(valor: string | number | bigint | Dec): Dec {
    if (valor instanceof Dec) {
      return valor;
    }
    if (typeof valor === "bigint") {
      return new Dec(valor * ESCALA);
    }
    if (typeof valor === "number") {
      if (!Number.isFinite(valor)) {
        throw new RangeError(`Numero no finito en Dec: ${valor}`);
      }
      if (Object.is(valor, -0)) {
        return Dec.CERO;
      }
      return new Dec(parsearCadenaDecimal(valor.toString()));
    }
    return new Dec(parsearCadenaDecimal(valor));
  }

  static fromRaw(raw: bigint): Dec {
    return new Dec(raw);
  }

  add(otro: Dec | string | number): Dec {
    const b = Dec.from(otro);
    return new Dec(this.raw + b.raw);
  }

  sub(otro: Dec | string | number): Dec {
    const b = Dec.from(otro);
    return new Dec(this.raw - b.raw);
  }

  neg(): Dec {
    return new Dec(-this.raw);
  }

  abs(): Dec {
    return this.raw < 0n ? new Dec(-this.raw) : this;
  }

  mul(otro: Dec | string | number): Dec {
    const b = Dec.from(otro);
    return new Dec(redondearDivBigInt(this.raw * b.raw, ESCALA));
  }

  div(otro: Dec | string | number): Dec {
    const b = Dec.from(otro);
    return new Dec(redondearDivBigInt(this.raw * ESCALA, b.raw));
  }

  cmp(otro: Dec | string | number): -1 | 0 | 1 {
    const b = Dec.from(otro);
    if (this.raw < b.raw) return -1;
    if (this.raw > b.raw) return 1;
    return 0;
  }

  lt(otro: Dec | string | number): boolean {
    return this.cmp(otro) < 0;
  }

  lte(otro: Dec | string | number): boolean {
    return this.cmp(otro) <= 0;
  }

  gt(otro: Dec | string | number): boolean {
    return this.cmp(otro) > 0;
  }

  gte(otro: Dec | string | number): boolean {
    return this.cmp(otro) >= 0;
  }

  eq(otro: Dec | string | number): boolean {
    return this.cmp(otro) === 0;
  }

  esCero(): boolean {
    return this.raw === 0n;
  }

  max(otro: Dec | string | number): Dec {
    const b = Dec.from(otro);
    return this.raw >= b.raw ? this : b;
  }

  min(otro: Dec | string | number): Dec {
    const b = Dec.from(otro);
    return this.raw <= b.raw ? this : b;
  }

  floorBigInt(): bigint {
    if (this.raw >= 0n) {
      return this.raw / ESCALA;
    }
    const q = this.raw / ESCALA;
    const r = this.raw % ESCALA;
    return r === 0n ? q : q - 1n;
  }

  truncFloor(): Dec {
    return Dec.from(this.floorBigInt());
  }

  roundHalfEven(decimales = 2): Dec {
    if (decimales < 0 || decimales > DECIMALES_INTERNOS) {
      throw new RangeError(`Decimales fuera de rango: ${decimales}`);
    }
    const paso = 10n ** BigInt(DECIMALES_INTERNOS - decimales);
    const redondeado = redondearDivBigInt(this.raw, paso);
    return new Dec(redondeado * paso);
  }

  toFixed(decimales = 2): string {
    const q = this.roundHalfEven(decimales);
    const signo = q.raw < 0n ? "-" : "";
    const absRaw = q.raw < 0n ? -q.raw : q.raw;
    const paso = 10n ** BigInt(DECIMALES_INTERNOS - decimales);
    const unidadesEscaladas = absRaw / paso;
    const factorDec = 10n ** BigInt(decimales);
    const parteEntera = unidadesEscaladas / factorDec;
    if (decimales === 0) {
      return `${signo}${parteEntera.toString()}`;
    }
    const parteFrac = (unidadesEscaladas % factorDec).toString().padStart(decimales, "0");
    return `${signo}${parteEntera.toString()}.${parteFrac}`;
  }

  toNumber(): number {
    return Number(this.raw) / Number(ESCALA);
  }
}

const K_SHA256 = new Uint32Array([
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]);

function rotr(x: number, n: number): number {
  return (x >>> n) | (x << (32 - n));
}

export function sha256Hex(texto: string): string {
  const bytes = new TextEncoder().encode(texto);
  const bitLen = bytes.length * 8;
  const paddedLen = Math.ceil((bytes.length + 9) / 64) * 64;
  const padded = new Uint8Array(paddedLen);
  padded.set(bytes);
  padded[bytes.length] = 0x80;
  const view = new DataView(padded.buffer);
  const hi = Math.floor(bitLen / 0x100000000);
  const lo = bitLen >>> 0;
  view.setUint32(paddedLen - 8, hi, false);
  view.setUint32(paddedLen - 4, lo, false);

  let h0 = 0x6a09e667;
  let h1 = 0xbb67ae85;
  let h2 = 0x3c6ef372;
  let h3 = 0xa54ff53a;
  let h4 = 0x510e527f;
  let h5 = 0x9b05688c;
  let h6 = 0x1f83d9ab;
  let h7 = 0x5be0cd19;

  const w = new Uint32Array(64);
  for (let offset = 0; offset < paddedLen; offset += 64) {
    for (let i = 0; i < 16; i++) {
      w[i] = view.getUint32(offset + i * 4, false);
    }
    for (let i = 16; i < 64; i++) {
      const w15 = w[i - 15] ?? 0;
      const w2 = w[i - 2] ?? 0;
      const w16 = w[i - 16] ?? 0;
      const w7 = w[i - 7] ?? 0;
      const s0 = rotr(w15, 7) ^ rotr(w15, 18) ^ (w15 >>> 3);
      const s1 = rotr(w2, 17) ^ rotr(w2, 19) ^ (w2 >>> 10);
      w[i] = (w16 + s0 + w7 + s1) >>> 0;
    }

    let a = h0;
    let b = h1;
    let c = h2;
    let d = h3;
    let e = h4;
    let f = h5;
    let g = h6;
    let h = h7;

    for (let i = 0; i < 64; i++) {
      const S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
      const ch = (e & f) ^ (~e & g);
      const temp1 = (h + S1 + ch + (K_SHA256[i] ?? 0) + (w[i] ?? 0)) >>> 0;
      const S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
      const maj = (a & b) ^ (a & c) ^ (b & c);
      const temp2 = (S0 + maj) >>> 0;

      h = g;
      g = f;
      f = e;
      e = (d + temp1) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (temp1 + temp2) >>> 0;
    }

    h0 = (h0 + a) >>> 0;
    h1 = (h1 + b) >>> 0;
    h2 = (h2 + c) >>> 0;
    h3 = (h3 + d) >>> 0;
    h4 = (h4 + e) >>> 0;
    h5 = (h5 + f) >>> 0;
    h6 = (h6 + g) >>> 0;
    h7 = (h7 + h) >>> 0;
  }

  return [h0, h1, h2, h3, h4, h5, h6, h7].map((x) => x.toString(16).padStart(8, "0")).join("");
}

function ordenarValor(val: unknown): unknown {
  if (Array.isArray(val)) {
    return val.map(ordenarValor);
  }
  if (val !== null && typeof val === "object") {
    const obj = val as Record<string, unknown>;
    const ordenado: Record<string, unknown> = {};
    for (const k of Object.keys(obj).sort()) {
      const v = obj[k];
      if (v !== undefined) {
        ordenado[k] = ordenarValor(v);
      }
    }
    return ordenado;
  }
  return val;
}

export function huellaJson(objeto: unknown): string {
  return sha256Hex(JSON.stringify(ordenarValor(objeto)));
}
