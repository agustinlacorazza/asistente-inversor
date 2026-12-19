/**
 * Espejo exacto de `inversor/dominio/cartera/asignacion.py` (`construir_detallado`).
 */

import { LIQUIDEZ, type FilaAsignacion } from "./compras";

export const CLASES_CARTERA: Record<string, string> = {
  mercado_amplio: "Mercado amplio",
  tecnologia_ia: "Tecnología e IA",
  energia: "Energía",
  refugio: "Refugio",
  bonos_usd: "Bonos en dólares",
  pesos: "Pesos",
};

export const TEMAS = ["tecnologia_ia", "energia"] as const;

export interface ReglasBonos {
  cantidad: number;
  duracion_maxima: number;
  al_menos_uno_ley_ny?: boolean;
}

export interface ReglasPesos {
  dias_minimos: number;
  dias_maximos: number;
  volumen_minimo_ars: number;
}

export interface LimitesAsignacion {
  max_deuda_tesoro_ar: number;
  max_por_instrumento: number;
  max_por_tema: number;
  min_liquidez: number;
  banda_clase_pp: number;
  banda_instrumento_pp: number;
  umbral_rebalanceo_pp?: number;
}

export interface PerfilAsignacion {
  asignacion: Record<string, number>;
  vehiculos: Record<string, Record<string, number>>;
  limites: LimitesAsignacion;
  bonos?: ReglasBonos;
  pesos?: ReglasPesos;
}

export interface BonoEntrada {
  ticker: string;
  tir: number;
  duracion: number;
  ley: string;
  volumen: number;
  spread?: number | null;
}

export interface LetraEntrada {
  ticker: string;
  tem: number;
  equilibrio?: number | null;
  dias: number;
  volumen: number;
  real?: number | null;
  vence: string;
}

export interface AjusteAsignacion {
  objetivo: string;
  delta_pp: number;
  motivo?: string;
  grupo?: string;
}

export type TipoRecorteDetalle =
  | "banda_clase"
  | "banda_instrumento"
  | "fuera_de_cartera"
  | "max_por_instrumento"
  | "max_por_tema"
  | "max_deuda_tesoro"
  | "sin_instrumento"
  | "plan_no_justificado";

export interface RecorteDetalle {
  tipo: TipoRecorteDetalle;
  objetivo: string;
  pedido_pp: number;
  aplicado_pp: number;
  limite: number | null;
  grupo: string;
}

export interface ResultadoConstruirDetallado {
  filas: FilaAsignacion[];
  recortes: string[];
  recortesDetalle: RecorteDetalle[];
}

function fmtNum(x: number, dec = 0): string {
  const signo = x < 0 ? "-" : "";
  const abs = Math.abs(x);
  const full = abs.toFixed(20);
  const dot = full.indexOf(".");
  const ent = full.slice(0, dot);
  const frac = full.slice(dot + 1);
  const digits = (ent + frac).split("").map((c) => c.charCodeAt(0) - 48);
  const cut = ent.length + dec;
  const sig = digits[cut] ?? 0;
  const restoNoCero = digits.slice(cut + 1).some((d) => d > 0);
  const prevImpar = (digits[cut - 1] ?? 0) % 2 === 1;
  let subir = sig > 5 || (sig === 5 && (restoNoCero || prevImpar));
  const res = digits.slice(0, cut);
  for (let i = res.length - 1; i >= 0 && subir; i--) {
    const val = (res[i] ?? 0) + 1;
    if (val === 10) {
      res[i] = 0;
    } else {
      res[i] = val;
      subir = false;
    }
  }
  const str = (subir ? "1" : "") + res.join("");
  const entRes = dec > 0 ? str.slice(0, str.length - dec) : str;
  const fracRes = dec > 0 ? str.slice(str.length - dec) : "";
  const entSep = entRes.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return dec > 0 ? `${signo}${entSep},${fracRes}` : `${signo}${entSep}`;
}

function fmtPct(x: number, dec = 1): string {
  return `${fmtNum(100 * x, dec)}%`;
}

