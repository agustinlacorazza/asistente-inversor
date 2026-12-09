import { useNavigate, useParams } from "@tanstack/react-router";
import { Pestanas } from "../../ui";
import { ActualizacionesDatosTab } from "./ActualizacionesDatosTab";
import { AparienciaTab } from "./AparienciaTab";
import { DiagnosticoRespaldosTab } from "./DiagnosticoRespaldosTab";
import { FuentesTab } from "./FuentesTab";
import { IaTab } from "./IaTab";
import { PerfilTab } from "./PerfilTab";

const SECCIONES_VALIDAS = new Set([
  "perfil",
  "ia",
  "fuentes",
  "apariencia",
  "diagnostico",
  "actualizaciones",
]);

export default function Sistema() {
  const navegar = useNavigate();
  const params = useParams({ strict: false }) as { seccion?: string };
  const activa =
    params.seccion && SECCIONES_VALIDAS.has(params.seccion) ? params.seccion : "perfil";

  return (
    <Pestanas
      valor={activa}
      alCambiar={(v) => {
        void navegar({ to: "/sistema/$seccion", params: { seccion: v } });
      }}
      pestanas={[
        { valor: "perfil", etiqueta: "Perfil y brokers", contenido: <PerfilTab /> },
        { valor: "ia", etiqueta: "IA y claves", contenido: <IaTab /> },
        { valor: "fuentes", etiqueta: "Fuentes", contenido: <FuentesTab /> },
        { valor: "apariencia", etiqueta: "Apariencia", contenido: <AparienciaTab /> },
        {
          valor: "diagnostico",
          etiqueta: "Diagnóstico y respaldos",
          contenido: <DiagnosticoRespaldosTab />,
        },
        {
          valor: "actualizaciones",
          etiqueta: "Actualizaciones y datos",
          contenido: <ActualizacionesDatosTab />,
        },
      ]}
    />
  );
}
