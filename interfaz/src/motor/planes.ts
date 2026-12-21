/**
 * Espejo exacto de `inversor/dominio/planes/planificador.py` (`cumple` y `elegir`).
 */

import { CLASES_RIESGO } from "./riesgo";

const NOMBRES_CLASES: Record<(typeof CLASES_RIESGO)[number], string> = {
  mercado_amplio: "Mercado amplio",
  tecnologia_ia: "Tecnología e IA",
  energia: "Energía",
  refugio: "Refugio",
  cripto: "Cripto",
  acciones_ar: "Acciones argentinas",
  bonos_usd: "Bonos en dólares",
  pesos: "Letras y bonos CER",
  dolares: "Dólares sin invertir",
  liquidez: "Liquidez en pesos",
};

const GRUPOS: readonly {
  clave: "renta_variable" | "argentina" | "tesoro";
  indices: readonly number[];
  nombre: string;
}[] = [
  {
    clave: "renta_variable",
    indices: ["mercado_amplio", "tecnologia_ia", "energia", "refugio", "cripto", "acciones_ar"].map(
      (c) => CLASES_RIESGO.indexOf(c as (typeof CLASES_RIESGO)[number]),
    ),
    nombre: "Renta variable",
  },
  {
    clave: "argentina",
    indices: ["bonos_usd", "pesos", "acciones_ar"].map((c) =>
      CLASES_RIESGO.indexOf(c as (typeof CLASES_RIESGO)[number]),
    ),
    nombre: "Riesgo Argentina",
  },
  {
    clave: "tesoro",
    indices: ["bonos_usd", "pesos"].map((c) =>
      CLASES_RIESGO.indexOf(c as (typeof CLASES_RIESGO)[number]),
    ),
    nombre: "Deuda del Tesoro argentino",
  },
];

const IDX_LIQUIDEZ = CLASES_RIESGO.indexOf("liquidez");

export interface LimitesPlan {
  max_clase: Record<string, number>;
  renta_variable: number;
  argentina: number;
  tesoro: number;
  liquidez_minima: number;
}

export interface InfraccionPlan {
  clave: string;
  valor: number;
  limite: number;
  texto: string;
}

export interface PuntoFrontera {
  w: readonly number[];
  esperado: number;
  cvar: number;
  /** Chance de quedar debajo de la inflación (fracción); falta en paquetes viejos. */
  prob?: number;
}

function fmtNum(x: number): string {
  return x.toFixed(1).replace(/0+$/, "").replace(/\.$/, "").replace(".", ",");
}

export function cumple(w: readonly number[], lim: LimitesPlan): InfraccionPlan[] {
  const salida: InfraccionPlan[] = [];
  const mal = (clave: string, valor: number, limite: number, texto: string) => {
    salida.push({ clave, valor, limite, texto });
  };

  let total = 0;
  for (let i = 0; i < w.length; i++) total += w[i] ?? 0;

  if (Math.abs(total - 100) > 0.01) {
    mal("suma", total, 100, `El reparto suma ${fmtNum(total)}% y tiene que sumar 100%.`);
  }

  for (let i = 0; i < CLASES_RIESGO.length; i++) {
    const clase = CLASES_RIESGO[i];
    if (!clase) continue;
    const peso = w[i] ?? 0;
    const maximo = lim.max_clase[clase] ?? 100;
    if (peso > maximo + 1e-6) {
      mal(
        clase,
        peso,
        maximo,
        `${NOMBRES_CLASES[clase]} ${fmtNum(peso)}%: el máximo es ${fmtNum(maximo)}%.`,
      );
    } else if (peso < -1e-9) {
      mal(clase, peso, 0, `${NOMBRES_CLASES[clase]}: no puede ser negativo.`);
    }
  }

  for (const grupo of GRUPOS) {
    let suma = 0;
    for (const idx of grupo.indices) suma += w[idx] ?? 0;
    const limite = lim[grupo.clave];
    if (suma > limite + 1e-6) {
      mal(
        grupo.clave,
        suma,
        limite,
        `${grupo.nombre} ${fmtNum(suma)}%: el máximo es ${fmtNum(limite)}%.`,
      );
    }
  }

  const pesoLiq = w[IDX_LIQUIDEZ] ?? 0;
  if (pesoLiq < lim.liquidez_minima - 1e-6) {
    mal(
      "liquidez_minima",
      pesoLiq,
      lim.liquidez_minima,
      `Liquidez ${fmtNum(pesoLiq)}%: el mínimo es ${fmtNum(lim.liquidez_minima)}%.`,
    );
  }

  return salida;
}

export function elegir(
  curva: readonly PuntoFrontera[],
  tope: number,
  robustez: number,
  probMax: number | null = null,
  piso: number | null = null,
): PuntoFrontera | null {
  let admisibles = curva.filter((p) => p.cvar <= tope + 1e-9);
  if (piso !== null) admisibles = admisibles.filter((p) => p.esperado >= piso - 1e-9);
  if (probMax !== null) {
    const bajos = admisibles.filter((p) => (p.prob ?? 1) <= probMax + 1e-9);
    // Si ninguno llega a la chance máxima, el que menos puede perder (la curva va de menor a mayor riesgo).
    if (bajos.length === 0) return admisibles[0] ?? null;
    admisibles = bajos;
  }
  const ultimo = admisibles[admisibles.length - 1];
  if (!ultimo) {
    return null;
  }
  const maximo = ultimo.esperado;
  return admisibles.find((p) => p.esperado >= maximo - robustez - 1e-12) ?? null;
}
