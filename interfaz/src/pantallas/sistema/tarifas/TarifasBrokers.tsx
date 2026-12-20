import { useState } from "react";
import { ErrorApi } from "../../../api/errores";
import { TEXTOS } from "../../../textos";
import { TarifasBrokersVista } from "./TarifasBrokersVista";
import type { ResultadoLecturaTarifa, TarifarioBroker } from "./tipos";
import { useActualizarTarifas, useConfirmarTarifa, useTarifarios } from "./useTarifarios";

const T = TEXTOS.tarifas;

/**
 * «Tarifas de brokers» en Configuración → Perfil y brokers (G25): qué tarifa se usa de cada broker, de qué día es y
 * qué avisos tiene. «Actualizar tarifas» es síncrono: mientras busca el botón dice «Buscando…» y el resultado se
 * cuenta en línea. Lo que cambia mucho se retiene hasta que la persona lo confirma.
 */
export function TarifasBrokers() {
  const consulta = useTarifarios();
  const actualizar = useActualizarTarifas();
  const confirmar = useConfirmarTarifa();
  const [resultados, setResultados] = useState<ResultadoLecturaTarifa[] | null>(null);
  const [confirmado, setConfirmado] = useState<string | null>(null);
  const [errorTexto, setErrorTexto] = useState<string | null>(null);
  const [confirmandoId, setConfirmandoId] = useState<string | null>(null);

  const brokers = consulta.data?.brokers ?? [];
  const sinLegibles = consulta.isSuccess && !brokers.some((b) => b.legible);

  const alActualizar = () => {
    setResultados(null);
    setConfirmado(null);
    setErrorTexto(null);
    actualizar.mutate(undefined, {
      onSuccess: (res) => setResultados(res.resultados),
      onError: () => setErrorTexto(T.errorActualizar),
    });
  };

  const alConfirmar = (b: TarifarioBroker) => {
    setResultados(null);
    setConfirmado(null);
    setErrorTexto(null);
    setConfirmandoId(b.broker);
    confirmar.mutate(b.broker, {
      onSuccess: () => setConfirmado(T.retenida.confirmada(b.nombre)),
      onError: (err) => {
        if (err instanceof ErrorApi && err.status === 409) {
          setConfirmado(T.yaNoHayNada(b.nombre));
          void consulta.refetch();
        } else {
          setErrorTexto(T.errorConfirmar(b.nombre));
        }
      },
      onSettled: () => setConfirmandoId(null),
    });
  };

  return (
    <TarifasBrokersVista
      brokers={brokers}
      cargando={consulta.isLoading}
      error={consulta.isError ? consulta.error : null}
      buscando={actualizar.isPending}
      resultados={resultados}
      confirmado={confirmado}
      errorTexto={errorTexto}
      confirmandoId={confirmandoId}
      sinLegibles={sinLegibles}
      alActualizar={alActualizar}
      alConfirmar={alConfirmar}
      alReintentar={() => void consulta.refetch()}
    />
  );
}
