/**
 * Espejo exacto de `inversor/dominio/riesgo/medidas.py` y `planes/calculo.py::evaluar`.
 */

export const CLASES_RIESGO = [
  "mercado_amplio",
  "tecnologia_ia",
  "energia",
  "refugio",
  "cripto",
  "acciones_ar",
  "bonos_usd",
  "pesos",
  "dolares",
  "liquidez",
] as const;

export const NIVEL_RIESGO = 0.95;

export interface EscenariosMatriz {
  R: readonly (readonly number[])[];
  p: readonly number[];
  nombres: readonly string[];
}

export interface ResultadoRiesgo {
  esperado: number;
  var: number;
  cvar: number;
  p10: number;
  p50: number;
  p90: number;
  probPerdida: number;
  peor: { nombre: string; valor: number };
  contribuciones: Record<string, number>;
}

export function rendimientos(R: readonly (readonly number[])[], w: readonly number[]): number[] {
  const n = R.length;
  const cols: number[] = [];
  for (let k = 0; k < w.length; k++) {
    if ((w[k] ?? 0) !== 0) cols.push(k);
  }
  if (cols.length === 0) {
    return new Array<number>(n).fill(0);
  }
  const out = new Array<number>(n);
  const c0 = cols[0] ?? 0;
  const w0 = w[c0] ?? 0;
  for (let s = 0; s < n; s++) {
    const fila = R[s] ?? [];
    let acum = (fila[c0] ?? 0) * w0;
    for (let j = 1; j < cols.length; j++) {
      const col = cols[j] ?? 0;
      acum += (fila[col] ?? 0) * (w[col] ?? 0);
    }
    out[s] = acum;
  }
  return out;
}

function ordenarIndicesEstable(r: readonly number[]): number[] {
  const orden = new Array<number>(r.length);
  for (let i = 0; i < r.length; i++) {
    orden[i] = i;
  }
  orden.sort((a, b) => {
    const ra = r[a] ?? 0;
    const rb = r[b] ?? 0;
    if (ra < rb) return -1;
    if (ra > rb) return 1;
    return a - b;
  });
  return orden;
}

function pesosCola(
  p: readonly number[],
  orden: readonly number[],
  cola: number,
): { tomas: Float64Array; ultimoIdx: number; acum: Float64Array } {
  const n = orden.length;
  const tomas = new Float64Array(n);
  const acum = new Float64Array(n);
  let sumaAcum = 0;
  let prev = 0;
  let ultimoIdx = orden[0] ?? 0;

  for (let i = 0; i < n; i++) {
    const idx = orden[i] ?? 0;
    const pOrd = p[idx] ?? 0;
    sumaAcum += pOrd;
    acum[i] = sumaAcum;
    const rawToma = cola - prev;
    const toma = rawToma <= 0 ? 0 : rawToma >= pOrd ? pOrd : rawToma;
    tomas[i] = toma;
    if (toma > 1e-15) {
      ultimoIdx = idx;
    }
    prev = sumaAcum;
  }

  return { tomas, ultimoIdx, acum };
}

function percentilDiscreto(
  r: readonly number[],
  orden: readonly number[],
  acum: Float64Array,
  q: number,
): number {
  const objetivo = q - 1e-12;
  let lo = 0;
  let hi = acum.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if ((acum[mid] ?? 0) < objetivo) {
      lo = mid + 1;
    } else {
      hi = mid;
    }
  }
  const pos = Math.min(lo, Math.max(0, orden.length - 1));
  const idx = orden[pos] ?? 0;
  return r[idx] ?? 0;
}

function _metricasInternas(
  r: readonly number[],
  p: readonly number[],
  nivel = NIVEL_RIESGO,
): {
  esperado: number;
  varVal: number;
  cvar: number;
  p10: number;
  p50: number;
  p90: number;
  probPerdida: number;
  peorIdx: number;
  orden: number[];
  tomas: Float64Array;
  cola: number;
} {
  const orden = ordenarIndicesEstable(r);
  const cola = 1.0 - nivel;
  const { tomas, ultimoIdx, acum } = pesosCola(p, orden, cola);

  let esperado = 0;
  let sumCola = 0;
  let probPerdida = 0;

  for (let i = 0; i < r.length; i++) {
    const ri = r[i] ?? 0;
    const pi = p[i] ?? 0;
    esperado += ri * pi;
    if (ri < 0) probPerdida += pi;
    const ordI = orden[i] ?? 0;
    sumCola += (r[ordI] ?? 0) * (tomas[i] ?? 0);
  }

  return {
    esperado,
    varVal: -(r[ultimoIdx] ?? 0),
    cvar: -sumCola / cola,
    p10: percentilDiscreto(r, orden, acum, 0.1),
    p50: percentilDiscreto(r, orden, acum, 0.5),
    p90: percentilDiscreto(r, orden, acum, 0.9),
    probPerdida,
    peorIdx: orden[0] ?? 0,
    orden,
    tomas,
    cola,
  };
}

export function metricasRiesgo(
  r: readonly number[],
  p: readonly number[],
  nivel = NIVEL_RIESGO,
): {
  esperado: number;
  var: number;
  cvar: number;
  p10: number;
  p50: number;
  p90: number;
  probPerdida: number;
  peorIdx: number;
} {
  const met = _metricasInternas(r, p, nivel);
  return {
    esperado: met.esperado,
    var: met.varVal,
    cvar: met.cvar,
    p10: met.p10,
    p50: met.p50,
    p90: met.p90,
    probPerdida: met.probPerdida,
    peorIdx: met.peorIdx,
  };
}

