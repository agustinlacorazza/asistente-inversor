import { Link, useNavigate, useSearch } from "@tanstack/react-router";
import { useUltimoInforme } from "../../funciones/informe";
import { TarjetaMiPlan } from "../../dominio";
import { PanelLateral } from "../../ui";
import DecidirHoy from "../DecidirHoy";
import InformeMes from "../InformeMes";

export default function DecidirHub() {
  const navegar = useNavigate();
  const search = useSearch({ strict: false }) as { panel?: "informe" };
  const ultimoQuery = useUltimoInforme();
  const corridaId = ultimoQuery.data?.corrida;
  const panelAbierto = search.panel === "informe";

  const cerrarPanel = () => {
    void navegar({ to: "/decidir", search: {}, replace: true });
  };

  return (
    <>
      <div className="mb-4">
        <TarjetaMiPlan />
      </div>
      <DecidirHoy
        alAbrirInforme={() => {
          void navegar({ to: "/decidir", search: { panel: "informe" } });
        }}
      />
      <PanelLateral
        abierto={panelAbierto}
        alCerrar={cerrarPanel}
        ancho="amplio"
        titulo="Informe completo"
        descripcion="Lectura completa de la corrida y explicaciones de la IA"
        pie={
          corridaId ? (
            <Link
              to="/decidir/informe/$corrida"
              params={{ corrida: String(corridaId) }}
              onClick={cerrarPanel}
              className="text-[length:var(--texto-cuerpo-sm)] font-medium text-acento no-underline hover:underline"
            >
              Abrir vista de lectura / impresión
            </Link>
          ) : undefined
        }
      >
        <InformeMes />
      </PanelLateral>
    </>
  );
}
