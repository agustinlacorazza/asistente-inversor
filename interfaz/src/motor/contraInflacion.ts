/**
 * Espejo de `planes/ganancia.py::evaluar_contra_inflacion` (G24, OG-2): el reparto medido contra la inflación del
 * plazo, con rango p10-p90, la fuente de la inflación y lo que rinde la liquidez sola.
 */

import { CLASES_RIESGO, metricasRiesgo, rendimientos, type EscenariosMatriz } from "./riesgo";

/** Lo que el servidor calcula por clase: rendimiento esperado en pesos y sobre la inflación del plazo. */
export interface RealPlan {
  por_clase: readonly number[];
  /** `null` cuando la macro no trae inflación esperada para el plazo. */
  inflacion: number | null;
  dolar: number;
  supuesto: string | null;
  /** Los escenarios ya están en pesos reales (se eligió y se mide en el mismo mundo). */
  en_pesos_reales?: boolean;
}

export interface ResultadoReal {
  /** Rendimiento esperado por encima de la inflación del plazo, en pesos (fracción del aporte). */
  esperado: number;
  /** Probabilidad (0–1) de terminar por debajo de la inflación. */
  probPerder: number;
  inflacion: number | null;
  supuesto: string | null;
  /** Los escenarios que se usaron ya estaban en pesos reales: el rango y el peor caso también. */
  enPesosReales: boolean;
  /** Percentil 10 real (fracción del aporte). En el mundo en dólares está desplazado: es una estimación. */
  p10: number;
  p90: number;
  /** `true` en el mundo en dólares (el rango se desplaza con el promedio). */
  rangoEstimado: boolean;
  /** Fuente de la inflación (`planes[clave].procedencia.fuente_inflacion`, «REM del BCRA…»); no es el `supuesto`. */
  fuente: string | null;
  /** Lo que rinde la liquidez sola en el plazo (`real.por_clase` en el índice de liquidez), real. */
  liquidez: number | null;
}

const INDICE_LIQUIDEZ = CLASES_RIESGO.indexOf("liquidez");

/**
 * El mismo reparto medido contra la inflación. `w` va en puntos porcentuales. En el mundo en dólares el esperado es
 * `Σ w·por_clase` y los percentiles de los escenarios (en dólares) se desplazan `esperado − esperadoUsd`, igual que la
 * chance de perderle a la inflación; el rango se rotula estimado (se ignora la correlación entre dólar y activos).
 * Sin `esperadoUsd` se usa el esperado de los propios escenarios.
 */
export function evaluarContraInflacion(
  escenarios: EscenariosMatriz,
  w: readonly number[],
  real: RealPlan,
  esperadoUsd?: number | null,
  fuente?: string | null,
): ResultadoReal {
  const fracciones = w.map((x) => x / 100);
  const r = rendimientos(escenarios.R, fracciones);
  const m = metricasRiesgo(r, escenarios.p);
  const liquidez = real.por_clase[INDICE_LIQUIDEZ] ?? null;
  const comunes = {
    inflacion: real.inflacion ?? null,
    supuesto: real.supuesto ?? null,
    fuente: fuente ?? null,
    liquidez,
  };
  if (real.en_pesos_reales) {
    // Los escenarios ya están en pesos reales: no hay nada que estimar.
    return {
      esperado: m.esperado,
      probPerder: m.probPerdida,
      p10: m.p10,
      p90: m.p90,
      rangoEstimado: false,
      enPesosReales: true,
      ...comunes,
    };
  }
  let esperado = 0;
  for (let k = 0; k < fracciones.length; k++) {
    esperado += (fracciones[k] ?? 0) * (real.por_clase[k] ?? 0);
  }
  const usd = esperadoUsd ?? m.esperado;
  const desplazamiento = esperado - usd;
  let probPerder = 0;
  for (let i = 0; i < r.length; i++) {
    if ((r[i] ?? 0) - usd + esperado < 0) probPerder += escenarios.p[i] ?? 0;
  }
  return {
    esperado,
    probPerder,
    p10: m.p10 + desplazamiento,
    p90: m.p90 + desplazamiento,
    rangoEstimado: true,
    enPesosReales: false,
    ...comunes,
  };
}
