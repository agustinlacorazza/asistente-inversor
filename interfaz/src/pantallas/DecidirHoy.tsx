import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { ErrorApi } from "../api/errores";
import {
  AvisoPlanDecision,
  BarraLimites,
  BloqueIA,
  FilaKpiDecision,
  LineaTiempoIA,
  Mosaico,
  PanelEvidencia,
  PreguntaleIA,
  TarjetaPropuesta,
  type EvidenciaItem,
  type LimiteClaseBarra,
  type Procedencia,
  type PropuestaTarjeta,
  type SeccionApi,
} from "../dominio";
import { fechaCorta, numero, pesos, porcentaje } from "../formato";
import { useAnalisisInforme, useUltimoInforme } from "../funciones/informe";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import {
  CLASES_RIESGO,
  impactoPorPropuesta,
  MESES_POR_CLAVE,
  recalcular,
  type AjusteAsignacion,
  type ContextoDecision,
  type EntradaDecision,
  type HorizontePlan,
  type ItemOrdenTS,
  type ModoRebalanceo,
} from "../motor";
import { TEXTOS } from "../textos";
import { etiquetaClase } from "../textos/etiquetas";
import {
  Alerta,
  avisar,
  Boton,
  CampoMonto,
  Chip,
  DialogoConfirmacion,
  Esqueleto,
  EsqueletoKpi,
  EsqueletoTabla,
  EstadoError,
  EstadoVacio,
  Globo,
  Interruptor,
  Segmentado,
  Selector,
  TablaFinanciera,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";
import { PanelGenerarInforme } from "./PanelGenerarInforme";

type ObjetivoPlazo = "largo" | "6m" | "3m";
type NivelRiesgo = "prudente" | "alto";

interface FilaCompraTabla {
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

function procPorDefecto(ref: string, fecha: string): Procedencia {
  return {
    fuente: "base_local",
    referencia: ref,
    fecha_dato: fecha,
    obtenido: null,
    metodo: "directo",
  };
}

function ajustesDePropuesta(p: PropuestaTarjeta): AjusteAsignacion[] {
  return p.patas.map((pata) => ({
    objetivo: pata.objetivo,
    delta_pp: pata.aplicable_pp,
    motivo: p.motivo,
    grupo: p.grupo,
  }));
}

export default function DecidirHoy({ alAbrirInforme }: { alAbrirInforme?: () => void } = {}) {
  const qc = useQueryClient();
  const navegar = useNavigate();
  const infQuery = useUltimoInforme();
  const inf = infQuery.data;
  const { estado: estadoTrabajo } = useTrabajoEnCurso();

  const ctxQuery = useQuery({
    queryKey: ["decidir", "contexto", inf?.corrida ?? null],
    enabled: Boolean(inf),
    queryFn: async () => {
      try {
        return extraerDatos(
          await api.GET("/api/v1/decidir/contexto", {
            params: { query: inf?.corrida ? { corrida_id: inf.corrida } : undefined },
          }),
        ) as unknown as ContextoDecision;
      } catch (err) {
        if (err instanceof ErrorApi && err.status === 404) return null;
        throw err;
      }
    },
  });

  const propuestasQuery = useQuery({
    queryKey: ["decidir", "propuestas", inf?.corrida ?? null, inf?.analisis?.version ?? null],
    enabled: Boolean(inf),
    queryFn: async () => {
      try {
        return extraerDatos(
          await api.GET("/api/v1/decidir/propuestas", {
            params: {
              query: {
                corrida_id: inf?.corrida ?? undefined,
                analisis_version: inf?.analisis?.version ?? undefined,
              },
            },
          }),
        );
      } catch (err) {
        if (err instanceof ErrorApi && err.status === 404) return null;
        throw err;
      }
    },
  });

  const brokersQuery = useQuery({
    queryKey: ["brokers"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/brokers")),
  });

  const analisisQuery = useAnalisisInforme(inf?.corrida ?? null, inf?.analisis?.version ?? null);
  const tesisObsQuery = useQuery({
    queryKey: ["observatorio", "tesis"],
    queryFn: async () => {
      try {
        return extraerDatos(await api.GET("/api/v1/observatorio/tesis"));
      } catch {
        return null;
      }
    },
  });

  const [panelAbierto, setPanelAbierto] = useState(false);
  const [panelModoIA, setPanelModoIA] = useState(false);
  const [evidenciaSel, setEvidenciaSel] = useState<EvidenciaItem | null>(null);
  const [confirmarAprobar, setConfirmarAprobar] = useState(false);
  const [mostrarNoAplicables, setMostrarNoAplicables] = useState(false);

  const [aporte, setAporte] = useState<number | null>(null);
  const [objetivoPlazo, setObjetivoPlazo] = useState<ObjetivoPlazo>("largo");
  const [nivelRiesgo, setNivelRiesgo] = useState<NivelRiesgo>("prudente");
  const [aporteInteligente, setAporteInteligente] = useState(false);
  const [modoRebalanceo, setModoRebalanceo] = useState<"solo_comprar" | "comprar_vender">(
    "solo_comprar",
  );
  const [brokerSel, setBrokerSel] = useState<string>("");
  const [seleccionPropuestas, setSeleccionPropuestas] = useState<Record<number, boolean>>({});
  const [recalculadoSeq, setRecalculadoSeq] = useState(0);
  const [aprobacionExito, setAprobacionExito] = useState(false);
  const [ultimaAprobacionId, setUltimaAprobacionId] = useState<number | null>(null);
  const [planSeguido, setPlanSeguido] = useState<{ id: number | null; motivo: string } | null>(
    null,
  );

  const ctx = ctxQuery.data ?? null;
  const montoDefecto = Number(inf?.recomendacion.aporte ?? 0) || 0;
  const montoEfectivo = aporte ?? montoDefecto;
  const tieneTenencias = (ctx?.tenencias_valuadas?.items?.length ?? 0) > 0;

  useEffect(() => {
    const props = propuestasQuery.data?.propuestas ?? [];
    if (props.length === 0) return;
    setSeleccionPropuestas((prev) => {
      const siguiente = { ...prev };
      let cambio = false;
      for (const p of props) {
        if (!(p.id in siguiente)) {
          siguiente[p.id] = p.aplicar_por_defecto;
          cambio = true;
        }
      }
      return cambio ? siguiente : prev;
    });
  }, [propuestasQuery.data]);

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

  const listaPropuestas = useMemo(
    () => propuestasQuery.data?.propuestas ?? [],
    [propuestasQuery.data],
  );

  const ajustesAplicados = useMemo<AjusteAsignacion[]>(() => {
    const out: AjusteAsignacion[] = [];
    for (const p of listaPropuestas) {
      const elegible =
        p.estado === "aplicable" || p.estado === "acotada" || p.estado === "contradice_tesis";
      if (!elegible) continue;
      if (!seleccionPropuestas[p.id]) continue;
      out.push(...ajustesDePropuesta(p));
    }
    return out;
  }, [listaPropuestas, seleccionPropuestas]);

  const entradaMotor = useMemo<EntradaDecision>(
    () => ({
      aporteArs: montoEfectivo.toFixed(2),
      horizonte: horizonteMotor,
      modo: modoMotor,
      ajustes: ajustesAplicados,
      brokers: brokerSel ? [brokerSel] : [],
      planBroker: "estandar",
      tenencias: ctx?.tenencias_valuadas?.items ?? [],
    }),
    [montoEfectivo, horizonteMotor, modoMotor, ajustesAplicados, brokerSel, ctx],
  );

  const resultado = useMemo(() => {
    if (!ctx) return null;
    return recalcular(ctx, entradaMotor);
  }, [ctx, entradaMotor]);

  const impactosPorId = useMemo(() => {
    const mapa = new Map<number, ReturnType<typeof impactoPorPropuesta>>();
    if (!ctx) return mapa;
    for (const p of listaPropuestas) {
      const elegible =
        p.estado === "aplicable" || p.estado === "acotada" || p.estado === "contradice_tesis";
      if (!elegible) continue;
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

  const marcarRecalculo = () => {
    setAprobacionExito(false);
    setUltimaAprobacionId(null);
    setPlanSeguido(null);
    setRecalculadoSeq((n) => n + 1);
  };

  const reintentarSeccion = useMutation({
    mutationFn: async (seccion: SeccionApi["seccion"]) => {
      if (!inf || !analisisQuery.data) return;
      return extraerDatos(
        await api.POST(
          "/api/v1/informes/{corrida_id}/analisis/{version}/secciones/{seccion}/reintento",
          {
            params: {
              path: {
                corrida_id: inf.corrida,
                version: analisisQuery.data.version,
                seccion,
              },
            },
          },
        ),
      );
    },
    onSuccess: () => {
      avisar.exito("Sección reintentada.");
      void qc.invalidateQueries({ queryKey: ["analisis"] });
    },
  });

  const aprobarMut = useMutation({
    mutationFn: async () => {
      if (!inf || !ctx || !resultado) return null;
      const aplicadasIds = listaPropuestas
        .filter((p) => seleccionPropuestas[p.id])
        .map((p) => p.id);
      return extraerDatos(
        await api.POST("/api/v1/decidir/aprobaciones", {
          body: {
            corrida_id: inf.corrida,
            huella_contexto: ctx.huella,
            entrada: {
              aporte_ars: entradaMotor.aporteArs,
              horizonte: entradaMotor.horizonte,
              modo: entradaMotor.modo,
              ajustes: entradaMotor.ajustes,
              propuestas_aplicadas: aplicadasIds,
              brokers: entradaMotor.brokers,
              plan_broker: entradaMotor.planBroker,
            },
            resultado_cliente: {
              compras: resultado.compras.compras,
              liquidez: resultado.compras.liquidez,
              pesos_por_clase: resultado.pesosPorClase,
              filas: resultado.filas,
            },
          },
        }),
      );
    },
    onSuccess: (resp) => {
      if (!resp) return;
      setConfirmarAprobar(false);
      setAprobacionExito(true);
      setUltimaAprobacionId(resp.aprobacion_id);
      setPlanSeguido({ id: resp.plan_seguido_id ?? null, motivo: resp.plan_seguido_motivo ?? "" });
      avisar.exito(TEXTOS.decidir.aprobadaExito);
      void qc.invalidateQueries({ queryKey: ["informe"] });
      void qc.invalidateQueries({ queryKey: ["mi-plan"] });
      void qc.invalidateQueries({ queryKey: ["planes"] });
    },
    onError: (err) => {
      setConfirmarAprobar(false);
      if (err instanceof ErrorApi && err.status === 409) {
        avisar.info(
          err.codigo === "contexto_viejo"
            ? TEXTOS.decidir.contextoViejo
            : TEXTOS.decidir.calculoDistinto,
        );
        void qc.invalidateQueries({ queryKey: ["decidir"] });
        return;
      }
      avisar.error(err instanceof Error ? err.message : "No pudimos guardar la aprobación.");
    },
  });

  const crearLoteMut = useMutation({
    mutationFn: async () => {
      if (ultimaAprobacionId == null) {
        throw new Error("Aprobá esta compra primero para armar el lote manual.");
      }
      return extraerDatos(
        await api.POST("/api/v1/ordenes/lotes", {
          body: {
            aprobacion_id: ultimaAprobacionId,
            broker: brokerSel || undefined,
            entorno: "manual",
          },
        }),
      );
    },
    onSuccess: (lote) => {
      void qc.invalidateQueries({ queryKey: ["ordenes"] });
      avisar.exito(`Lote #${lote.id} creado para carga manual.`);
      void navegar({ to: "/cartera", search: { pestana: "ordenes" } });
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos armar el lote de órdenes.");
    },
  });

  if (infQuery.isLoading) {
    return (
      <div className="flex flex-col gap-5">
        <Esqueleto className="h-14 w-full" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <EsqueletoKpi />
          <EsqueletoKpi />
          <EsqueletoKpi />
          <EsqueletoKpi />
        </div>
        <EsqueletoTabla filas={6} />
      </div>
    );
  }

  if (infQuery.isError) {
    return (
      <EstadoError
        error={infQuery.error}
        alReintentar={() => {
          void infQuery.refetch();
        }}
      />
    );
  }

  if (!inf) {
    return (
      <>
        <EstadoVacio
          icono="Sparkles"
          titulo={TEXTOS.vacios.resumenTitulo}
          descripcion={TEXTOS.vacios.resumenDesc}
          accion={
            <Boton
              variante="primario"
              onClick={() => {
                setPanelModoIA(false);
                setPanelAbierto(true);
              }}
            >
              {TEXTOS.vacios.resumenAccion}
            </Boton>
          }
        />
        <PanelGenerarInforme
          abierto={panelAbierto}
          alCerrar={() => setPanelAbierto(false)}
          corridaActualId={null}
        />
      </>
    );
  }

  const propuestasAplicables = listaPropuestas
    .filter((p) => p.estado === "aplicable" || p.estado === "acotada")
    .sort((a, b) => {
      const ia = Math.abs(impactosPorId.get(a.id)?.esperadoPp ?? 0);
      const ib = Math.abs(impactosPorId.get(b.id)?.esperadoPp ?? 0);
      return ib - ia;
    });
  const propuestasContradicen = listaPropuestas.filter((p) => p.estado === "contradice_tesis");
  const propuestasNoAplicables = listaPropuestas.filter(
    (p) => p.estado === "sin_respaldo" || p.estado === "fuera_de_cartera",
  );

  const filasPorTk = new Map((resultado?.filas ?? []).map((f) => [f.ticker, f]));
  const itemsCompras: ItemOrdenTS[] = resultado?.compras.compras ?? [];
  const filasTabla: FilaCompraTabla[] =
    itemsCompras.length > 0
      ? itemsCompras.map((c, idx) => {
          const fila = filasPorTk.get(c.ticker);
          const claseRaw = c.ticker === "LIQUIDEZ" ? "liquidez" : (fila?.clase ?? "mercado_amplio");
          const montoNum = Number(c.monto || 0);
          return {
            clave: `${c.lado}-${c.ticker}-${idx}`,
            ticker: c.ticker,
            lado: c.lado,
            clase: claseRaw,
            cantidad: c.cantidad,
            precio: c.precio,
            monto: montoNum,
            pesoPct: montoEfectivo > 0 ? (montoNum / montoEfectivo) * 100 : 0,
            nota: c.nota,
          };
        })
      : inf.recomendacion.compras.map((c, idx) => ({
          clave: `api-${c.ticker}-${idx}`,
          ticker: c.ticker,
          lado: "compra",
          clase: c.ticker === "LIQUIDEZ" ? "liquidez" : "mercado_amplio",
          cantidad: c.cantidad ?? null,
          precio: c.precio ?? null,
          monto: Number(c.monto || 0),
          pesoPct: montoEfectivo > 0 ? (Number(c.monto || 0) / montoEfectivo) * 100 : 0,
          nota: c.nota ?? "",
        }));

  const barrasClases: LimiteClaseBarra[] = CLASES_RIESGO.map((clase, idx) => ({
    clase,
    idx,
  }))
    .filter(({ clase }) => clase !== "cripto" && clase !== "acciones_ar" && clase !== "dolares")
    .map(({ clase, idx }) => {
      const pesoActual = resultado ? (resultado.pesosPorClase[idx] ?? 0) : 0;
      const estSum = (resultado?.filas ?? [])
        .filter((f) => (f.ticker === "LIQUIDEZ" ? "liquidez" : f.clase) === clase)
        .reduce((acc, f) => acc + (f.estrategico ?? 0), 0);
      const limPlan = planDeLaClave?.limites;
      return {
        clase,
        actualPct: pesoActual,
        estrategicoPct: estSum,
        maxPct: limPlan?.max_clase[clase] ?? (clase === "liquidez" ? 100 : 40),
        minPct: clase === "liquidez" ? (limPlan?.liquidez_minima ?? 5) : 0,
      };
    });

  const columnasTabla: ColumnaTabla<FilaCompraTabla>[] = [
    {
      clave: "ticker",
      titulo: "Instrumento",
      ordenarPor: (f) => f.ticker,
      renderizar: (f) => (
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-[13px] font-semibold text-texto">
            {f.ticker === "LIQUIDEZ" ? "Liquidez" : f.ticker}
          </span>
          {f.lado === "venta" ? <Chip tono="cautela">Vender</Chip> : null}
          {f.nota ? <span className="text-[12px] text-texto-3">{f.nota}</span> : null}
        </div>
      ),
      textoCsv: (f) => f.ticker,
    },
    {
      clave: "clase",
      titulo: "Clase",
      ordenarPor: (f) => etiquetaClase(f.clase),
      renderizar: (f) => <span className="text-texto-2">{etiquetaClase(f.clase)}</span>,
      textoCsv: (f) => etiquetaClase(f.clase),
    },
    {
      clave: "cantidad",
      titulo: "Cantidad",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (f) => f.cantidad ?? -1,
      renderizar: (f) =>
        f.cantidad !== null ? (
          <span>
            {f.lado === "venta" ? `−${numero(Math.abs(f.cantidad), 0)}` : numero(f.cantidad, 0)}
          </span>
        ) : (
          <Chip tono="neutral">Sin dato</Chip>
        ),
      textoCsv: (f) => (f.cantidad !== null ? String(f.cantidad) : ""),
    },
    {
      clave: "precio",
      titulo: "Precio límite sugerido",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (f) => (f.precio ? Number(f.precio) : -1),
      renderizar: (f) =>
        f.precio ? pesos(Number(f.precio)) : <Chip tono="neutral">Sin dato</Chip>,
      textoCsv: (f) => f.precio ?? "",
    },
    {
      clave: "monto",
      titulo: "Monto",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (f) => f.monto,
      renderizar: (f) => (
        <span className="font-semibold text-texto">
          {f.lado === "venta" ? `−${pesos(f.monto)}` : pesos(f.monto)}
        </span>
      ),
      textoCsv: (f) => f.monto.toFixed(2).replace(".", ","),
    },
    {
      clave: "peso",
      titulo: "Peso",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (f) => f.pesoPct,
      renderizar: (f) => porcentaje(f.pesoPct / 100, 1),
      textoCsv: (f) => f.pesoPct.toFixed(1).replace(".", ","),
    },
  ];

  const copiarLista = async () => {
    const lineas = filasTabla.map((f) => {
      const cant = f.cantidad !== null ? String(f.cantidad) : "Sin dato";
      const px = f.precio ? pesos(Number(f.precio)) : "Sin dato";
      return `${f.ticker} (${f.lado}): ${cant} u · ${px} · ${pesos(f.monto)}`;
    });
    try {
      await navigator.clipboard.writeText(lineas.join("\n"));
      avisar.exito(TEXTOS.decidir.listaCopiada);
    } catch {
      avisar.info("No pudimos copiar al portapapeles en esta ventana.");
    }
  };

  const brokersLista = brokersQuery.data?.brokers ?? [];
  const opcionesBroker = [
    { valor: "", etiqueta: TEXTOS.decidir.sinBroker },
    ...brokersLista.map((b) => ({ valor: b.id, etiqueta: b.nombre })),
  ];

  const indicadores = [...(inf.tablero.argentina ?? []), ...(inf.tablero.mundo ?? [])];
  const buscarIndicador = (clave: string) =>
    indicadores.find((it) =>
      String(it.nombre ?? it.clave ?? "")
        .toLowerCase()
        .includes(clave),
    );
  const indRiesgo = buscarIndicador("riesgo");
  const indInf = buscarIndicador("infla");
  const indSp = buscarIndicador("s&p") ?? buscarIndicador("sp500");

  const liquidezArs = resultado ? Number(resultado.compras.liquidez || 0) : 0;
  const liquidezIdx = CLASES_RIESGO.indexOf("liquidez");
  const liquidezPct = resultado ? (resultado.pesosPorClase[liquidezIdx] ?? 0) : 0;
  const costoTotalArs =
    resultado?.compras.costoTotal != null ? Number(resultado.compras.costoTotal) : null;

  const aplicadasCount = Object.values(seleccionPropuestas).filter(Boolean).length;
  const elegiblesCount = propuestasAplicables.length + propuestasContradicen.length;
  const mostrarTimelineIA =
    Boolean(estadoTrabajo) &&
    (estadoTrabajo?.enCurso ||
      estadoTrabajo?.pasoActual === "ia" ||
      (estadoTrabajo?.etapas?.length ?? 0) > 0);

  return (
    <div className="flex flex-col gap-5 pb-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2 text-[length:var(--texto-cuerpo-sm)] text-texto-2">
          <Chip tono={inf.aprobada ? "positivo" : "info"}>
            {inf.aprobada ? `Aprobada el ${fechaCorta(inf.aprobada)}` : `Corrida #${inf.corrida}`}
          </Chip>
          <span>{fechaCorta(inf.fecha)}</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {alAbrirInforme ? (
            <Boton variante="secundario" tamano="sm" onClick={alAbrirInforme}>
              {TEXTOS.decidir.verInforme}
            </Boton>
          ) : null}
          <Boton
            variante="fantasma"
            tamano="sm"
            onClick={() => {
              setPanelModoIA(false);
              setPanelAbierto(true);
            }}
          >
            {TEXTOS.decidir.generarInforme}
          </Boton>
        </div>
      </div>

      {aprobacionExito ? (
        <Alerta variante="exito" titulo="Decisión aprobada">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span>
              Registramos tu compra aprobada en el historial y la dejamos lista para cargar órdenes.
              {planSeguido?.id != null ? ` ${TEXTOS.decidir.planSeguido}` : null}
              {planSeguido && planSeguido.id == null && planSeguido.motivo
                ? ` ${TEXTOS.decidir.planNoSeguido} ${planSeguido.motivo}`
                : null}
            </span>
            {ultimaAprobacionId != null ? (
              <Boton
                variante="secundario"
                tamano="sm"
                cargando={crearLoteMut.isPending}
                onClick={() => crearLoteMut.mutate()}
              >
                {TEXTOS.decidir.pasarAOrdenes}
              </Boton>
            ) : null}
          </div>
        </Alerta>
      ) : null}

      {/* Paso 1 · Tu aporte y objetivo */}
      <Tarjeta titulo={TEXTOS.decidir.paso1Titulo}>
        <div className="flex flex-wrap items-end gap-4">
          <div className="w-full sm:w-[200px]">
            <CampoMonto
              etiqueta={TEXTOS.decidir.montoLabel}
              valor={montoEfectivo}
              minimo={1}
              alCambiar={(v) => {
                setAporte(v);
                marcarRecalculo();
              }}
            />
          </div>

          <div className="flex flex-col gap-2">
            <Globo
              contenido={
                tieneTenencias
                  ? TEXTOS.decidir.aporteInteligenteGlobo
                  : TEXTOS.decidir.cargarTenenciasGlobo
              }
            >
              <div>
                <Interruptor
                  etiqueta={TEXTOS.decidir.aporteInteligente}
                  activo={aporteInteligente}
                  disabled={!tieneTenencias}
                  alCambiar={(checked) => {
                    setAporteInteligente(checked);
                    marcarRecalculo();
                  }}
                />
              </div>
            </Globo>
            {aporteInteligente && tieneTenencias ? (
              <Segmentado
                tamano="sm"
                etiqueta="Modo de rebalanceo"
                valor={modoRebalanceo}
                alCambiar={(v) => {
                  setModoRebalanceo(v as "solo_comprar" | "comprar_vender");
                  marcarRecalculo();
                }}
                opciones={[
                  { valor: "solo_comprar", etiqueta: TEXTOS.decidir.soloComprar },
                  { valor: "comprar_vender", etiqueta: TEXTOS.decidir.comprarYVender },
                ]}
              />
            ) : null}
          </div>

          <div className="flex flex-wrap items-end gap-3">
            <Segmentado
              tamano="md"
              etiqueta="Objetivo de plazo"
              valor={objetivoPlazo}
              alCambiar={(v) => {
                setObjetivoPlazo(v as ObjetivoPlazo);
                marcarRecalculo();
              }}
              opciones={[
                { valor: "largo", etiqueta: TEXTOS.decidir.objetivoLargo },
                { valor: "6m", etiqueta: TEXTOS.decidir.objetivo6m },
                { valor: "3m", etiqueta: TEXTOS.decidir.objetivo3m },
              ]}
            />

            {objetivoPlazo !== "largo" ? (
              <Segmentado
                tamano="md"
                etiqueta="Nivel de riesgo"
                valor={nivelRiesgo}
                alCambiar={(v) => {
                  setNivelRiesgo(v as NivelRiesgo);
                  marcarRecalculo();
                }}
                opciones={[
                  { valor: "prudente", etiqueta: TEXTOS.decidir.riesgoPrudente },
                  { valor: "alto", etiqueta: TEXTOS.decidir.riesgoAlto },
                ]}
              />
            ) : null}
          </div>

          <div className="min-w-[160px]">
            <Selector
              etiqueta={TEXTOS.decidir.brokerLabel}
              tamano="sm"
              valor={brokerSel}
              opciones={opcionesBroker}
              alCambiar={(v) => {
                setBrokerSel(v);
                marcarRecalculo();
              }}
            />
          </div>
        </div>
        <AvisoPlanDecision clave={horizonteMotor} plan={planDeLaClave} hayContexto={Boolean(ctx)} />
      </Tarjeta>

      {/* Grilla principal: Paso 2 (4 col) + Paso 3 (8 col) */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Paso 2 · Propuestas de la IA */}
        <section
          className="flex flex-col gap-3 xl:col-span-4"
          aria-label={TEXTOS.decidir.paso2Titulo}
        >
          <div className="flex items-center justify-between">
            <h2 className="m-0 text-[length:var(--texto-h2)] leading-[22px] font-semibold text-texto">
              {TEXTOS.decidir.paso2Titulo}
            </h2>
            {propuestasQuery.data?.veredicto_revisor === "observar" ? (
              <Chip tono="neutral">{TEXTOS.propuestas.revisorObservar}</Chip>
            ) : null}
          </div>

          {mostrarTimelineIA && estadoTrabajo?.etapas ? (
            <LineaTiempoIA
              etapas={estadoTrabajo.etapas}
              progresoPonderado={estadoTrabajo.progresoPonderado}
              etiquetaEta={estadoTrabajo.etiquetaEta}
              enCurso={estadoTrabajo.enCurso}
              compacto
            />
          ) : null}

          {propuestasQuery.isLoading ? (
            <div className="flex flex-col gap-3">
              <Esqueleto className="h-28 w-full" />
              <Esqueleto className="h-28 w-full" />
            </div>
          ) : listaPropuestas.length === 0 ? (
            <Tarjeta>
              <EstadoVacio
                icono="Sparkles"
                titulo={TEXTOS.propuestas.soloReglasTitulo}
                descripcion={TEXTOS.propuestas.soloReglasDesc}
                accion={
                  <Boton
                    variante="secundario"
                    tamano="sm"
                    onClick={() => {
                      setPanelModoIA(true);
                      setPanelAbierto(true);
                    }}
                  >
                    {TEXTOS.propuestas.pedirAnalisis}
                  </Boton>
                }
              />
            </Tarjeta>
          ) : (
            <div className="flex flex-col gap-3">
              {propuestasAplicables.map((p) => (
                <TarjetaPropuesta
                  key={p.id}
                  propuesta={p}
                  aplicada={Boolean(seleccionPropuestas[p.id])}
                  impacto={impactosPorId.get(p.id) ?? null}
                  alCambiar={(id, ap) => {
                    setSeleccionPropuestas((prev) => ({ ...prev, [id]: ap }));
                    marcarRecalculo();
                  }}
                  alAbrirEvidencia={(ev) => setEvidenciaSel(ev)}
                />
              ))}
              {propuestasContradicen.map((p) => (
                <TarjetaPropuesta
                  key={p.id}
                  propuesta={p}
                  aplicada={Boolean(seleccionPropuestas[p.id])}
                  impacto={impactosPorId.get(p.id) ?? null}
                  alCambiar={(id, ap) => {
                    setSeleccionPropuestas((prev) => ({ ...prev, [id]: ap }));
                    marcarRecalculo();
                  }}
                  alAbrirEvidencia={(ev) => setEvidenciaSel(ev)}
                />
              ))}
              {propuestasNoAplicables.length > 0 ? (
                <div className="rounded-[var(--radio-lg)] border border-borde bg-superficie p-3">
                  <button
                    type="button"
                    onClick={() => setMostrarNoAplicables((v) => !v)}
                    className="flex w-full cursor-pointer items-center justify-between border-0 bg-transparent p-0 text-[length:var(--texto-cuerpo-sm)] font-medium text-texto-2 hover:text-texto"
                  >
                    <span>
                      {TEXTOS.propuestas.grupoNoAplicables(propuestasNoAplicables.length)}
                    </span>
                    <span>{mostrarNoAplicables ? "Ocultar" : "Ver"}</span>
                  </button>
                  {mostrarNoAplicables ? (
                    <div className="mt-3 flex flex-col gap-2">
                      {propuestasNoAplicables.map((p) => (
                        <TarjetaPropuesta
                          key={p.id}
                          propuesta={p}
                          aplicada={false}
                          impacto={null}
                          alCambiar={() => undefined}
                          alAbrirEvidencia={(ev) => setEvidenciaSel(ev)}
                        />
                      ))}
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>
          )}
          <PreguntaleIA corridaId={inf.corrida} analisisVersion={inf.analisis?.version ?? null} />
        </section>

        {/* Paso 3 · Resultado en vivo */}
        <section
          className="flex flex-col gap-4 xl:col-span-8"
          aria-label={TEXTOS.decidir.paso3Titulo}
        >
          <FilaKpiDecision
            riesgo={resultado?.riesgo ?? null}
            contraInflacion={resultado?.contraInflacion ?? null}
            plazoMeses={plazoMeses}
            aporteArs={montoEfectivo}
            liquidezArs={liquidezArs}
            liquidezPct={liquidezPct}
            costoTotalArs={costoTotalArs}
            broker={brokerSel || null}
            fechaDato={inf.fecha}
            recalculadoSeq={recalculadoSeq}
          />

          <BarraLimites clases={barrasClases} />

          <TablaFinanciera
            titulo={TEXTOS.decidir.queComprarAhora}
            filas={filasTabla}
            claveFila={(f) => f.clave}
            columnas={columnasTabla}
            nombreArchivoCsv="compras_decidir.csv"
            etiquetaTabla={TEXTOS.decidir.queComprarAhora}
            accionesCabecera={
              <div className="flex flex-wrap items-center gap-2">
                <Boton variante="fantasma" tamano="sm" onClick={() => void copiarLista()}>
                  {TEXTOS.resumen.copiarLista}
                </Boton>
                <Boton
                  variante="secundario"
                  tamano="sm"
                  disabled={ultimaAprobacionId === null || crearLoteMut.isPending}
                  cargando={crearLoteMut.isPending}
                  title={
                    ultimaAprobacionId === null
                      ? "Aprobá esta compra primero para armar el lote manual"
                      : undefined
                  }
                  onClick={() => crearLoteMut.mutate()}
                >
                  {TEXTOS.decidir.pasarAOrdenes}
                </Boton>
              </div>
            }
          />

          {/* Pie del Paso 3 */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radio-lg)] border border-borde bg-superficie px-4 py-3">
            <span className="text-[length:var(--texto-cuerpo-sm)] text-texto-2">
              {aplicadasCount} de {elegiblesCount} propuestas aplicadas ·{" "}
              {objetivoPlazo === "largo"
                ? etiquetaObjetivo
                : `${etiquetaObjetivo} · ${
                    nivelRiesgo === "prudente"
                      ? TEXTOS.decidir.riesgoPrudente
                      : TEXTOS.decidir.riesgoAlto
                  }`}
            </span>
            <Boton
              variante="primario"
              disabled={!ctx || !resultado || montoEfectivo <= 0}
              onClick={() => setConfirmarAprobar(true)}
            >
              {TEXTOS.decidir.aprobarCompra}
            </Boton>
          </div>
        </section>
      </div>

      {/* Fundamentos e indicadores con procedencia */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Mosaico
          etiqueta="Dólar CCL"
          valor={inf.ccl.valor}
          formato="pesos"
          procedencia={inf.ccl.procedencia}
        />
        <Mosaico
          etiqueta="Riesgo país"
          valor={indRiesgo?.valor != null ? Number(indRiesgo.valor) : null}
          decimales={0}
          unidad="pts"
          procedencia={procPorDefecto("ArgentinaDatos · riesgo país", inf.fecha)}
        />
        <Mosaico
          etiqueta="Inflación mensual"
          valor={indInf?.valor != null ? Number(indInf.valor) / 100 : null}
          formato="porcentaje"
          procedencia={procPorDefecto("BCRA / ArgentinaDatos · IPC", inf.fecha)}
        />
        <Mosaico
          etiqueta="S&P 500"
          valor={indSp?.valor != null ? Number(indSp.valor) : null}
          decimales={0}
          procedencia={procPorDefecto("Yahoo Finance · ^GSPC", inf.fecha)}
        />
      </div>

      {tesisObsQuery.data ? (
        <Tarjeta
          titulo={TEXTOS.resumen.visionObservatorio}
          subtitulo={fechaCorta(tesisObsQuery.data.fecha)}
          accion={
            <Link
              to="/observatorio"
              className="text-xs font-medium text-acento no-underline hover:underline"
            >
              {TEXTOS.resumen.abrirObservatorio}
            </Link>
          }
        >
          <p className="m-0 text-sm text-texto">
            <strong>Argentina: </strong>
            {tesisObsQuery.data.panorama.nacional}
          </p>
          <p className="m-0 mt-2 text-sm text-texto-2">
            <strong>Mundo: </strong>
            {tesisObsQuery.data.panorama.internacional}
          </p>
        </Tarjeta>
      ) : null}

      {analisisQuery.data ? (
        <BloqueIA
          secciones={analisisQuery.data.secciones}
          proveedor={analisisQuery.data.proveedor}
          costoUsd={analisisQuery.data.costo_usd}
          alReintentar={(sec) => reintentarSeccion.mutate(sec)}
        />
      ) : null}

      <PanelEvidencia
        evidencia={evidenciaSel}
        abierto={Boolean(evidenciaSel)}
        alCerrar={() => setEvidenciaSel(null)}
      />

      <DialogoConfirmacion
        abierto={confirmarAprobar}
        alCerrar={() => setConfirmarAprobar(false)}
        alConfirmar={() => aprobarMut.mutate()}
        titulo={TEXTOS.decidir.confirmarTitulo}
        textoConfirmar={TEXTOS.decidir.confirmarBoton}
        cargando={aprobarMut.isPending}
      >
        {`${etiquetaObjetivo} · ${pesos(montoEfectivo)} · ${filasTabla.length} instrumentos · ${aplicadasCount} propuestas · Costo ${
          costoTotalArs !== null ? pesos(costoTotalArs) : "Sin dato"
        }`}
      </DialogoConfirmacion>

      <PanelGenerarInforme
        abierto={panelAbierto}
        alCerrar={() => setPanelAbierto(false)}
        corridaActualId={inf.corrida}
        modoInicial={panelModoIA ? "solo_ia" : "todo"}
        usarIAInicial={panelModoIA}
      />
    </div>
  );
}
