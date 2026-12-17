import { useNavigate, useSearch } from "@tanstack/react-router";
import { Pestanas } from "../../ui";
import Cartera from "../Cartera";
import CostosBrokers from "../CostosBrokers";
import Ordenes from "../cartera/Ordenes";

export type PestanaCartera = "tenencias" | "costos" | "ordenes";

export default function CarteraHub() {
  const navegar = useNavigate();
  const search = useSearch({ strict: false }) as { pestana?: PestanaCartera };
  const activa: PestanaCartera = search.pestana ?? "tenencias";

  return (
    <Pestanas
      valor={activa}
      alCambiar={(v) => {
        void navegar({
          to: "/cartera",
          search: { pestana: v as PestanaCartera },
          replace: true,
        });
      }}
      pestanas={[
        { valor: "tenencias", etiqueta: "Tenencias", contenido: <Cartera /> },
        { valor: "costos", etiqueta: "Costos", contenido: <CostosBrokers /> },
        {
          valor: "ordenes",
          etiqueta: "Órdenes",
          contenido: <Ordenes />,
        },
      ]}
    />
  );
}
