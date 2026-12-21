import type { PropuestaTarjeta } from "../../dominio";
import type { AjusteAsignacion } from "../../motor";

export type ObjetivoPlazo = "largo" | "6m" | "3m";
export type NivelRiesgo = "prudente" | "alto";
export type ModoVenta = "solo_comprar" | "comprar_vender";

export interface FilaCompraTabla {
  clave: string;
  ticker: string;
  lado: "compra" | "venta";
  clase: string;
  cantidad: number | null;
  precio: string | null;
  monto: number;
  pesoPct: number;
  nota: string;
}

export function ajustesDePropuesta(p: PropuestaTarjeta): AjusteAsignacion[] {
  return p.patas.map((pata) => ({
    objetivo: pata.objetivo,
    delta_pp: pata.aplicable_pp,
    motivo: p.motivo,
    grupo: p.grupo,
  }));
}

/** Una propuesta se puede tildar si no es de las que «no se pueden aplicar». */
export function esElegible(p: PropuestaTarjeta): boolean {
  return p.estado === "aplicable" || p.estado === "acotada" || p.estado === "contradice_tesis";
}
