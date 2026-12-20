import { Alerta, Chip, Tarjeta } from "../ui";
import { SeccionInforme, type SeccionApi } from "./SeccionInforme";

export interface PropiedadesBloqueIA {
  secciones: SeccionApi[];
  proveedor?: string | null;
  costoUsd?: string | null;
  alReintentar?: (sec: SeccionApi["seccion"]) => void;
}

export function BloqueIA({ secciones, proveedor, costoUsd, alReintentar }: PropiedadesBloqueIA) {
  if (secciones.length === 0) {
    return (
      <Alerta variante="info" titulo="Sin análisis con IA">
        Generá el informe sumando IA para ver la lectura contextual y las explicaciones de cada
        sección.
      </Alerta>
    );
  }

  return (
    <Tarjeta
      titulo="Análisis con IA"
      subtitulo="Redacción explicativa sobre datos verificados localmente"
      accion={
        <div className="flex items-center gap-2">
          {proveedor ? <Chip tono="info">{proveedor}</Chip> : null}
          {costoUsd ? <Chip tono="neutral">{`US$ ${costoUsd}`}</Chip> : null}
        </div>
      }
    >
      <div className="flex flex-col gap-4">
        {secciones.map((s) => (
          <SeccionInforme key={s.seccion} seccion={s} alReintentar={alReintentar} incrustada />
        ))}
      </div>
    </Tarjeta>
  );
}
