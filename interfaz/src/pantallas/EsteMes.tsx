import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { ErrorApi } from "../api/errores";
import type { components } from "../api/esquema";
import {
  BarraAsignacion,
  BloqueIA,
  ListaCompras,
  Mosaico,
  ResumenRiesgo,
  useSaludDatos,
  type CompraApi,
  type Procedencia,
  type SeccionApi,
} from "../dominio";
import { fechaCorta, porcentaje } from "../formato";
import { etiquetaClase } from "../textos/etiquetas";
import {
  normalizarClases,
  normalizarCompras,
  useAnalisisInforme,
  useUltimoInforme,
} from "../funciones/informe";
import {
  Alerta,
  avisar,
  Boton,
  CampoMonto,
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Segmentado,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";
import { PanelGenerarInforme } from "./PanelGenerarInforme";

type PlanTipo = "largo" | "moderado" | "alto";
type Horizonte = "3" | "6" | "12";
type FilaCarteraApi = components["schemas"]["FilaCarteraAPI"];

interface PlanCalculoResp {
  estado?: string;
  motivo?: string;
  avisos?: string[];
  sin_asignar?: number | string;
  metricas?: {
    esperado?: number | null;
    p10?: number | null;
    p90?: number | null;
    cvar?: number | null;
    var?: number | null;
  } | null;
}

function agruparClasesDeFilas(filas: FilaCarteraApi[]): Array<{ clase: string; peso: number }> {
  const mapa = new Map<string, number>();
  for (const f of filas) {
    mapa.set(f.clase, (mapa.get(f.clase) ?? 0) + Number(f.peso || 0));
  }
  return Array.from(mapa.entries()).map(([clase, peso]) => ({ clase, peso }));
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

export default function EsteMes({ alAbrirInforme }: { alAbrirInforme?: () => void } = {}) {
  const qc = useQueryClient();
  const infQuery = useUltimoInforme();
  const inf = infQuery.data;
  const saludDatosQuery = useSaludDatos();
  const analisisQuery = useAnalisisInforme(inf?.corrida ?? null, inf?.analisis?.version ?? null);

  const [panelAbierto, setPanelAbierto] = useState(false);
  const [aporte, setAporte] = useState<number | null>(null);
  const [plan, setPlan] = useState<PlanTipo>("largo");
  const [horizonte, setHorizonte] = useState<Horizonte>("12");
  const [avisoRecalculo, setAvisoRecalculo] = useState("");
  const [comprasCalc, setComprasCalc] = useState<CompraApi[] | null>(null);
  const [clasesCalc, setClasesCalc] = useState<Array<{ clase: string; peso: number }> | null>(null);
  const [planCalc, setPlanCalc] = useState<PlanCalculoResp | null>(null);

  const tesisObsQuery = useQuery({
    queryKey: ["observatorio", "tesis"],
    queryFn: async () => {
      try {
        return extraerDatos(await api.GET("/api/v1/observatorio/tesis"));
      } catch {
        return null;
      }
    },
    retry: false,
  });

  useEffect(() => {
    if (!inf) return;
    setAporte(Number(inf.recomendacion.aporte || 0));
  }, [inf]);

  const recalcular = useMutation({
    mutationFn: async (params: { monto: number; plan: PlanTipo; horizonte: 3 | 6 | 12 }) => {
      const fechaMes = inf?.fecha ? inf.fecha.slice(0, 7) : "2026-12";
      await api.PUT("/api/v1/aportes/{mes}", {
        params: { path: { mes: fechaMes } },
        body: { monto: String(params.monto) },
      });
      return extraerDatos(
        await api.POST("/api/v1/planes/calculo", {
          body: {
            plan: params.plan,
            horizonte: params.horizonte,
            monto: String(params.monto),
          },
        }),
      );
    },
    onSuccess: (res: Record<string, unknown>) => {
      const lista = normalizarCompras(res.compras);
      if (lista) setComprasCalc(lista);
      const clases = normalizarClases(res.clases);
      if (clases) setClasesCalc(clases);
      const metRaw =
        res.metricas && typeof res.metricas === "object"
          ? (res.metricas as Record<string, unknown>)
          : null;
      setPlanCalc({
        estado: typeof res.estado === "string" ? res.estado : undefined,
        motivo: typeof res.motivo === "string" ? res.motivo : undefined,
        avisos: Array.isArray(res.avisos) ? res.avisos.map(String) : undefined,
        sin_asignar:
          typeof res.sin_asignar === "number" || typeof res.sin_asignar === "string"
            ? res.sin_asignar
            : undefined,
        metricas: metRaw
          ? {
              esperado: typeof metRaw.esperado === "number" ? metRaw.esperado : null,
              p10: typeof metRaw.p10 === "number" ? metRaw.p10 : null,
              p90: typeof metRaw.p90 === "number" ? metRaw.p90 : null,
              cvar: typeof metRaw.cvar === "number" ? metRaw.cvar : null,
              var: typeof metRaw.var === "number" ? metRaw.var : null,
            }
          : null,
      });
      setAvisoRecalculo("Plan recalculado");
    },
    onError: (err) => {
      setAvisoRecalculo("");
      avisar.error(err instanceof Error ? err.message : "No pudimos recalcular el plan.");
    },
  });

  const elegirVariante = useMutation({
    mutationFn: async (variante: "reglas" | "con_ajustes_ia") => {
      if (!inf) return;
      return extraerDatos(
        await api.POST("/api/v1/informes/{corrida_id}/variante", {
          params: { path: { corrida_id: inf.corrida } },
          body: {
            variante,
            analisis_version:
              variante === "con_ajustes_ia" ? (analisisQuery.data?.version ?? null) : null,
          },
        }),
      );
    },
    onSuccess: () => {
      setComprasCalc(null);
      setClasesCalc(null);
      void qc.invalidateQueries({ queryKey: ["informe"] });
      avisar.exito("Cartera activa actualizada.");
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos cambiar la variante.");
    },
  });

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
      void qc.invalidateQueries({ queryKey: ["analisis"] });
      avisar.exito("Sección reintentada.");
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos reintentar la sección.");
    },
  });

  const aprobarCorrida = useMutation({
    mutationFn: async () => {
      if (!inf) return;
      return extraerDatos(
        await api.POST("/api/v1/informes/{corrida_id}/aprobacion", {
          params: { path: { corrida_id: inf.corrida } },
        }),
      );
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["informe"] });
      avisar.exito("Corrida aprobada y registrada.");
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos aprobar la corrida.");
    },
  });

  if (infQuery.isLoading) {
    return (
      <div className="flex flex-col gap-4">
        <Esqueleto className="h-44 w-full" />
        <Esqueleto className="h-64 w-full" />
      </div>
    );
  }

  const vistaSinInforme = (
    <>
      <EstadoVacio
        icono="CalendarCheck"
        titulo="Todavía no hay un informe"
        descripcion="Generá el primero para ver tu recomendación actual, tus límites y el contexto."
        accion={
          <Boton variante="primario" icono="RefreshCw" onClick={() => setPanelAbierto(true)}>
            Generar el primer informe
          </Boton>
        }
      />
      <PanelGenerarInforme abierto={panelAbierto} alCerrar={() => setPanelAbierto(false)} />
    </>
  );

  if (infQuery.isError) {
    const err = infQuery.error;
    if (
      err instanceof ErrorApi &&
      (err.codigo === "sin_informe" || err.codigo === "no_encontrado")
    ) {
      return vistaSinInforme;
    }
    return (
      <>
        <EstadoError
          error={err}
          alReintentar={() => void infQuery.refetch()}
          acciones={
            <>
              <Boton
                variante="primario"
                tamano="sm"
                icono="RefreshCw"
                onClick={() => setPanelAbierto(true)}
              >
                Generar informe
              </Boton>
              <Link
                to="/observatorio"
                search={{ pestana: "salud", seccion: "registros" }}
                className="inline-flex h-8 items-center gap-1.5 rounded-[var(--radio-md)] border border-borde bg-superficie px-2.5 text-xs font-medium text-texto no-underline transition hover:bg-fondo"
              >
                Ver registros
              </Link>
            </>
          }
        />
        <PanelGenerarInforme abierto={panelAbierto} alCerrar={() => setPanelAbierto(false)} />
      </>
    );
  }

  if (!inf) return vistaSinInforme;

  const dispararRecalculo = (m: number | null, p: PlanTipo, h: Horizonte) => {
    const montoVal = m && m > 0 ? m : Number(inf.recomendacion.aporte || 100_000);
    const horNum = (p === "largo" ? 12 : Number(h)) as 3 | 6 | 12;
    recalcular.mutate({ monto: montoVal, plan: p, horizonte: horNum });
  };

  const varianteIA = analisisQuery.data?.variante ?? null;
  const usarVarianteIA = Boolean(varianteIA && inf.variante_elegida === "con_ajustes_ia");
  const filasVisibles: FilaCarteraApi[] =
    usarVarianteIA && varianteIA ? varianteIA.filas : inf.recomendacion.filas;
  const comprasBase = usarVarianteIA && varianteIA ? varianteIA.compras : inf.recomendacion.compras;
  const comprasVisibles = comprasCalc ?? comprasBase;
  const clasesBase =
    usarVarianteIA && varianteIA
      ? agruparClasesDeFilas(varianteIA.filas)
      : inf.recomendacion.clases.map((c) => ({
          clase: String(c.clase ?? ""),
          peso: Number(c.peso ?? 0),
        }));
  const clasesVisibles = clasesCalc ?? clasesBase;
  const recortesVisibles =
    usarVarianteIA && varianteIA ? varianteIA.recortes : inf.recomendacion.recortes;
  const sinAsignarVisible = planCalc?.sin_asignar ?? inf.recomendacion.sin_asignar;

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

  const proy = (inf.proyeccion ?? {}) as Record<string, unknown>;
  const planesObj = (inf.planes ?? {}) as Record<string, unknown>;
  const planesLista = Array.isArray(planesObj.planes)
    ? (planesObj.planes as Array<Record<string, unknown>>)
    : [];
  const horActual = plan === "largo" ? 12 : Number(horizonte);
  const planInf =
    planesLista.find((p) => p.perfil === plan && Number(p.horizonte) === horActual) ??
    planesLista.find((p) => p.perfil === "largo") ??
    planesLista[0] ??
    null;

  const aporteActual = aporte ?? Number(inf.recomendacion.aporte || 0);
  const cclNum = inf.ccl.valor != null ? Number(inf.ccl.valor) : 0;
  const aporteUsd = cclNum > 0 && aporteActual > 0 ? aporteActual / cclNum : null;

  const tablaProy = Array.isArray(proy.tabla) ? (proy.tabla as Array<Record<string, unknown>>) : [];
  const fila1Anio = tablaProy.find((t) => Number(t.anios) === 1) ?? null;
  const rendimientoProy1a =
    fila1Anio && Number(fila1Anio.aportado) > 0 && typeof fila1Anio.p50 === "number"
      ? (Number(fila1Anio.p50) - Number(fila1Anio.aportado)) / Number(fila1Anio.aportado)
      : null;

  const rendimientoPct =
    planCalc?.metricas?.esperado ??
    (typeof planInf?.esperado === "number" ? planInf.esperado : rendimientoProy1a);
  const p10Pct = planCalc?.metricas?.p10 ?? (typeof planInf?.p10 === "number" ? planInf.p10 : null);
  const p90Pct = planCalc?.metricas?.p90 ?? (typeof planInf?.p90 === "number" ? planInf.p90 : null);
  const rendimientoUsd =
    rendimientoPct != null && aporteUsd != null ? aporteUsd * rendimientoPct : null;

  const cvarFrac =
    planCalc?.metricas?.cvar ??
    (typeof planInf?.cvar === "number"
      ? planInf.cvar
      : typeof proy.peor_anio === "number"
        ? proy.peor_anio
        : null);
  const cvarArs = cvarFrac != null && aporteActual > 0 ? aporteActual * cvarFrac : null;
  const cvarUsd = cvarFrac != null && aporteUsd != null ? aporteUsd * cvarFrac : null;

  const liquidezPct = clasesCalc
    ? clasesCalc
        .filter((c) => c.clase === "liquidez" || c.clase === "dolares")
        .reduce((acc, c) => acc + c.peso, 0)
    : filasVisibles.length > 0
      ? filasVisibles
          .filter((f) => f.ticker === "LIQUIDEZ" || f.clase === "liquidez" || f.clase === "dolares")
          .reduce((acc, f) => acc + Number(f.peso || 0), 0)
      : null;
  const liquidezUsd = liquidezPct != null && aporteUsd != null ? aporteUsd * liquidezPct : null;

  const columnasCartera: ColumnaTabla<FilaCarteraApi>[] = [
    {
      clave: "ticker",
      titulo: "Opción / Ticker",
      ordenarPor: (f) => f.ticker,
      renderizar: (f) => <span className="font-semibold text-texto">{f.ticker}</span>,
      textoCsv: (f) => f.ticker,
    },
    {
      clave: "clase",
      titulo: "Clase",
      ordenarPor: (f) => f.clase,
      renderizar: (f) => <Chip tono="neutral">{etiquetaClase(f.clase)}</Chip>,
      textoCsv: (f) => etiquetaClase(f.clase),
    },
    {
      clave: "peso",
      titulo: "Objetivo",
      alineacion: "derecha",
      ordenarPor: (f) => Number(f.peso),
      renderizar: (f) => <span className="font-medium">{porcentaje(Number(f.peso), 1)}</span>,
      textoCsv: (f) => porcentaje(Number(f.peso), 1),
    },
    {
      clave: "estrategico",
      titulo: "Base",
      alineacion: "derecha",
      ordenarPor: (f) => Number(f.estrategico),
      renderizar: (f) => (
        <span className="text-texto-2">{porcentaje(Number(f.estrategico), 1)}</span>
      ),
      textoCsv: (f) => porcentaje(Number(f.estrategico), 1),
    },
    {
      clave: "motivo",
      titulo: "Criterio",
      renderizar: (f) => <span className="text-xs text-texto-2">{f.motivo}</span>,
      textoCsv: (f) => f.motivo,
    },
  ];

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Chip tono={inf.aprobada ? "positivo" : "info"}>
            {inf.aprobada ? `Aprobada el ${fechaCorta(inf.aprobada)}` : `Corrida #${inf.corrida}`}
          </Chip>
          <span aria-live="polite" className="text-xs text-texto-3">
            {recalcular.isPending ? "Recalculando..." : avisoRecalculo}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {!inf.aprobada ? (
            <Boton
              variante="secundario"
              icono="CircleCheck"
              cargando={aprobarCorrida.isPending}
              onClick={() => aprobarCorrida.mutate()}
            >
              Aprobar corrida
            </Boton>
          ) : null}
          {alAbrirInforme ? (
            <Boton variante="secundario" icono="FileText" onClick={alAbrirInforme}>
              Ver informe completo
            </Boton>
          ) : null}
          <Boton variante="primario" icono="RefreshCw" onClick={() => setPanelAbierto(true)}>
            Generar informe
          </Boton>
        </div>
      </div>

      {inf.criticos.map((c, idx) => (
        <Alerta key={idx} variante="peligro" titulo="Atención sobre la recomendación">
          {c}
        </Alerta>
      ))}
      {saludDatosQuery.data?.estado === "critico" ? (
        <Alerta variante="peligro" titulo="Faltan datos críticos para recomendar">
          {(saludDatosQuery.data.avisos ?? []).length > 0
            ? (saludDatosQuery.data.avisos ?? []).map((a) => a.texto).join(" · ")
            : "Falta una fuente crítica del mercado. Revisá Salud de datos en la barra superior."}
        </Alerta>
      ) : null}

      {planCalc?.estado === "sin_plan" && planCalc.motivo ? (
        <Alerta variante="cautela" titulo="Sin plan para ese tope de riesgo">
          {planCalc.motivo}
        </Alerta>
      ) : null}

      {planCalc?.avisos && planCalc.avisos.length > 0 ? (
        <Alerta variante="info" titulo="Avisos del plan recalculado">
          <ul className="m-0 list-disc pl-4">
            {planCalc.avisos.map((av, idx) => (
              <li key={idx}>{av}</li>
            ))}
          </ul>
        </Alerta>
      ) : null}

      <Tarjeta
        titulo="Tu aporte actual"
        subtitulo={`Al ${fechaCorta(inf.fecha)} · ${inf.estado}`}
        className="border-borde-fuerte"
        accion={
          varianteIA ? (
            <Segmentado
              etiqueta="Cartera activa"
              valor={inf.variante_elegida}
              alCambiar={(v) => elegirVariante.mutate(v as "reglas" | "con_ajustes_ia")}
              opciones={[
                { valor: "reglas", etiqueta: "Por reglas" },
                { valor: "con_ajustes_ia", etiqueta: "Con ajustes IA" },
              ]}
            />
          ) : undefined
        }
      >
        <div className="grid gap-4 lg:grid-cols-12">
          <div className="flex flex-col gap-3 lg:col-span-5">
            <CampoMonto
              etiqueta="Aporte a invertir (ARS)"
              valor={aporte}
              alCambiar={(nuevo) => {
                setAporte(nuevo);
                if (nuevo && nuevo > 0) dispararRecalculo(nuevo, plan, horizonte);
              }}
            />
            <div className="flex flex-wrap gap-2">
              <Segmentado
                etiqueta="Plan"
                valor={plan}
                alCambiar={(p) => {
                  setPlan(p);
                  const nextH = p === "largo" ? "12" : horizonte === "12" ? "6" : horizonte;
                  setHorizonte(nextH as Horizonte);
                  dispararRecalculo(aporte, p, nextH as Horizonte);
                }}
                opciones={[
                  { valor: "largo", etiqueta: "Largo plazo" },
                  { valor: "moderado", etiqueta: "Moderado" },
                  { valor: "alto", etiqueta: "Alto" },
                ]}
              />
              {plan !== "largo" ? (
                <Segmentado
                  etiqueta="Plazo"
                  valor={horizonte === "12" ? "6" : horizonte}
                  alCambiar={(h) => {
                    setHorizonte(h as Horizonte);
                    dispararRecalculo(aporte, plan, h as Horizonte);
                  }}
                  opciones={[
                    { valor: "3", etiqueta: "3 meses" },
                    { valor: "6", etiqueta: "6 meses" },
                  ]}
                />
              ) : null}
            </div>
          </div>

          <div className="lg:col-span-7">
            <ResumenRiesgo
              rendimientoPct={rendimientoPct}
              rendimientoUsd={rendimientoUsd}
              p10Pct={p10Pct}
              p90Pct={p90Pct}
              cvarArs={cvarArs}
              cvarUsd={cvarUsd}
              liquidezPct={liquidezPct}
              liquidezUsd={liquidezUsd}
            />
          </div>
        </div>
      </Tarjeta>

      <div className="grid gap-4 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <ListaCompras compras={comprasVisibles} sinAsignar={sinAsignarVisible} />
        </div>
        <div className="flex flex-col gap-4 lg:col-span-4">
          <Tarjeta titulo="Reparto por clase">
            <BarraAsignacion segmentos={clasesVisibles} />
          </Tarjeta>
          <Tarjeta titulo="Límites que actuaron">
            {recortesVisibles.length > 0 ? (
              <ul className="m-0 list-disc pl-4 text-xs text-texto-2">
                {recortesVisibles.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            ) : (
              <p className="m-0 text-xs text-texto-2">
                Ningún límite recortó la cartera propuesta.
              </p>
            )}
          </Tarjeta>
        </div>
      </div>

      <Tarjeta
        titulo="Opciones y cartera objetivo"
        subtitulo={
          usarVarianteIA
            ? "Distribución con ajustes sugeridos por la IA dentro de tus bandas"
            : "Distribución determinista calculada por reglas para tu perfil"
        }
      >
        {filasVisibles.length > 0 ? (
          <Tabla
            filas={filasVisibles}
            columnas={columnasCartera}
            claveFila={(f) => `${f.ticker}-${f.clase}`}
            nombreArchivoCsv="opciones_cartera.csv"
            etiquetaTabla="Opciones y cartera objetivo"
          />
        ) : (
          <p className="m-0 text-sm text-texto-2">
            No se emitieron opciones de inversión porque hay controles críticos activos sobre los
            datos de esta corrida.
          </p>
        )}
      </Tarjeta>

      {varianteIA && varianteIA.ajustes.length > 0 ? (
        <Tarjeta titulo="Ajustes propuestos por la IA sobre las bandas">
          <ul className="m-0 flex list-none flex-col gap-2 p-0 text-sm">
            {varianteIA.ajustes.map((a, i) => (
              <li
                key={`${a.objetivo}-${i}`}
                className="flex flex-wrap items-center justify-between gap-2 border-b border-borde pb-2 last:border-0"
              >
                <div>
                  <span className="font-semibold text-texto">{a.objetivo}</span>
                  <span className="ml-2 text-xs text-texto-2">{a.motivo}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Chip tono="info">
                    {`${a.delta_pp_aplicado >= 0 ? "+" : ""}${porcentaje(a.delta_pp_aplicado, 1)}`}
                  </Chip>
                  {a.contradice_tesis ? <Chip tono="cautela">Contradice la tesis</Chip> : null}
                </div>
              </li>
            ))}
          </ul>
        </Tarjeta>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2">
        <Tarjeta titulo="Por qué esta cartera">
          <ul className="m-0 list-disc pl-4 text-sm text-texto-2">
            {inf.recomendacion.explicacion.map((e, i) => (
              <li key={i}>{e}</li>
            ))}
          </ul>
        </Tarjeta>
        <Tarjeta titulo="Riesgos y cambios">
          <ul className="m-0 list-disc pl-4 text-sm text-texto-2">
            {inf.recomendacion.riesgos.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </Tarjeta>
      </div>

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
          titulo="Observatorio económico · Visión de la IA"
          subtitulo={fechaCorta(tesisObsQuery.data.fecha)}
          accion={
            <Link
              to="/observatorio"
              className="text-xs font-medium text-acento no-underline hover:underline"
            >
              Abrir Observatorio
            </Link>
          }
        >
          <p className="m-0 text-sm text-texto">
            <strong>Argentina: </strong>
            {tesisObsQuery.data.panorama.nacional}
          </p>
          <p className="m-0 mt-1.5 text-sm text-texto-2">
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

      <PanelGenerarInforme
        abierto={panelAbierto}
        alCerrar={() => setPanelAbierto(false)}
        corridaActualId={inf.corrida}
      />
    </div>
  );
}
