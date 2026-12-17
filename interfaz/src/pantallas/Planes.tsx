import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { BarraAsignacion } from "../dominio";
import { fechaCorta, pesos, porcentaje } from "../formato";
import {
  esNoEncontrado,
  normalizarClases,
  useListaPlanes,
  useUltimoInforme,
} from "../funciones/informe";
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

interface PlanPaquete {
  id?: string;
  plan: string;
  horizonte: number;
  esperado?: number | null;
  p10?: number | null;
  p90?: number | null;
  cvar?: number | null;
  clases?: Array<{ clase: string; peso: number }>;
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

  const paqueteQuery = useQuery({
    queryKey: ["planes", "paquete"],
    queryFn: async () => {
      try {
        return extraerDatos(await api.GET("/api/v1/planes/paquete"));
      } catch (err) {
        if (esNoEncontrado(err)) return null;
        throw err;
      }
    },
    retry: false,
  });

  const guardarPlan = useMutation({
    mutationFn: async (p: PlanPaquete) => {
      const planNorm =
        p.plan === "moderado" || p.plan === "alto" || p.plan === "largo" ? p.plan : "moderado";
      const horNorm =
        p.horizonte === 3 || p.horizonte === 6 || p.horizonte === 12 ? p.horizonte : 6;
      const montoUsar = monto && monto > 0 ? monto : 500_000;
      return extraerDatos(
        await api.POST("/api/v1/planes", {
          body: {
            plan: planNorm,
            horizonte: horNorm,
            monto: String(montoUsar),
            confirmacion: "CONFIRMAR",
          },
        }),
      );
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["planes"] });
      avisar.exito("Plan guardado para seguimiento.");
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos guardar el plan.");
    },
  });

  if (paqueteQuery.isLoading || guardadosQuery.isLoading) {
    return <Esqueleto className="h-64 w-full" />;
  }
  if (paqueteQuery.isError) {
    return (
      <EstadoError error={paqueteQuery.error} alReintentar={() => void paqueteQuery.refetch()} />
    );
  }

  const raw = (paqueteQuery.data ?? {}) as Record<string, unknown>;
  const planesListaCruda = Array.isArray(raw.planes) ? (raw.planes as PlanPaquete[]) : [];
  const planObj = (raw.plan ?? {}) as Record<string, Record<string, Record<string, unknown>>>;
  const derivados: PlanPaquete[] = [];
  for (const tipo of ["moderado", "alto"] as const) {
    for (const h of ["3", "6"] as const) {
      const nodo = planObj[tipo]?.[h];
      if (!nodo) continue;
      const met = (nodo.metricas ?? {}) as Record<string, number>;
      derivados.push({
        plan: tipo,
        horizonte: Number(h),
        esperado: typeof met.esperado === "number" ? met.esperado : null,
        p10: typeof met.p10 === "number" ? met.p10 : null,
        p90: typeof met.p90 === "number" ? met.p90 : null,
        clases: normalizarClases(nodo.clases) ?? undefined,
      });
    }
  }
  const paquetes: PlanPaquete[] =
    planesListaCruda.length > 0
      ? planesListaCruda.map((p) => ({
          ...p,
          clases: normalizarClases(p.clases) ?? undefined,
        }))
      : derivados;
  const guardados = (guardadosQuery.data?.planes ?? []) as Array<Record<string, unknown>>;

  const colsGuardados: ColumnaTabla<Record<string, unknown>>[] = [
    {
      clave: "plan",
      titulo: "Plan",
      renderizar: (g) => {
        const val = String(g.plan ?? "");
        const mapa: Record<string, string> = {
          moderado: "Moderado",
          alto: "Más riesgo",
          largo: "Largo plazo",
        };
        return mapa[val] ?? (val || "Sin dato");
      },
      textoCsv: (g) => String(g.plan ?? ""),
    },
    {
      clave: "fecha",
      titulo: "Inicio",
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
      titulo: "Estado",
      renderizar: (g) => {
        const st = String(g.estado ?? "");
        const etiquetas: Record<string, string> = {
          vigente: "Vigente",
          cerrado: "Cerrado",
          sin_plan: "Sin plan",
          parcial: "Parcial",
          vencido: "Vencido",
        };
        return (
          <Chip tono={st === "vigente" ? "positivo" : "neutral"}>
            {etiquetas[st] ?? (st || "Sin dato")}
          </Chip>
        );
      },
      textoCsv: (g) => String(g.estado ?? ""),
    },
  ];

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Comparador de planes"
        subtitulo="Elegí monto, plazo y perfil de riesgo para guardar o seguir"
        accion={
          <div className="w-48">
            <CampoMonto etiqueta="Monto a planificar (ARS)" valor={monto} alCambiar={setMonto} />
          </div>
        }
      >
        {paquetes.length === 0 ? (
          <EstadoVacio
            titulo="Sin planes calculados todavía"
            descripcion="Generá un informe para calcular las alternativas a 3 y 6 meses."
          />
        ) : (
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {paquetes.map((p, idx) => {
              const nombrePlan: Record<string, string> = {
                moderado: "Moderado",
                alto: "Más riesgo",
                largo: "Largo plazo",
              };
              return (
                <Tarjeta
                  key={`${p.plan}-${p.horizonte}-${idx}`}
                  titulo={`${nombrePlan[p.plan] ?? p.plan} · ${p.horizonte} meses`}
                  accion={
                    <Boton
                      variante="secundario"
                      tamano="sm"
                      cargando={guardarPlan.isPending}
                      onClick={() => guardarPlan.mutate(p)}
                    >
                      Guardar plan
                    </Boton>
                  }
                >
                  <p className="tabular-nums m-0 text-sm text-texto">
                    {`Esperado: ${p.esperado != null ? porcentaje(p.esperado, 1) : "Sin dato"} · Banda ${p.p10 != null ? porcentaje(p.p10, 1) : "Sin dato"} a ${p.p90 != null ? porcentaje(p.p90, 1) : "Sin dato"}`}
                  </p>
                  {p.clases ? (
                    <div className="mt-2">
                      <BarraAsignacion segmentos={p.clases} compacta />
                    </div>
                  ) : null}
                </Tarjeta>
              );
            })}
          </div>
        )}
      </Tarjeta>

      <Tarjeta titulo="Planes guardados en seguimiento">
        {guardados.length === 0 ? (
          <EstadoVacio
            titulo="Todavía no guardaste ningún plan"
            descripcion="Podés guardar cualquiera de las opciones de arriba para seguir su avance mes a mes."
          />
        ) : (
          <Tabla
            filas={guardados}
            columnas={colsGuardados}
            claveFila={(g) => String(g.id ?? Math.random())}
            nombreArchivoCsv="planes_guardados.csv"
            etiquetaTabla="Planes guardados"
          />
        )}
      </Tarjeta>
    </div>
  );
}
