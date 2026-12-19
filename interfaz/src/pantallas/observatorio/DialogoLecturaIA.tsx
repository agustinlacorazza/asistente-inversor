import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { api, extraerDatos } from "../../api/cliente";
import { SelectorMotorIA } from "../../dominio/SelectorMotorIA";
import { useMotorIA, type SuperficieIA } from "../../funciones/motorIA";
import { Alerta, Boton, Dialogo } from "../../ui";

export interface PropiedadesDialogoLecturaIA {
  abierto: boolean;
  alCerrar: () => void;
  superficie: Extract<SuperficieIA, "vision" | "escenarios" | "estudio">;
  corridaId?: number;
  alLanzado: (trabajoId: string) => void;
}

const TEXTOS_SUPERFICIE = {
  vision: {
    titulo: "Actualizar la lectura de la IA",
    descripcion:
      "Rehace solo la lectura del Observatorio (noticias por eje, panorama y escenarios). El resto del informe queda como está.",
  },
  estudio: {
    titulo: "Hacer el estudio económico",
    descripcion:
      "Un economista profesional estudia ocho temas (actividad, precios, tasas, tipo de cambio, deuda, mundo, sectores e instrumentos) y los integra con escenarios. Con el modelo local tarda bastante más.",
  },
  escenarios: {
    titulo: "Rehacer los escenarios",
    descripcion:
      "Vuelve a leer las noticias y arma de nuevo los escenarios y las señales. El resto del informe queda como está.",
  },
} as const;

export function DialogoLecturaIA({
  abierto,
  alCerrar,
  superficie,
  corridaId,
  alLanzado,
}: PropiedadesDialogoLecturaIA) {
  const { cargado, motor, elegirMotor, respaldoExterno, setRespaldoExterno } =
    useMotorIA(superficie);
  const [error, setError] = useState<string | null>(null);

  const lanzar = useMutation({
    mutationFn: async () => {
      const comunes = {
        proveedor: motor ?? undefined,
        permitir_respaldo_externo: motor === "local" ? respaldoExterno : false,
      };
      if (superficie === "estudio") {
        return extraerDatos(await api.POST("/api/v1/observatorio/estudio", { body: comunes }));
      }
      return extraerDatos(
        await api.POST("/api/v1/observatorio/lectura", {
          body: { corrida_id: corridaId, ...comunes },
        }),
      );
    },
    onMutate: () => setError(null),
    onSuccess: (resp) => {
      alLanzado(resp.trabajo_id);
      alCerrar();
    },
    onError: (err) =>
      setError(err instanceof Error ? err.message : "No pudimos iniciar la lectura."),
  });

  const textos = TEXTOS_SUPERFICIE[superficie];
  return (
    <Dialogo
      abierto={abierto}
      alCerrar={alCerrar}
      titulo={textos.titulo}
      descripcion={textos.descripcion}
      pie={
        <>
          <Boton variante="secundario" onClick={alCerrar}>
            Cancelar
          </Boton>
          <Boton
            variante="primario"
            icono="Sparkles"
            cargando={lanzar.isPending}
            disabled={!cargado}
            onClick={() => lanzar.mutate()}
          >
            {superficie === "estudio" ? "Hacer el estudio" : "Rehacer lectura"}
          </Boton>
        </>
      }
    >
      <div className="flex flex-col gap-3">
        <SelectorMotorIA
          valor={motor}
          alCambiar={elegirMotor}
          respaldoExterno={respaldoExterno}
          alCambiarRespaldo={setRespaldoExterno}
        />
        {error ? <Alerta variante="peligro">{error}</Alerta> : null}
      </div>
    </Dialogo>
  );
}
