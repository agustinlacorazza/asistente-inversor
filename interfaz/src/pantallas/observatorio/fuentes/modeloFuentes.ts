import type { components } from "../../../api/esquema";
import { diasDeDiferencia, fechaCortaBA, fechaHoraBA } from "./fechasFuentes";
import { motivoCorto } from "./motivosFuentes";

export type Fuente = components["schemas"]["FuenteAPI"];
export type PruebaFuente = components["schemas"]["PruebaFuenteAPI"];
export type ClaveGrupo = "nacional" | "internacional" | "propias";

export interface GrupoDeFuentes {
  clave: ClaveGrupo;
  fuentes: Fuente[];
  activas: number;
}

const ORDEN_GRUPOS: ClaveGrupo[] = ["nacional", "internacional", "propias"];

function claveDeGrupo(f: Fuente): ClaveGrupo {
  return f.propia ? "propias" : f.ambito;
}

/** Orden estable: activas primero y, dentro de cada bloque, alfabético en es-AR. */
export function ordenarFuentes(fuentes: Fuente[]): Fuente[] {
  return [...fuentes].sort((a, b) => {
    if (a.activa !== b.activa) return a.activa ? -1 : 1;
    const porNombre = a.nombre.localeCompare(b.nombre, "es-AR");
    return porNombre !== 0 ? porNombre : a.id.localeCompare(b.id);
  });
}

/** Tres grupos fijos (Nacional, Internacional, Propias); un grupo sin fuentes no se devuelve. */
export function agruparFuentes(fuentes: Fuente[]): GrupoDeFuentes[] {
  return ORDEN_GRUPOS.map((clave) => {
    const delGrupo = ordenarFuentes(fuentes.filter((f) => claveDeGrupo(f) === clave));
    return { clave, fuentes: delGrupo, activas: delGrupo.filter((f) => f.activa).length };
  }).filter((g) => g.fuentes.length > 0);
}

export function hostDe(url: string | null | undefined): string | null {
  if (!url) return null;
  try {
    return new URL(url).host || null;
  } catch {
    return null;
  }
}

export type EstadoLectura =
  | { tipo: "leida"; cuando: "hoy" | "ayer" | "antes"; fecha: string }
  | {
      tipo: "error";
      motivo: string | null;
      detalle: string | null;
      ultimoIntento: string | null;
      ultimaBuena: string | null;
    }
  | { tipo: "sin_leer" };

function esMasReciente(a: string, b: string): boolean {
  const ta = new Date(a).getTime();
  const tb = new Date(b).getTime();
  return Number.isNaN(tb) || ta >= tb;
}

/** Decide el estado con el último dato de salud; si hay lectura buena y error, manda el más reciente. */
export function estadoDeLectura(salud: Fuente["salud"], ahora: Date): EstadoLectura {
  const ok = salud?.ultimo_ok ?? null;
  const error = salud?.ultimo_error ?? null;
  if (error && (!ok || esMasReciente(error, ok))) {
    return {
      tipo: "error",
      motivo: motivoCorto(salud?.detalle),
      detalle: salud?.detalle ?? null,
      ultimoIntento: fechaHoraBA(error, ahora),
      ultimaBuena: ok ? fechaCortaBA(ok, ahora) : null,
    };
  }
  if (ok) {
    const dias = diasDeDiferencia(ok, ahora);
    const cuando = dias === 0 ? "hoy" : dias === 1 ? "ayer" : "antes";
    return { tipo: "leida", cuando, fecha: fechaCortaBA(ok, ahora) };
  }
  return { tipo: "sin_leer" };
}

export type ResultadoPrueba =
  | { tipo: "ok"; items: number }
  | { tipo: "vacio" }
  | { tipo: "fallo"; motivo: string | null }
  | { tipo: "app" };

export function resultadoDePrueba(p: PruebaFuente): ResultadoPrueba {
  if (p.es_feed) return p.items > 0 ? { tipo: "ok", items: p.items } : { tipo: "vacio" };
  return { tipo: "fallo", motivo: motivoCorto(p.motivo) };
}

/** Última parte de la ruta («economia.xml»), para candidatos sin título. */
export function nombreDeRuta(url: string): string {
  try {
    const partes = new URL(url).pathname.split("/").filter(Boolean);
    return partes[partes.length - 1] ?? new URL(url).host;
  } catch {
    return url;
  }
}
