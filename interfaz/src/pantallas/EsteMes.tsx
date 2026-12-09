import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { ErrorApi } from "../api/errores";
import {
  BarraAsignacion,
  BloqueIA,
  ListaCompras,
  Mosaico,
  ResumenRiesgo,
  type CompraApi,
  type Procedencia,
} from "../dominio";
import { fechaCorta } from "../formato";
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
  Tarjeta,
} from "../ui";
import { PanelGenerarInforme } from "./PanelGenerarInforme";

type PlanTipo = "largo" | "moderado" | "alto";
type Horizonte = "3" | "6" | "12";

function procPorDefecto(ref: string, fecha: string): Procedencia {
  return {
    fuente: "base_local",
    referencia: ref,
    fecha_dato: fecha,
    obtenido: null,
    metodo: "directo",
  };
}

export default function EsteMes() {
  const qc = useQueryClient();
  const infQuery = useUltimoInforme();
  const inf = infQuery.data;
  const analisisQuery = useAnalisisInforme(inf?.corrida ?? null, inf?.analisis?.version ?? null);

  const [panelAbierto, setPanelAbierto] = useState(false);
  const [aporte, setAporte] = useState<number | null>(null);
  const [plan, setPlan] = useState<PlanTipo>("largo");
  const [horizonte, setHorizonte] = useState<Horizonte>("12");
  const [avisoRecalculo, setAvisoRecalculo] = useState("");
  const [comprasCalc, setComprasCalc] = useState<CompraApi[] | null>(null);
  const [clasesCalc, setClasesCalc] = useState<Array<{ clase: string; peso: number }> | null>(null);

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
      setAvisoRecalculo("Plan recalculado");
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

  if (infQuery.isError) {
    const err = infQuery.error;
    if (
      err instanceof ErrorApi &&
      (err.codigo === "sin_informe" || err.codigo === "no_encontrado")
    ) {
      return (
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
                to="/registros"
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

  if (!inf) return null;

  const dispararRecalculo = (m: number | null, p: PlanTipo, h: Horizonte) => {
    const montoVal = m && m > 0 ? m : Number(inf.recomendacion.aporte || 100_000);
    const horNum = (p === "largo" ? 12 : Number(h)) as 3 | 6 | 12;
    recalcular.mutate({ monto: montoVal, plan: p, horizonte: horNum });
  };

  const comprasVisibles = comprasCalc ?? inf.recomendacion.compras;
  const clasesVisibles =
    clasesCalc ??
    inf.recomendacion.clases.map((c) => ({
      clase: String(c.clase ?? ""),
      peso: Number(c.peso ?? 0),
    }));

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
  const sit = (inf.situacion ?? {}) as Record<string, unknown>;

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
      {inf.avisos.length > 0 ? (
        <Alerta variante="cautela" titulo="Avisos sobre los datos">
          {inf.avisos[0]}
        </Alerta>
      ) : null}

      <Tarjeta
        titulo="Tu aporte actual"
        subtitulo={`Al ${fechaCorta(inf.fecha)} · ${inf.estado}`}
        className="border-acento/40"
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
              rendimientoPct={typeof proy.esperado_anual === "number" ? proy.esperado_anual : null}
              rendimientoUsd={typeof proy.p50_usd === "number" ? proy.p50_usd : null}
              cvarArs={typeof sit.cvar_ars === "number" ? sit.cvar_ars : null}
              cvarUsd={typeof sit.cvar_usd === "number" ? sit.cvar_usd : null}
              liquidezPct={
                clasesVisibles.find((c) => c.clase === "liquidez" || c.clase === "dolares")?.peso ??
                null
              }
            />
          </div>
        </div>
      </Tarjeta>

      <div className="grid gap-4 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <ListaCompras compras={comprasVisibles} sinAsignar={inf.recomendacion.sin_asignar} />
        </div>
        <div className="flex flex-col gap-4 lg:col-span-4">
          <Tarjeta titulo="Reparto por clase">
            <BarraAsignacion segmentos={clasesVisibles} />
          </Tarjeta>
          <Tarjeta titulo="Límites que actuaron">
            {inf.recomendacion.recortes.length > 0 ? (
              <ul className="m-0 list-disc pl-4 text-xs text-texto-2">
                {inf.recomendacion.recortes.map((r, i) => (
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

      {analisisQuery.data ? (
        <BloqueIA
          secciones={analisisQuery.data.secciones}
          proveedor={analisisQuery.data.proveedor}
          costoUsd={analisisQuery.data.costo_usd}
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
