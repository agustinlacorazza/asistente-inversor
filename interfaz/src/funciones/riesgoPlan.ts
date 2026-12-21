import { pesos, porcentaje } from "../formato";

export interface RealPlan {
  esperado: number;
  prob_perder: number;
  inflacion: number;
  p10?: number | null;
  p90?: number | null;
  cvar?: number | null;
}

export interface MetricasDolares {
  esperado: number;
  p10: number;
  p90: number;
  cvar: number;
}

/**
 * El rango y la pérdida de un plan, en la misma moneda en que se eligió el reparto y se cumplió el tope.
 *
 * Si el paquete trae el rango en pesos reales, se muestra ese. Solo cuando no lo trae (falta la inflación
 * histórica) se cae a dólares, y se dice.
 */
export function textoRiesgoPlan(
  real: RealPlan | null | undefined,
  dolares: MetricasDolares | null | undefined,
  monto: number,
): string | null {
  if (real && real.p10 != null && real.p90 != null && real.cvar != null) {
    return (
      `En 8 de cada 10 escenarios, entre ${porcentaje(real.p10, 1)} y ${porcentaje(real.p90, 1)} sobre la inflación. ` +
      `En un escenario muy malo (1 de cada 20): en promedio, ${pesos(Math.round(real.cvar * monto))} de pérdida sobre la inflación.`
    );
  }
  if (dolares) {
    return (
      `En dólares: ${porcentaje(dolares.esperado, 1)}. En 8 de cada 10 escenarios, entre ${porcentaje(dolares.p10, 1)} ` +
      `y ${porcentaje(dolares.p90, 1)}. En un escenario muy malo (1 de cada 20): en promedio, ` +
      `${pesos(Math.round(dolares.cvar * monto))} de pérdida.`
    );
  }
  return null;
}
