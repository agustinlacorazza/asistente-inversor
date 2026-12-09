import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, extraerDatos } from "../../api/cliente";
import { fechaCorta } from "../../formato";
import { avisar, Boton, Chip, Esqueleto, EstadoError, Tarjeta } from "../../ui";

export function DiagnosticoRespaldosTab() {
  const qc = useQueryClient();
  const diagQuery = useQuery({
    queryKey: ["sistema", "diagnostico"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/sistema/diagnostico")),
  });

  const crearCopia = useMutation({
    mutationFn: async () => extraerDatos(await api.POST("/api/v1/sistema/respaldo")),
    onSuccess: (res) => {
      void qc.invalidateQueries({ queryKey: ["sistema"] });
      avisar.exito(`Copia guardada: ${res.archivo}`);
    },
    onError: (err) =>
      avisar.error(err instanceof Error ? err.message : "No pudimos crear la copia."),
  });

  if (diagQuery.isLoading) return <Esqueleto className="h-48 w-full" />;
  if (diagQuery.isError)
    return <EstadoError error={diagQuery.error} alReintentar={() => void diagQuery.refetch()} />;

  const d = diagQuery.data;
  if (!d) return null;

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Diagnóstico del sistema"
        accion={
          <Chip tono={d.cadena_auditoria_ok ? "positivo" : "negativo"} conIcono>
            {d.cadena_auditoria_ok ? "Auditoría íntegra" : "Revisar cadena"}
          </Chip>
        }
      >
        <dl className="m-0 grid grid-cols-2 gap-y-2 text-sm">
          <dt className="text-texto-2">Versión</dt>
          <dd className="m-0 text-right font-medium">{d.version}</dd>
          <dt className="text-texto-2">Modo</dt>
          <dd className="m-0 text-right">{d.modo}</dd>
          <dt className="text-texto-2">Esquema de base</dt>
          <dd className="tabular-nums m-0 text-right">{`v${d.version_esquema}`}</dd>
          <dt className="text-texto-2">Corridas guardadas</dt>
          <dd className="tabular-nums m-0 text-right">{String(d.corridas_guardadas)}</dd>
          <dt className="text-texto-2">Planes guardados</dt>
          <dd className="tabular-nums m-0 text-right">{String(d.planes_guardados)}</dd>
        </dl>
      </Tarjeta>

      <Tarjeta
        titulo="Respaldos de la base local"
        subtitulo="Copias de seguridad antes de cambios importantes o actualizaciones"
        accion={
          <Boton
            variante="primario"
            tamano="sm"
            cargando={crearCopia.isPending}
            onClick={() => crearCopia.mutate()}
          >
            Hacer copia ahora
          </Boton>
        }
      >
        <p className="m-0 text-xs text-texto-2">
          {crearCopia.data
            ? `Última copia hecha recién: ${crearCopia.data.archivo} (${fechaCorta(crearCopia.data.momento)})`
            : "Usá Hacer copia ahora para guardar una instantánea fechada de tus datos."}
        </p>
      </Tarjeta>
    </div>
  );
}
