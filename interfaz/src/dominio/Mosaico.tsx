import { Chispa } from "../graficos";
import { lineaDeProcedencia } from "../formato/procedencia";
import { cn, Tarjeta } from "../ui";
import { Cifra, type FormatoCifra, type Procedencia } from "./Cifra";
import { LineaProcedencia } from "./LineaProcedencia";
import { Variacion } from "./Variacion";

export interface PropiedadesMosaico {
  etiqueta: string;
  valor: number | string | null | undefined;
  formato?: FormatoCifra;
  decimales?: number;
  unidad?: string;
  variacion?: number | null;
  modoVariacion?: "porcentaje" | "pp";
  serieChispa?: number[];
  /** Obligatoria: sin ella no compila. `null` dice «sin dato» a la vista. */
  procedencia: Procedencia | null;
  nota?: string;
  className?: string;
}

export function Mosaico({
  etiqueta,
  valor,
  formato = "numero",
  decimales = 2,
  unidad,
  variacion = null,
  modoVariacion = "porcentaje",
  serieChispa,
  procedencia,
  nota,
  className,
}: PropiedadesMosaico) {
  return (
    <Tarjeta
      superficie="metrica"
      datos={{ "data-metrica-card": "" }}
      className={cn("flex flex-col justify-between gap-2 hover:border-borde-fuerte", className)}
    >
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-medium text-texto-2">{etiqueta}</span>
        {variacion !== null ? <Variacion valor={variacion} modo={modoVariacion} /> : null}
      </div>

      <div className="flex items-end justify-between gap-2">
        <Cifra
          etiqueta={etiqueta}
          valor={valor}
          formato={formato}
          decimales={decimales}
          unidad={unidad}
          procedencia={procedencia}
          className="text-kpi font-semibold tracking-tight"
        />
        {serieChispa && serieChispa.length >= 2 ? (
          <Chispa
            valores={serieChispa}
            etiqueta={`Tendencia de ${etiqueta}`}
            positivo={(variacion ?? 0) >= 0}
          />
        ) : null}
      </div>

      {nota ? <p className="m-0 text-xs text-texto-3">{nota}</p> : null}
      <LineaProcedencia texto={lineaDeProcedencia(procedencia)} />
    </Tarjeta>
  );
}