function _contribucionesDesdeCola(
  R: readonly (readonly number[])[],
  w: readonly number[],
  orden: readonly number[],
  tomas: Float64Array,
  cola: number,
): number[] {
  const n = R.length;
  const kLen = w.length;
  const out = new Array<number>(kLen).fill(0);
  for (let i = 0; i < n; i++) {
    const t = tomas[i] ?? 0;
    if (t === 0) continue;
    const ordI = orden[i] ?? 0;
    const fila = R[ordI] ?? [];
    for (let k = 0; k < kLen; k++) {
      out[k] = (out[k] ?? 0) + (fila[k] ?? 0) * t;
    }
  }
  for (let k = 0; k < kLen; k++) {
    out[k] = -(w[k] ?? 0) * ((out[k] ?? 0) / cola);
  }
  return out;
}

export function contribucionesRiesgo(
  R: readonly (readonly number[])[],
  p: readonly number[],
  w: readonly number[],
  nivel = NIVEL_RIESGO,
): number[] {
  const r = rendimientos(R, w);
  const orden = ordenarIndicesEstable(r);
  const cola = 1.0 - nivel;
  const { tomas } = pesosCola(p, orden, cola);
  return _contribucionesDesdeCola(R, w, orden, tomas, cola);
}

export function esperadoYCvar(
  escenarios: EscenariosMatriz,
  w: readonly number[],
  nivel = NIVEL_RIESGO,
): { esperado: number; cvar: number } {
  const fracciones = w.map((x) => x / 100);
  const r = rendimientos(escenarios.R, fracciones);
  const orden = ordenarIndicesEstable(r);
  const cola = 1.0 - nivel;
  const p = escenarios.p;
  let esperado = 0;
  let sumCola = 0;
  let prev = 0;

  for (let i = 0; i < r.length; i++) {
    esperado += (r[i] ?? 0) * (p[i] ?? 0);
    const ordI = orden[i] ?? 0;
    const pOrd = p[ordI] ?? 0;
    if (prev < cola) {
      const rem = cola - prev;
      const toma = rem >= pOrd ? pOrd : rem;
      sumCola += (r[ordI] ?? 0) * toma;
    }
    prev += pOrd;
  }

  return { esperado, cvar: -sumCola / cola };
}

export function evaluarRiesgo(
  escenarios: EscenariosMatriz,
  w: readonly number[],
  nivel = NIVEL_RIESGO,
): ResultadoRiesgo {
  const fracciones = w.map((x) => x / 100);
  const r = rendimientos(escenarios.R, fracciones);
  const met = _metricasInternas(r, escenarios.p, nivel);
  const aporte = _contribucionesDesdeCola(escenarios.R, fracciones, met.orden, met.tomas, met.cola);
  const contribs: Record<string, number> = {};
  for (let k = 0; k < CLASES_RIESGO.length; k++) {
    const clase = CLASES_RIESGO[k];
    if (clase && w[k]) {
      contribs[clase] = aporte[k] ?? 0;
    }
  }
  return {
    esperado: met.esperado,
    var: met.varVal,
    cvar: met.cvar,
    p10: met.p10,
    p50: met.p50,
    p90: met.p90,
    probPerdida: met.probPerdida,
    peor: {
      nombre: escenarios.nombres[met.peorIdx] ?? "",
      valor: r[met.peorIdx] ?? 0,
    },
    contribuciones: contribs,
  };
}

/** Lo que el servidor calcula por clase: rendimiento esperado en pesos y sobre la inflación del plazo. */
export interface RealPlan {
  por_clase: readonly number[];
  inflacion: number;
  dolar: number;
  supuesto: string;
  /** Los escenarios ya están en pesos reales (se eligió y se mide en el mismo mundo). */
  en_pesos_reales?: boolean;
}

export interface ResultadoReal {
  /** Rendimiento esperado por encima de la inflación del plazo, en pesos. */
  esperado: number;
  /** Probabilidad (0–1) de terminar por debajo de la inflación. */
  probPerder: number;
  inflacion: number;
  supuesto: string;
  /** Los escenarios que se usaron ya estaban en pesos reales: el rango y el peor caso también. */
  enPesosReales: boolean;
}

/**
 * Espejo de `planes/calculo.py::en_pesos_reales`: el mismo reparto medido contra la inflación.
 * Estimación: se ignora la correlación entre el dólar y los activos.
 */
export function evaluarContraInflacion(
  escenarios: EscenariosMatriz,
  w: readonly number[],
  real: RealPlan,
  esperadoUsd: number,
): ResultadoReal {
  const fracciones = w.map((x) => x / 100);
  const r = rendimientos(escenarios.R, fracciones);
  if (real.en_pesos_reales) {
    // Los escenarios ya están en pesos reales: no hay nada que estimar.
    let media = 0;
    let perder = 0;
    for (let i = 0; i < r.length; i++) {
      media += (r[i] ?? 0) * (escenarios.p[i] ?? 0);
      if ((r[i] ?? 0) < 0) perder += escenarios.p[i] ?? 0;
    }
    return {
      esperado: media,
      probPerder: perder,
      inflacion: real.inflacion,
      supuesto: real.supuesto,
      enPesosReales: true,
    };
  }
  let esperado = 0;
  for (let k = 0; k < fracciones.length; k++) {
    esperado += (fracciones[k] ?? 0) * (real.por_clase[k] ?? 0);
  }
  let probPerder = 0;
  for (let i = 0; i < r.length; i++) {
    if ((r[i] ?? 0) - esperadoUsd + esperado < 0) probPerder += escenarios.p[i] ?? 0;
  }
  return {
    esperado,
    probPerder,
    inflacion: real.inflacion,
    supuesto: real.supuesto,
    enPesosReales: false,
  };
}
