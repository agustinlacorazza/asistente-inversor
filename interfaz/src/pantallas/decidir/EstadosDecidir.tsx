import type { ReactNode } from "react";
import { Esqueleto, EsqueletoKpi, clavesFijas } from "../../ui";

/**
 * La pantalla mientras llega el informe: esqueletos con la misma geometría de lo que viene (G27 ZR9), para que al
 * llegar los datos nada se corra: la barra de decisión de 64 px, la línea de contexto, las seis tarjetas en tres
 * columnas y la tabla de compras. El panel de IA no se esquematiza: llega plegado o aparte.
 */
export function CargandoDecidir(): ReactNode {
  return (
    <div className="@container flex flex-col gap-4" aria-busy="true">
      <Esqueleto className="h-[var(--alto-barra)] w-full" />
      <div className="grid grid-cols-1 gap-3 @min-[400px]:grid-cols-2 @min-[600px]:grid-cols-3">
        {clavesFijas("kpi", 6).map((clave) => (
          <EsqueletoKpi key={clave} />
        ))}
      </div>
      <Esqueleto className="h-64 w-full" />
    </div>
  );
}
