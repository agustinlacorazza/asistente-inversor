import { screen } from "@testing-library/react";
import type userEvent from "@testing-library/user-event";
import { useState } from "react";
import {
  MultiSelector,
  type OpcionMultiSelector,
  type SalidaMultiSelector,
  type ValorMultiSelector,
} from "./index";

export const OPCIONES: OpcionMultiSelector[] = [
  {
    id: "iol",
    etiqueta: "InvertirOnline",
    etiquetaCorta: "IOL",
    descripcion: "Tarifa del 19 dic 2026",
    insignia: "Principal",
  },
  {
    id: "ppi",
    etiqueta: "Portfolio Personal Inversiones",
    etiquetaCorta: "PPI",
    descripcion: "Comisiones cargadas por vos",
  },
  { id: "balanz", etiqueta: "Balanz", descripcion: "Sin tarifa cargada" },
  { id: "bull", etiqueta: "Bull Market Brokers", etiquetaCorta: "Bull" },
  { id: "cocos", etiqueta: "Cocos Capital", etiquetaCorta: "Cocos" },
  { id: "ieb", etiqueta: "Invertir en Bolsa", etiquetaCorta: "IEB" },
];

export function Montaje({
  inicial = "todos",
  alCambiar,
  extra,
}: {
  inicial?: ValorMultiSelector;
  alCambiar?: (v: SalidaMultiSelector) => void;
  extra?: Partial<React.ComponentProps<typeof MultiSelector>>;
}) {
  const [valor, setValor] = useState<ValorMultiSelector>(inicial);
  return (
    <div>
      <input aria-label="Antes" />
      <MultiSelector
        etiqueta="Brokers"
        opciones={OPCIONES}
        valor={valor}
        alCambiar={(v) => {
          setValor(v);
          alCambiar?.(v);
        }}
        {...extra}
      />
      <input aria-label="Aporte" />
    </div>
  );
}

export const disparador = (nombre: string | RegExp) => screen.getByRole("button", { name: nombre });
export const casilla = (nombre: string | RegExp) => screen.getByRole("checkbox", { name: nombre });

export async function abrir(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("button", { name: /^Brokers:/ }));
  return screen.findByRole("dialog", { name: "Elegir brokers" });
}
