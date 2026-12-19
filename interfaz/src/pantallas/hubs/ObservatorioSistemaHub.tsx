import { useNavigate, useSearch } from "@tanstack/react-router";
import { Pestanas, Segmentado } from "../../ui";
import Actividad from "../Actividad";
import Observatorio from "../Observatorio";
import Registros from "../Registros";
import Sistema from "../sistema/Sistema";

export type PestanaObservatorioHub =
  "hoy" | "vision" | "senales" | "estudio" | "agenda" | "fuentes" | "salud" | "configuracion";

export default function ObservatorioSistemaHub() {
  const navegar = useNavigate();
  const search = useSearch({ strict: false }) as {
    pestana?: PestanaObservatorioHub;
    seccion?: string;
    trabajo?: string;
  };
  const activa: PestanaObservatorioHub = search.pestana ?? "hoy";
  const subSalud = search.seccion === "registros" ? "registros" : "trabajos";

  const cambiarPestana = (v: string) => {
    void navegar({
      to: "/observatorio",
      search: { pestana: v as PestanaObservatorioHub },
      replace: true,
    });
  };

  return (
    <Pestanas
      valor={activa}
      alCambiar={cambiarPestana}
      pestanas={[
        {
          valor: "hoy",
          etiqueta: "Hoy",
          contenido: <Observatorio pestana="hoy" ocultarBarraPestanas />,
        },
        {
          valor: "vision",
          etiqueta: "Visión",
          contenido: <Observatorio pestana="vision" ocultarBarraPestanas />,
        },
        {
          valor: "senales",
          etiqueta: "Señales",
          contenido: <Observatorio pestana="escenarios" ocultarBarraPestanas />,
        },
        {
          valor: "estudio",
          etiqueta: "Estudio",
          contenido: <Observatorio pestana="estudio" ocultarBarraPestanas />,
        },
        {
          valor: "agenda",
          etiqueta: "Agenda",
          contenido: <Observatorio pestana="agenda" ocultarBarraPestanas />,
        },
        {
          valor: "fuentes",
          etiqueta: "Fuentes",
          contenido: <Observatorio pestana="fuentes" ocultarBarraPestanas />,
        },
        {
          valor: "salud",
          etiqueta: "Salud",
          contenido: (
            <div className="flex flex-col gap-5">
              <div className="flex flex-wrap items-center gap-2">
                <Segmentado
                  etiqueta="Vista de salud"
                  valor={subSalud}
                  alCambiar={(v) => {
                    void navegar({
                      to: "/observatorio",
                      search: { pestana: "salud", seccion: v },
                      replace: true,
                    });
                  }}
                  opciones={[
                    { valor: "trabajos", etiqueta: "Trabajos" },
                    { valor: "registros", etiqueta: "Registros" },
                  ]}
                />
              </div>
              {subSalud === "registros" ? (
                <Registros />
              ) : (
                <Actividad trabajoInicial={search.trabajo ?? null} />
              )}
            </div>
          ),
        },
        {
          valor: "configuracion",
          etiqueta: "Configuración",
          contenido: (
            <Sistema
              modoHub
              seccion={search.seccion}
              alCambiarSeccion={(s) => {
                void navegar({
                  to: "/observatorio",
                  search: { pestana: "configuracion", seccion: s },
                  replace: true,
                });
              }}
            />
          ),
        },
      ]}
    />
  );
}
