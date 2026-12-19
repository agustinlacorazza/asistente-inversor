import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";

export type SuperficieIA = "vision" | "escenarios" | "estudio" | "consulta" | "informe";
export type MotorIA = "gemini" | "claude" | "openai" | "openrouter" | "local";

const MOTORES: readonly string[] = ["gemini", "claude", "openai", "openrouter", "local"];

/** Motor de IA elegido para una pantalla: se recuerda en el servidor, por superficie. */
export function useMotorIA(superficie: SuperficieIA) {
  const qc = useQueryClient();
  const [respaldoExterno, setRespaldoExterno] = useState(false);
  const prefs = useQuery({
    queryKey: ["preferencias"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/preferencias")),
    retry: false,
  });
  const mapa = (prefs.data?.preferencias?.ia_motor_por_superficie ?? {}) as Record<string, string>;
  const crudo = mapa[superficie];
  const motor = crudo && MOTORES.includes(crudo) ? (crudo as MotorIA) : null;

  const guardar = useMutation({
    mutationFn: async (nuevo: MotorIA | null) => {
      const resto = Object.entries(mapa).filter(([k]) => k !== superficie);
      const siguiente: Record<string, string> = Object.fromEntries(resto);
      if (nuevo) siguiente[superficie] = nuevo;
      await api.PUT("/api/v1/preferencias/{preferencia}", {
        params: { path: { preferencia: "ia_motor_por_superficie" } },
        body: { valor: siguiente },
      });
    },
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["preferencias"] }),
  });

  return {
    cargado: !prefs.isLoading,
    motor,
    elegirMotor: (nuevo: MotorIA | null) => {
      setRespaldoExterno(false);
      guardar.mutate(nuevo);
    },
    respaldoExterno,
    setRespaldoExterno,
  };
}
