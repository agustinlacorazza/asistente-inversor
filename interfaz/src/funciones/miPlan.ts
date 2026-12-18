import { useQuery } from "@tanstack/react-query";
import { api, extraerDatos } from "../api/cliente";

export type EstadoMiPlan = "en_curso" | "para_revisar" | "terminado_gano" | "terminado_no_gano";

export interface MesMiPlan {
  mes: string;
  r_pesos: number;
  inflacion: number;
  fuente_inflacion: "indec" | "estimada";
  real: number;
}

export interface TarjetaMiPlanApi {
  plan_id: number;
  perfil: string;
  horizonte: number;
  desde: string;
  hasta: string;
  monto: number;
  estado: EstadoMiPlan;
  meses: MesMiPlan[];
  meses_total: number;
  meses_ganados: number;
  acumulado_real: number;
  avance: number;
  esperado: number | null;
  esperado_a_la_fecha: number | null;
  p10: number | null;
  p90: number | null;
  revisar: string[];
}

export function useMiPlan() {
  return useQuery({
    queryKey: ["mi-plan"],
    queryFn: async () => {
      const datos = extraerDatos(await api.GET("/api/v1/mi-plan"));
      return datos.tarjetas as unknown as TarjetaMiPlanApi[];
    },
  });
}