function fmtFechaDdMmYyyy(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split("-");
  return `${d ?? ""}/${m ?? ""}/${y ?? ""}`;
}

function fmtConSigno1(x: number): string {
  const abs = Math.abs(x).toFixed(1);
  return `${x >= 0 ? "+" : "-"}${abs}`;
}

export function elegirBonos(bonos: readonly BonoEntrada[], reglas: ReglasBonos): BonoEntrada[] {
  const aptos = bonos.filter(
    (b) =>
      b.duracion <= reglas.duracion_maxima &&
      b.volumen !== 0 &&
      b.spread !== null &&
      b.spread !== undefined,
  );
  aptos.sort((a, b) => {
    const keyA = -(a.spread as number) / Math.max(a.duracion, 0.5);
    const keyB = -(b.spread as number) / Math.max(b.duracion, 0.5);
    return keyA - keyB;
  });
  const elegidos: BonoEntrada[] = [];
  if (reglas.al_menos_uno_ley_ny) {
    const primeroNy = aptos.find((b) => b.ley === "ny");
    if (primeroNy) elegidos.push(primeroNy);
  }
  for (const b of aptos) {
    if (elegidos.length >= reglas.cantidad) break;
    if (elegidos.every((e) => b.ticker.slice(2) !== e.ticker.slice(2))) {
      elegidos.push(b);
    }
  }
  return elegidos.slice(0, reglas.cantidad);
}

export function elegirLetra(
  letras: readonly LetraEntrada[],
  reglas: ReglasPesos,
): LetraEntrada | null {
  const aptas = letras.filter(
    (l) =>
      l.dias >= reglas.dias_minimos &&
      l.dias <= reglas.dias_maximos &&
      l.volumen >= reglas.volumen_minimo_ars &&
      l.real !== null &&
      l.real !== undefined &&
      l.real > 0,
  );
  let mejor = aptas[0];
  if (!mejor) return null;
  for (let i = 1; i < aptas.length; i++) {
    const cand = aptas[i];
    if (cand && cand.tem > mejor.tem) mejor = cand;
  }
  return mejor;
}

