import { Link } from "@tanstack/react-router";
import { TEXTOS } from "../textos";
import { Chip, PanelLateral } from "../ui";
import type { EvidenciaItem } from "./TarjetaPropuesta";

export function PanelEvidencia({
  evidencia,
  abierto,
  alCerrar,
}: {
  evidencia: EvidenciaItem | null;
  abierto: boolean;
  alCerrar: () => void;
}) {
  const etiquetaTipo =
    evidencia?.tipo === "eje"
      ? "Eje macroeconómico"
      : evidencia?.tipo === "hecho"
        ? "Hecho validado"
        : evidencia?.tipo === "marca"
          ? "Dato verificado del día"
          : "Evidencia citada";

  return (
    <PanelLateral
      abierto={abierto}
      alCerrar={alCerrar}
      ancho="normal"
      titulo={TEXTOS.decidir.evidenciaTitulo}
      descripcion={evidencia?.id ?? undefined}
    >
      {evidencia ? (
        <div className="flex flex-col gap-4">
          <div className="flex items-center gap-2">
            <Chip tono="info">{etiquetaTipo}</Chip>
            <span className="font-mono text-cuerpo-sm font-semibold text-texto">
              {evidencia.id}
            </span>
          </div>
          <p className="m-0 text-[length:var(--texto-cuerpo)] leading-5 text-texto">
            {evidencia.titulo}
          </p>
          <p className="m-0 text-[length:var(--texto-cuerpo-sm)] text-texto-2">
            Esta cita proviene del catálogo verificable utilizado por el estratega en la última
            corrida. Podés revisar los hechos y fuentes originales en el Observatorio.
          </p>
          <div>
            <Link
              to="/observatorio"
              onClick={alCerrar}
              className="text-[length:var(--texto-cuerpo-sm)] font-medium text-acento no-underline hover:underline"
            >
              {TEXTOS.resumen.abrirObservatorio}
            </Link>
          </div>
        </div>
      ) : null}
    </PanelLateral>
  );
}
