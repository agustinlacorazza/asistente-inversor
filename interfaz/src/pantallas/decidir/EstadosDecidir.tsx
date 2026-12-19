import type { ReactNode } from "react";
import { Esqueleto, EsqueletoKpi, EsqueletoTabla } from "../../ui";

/** La pantalla mientras llega el informe: esqueletos con la forma de lo que viene. */
export function CargandoDecidir(): ReactNode {
  return (
    <div className="flex flex-col gap-5">
      <Esqueleto className="h-14 w-full" />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <EsqueletoKpi />
        <EsqueletoKpi />
        <EsqueletoKpi />
        <EsqueletoKpi />
      </div>
      <EsqueletoTabla filas={6} />
    </div>
  );
}