export function construirDetallado(
  perfil: PerfilAsignacion,
  bonos: readonly BonoEntrada[],
  letras: readonly LetraEntrada[],
  opciones: {
    tendencias?: Record<string, boolean> | null;
    ajustes?: readonly AjusteAsignacion[];
  } = {},
): ResultadoConstruirDetallado {
  const limites = perfil.limites;
  const recortes: string[] = [];
  const recortesDetalle: RecorteDetalle[] = [];

  const estrategico: Record<string, number> = {};
  const claseDe: Record<string, string> = {};
  const clasesOrden = ["mercado_amplio", "tecnologia_ia", "energia", "refugio"];
  for (const c of Object.keys(perfil.vehiculos)) {
    if (!clasesOrden.includes(c)) clasesOrden.push(c);
  }
  for (const c of clasesOrden) {
    const v = perfil.vehiculos[c];
    if (!v) continue;
    for (const [t, p] of Object.entries(v)) {
      estrategico[t] = p;
      claseDe[t] = c;
    }
  }

  const pesos: Record<string, number> = { ...estrategico };
  const motivos: Record<string, string> = {};
  for (const t of Object.keys(pesos)) {
    motivos[t] = "Peso del perfil";
  }

  const anotar = (texto: string) => {
    recortes.push(texto);
  };

  for (const t of Object.keys(pesos)) {
    if (opciones.tendencias && opciones.tendencias[t] === false) {
      pesos[t] = (pesos[t] ?? 0) / 2;
      motivos[t] = "Reducido a la mitad: bajo su promedio de 200 días (filtro aprobado)";
    }
  }

  const objBonosIni = perfil.asignacion.bonos_usd ?? 0;
  const objPesosIni = perfil.asignacion.pesos ?? 0;
  const objetivoClase: Record<string, number> = {
    bonos_usd: objBonosIni,
    pesos: objPesosIni,
  };
  const cambiado: Record<string, number> = {};

  for (const a of opciones.ajustes ?? []) {
    const objetivo = a.objetivo;
    const delta = Number(a.delta_pp);
    const grupo = String(a.grupo ?? "");
    let banda: number;
    let tipoBanda: TipoRecorteDetalle;
    if (objetivo in pesos) {
      banda = limites.banda_instrumento_pp;
      tipoBanda = "banda_instrumento";
    } else if (objetivo in objetivoClase || objetivo in perfil.vehiculos) {
      banda = limites.banda_clase_pp;
      tipoBanda = "banda_clase";
    } else {
      anotar(`Se ignoró un ajuste sobre '${objetivo}': no está en la cartera.`);
      recortesDetalle.push({
        tipo: "fuera_de_cartera",
        objetivo,
        pedido_pp: delta,
        aplicado_pp: 0.0,
        limite: null,
        grupo,
      });
      continue;
    }
    const previo = cambiado[objetivo] ?? 0;
    const aplicado = Math.max(-banda, Math.min(banda, previo + delta)) - previo;
    if (Math.abs(aplicado - delta) > 1e-9) {
      anotar(
        `Ajuste de ${objetivo} recortado de ${fmtConSigno1(delta)} a ${fmtConSigno1(aplicado)} puntos (banda ±${banda}).`,
      );
      recortesDetalle.push({
        tipo: tipoBanda,
        objetivo,
        pedido_pp: delta,
        aplicado_pp: aplicado,
        limite: banda,
        grupo,
      });
    }
    cambiado[objetivo] = previo + aplicado;
    if (objetivo in pesos) {
      pesos[objetivo] = Math.max(0, (pesos[objetivo] ?? 0) + aplicado);
      motivos[objetivo] = a.motivo || "Ajuste táctico";
    } else if (objetivo in objetivoClase) {
      objetivoClase[objetivo] = Math.max(0, (objetivoClase[objetivo] ?? 0) + aplicado);
    } else {
      const veh = perfil.vehiculos[objetivo] ?? {};
      const tickers = Object.keys(veh);
      for (const t of tickers) {
        pesos[t] = Math.max(0, (pesos[t] ?? 0) + aplicado / tickers.length);
        motivos[t] = a.motivo || "Ajuste táctico";
      }
    }
  }

  for (const t of Object.keys(pesos)) {
    const pAct = pesos[t] ?? 0;
    if (pAct > limites.max_por_instrumento) {
      const antes = pAct;
      anotar(`${t} limitado al ${limites.max_por_instrumento}% por instrumento.`);
      pesos[t] = limites.max_por_instrumento;
      recortesDetalle.push({
        tipo: "max_por_instrumento",
        objetivo: t,
        pedido_pp: antes,
        aplicado_pp: limites.max_por_instrumento,
        limite: limites.max_por_instrumento,
        grupo: "",
      });
    }
  }

  for (const tema of TEMAS) {
    let total = 0;
    for (const [t, p] of Object.entries(pesos)) {
      if (claseDe[t] === tema) total += p;
    }
    if (total > limites.max_por_tema) {
      anotar(`${CLASES_CARTERA[tema] ?? tema} limitado al ${limites.max_por_tema}% por tema.`);
      recortesDetalle.push({
        tipo: "max_por_tema",
        objetivo: tema,
        pedido_pp: total,
        aplicado_pp: limites.max_por_tema,
        limite: limites.max_por_tema,
        grupo: "",
      });
      for (const t of Object.keys(pesos)) {
        if (claseDe[t] === tema) {
          pesos[t] = (pesos[t] ?? 0) * (limites.max_por_tema / total);
        }
      }
    }
  }

  const filas: FilaAsignacion[] = [];
  for (const [t, p] of Object.entries(pesos)) {
    if (p > 0) {
      filas.push({
        ticker: t,
        clase: claseDe[t] ?? "mercado_amplio",
        peso: p,
        estrategico: estrategico[t] ?? 0,
        motivo: motivos[t] ?? "",
      });
    }
  }

  const objBonos = objetivoClase.bonos_usd ?? 0;
  const reglasBonos = perfil.bonos ?? {
    cantidad: 2,
    duracion_maxima: 6,
    al_menos_uno_ley_ny: true,
  };
  const elegidos = objBonos > 0 ? elegirBonos(bonos, reglasBonos) : [];
  let cupoBonos = elegidos.length > 0 ? objBonos : 0;
  if (objBonos > 0 && elegidos.length === 0) {
    anotar(`Ningún bono cumple las reglas: su ${fmtNum(objBonos)}% quedó en liquidez.`);
  }
  if (elegidos.length > 0) {
    let cadaUno = cupoBonos / elegidos.length;
    const tope = Math.min(
      limites.max_por_instrumento,
      limites.max_deuda_tesoro_ar / elegidos.length,
    );
    if (cadaUno > tope + 1e-9) {
      anotar(`Bonos limitados a ${tope.toFixed(1)}% cada uno.`);
      recortesDetalle.push({
        tipo: "max_por_instrumento",
        objetivo: "bonos_usd",
        pedido_pp: cadaUno,
        aplicado_pp: tope,
        limite: tope,
        grupo: "",
      });
      cadaUno = tope;
    }
    cupoBonos = cadaUno * elegidos.length;
    for (const b of elegidos) {
      filas.push({
        ticker: b.ticker,
        clase: "bonos_usd",
        peso: cadaUno,
        estrategico: objBonosIni / elegidos.length,
        motivo: `TIR ${fmtPct(b.tir)}, duración ${fmtNum(b.duracion, 1)}, ley ${b.ley === "ny" ? "Nueva York" : "argentina"}`,
      });
    }
  }

  const objPesos = objetivoClase.pesos ?? 0;
  const reglasPesos = perfil.pesos ?? {
    dias_minimos: 20,
    dias_maximos: 200,
    volumen_minimo_ars: 1_000_000_000,
  };
  const letra = elegirLetra(letras, reglasPesos);
  if (letra) {
    const deseado = Math.max(0, objPesos - limites.min_liquidez);
    const margen = Math.max(0, limites.max_deuda_tesoro_ar - cupoBonos);
    const enLetra = Math.min(deseado, margen, limites.max_por_instrumento);
    if (enLetra < deseado - 1e-9) {
      anotar(
        `Letra reducida de ${deseado.toFixed(1)}% a ${enLetra.toFixed(1)}%: la deuda del Tesoro argentino no puede superar ${limites.max_deuda_tesoro_ar}%.`,
      );
      recortesDetalle.push({
        tipo: "max_por_instrumento",
        objetivo: letra.ticker,
        pedido_pp: deseado,
        aplicado_pp: enLetra,
        limite: Math.min(margen, limites.max_por_instrumento),
        grupo: "",
      });
    }
    if (enLetra > 0) {
      filas.push({
        ticker: letra.ticker,
        clase: "pesos",
        peso: enLetra,
        estrategico: Math.max(0, objPesosIni - limites.min_liquidez),
        motivo: `TEM ${fmtPct(letra.tem, 2)}, vence ${fmtFechaDdMmYyyy(letra.vence)}`,
      });
    }
  }

  let sumaFilas = 0;
  for (const f of filas) sumaFilas += f.peso;
  let resto = 100 - sumaFilas;
  const minimo = limites.min_liquidez;
  if (resto < minimo - 1e-9) {
    const factor = (100 - minimo) / (100 - resto);
    for (const f of filas) {
      f.peso *= factor;
    }
    anotar(`Se redujo todo proporcionalmente para dejar ${minimo}% líquido.`);
    resto = minimo;
  }
  filas.push({
    ticker: LIQUIDEZ,
    clase: "pesos",
    peso: resto,
    estrategico: limites.min_liquidez,
    motivo: "Caución o fondo money market: reserva y excedente de los límites",
  });

  return { filas, recortes, recortesDetalle };
}
