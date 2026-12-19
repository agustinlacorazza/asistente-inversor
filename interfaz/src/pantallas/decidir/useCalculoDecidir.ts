import { useEffect, useMemo, useState } from "react";
import type { PropuestaTarjeta } from "../../dominio";
import type { InformeApi } from "../../funciones/informe";
import { useBrokersDecidir } from "../../funciones/brokersDecidir";
import {
  type AjusteAsignacion,
  type ContextoDecision,
  type EntradaDecision,
  type HorizontePlan,
  impactoPorPropuesta,
  MESES_POR_CLAVE,
  type ModoRebalanceo,
  recalcular,
} from "../../motor";
import { TEXTOS } from "../../textos";
import {
  ajustesDePropuesta,
  esElegible,
  type ModoVenta,
  type NivelRiesgo,
  type ObjetivoPlazo,
} from "./tipos";

/**
 * Lo que la persona elige en «Decidir hoy» (brokers, aporte, objetivo, propuestas) y lo que el motor calcula con eso.
 * El cálculo corre en el navegador con el contexto que armó el servidor; «Todos» los brokers viaja como lista vacía.
 */
export function useCalculoDecidir({
  inf,
  ctx,
  listaPropuestas,
}: {
  inf: InformeApi | null | undefined;
  ctx: ContextoDecision | null;
  listaPropuestas: PropuestaTarjeta[];
}) {
  const brokersDecidir = useBrokersDecidir();
  const [aporte, setAporte] = useState<number | null>(null);
  const [objetivoPlazo, setObjetivoPlazo] = useState<ObjetivoPlazo>("largo");
  const [nivelRiesgo, setNivelRiesgo] = useState<NivelRiesgo>("prudente");
  const [aporteInteligente, setAporteInteligente] = useState(false);
  const [modoRebalanceo, setModoRebalanceo] = useState<ModoVenta>("solo_comprar");
  const [seleccionPropuestas, setSeleccionPropuestas] = useState<Record<number, boolean>>({});

  const montoDefecto = Number(inf?.recomendacion.aporte ?? 0) || 0;
  const montoEfectivo = aporte ?? montoDefecto;
  const tieneTenencias = (ctx?.tenencias_valuadas?.items?.length ?? 0) > 0;

  useEffect(() => {
    if (listaPropuestas.length === 0) return;
    setSeleccionPropuestas((prev) => {
      const siguiente = { ...prev };
      let cambio = false;
      for (const p of listaPropuestas) {
        if (!(p.id in siguiente)) {
          siguiente[p.id] = p.aplicar_por_defecto;
          cambio = true;
        }
      }
      return cambio ? siguiente : prev;
    });
  }, [listaPropuestas]);

  // Cinco claves reales (G23): `largo` y los cuatro planes por plazo. «3 meses» y «6 meses» son planes distintos.
  const horizonteMotor: HorizontePlan =
    objetivoPlazo === "largo"
      ? "largo"
      : `${nivelRiesgo === "alto" ? "alto" : "moderado"}_${objetivoPlazo === "3m" ? 3 : 6}`;

  const planDeLaClave = ctx?.planes[horizonteMotor];
  // El plazo sale del plan (3, 6 o 12); sin plan generado vale el de la clave.
  const plazoMeses = planDeLaClave?.meses ?? MESES_POR_CLAVE[horizonteMotor];
  const etiquetaObjetivo =
    objetivoPlazo === "largo"
      ? TEXTOS.decidir.objetivoLargo
      : objetivoPlazo === "6m"
        ? TEXTOS.decidir.objetivo6m
        : TEXTOS.decidir.objetivo3m;

  const modoMotor: ModoRebalanceo = !aporteInteligente
    ? "aislado"
    : modoRebalanceo === "comprar_vender"
      ? "rebalanceo_compra_venta"
      : "rebalanceo_compra";

  const ajustesAplicados = useMemo<AjusteAsignacion[]>(() => {
    const out: AjusteAsignacion[] = [];
    for (const p of listaPropuestas) {
      if (!esElegible(p) || !seleccionPropuestas[p.id]) continue;
      out.push(...ajustesDePropuesta(p));
    }
    return out;
  }, [listaPropuestas, seleccionPropuestas]);

  // «Todos» viaja como lista vacía: el motor la entiende como el catálogo completo.
  const brokersElegidos = brokersDecidir.valor;
  const brokersMotor = useMemo(
    () => (brokersElegidos === "todos" ? [] : [...brokersElegidos]),
    [brokersElegidos],
  );

  const entradaMotor = useMemo<EntradaDecision>(
    () => ({
      aporteArs: montoEfectivo.toFixed(2),
      horizonte: horizonteMotor,
      modo: modoMotor,
      ajustes: ajustesAplicados,
      brokers: brokersMotor,
      planBroker: "estandar",
      tenencias: ctx?.tenencias_valuadas?.items ?? [],
    }),
    [montoEfectivo, horizonteMotor, modoMotor, ajustesAplicados, brokersMotor, ctx],
  );

  const resultado = useMemo(
    () => (ctx ? recalcular(ctx, entradaMotor) : null),
    [ctx, entradaMotor],
  );

  const impactosPorId = useMemo(() => {
    const mapa = new Map<number, ReturnType<typeof impactoPorPropuesta>>();
    if (!ctx) return mapa;
    for (const p of listaPropuestas) {
      if (!esElegible(p)) continue;
      const primera = p.patas[0];
      if (!primera) continue;
      mapa.set(
        p.id,
        impactoPorPropuesta(ctx, entradaMotor, {
          objetivo: primera.objetivo,
          delta_pp: primera.aplicable_pp,
          motivo: p.motivo,
          grupo: p.grupo,
        }),
      );
    }
    return mapa;
  }, [ctx, entradaMotor, listaPropuestas]);
  return {
    brokersDecidir,
    brokersElegidos,
    aporte,
    setAporte,
    objetivoPlazo,
    setObjetivoPlazo,
    nivelRiesgo,
    setNivelRiesgo,
    aporteInteligente,
    setAporteInteligente,
    modoRebalanceo,
    setModoRebalanceo,
    seleccionPropuestas,
    setSeleccionPropuestas,
    montoEfectivo,
    tieneTenencias,
    horizonteMotor,
    planDeLaClave,
    plazoMeses,
    etiquetaObjetivo,
    entradaMotor,
    resultado,
    impactosPorId,
  };
}
