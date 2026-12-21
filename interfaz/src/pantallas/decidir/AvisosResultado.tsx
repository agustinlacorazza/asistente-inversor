import type { ReactNode } from "react";
import { TEXTOS } from "../../textos";
import { Alerta, Boton } from "../../ui";
import { textoVencimiento, type AvisosResultado as ModeloAvisos } from "./avisos";

const A = TEXTOS.decidir.avisos;

function Aviso({
  tono,
  titulo,
  children,
  accion,
  id,
}: {
  tono: "info" | "cautela";
  titulo: string;
  children?: ReactNode;
  accion?: ReactNode;
  id: string;
}) {
  // Los avisos de resultados se leen en el orden de la página: no son regiones vivas (G23 O6, O7, O8, O11).
  return (
    <Alerta
      variante={tono}
      titulo={titulo}
      accion={accion}
      rol="ninguno"
      datos={{ "data-testid": id }}
    >
      {children}
    </Alerta>
  );
}

/**
 * Los avisos de la revisión del Economista que van debajo de la fila de resultados (G23 O6, O7, O8, O11 y la frase
 * de la liquidez a 3 meses). No son regiones vivas: se leen en el orden de la página.
 */
export function AvisosResultado({
  avisos,
  alGenerarInforme,
}: {
  avisos: ModeloAvisos;
  alGenerarInforme?: () => void;
}) {
  const hay =
    avisos.dolares ||
    avisos.noGarantizado ||
    avisos.paqueteViejoDias !== null ||
    avisos.liquidezAltaTresMeses ||
    avisos.chanceSobreMaximo !== null ||
    avisos.costoRepartidoMeses !== null ||
    avisos.infracciones.length > 0;
  if (!hay) return null;
  return (
    <div className="flex flex-col gap-2" data-testid="avisos-resultado">
      {avisos.infracciones.length > 0 ? (
        <Aviso id="aviso-infraccion" tono="cautela" titulo={A.infraccionTitulo}>
          <ul className="m-0 list-disc pl-5">
            {avisos.infracciones.map((texto) => (
              <li key={texto}>{texto}</li>
            ))}
          </ul>
          <p className="m-0 mt-1">{A.infraccionAyuda}</p>
        </Aviso>
      ) : null}
      {avisos.chanceSobreMaximo !== null ? (
        <Aviso id="aviso-chance-maxima" tono="cautela" titulo={A.chanceMaximaTitulo}>
          {A.chanceMaxima(avisos.chanceSobreMaximo.chance, avisos.chanceSobreMaximo.maximo)}
        </Aviso>
      ) : null}
      {avisos.paqueteViejoDias !== null ? (
        <Aviso
          id="aviso-paquete-viejo"
          tono="cautela"
          titulo={A.paqueteViejoTitulo}
          accion={
            alGenerarInforme ? (
              <Boton variante="secundario" tamano="sm" onClick={alGenerarInforme}>
                {A.paqueteViejoAccion}
              </Boton>
            ) : undefined
          }
        >
          {A.paqueteViejo(avisos.paqueteViejoDias)}
        </Aviso>
      ) : null}
      {avisos.dolares ? (
        <Aviso id="aviso-dolares" tono="info" titulo={A.dolaresTitulo}>
          {A.dolaresCuerpo}
        </Aviso>
      ) : null}
      {avisos.costoRepartidoMeses !== null ? (
        <Aviso id="aviso-costo-repartido" tono="info" titulo={A.costoRepartidoTitulo}>
          {A.costoRepartido(avisos.costoRepartidoMeses)}
        </Aviso>
      ) : null}
      {avisos.noGarantizado ? (
        <Aviso id="aviso-no-garantizado" tono="info" titulo={A.noGarantizadoTitulo}>
          <p className="m-0">{A.noGarantizadoCuerpo}</p>
          {avisos.vencimientos.length > 0 ? (
            <>
              <ul className="m-0 mt-1 list-disc pl-5">
                {avisos.vencimientos.map((e) => (
                  <li key={`${e.ticker}-${e.fecha}-${e.texto}`}>{textoVencimiento(e)}</li>
                ))}
              </ul>
              <p className="m-0 mt-1">{A.alVencer}</p>
            </>
          ) : null}
        </Aviso>
      ) : null}
      {avisos.liquidezAltaTresMeses ? (
        <Aviso
          id="aviso-liquidez-tres-meses"

          tono="info"
          titulo={TEXTOS.decidir.metricas.liquidez.etiqueta}
        >
          {avisos.costoRepartidoMeses === null ? A.liquidezTresMeses : A.liquidezTresMesesRiesgo}
        </Aviso>
      ) : null}
    </div>
  );
}
