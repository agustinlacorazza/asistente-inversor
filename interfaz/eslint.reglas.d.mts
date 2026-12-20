export interface SelectorRegla {
  selector: string;
  message: string;
}
export const GRUPOS_G27: Record<string, SelectorRegla[]>;
export const IDS_REGLAS: string[];
export function leerBaseline(): Record<string, string[]>;
export function crearConfig(opciones?: { conBaseline?: boolean }): unknown[];
