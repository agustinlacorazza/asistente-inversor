import { useNavigate, useParams } from "@tanstack/react-router";
import { Pestanas, Segmentado } from "../../ui";
import { ActualizacionesDatosTab } from "./ActualizacionesDatosTab";
import { AparienciaTab } from "./AparienciaTab";
import { DiagnosticoRespaldosTab } from "./DiagnosticoRespaldosTab";
import { FuentesTab } from "./FuentesTab";
import { IaTab } from "./IaTab";
import { PerfilTab } from "./PerfilTab";

export const SECCIONES_SISTEMA = new Set([
  "perfil",
  "ia",
  "fuentes",
  "apariencia",
  "diagnostico",
  "actualizaciones",
]);

export interface PropiedadesSistema {
  seccion?: string;
  alCambiarSeccion?: (s: string) => void;
  modoHub?: boolean;
}

export default function Sistema({
  seccion,
  alCambiarSeccion,
  modoHub = false,
}: PropiedadesSistema = {}) {
  const navegar = useNavigate();
  const params = useParams({ strict: false }) as { seccion?: string };
  const candidato = seccion ?? params.seccion;
  const activa = candidato && SECCIONES_SISTEMA.has(candidato) ? candidato : "perfil";

  const cambiar = (v: string) => {
    if (alCambiarSeccion) {
      alCambiarSeccion(v);
      return;
    }
    void navegar({ to: "/observatorio", search: { pestana: "configuracion", seccion: v } });
  };

  const pestanas = [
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
  ];

  if (modoHub) {
    const actual = pestanas.find((p) => p.valor === activa) ?? pestanas[0];
    if (!actual) return null;
    return (
      <div className="flex flex-col gap-5">
        <div className="flex flex-wrap items-center gap-2">
          <Segmentado
            etiqueta="Sección de configuración"
            valor={actual.valor}
            alCambiar={cambiar}
            opciones={pestanas.map((p) => ({ valor: p.valor, etiqueta: p.etiqueta }))}
          />
        </div>
        <div>{actual.contenido}</div>
      </div>
    );
  }

  return <Pestanas valor={activa} alCambiar={cambiar} pestanas={pestanas} />;
}
