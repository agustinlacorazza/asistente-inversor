import type { ReactNode } from "react";
import { TEXTOS } from "../../textos";
import { Boton, EstadoVacio } from "../../ui";
import { PanelGenerarInforme } from "../PanelGenerarInforme";

/** «Decidir hoy» sin ningún informe todavía: invita a generar el primero. */
export function SinInformeDecidir({
  encabezado,
  panelAbierto,
  alAbrirPanel,
  alCerrarPanel,
}: {
  encabezado: ReactNode;
  panelAbierto: boolean;
  alAbrirPanel: () => void;
  alCerrarPanel: () => void;
}): ReactNode {
  return (
    <>
      {encabezado}
      <EstadoVacio
        icono="Sparkles"
        titulo={TEXTOS.vacios.resumenTitulo}
        descripcion={TEXTOS.vacios.resumenDesc}
        accion={
          <Boton variante="primario" onClick={alAbrirPanel}>
            {TEXTOS.vacios.resumenAccion}
          </Boton>
        }
      />
      <PanelGenerarInforme abierto={panelAbierto} alCerrar={alCerrarPanel} corridaActualId={null} />
    </>
  );
}
