import type { ReactNode } from "react";
import { TEXTOS } from "../../textos";
import { Boton, cn, Icono, type NombreIcono } from "../../ui";
import { textoVencimiento, type AvisosResultado as ModeloAvisos } from "./avisos";

const A = TEXTOS.decidir.avisos;

function Aviso({
  icono,
  tono,
  titulo,
  children,
  accion,
  id,
}: {
  icono: NombreIcono;
  tono: "info" | "cautela";
  titulo: string;
  children?: ReactNode;
  accion?: ReactNode;
  id: string;
}) {
  return (
    <div
      data-testid={id}
      className={cn(
        "flex items-start gap-3 rounded-[var(--radio-lg)] border px-4 py-3 text-[length:var(--texto-cuerpo-sm)] leading-[20px]",
        tono === "cautela"
          ? "border-cautela-borde bg-cautela-fondo"
          : "border-info-borde bg-info-fondo",
      )}
    >
      <Icono
        nombre={icono}
        size={16}
        className={cn("mt-1 shrink-0", tono === "cautela" ? "text-cautela" : "text-info")}
      />
      <div className="min-w-0 flex-1">
        <p className="m-0 font-semibold text-texto">{titulo}</p>
        <div className="text-texto-2">{children}</div>
      </div>
      {accion ? <div className="shrink-0">{accion}</div> : null}
    </div>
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
    avisos.infracciones.length > 0;
  if (!hay) return null;
  return (
    <div className="flex flex-col gap-2" data-testid="avisos-resultado">
      {avisos.infracciones.length > 0 ? (
        <Aviso
          id="aviso-infraccion"
          icono="TriangleAlert"
          tono="cautela"
          titulo={A.infraccionTitulo}
        >
          <ul className="m-0 list-disc pl-5">
            {avisos.infracciones.map((texto) => (
              <li key={texto}>{texto}</li>
            ))}
          </ul>
          <p className="m-0 mt-1">{A.infraccionAyuda}</p>
        </Aviso>
      ) : null}
      {avisos.paqueteViejoDias !== null ? (
        <Aviso
          id="aviso-paquete-viejo"
          icono="TriangleAlert"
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
        <Aviso id="aviso-dolares" icono="Info" tono="info" titulo={A.dolaresTitulo}>
          {A.dolaresCuerpo}
        </Aviso>
      ) : null}
      {avisos.noGarantizado ? (
        <Aviso id="aviso-no-garantizado" icono="Info" tono="info" titulo={A.noGarantizadoTitulo}>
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
          icono="Info"
          tono="info"
          titulo={TEXTOS.decidir.metricas.liquidez.etiqueta}
        >
          {A.liquidezTresMeses}
        </Aviso>
      ) : null}
    </div>
  );
}
