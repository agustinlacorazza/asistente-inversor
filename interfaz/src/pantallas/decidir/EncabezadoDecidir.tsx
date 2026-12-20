import type { ReactNode } from "react";
import { fechaCorta } from "../../formato";
import { TEXTOS } from "../../textos";
import { Boton, Chip, EncabezadoPagina } from "../../ui";
import type { useDatosDecidir } from "./useDatosDecidir";

type Informe = ReturnType<typeof useDatosDecidir>["inf"];

/** El encabezado de «Decidir hoy»: título, corrida o aprobación con su fecha, y las acciones del informe. */
export function EncabezadoDecidir({
  inf,
  alAbrirInforme,
  alGenerarInforme,
}: {
  inf: Informe;
  alAbrirInforme?: () => void;
  alGenerarInforme: () => void;
}): ReactNode {
  return (
    <EncabezadoPagina
      titulo={TEXTOS.decidir.titulo}
      className="mb-0"
      meta={
        inf ? (
          <span className="flex flex-wrap items-center gap-2 text-[length:var(--texto-cuerpo-sm)] text-texto-2">
            {inf.aprobada ? (
              <Chip tono="positivo">{`Aprobada el ${fechaCorta(inf.aprobada)}`}</Chip>
            ) : (
              <Chip tono="info" conIcono>{`Corrida #${inf.corrida}`}</Chip>
            )}
            <span>{fechaCorta(inf.fecha)}</span>
          </span>
        ) : undefined
      }
      acciones={
        inf ? (
          <div className="flex flex-wrap items-center gap-2">
            {alAbrirInforme ? (
              <Boton variante="secundario" tamano="sm" onClick={alAbrirInforme}>
                {TEXTOS.decidir.verInforme}
              </Boton>
            ) : null}
            <Boton variante="fantasma" tamano="sm" onClick={alGenerarInforme}>
              {TEXTOS.decidir.generarInforme}
            </Boton>
          </div>
        ) : undefined
      }
    />
  );
}
