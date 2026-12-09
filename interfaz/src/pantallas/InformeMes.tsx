import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams } from "@tanstack/react-router";
import { api, extraerDatos } from "../api/cliente";
import { SeccionInforme, type SeccionApi } from "../dominio";
import { fechaCorta } from "../formato";
import { useAnalisisInforme, useInformePorId, useUltimoInforme } from "../funciones/informe";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import { Alerta, avisar, Boton, Chip, Esqueleto, EstadoError, EstadoVacio, Tarjeta } from "../ui";

export default function InformeMes() {
  const qc = useQueryClient();
  const params = useParams({ strict: false }) as { corrida?: string };
  const corridaParam = params.corrida ? Number(params.corrida) : null;

  const infUltimo = useUltimoInforme();
  const infEspecifico = useInformePorId(corridaParam);
  const infQuery = corridaParam !== null ? infEspecifico : infUltimo;
  const inf = infQuery.data;

  const analisisQuery = useAnalisisInforme(inf?.corrida ?? null, inf?.analisis?.version ?? null);
  const { lanzarAnalisisIA } = useTrabajoEnCurso();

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

  if (infQuery.isLoading) {
    return <Esqueleto className="h-80 w-full" />;
  }
  if (infQuery.isError) {
    return <EstadoError error={infQuery.error} alReintentar={() => void infQuery.refetch()} />;
  }
  if (!inf) {
    return (
      <EstadoVacio
        titulo="Todavía no hay un informe"
        descripcion="Generá un informe desde Resumen actual para leer las secciones completas."
      />
    );
  }

  const secciones = analisisQuery.data?.secciones ?? [];

  return (
    <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
      <aside className="lg:sticky lg:top-20 lg:w-52 shrink-0">
        <Tarjeta titulo="Secciones">
          <ul className="m-0 flex list-none flex-col gap-1.5 p-0 text-xs">
            {secciones.length > 0 ? (
              secciones.map((s) => (
                <li key={s.seccion} className="flex items-center justify-between gap-2">
                  <a href={`#sec-${s.seccion}`} className="text-texto no-underline hover:underline">
                    {s.seccion.replace("_", " ")}
                  </a>
                  <Chip
                    tono={
                      s.estado === "lista"
                        ? "positivo"
                        : s.estado === "fallida"
                          ? "negativo"
                          : "neutral"
                    }
                  >
                    {s.estado}
                  </Chip>
                </li>
              ))
            ) : (
              <li className="text-texto-3">Sin análisis con IA aún.</li>
            )}
          </ul>
          <div className="mt-3 flex flex-col gap-2">
            <a
              href={inf.enlaces.md}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs font-medium text-acento no-underline hover:underline"
            >
              Descargar Markdown
            </a>
            <Boton
              variante="secundario"
              tamano="sm"
              icono="Sparkles"
              onClick={() => void lanzarAnalisisIA(inf.corrida, { forzar: true })}
            >
              Generar análisis IA
            </Boton>
          </div>
        </Tarjeta>
      </aside>

      <div className="mx-auto flex w-full max-w-[720px] flex-1 flex-col gap-4">
        <Tarjeta
          titulo={`Informe #${inf.corrida} · ${fechaCorta(inf.fecha)}`}
          subtitulo={`Versión ${inf.version} · Variante activa: ${inf.variante_elegida}`}
        >
          {inf.resumen.length > 0 ? (
            <ul className="m-0 list-disc pl-5 text-[15px] leading-[1.6] text-texto">
              {inf.resumen.map((linea, i) => (
                <li key={i}>{linea}</li>
              ))}
            </ul>
          ) : (
            <Alerta variante="info">Resumen determinista disponible arriba.</Alerta>
          )}
        </Tarjeta>

        {secciones.map((s) => (
          <div key={s.seccion} id={`sec-${s.seccion}`}>
            <SeccionInforme seccion={s} alReintentar={(sec) => reintentarSeccion.mutate(sec)} />
          </div>
        ))}
      </div>
    </div>
  );
}
