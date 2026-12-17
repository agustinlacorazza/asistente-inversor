import { useMonedaVista } from "../funciones/moneda";
import type { MonedaVista } from "../funciones/preferencias";
import { Segmentado } from "../ui";

export function SelectorMoneda({ className }: { className?: string }) {
  const { moneda, cambiarMoneda } = useMonedaVista();

  return (
    <Segmentado
      etiqueta="Moneda de visualización"
      tamano="sm"
      valor={moneda}
      alCambiar={(v) => cambiarMoneda(v as MonedaVista)}
      className={className}
      opciones={[
        { valor: "ARS", etiqueta: "ARS" },
        { valor: "USD", etiqueta: "USD" },
        { valor: "ARS_REAL", etiqueta: "ARS reales" },
      ]}
    />
  );
}
