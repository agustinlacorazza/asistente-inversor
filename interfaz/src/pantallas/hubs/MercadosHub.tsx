import { useNavigate, useSearch } from "@tanstack/react-router";
import { Pestanas } from "../../ui";
import Acciones from "../Acciones";
import { PantallaRegion } from "../ArgentinaMundo";
import Bonos from "../Bonos";
import Fondos from "../Fondos";
import Pesos from "../Pesos";

export type PestanaMercados = "argentina" | "mundo" | "acciones" | "bonos" | "pesos" | "fondos";

export default function MercadosHub() {
  const navegar = useNavigate();
  const search = useSearch({ strict: false }) as { pestana?: PestanaMercados };
  const activa: PestanaMercados = search.pestana ?? "argentina";

  return (
    <Pestanas
      valor={activa}
      alCambiar={(v) => {
        void navegar({
          to: "/mercados",
          search: { pestana: v as PestanaMercados },
          replace: true,
        });
      }}
      pestanas={[
        {
          valor: "argentina",
          etiqueta: "Argentina",
          contenido: <PantallaRegion region="argentina" />,
        },
        {
          valor: "mundo",
          etiqueta: "Mundo",
          contenido: <PantallaRegion region="mundo" />,
        },
        { valor: "acciones", etiqueta: "Acciones y CEDEARs", contenido: <Acciones /> },
        { valor: "bonos", etiqueta: "Bonos en dólares", contenido: <Bonos /> },
        { valor: "pesos", etiqueta: "Pesos, CER y ON", contenido: <Pesos /> },
        { valor: "fondos", etiqueta: "Fondos", contenido: <Fondos /> },
      ]}
    />
  );
}
