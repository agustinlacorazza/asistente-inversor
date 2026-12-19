import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, extraerDatos } from "../../api/cliente";
import type { InformeApi } from "../../funciones/informe";
import type { SeccionApi } from "../../dominio";
import { avisar } from "../../ui";

/** Reintentar una sección del análisis de la IA que falló. */
export function useReintentoSeccion(inf: InformeApi | null | undefined, version: number | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (seccion: SeccionApi["seccion"]) => {
      if (!inf || version === null) return;
      return extraerDatos(
        await api.POST(
          "/api/v1/informes/{corrida_id}/analisis/{version}/secciones/{seccion}/reintento",
          { params: { path: { corrida_id: inf.corrida, version, seccion } } },
        ),
      );
    },
    onSuccess: () => {
      avisar.exito("Sección reintentada.");
      void qc.invalidateQueries({ queryKey: ["analisis"] });
    },
  });
}
