import { useNavigate, useSearch } from "@tanstack/react-router";
import { Pestanas } from "../../ui";
import Estrategias from "../Estrategias";
import Historial from "../Historial";
import Planes from "../Planes";
import Proyecciones from "../Proyecciones";

export type PestanaEstrategia = "planes" | "proyecciones" | "reglas" | "seguimiento";

export default function EstrategiaHub() {
  const navegar = useNavigate();
  const search = useSearch({ strict: false }) as {
    pestana?: PestanaEstrategia;
    corrida?: number;
  };
  const activa: PestanaEstrategia = search.pestana ?? "planes";

  return (
    <Pestanas
      valor={activa}
      alCambiar={(v) => {
        void navegar({
          to: "/estrategia",
          search: { pestana: v as PestanaEstrategia },
          replace: true,
        });
      }}
      pestanas={[
        { valor: "planes", etiqueta: "Planes", contenido: <Planes /> },
        { valor: "proyecciones", etiqueta: "Proyecciones", contenido: <Proyecciones /> },
        { valor: "reglas", etiqueta: "Reglas", contenido: <Estrategias /> },
        {
          valor: "seguimiento",
          etiqueta: "Seguimiento",
          contenido: <Historial corridaInicial={search.corrida ?? null} />,
        },
      ]}
    />
  );
}
