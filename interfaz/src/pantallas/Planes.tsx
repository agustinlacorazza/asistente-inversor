import { useMutation, useQueries, useQueryClient } from "@tanstack/react-query";
import { useEffect, useId, useState, type ReactNode } from "react";
import { api, extraerDatos } from "../api/cliente";
import { BarraAsignacion } from "../dominio";
import { fechaCorta, pesos, porcentaje } from "../formato";
import { normalizarClases, useListaPlanes, useUltimoInforme } from "../funciones/informe";
import { textoRiesgoPlan, type RealPlan } from "../funciones/riesgoPlan";
import { etiquetaPlan } from "../textos/etiquetas";
import {
  avisar,
  Boton,
  CampoMonto,
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

type NombrePlan = "moderado" | "alto";
type Plazo = 3 | 6;

const ALTERNATIVAS: ReadonlyArray<{ plan: NombrePlan; horizonte: Plazo }> = [
  { plan: "moderado", horizonte: 3 },
  { plan: "alto", horizonte: 3 },
  { plan: "moderado", horizonte: 6 },
  { plan: "alto", horizonte: 6 },
];

interface PlanCalculado {
  estado?: string;
  motivo?: string;
  clases?: Record<string, number>;
  metricas?: { esperado: number; p10: number; p90: number; cvar: number } | null;
  real?: RealPlan | null;
  avisos?: string[];
}

/**
 * Una alternativa de plan. Va sobre `--elevado` (el tercer nivel), sin borde y sin `data-superficie`: dentro de la
 * tarjeta «Comparar planes» no puede haber otra tarjeta (G27-1). En claro y en oscuro se distingue por el tono, no
 * por un marco.
 */
function AlternativaPlan({
  titulo,
  accion,
  children,
}: {
  titulo: string;
  accion: ReactNode;
  children: ReactNode;
}) {
  const idTitulo = useId();
  return (
    <section
      aria-labelledby={idTitulo}
      data-alternativa-plan
      className="rounded-[var(--radio-md)] bg-elevado p-4"
    >
      <header className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <h3
          id={idTitulo}
          className="m-0 text-[length:var(--texto-cuerpo)] font-semibold leading-6 text-texto"
        >
          {titulo}
        </h3>
        {accion}
      </header>
      {children}
    </section>
  );
}

export default function Planes() {
  const qc = useQueryClient();
  const guardadosQuery = useListaPlanes();
  const infQuery = useUltimoInforme();
  const [monto, setMonto] = useState<number | null>(500_000);
  const aporteInf = Number(infQuery.data?.recomendacion.aporte || 0);

  useEffect(() => {
    if (aporteInf > 0) setMonto(aporteInf);
  }, [aporteInf]);

  const montoUsar = monto && monto > 0 ? monto : 500_000;

  const calculos = useQueries({
    queries: ALTERNATIVAS.map((a) => ({
      queryKey: ["planes", "calculo", a.plan, a.horizonte, montoUsar],
      queryFn: async (): Promise<PlanCalculado> => {
        const r = await api.POST("/api/v1/planes/calculo", {
          body: { plan: a.plan, horizonte: a.horizonte, monto: String(montoUsar) },
        });
        return extraerDatos(r) as unknown as PlanCalculado;
      },
      retry: false,
    })),
  });

  const seguirPlan = useMutation({
    mutationFn: async (a: { plan: NombrePlan; horizonte: Plazo }) =>
      extraerDatos(
        await api.POST("/api/v1/planes", {
          body: {
            plan: a.plan,
            horizonte: a.horizonte,
            monto: String(montoUsar),
            confirmacion: "CONFIRMAR",
          },
        }),
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["planes", "lista"] });
      avisar.exito("Listo: vas a ver cómo le va a este plan en «Planes que estás siguiendo».");
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos guardar el plan.");
    },
  });

  if (calculos.every((c) => c.isLoading) || guardadosQuery.isLoading) {
    return <Esqueleto className="h-64 w-full" />;
  }
  const primerError = calculos.find((c) => c.isError && !esSinPlanes(c.error));
  if (primerError?.isError) {
    return (
      <EstadoError error={primerError.error} alReintentar={() => void primerError.refetch()} />
    );
  }

  const hayPlanes = calculos.some((c) => c.data && c.data.estado !== undefined);
  const guardados = ((guardadosQuery.data?.planes ?? []) as Array<Record<string, unknown>>).filter(
    (g) => g.origen !== "sistema",
  );
  const acierto = guardadosQuery.data?.acierto as
    { total?: { cerrados: number; dentro_del_rango: number; supero_var: number } } | undefined;
  const totalAcierto = acierto?.total;

  const colsGuardados: ColumnaTabla<Record<string, unknown>>[] = [
    {
      clave: "plan",
      titulo: "Plan",
      renderizar: (g) =>
        `${etiquetaPlan(String(g.plan ?? ""))} · ${String(g.horizonte ?? "")} meses`,
      textoCsv: (g) => `${String(g.plan ?? "")} ${String(g.horizonte ?? "")}`,
    },
    {
      clave: "fecha",
      titulo: "Desde",
      renderizar: (g) => fechaCorta(String(g.fecha ?? "")),
      textoCsv: (g) => String(g.fecha ?? ""),
    },
    {
      clave: "monto",
      titulo: "Monto",
      alineacion: "derecha",
      renderizar: (g) => pesos(Number(g.monto ?? 0)),
      textoCsv: (g) => String(g.monto ?? ""),
    },
    {
      clave: "estado",
      titulo: "Cómo va",
      renderizar: (g) => {
        if (g.cerrado) {
          const r = typeof g.resultado_usd === "number" ? g.resultado_usd : null;
          return r === null ? (
            <Chip tono="neutral">Terminado</Chip>
          ) : (
            <span className="tabular-nums">{`Terminado: ${porcentaje(r, 1)} en dólares`}</span>
          );
        }
        const avisos = (g.disparadores as string[] | undefined) ?? [];
        return avisos.length > 0 ? (
          <Chip tono="cautela">Para revisar</Chip>
        ) : (
          <Chip tono="positivo">En curso</Chip>
        );
      },
      textoCsv: (g) => (g.cerrado ? "Terminado" : "En curso"),
    },
    {
      clave: "revisar",
      titulo: "Qué revisar",
      renderizar: (g) => {
        const avisos = (g.disparadores as string[] | undefined) ?? [];
        return avisos.length > 0 ? avisos.join(" · ") : "Nada por ahora";
      },
      textoCsv: (g) => ((g.disparadores as string[] | undefined) ?? []).join(" | "),
    },
  ];

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Comparar planes"
        subtitulo="Cuatro alternativas con los datos de hoy. Elegí una para seguirla: te mostramos cómo le va contra la inflación."
        accion={
          <div className="w-48">
            <CampoMonto etiqueta="Monto a planificar (ARS)" valor={monto} alCambiar={setMonto} />
          </div>
        }
      >
        {!hayPlanes ? (
          <EstadoVacio
            incrustada
            titulo="Sin planes calculados todavía"
            descripcion="Generá un informe para calcular las alternativas a 3 y 6 meses."
          />
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {ALTERNATIVAS.map((a, idx) => {
              const q = calculos[idx];
              const p = q?.data;
              const clases = normalizarClases(p?.clases) ?? undefined;
              return (
                <AlternativaPlan
                  key={`${a.plan}-${a.horizonte}`}
                  titulo={`${etiquetaPlan(a.plan)} · ${a.horizonte} meses`}
                  accion={
                    <Boton
                      variante="secundario"
                      tamano="sm"
                      disabled={!p || p.estado === "sin_plan"}
                      cargando={seguirPlan.isPending}
                      onClick={() => seguirPlan.mutate(a)}
                    >
                      Seguir este plan
                    </Boton>
                  }
                >
                  {!p ? (
                    <Esqueleto className="h-16 w-full" />
                  ) : p.estado === "sin_plan" ? (
                    <div className="flex flex-col gap-1">
                      <p className="m-0 text-sm font-medium text-texto">Sin plan para este plazo</p>
                      <p className="m-0 text-sm text-texto-2">
                        {p.motivo || "Hoy no hay un reparto que cumpla el riesgo"}
                      </p>
                    </div>
                  ) : (
                    <div className="flex flex-col gap-2">
                      <p className="tabular-nums m-0 text-sm text-texto">
                        {p.real
                          ? `Sobre la inflación: ${porcentaje(p.real.esperado, 1)} en ${a.horizonte} meses (en pesos, con la inflación esperada de ${porcentaje(p.real.inflacion, 1)})`
                          : "Sobre la inflación: falta el dato de inflación esperada"}
                      </p>
                      {p.real ? (
                        <p className="tabular-nums m-0 text-sm text-texto-2">
                          {`Chance de quedar por debajo de la inflación: ${porcentaje(p.real.prob_perder, 0)}`}
                        </p>
                      ) : null}
                      {textoRiesgoPlan(p.real, p.metricas, montoUsar) ? (
                        <p className="tabular-nums m-0 text-sm text-texto-2">
                          {textoRiesgoPlan(p.real, p.metricas, montoUsar)}
                        </p>
                      ) : null}
                      {clases ? <BarraAsignacion segmentos={clases} /> : null}
                      {p.avisos && p.avisos.length > 0 ? (
                        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-sm text-texto-2">
                          {p.avisos.map((texto) => (
                            <li key={texto}>{texto}</li>
                          ))}
                        </ul>
                      ) : null}
                    </div>
                  )}
                </AlternativaPlan>
              );
            })}
          </div>
        )}
      </Tarjeta>

      <Tarjeta
        titulo="Planes que estás siguiendo"
        subtitulo="Cuando termina el plazo calculamos cuánto rindió de verdad. Mientras tanto, te avisamos si hay algo para revisar."
      >
        {guardados.length === 0 ? (
          <EstadoVacio
            incrustada
            titulo="Todavía no elegiste ningún plan"
            descripcion="Elegí «Seguir este plan» en una de las alternativas de arriba."
          />
        ) : (
          <Tabla
            incrustada
            filas={guardados}
            columnas={colsGuardados}
            claveFila={(g) => String(g.id)}
            nombreArchivoCsv="planes_que_seguis.csv"
            etiquetaTabla="Planes que estás siguiendo"
          />
        )}
      </Tarjeta>

      <Tarjeta
        titulo="¿Cuánto acierta Inversor?"
        subtitulo="Con cada plan que vence medimos si el resultado cayó en el rango que habíamos dicho."
      >
        {totalAcierto && totalAcierto.cerrados > 0 ? (
          <p className="tabular-nums m-0 text-sm text-texto">
            {`De ${totalAcierto.cerrados} planes terminados, ${totalAcierto.dentro_del_rango} cayeron dentro del rango (esperábamos 8 de cada 10) y ${totalAcierto.supero_var} pasaron el límite de pérdida previsto (esperábamos que lo pasara 1 de cada 20).`}
          </p>
        ) : (
          <EstadoVacio
            incrustada
            titulo="Todavía no hay planes terminados"
            descripcion="La primera medición llega cuando venza el primer plan de 3 meses."
          />
        )}
      </Tarjeta>
    </div>
  );
}

function esSinPlanes(err: unknown): boolean {
  const msg = err instanceof Error ? err.message : String(err ?? "");
  return /409|sin paquete|primero gener/i.test(msg);
}
