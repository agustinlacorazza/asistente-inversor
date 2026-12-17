import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { LineaTiempoIA, RegistroActividad, type LineaActividad } from "../dominio";
import { Boton, Chip, Esqueleto, EstadoError, EstadoVacio, Tarjeta } from "../ui";

export default function Actividad({ trabajoInicial }: { trabajoInicial?: string | null } = {}) {
  const params = useParams({ strict: false }) as { trabajo?: string };
  const [seleccionado, setSeleccionado] = useState<string | null>(
    trabajoInicial ?? params.trabajo ?? null,
  );

  const listaQuery = useQuery({
    queryKey: ["actividad"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/actividad")),
    refetchInterval: 4000,
  });

  const trabajos = listaQuery.data?.items ?? [];
  const trabajoId = seleccionado ?? trabajos[0]?.id ?? null;

  const detalleQuery = useQuery({
    queryKey: ["actividad", "detalle", trabajoId],
    enabled: trabajoId !== null,
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/trabajos/{trabajo_id}", {
          params: { path: { trabajo_id: trabajoId as string } },
        }),
      ),
    refetchInterval: 2500,
  });

  const lineas: LineaActividad[] = useMemo(() => {
    const evs = detalleQuery.data?.eventos ?? [];
    return evs.map((ev, i) => {
      const d = ev.datos as Record<string, unknown>;
      const nivel =
        d.nivel === "error" || d.estado === "fallida"
          ? "error"
          : d.nivel === "aviso"
            ? "aviso"
            : "info";
      const mensaje = String(
        d.texto ??
          d.resumen ??
          (d.motivo
            ? `Estado: ${String(d.estado ?? "fallida")} — ${String(d.motivo)}`
            : d.estado
              ? `Estado: ${String(d.estado)}`
              : ev.tipo),
      );
      return {
        id: `${ev.orden ?? i}`,
        hora: ev.momento.slice(11, 19),
        nivel,
        paso: ev.paso,
        mensaje,
      };
    });
  }, [detalleQuery.data?.eventos]);

  if (listaQuery.isLoading) {
    return <Esqueleto className="h-64 w-full" />;
  }
  if (listaQuery.isError) {
    return <EstadoError error={listaQuery.error} alReintentar={() => void listaQuery.refetch()} />;
  }
  if (trabajos.length === 0) {
    return (
      <EstadoVacio
        icono="Activity"
        titulo="Sin actividad registrada"
        descripcion="Cuando generes un informe o actualices datos vas a ver cada paso acá."
      />
    );
  }

  return (
    <div className="grid gap-4 lg:grid-cols-12">
      <div className="lg:col-span-4">
        <Tarjeta titulo="Corridas y tareas">
          <ul className="m-0 flex list-none flex-col gap-2 p-0">
            {trabajos.map((t) => (
              <li key={t.id}>
                <button
                  type="button"
                  onClick={() => setSeleccionado(t.id)}
                  className="flex w-full items-center justify-between gap-2 rounded-[var(--radio-md)] border border-borde bg-superficie px-3 py-2 text-left text-sm hover:bg-elevado cursor-pointer"
                >
                  <span className="truncate font-medium text-texto">
                    {t.tipo.replace("_", " ")}
                  </span>
                  <Chip
                    tono={
                      t.estado === "terminado"
                        ? "positivo"
                        : t.estado === "fallido"
                          ? "negativo"
                          : "info"
                    }
                  >
                    {t.estado}
                  </Chip>
                </button>
              </li>
            ))}
          </ul>
        </Tarjeta>
      </div>

      <div className="flex flex-col gap-4 lg:col-span-8">
        {detalleQuery.data?.linea_tiempo ? (
          <LineaTiempoIA
            etapas={detalleQuery.data.linea_tiempo.etapas ?? []}
            progresoPonderado={detalleQuery.data.linea_tiempo.progreso_ponderado}
            etiquetaEta={detalleQuery.data.linea_tiempo.etiqueta_eta}
            etiquetaRango={detalleQuery.data.linea_tiempo.etiqueta_rango}
            origen={detalleQuery.data.linea_tiempo.origen}
            transcurridoTotalMs={detalleQuery.data.linea_tiempo.transcurrido_total_ms}
            enCurso={
              detalleQuery.data.estado === "corriendo" || detalleQuery.data.estado === "en_cola"
            }
          />
        ) : null}
        <Tarjeta
          titulo={detalleQuery.data ? `Trabajo ${detalleQuery.data.id.slice(0, 8)}` : "Detalle"}
          accion={
            <div className="flex items-center gap-2">
              <Link
                to="/observatorio"
                search={{ pestana: "salud", seccion: "registros" }}
                className="no-underline"
              >
                <Boton variante="secundario" tamano="sm" icono="ScrollText">
                  Ver registros técnicos
                </Boton>
              </Link>
              {trabajoId ? (
                <a
                  href={`/api/v1/trabajos/${encodeURIComponent(trabajoId)}/exportacion`}
                  className="text-xs font-medium text-acento no-underline hover:underline"
                >
                  <Boton variante="fantasma" tamano="sm" icono="Download">
                    Exportar registro
                  </Boton>
                </a>
              ) : null}
            </div>
          }
        >
          <RegistroActividad lineas={lineas} />
        </Tarjeta>
      </div>
    </div>
  );
}
