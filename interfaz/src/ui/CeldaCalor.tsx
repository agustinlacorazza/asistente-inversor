import { variacion } from "../formato";
import { cn } from "./cn";

export interface PropiedadesCeldaCalor {
  valor: number | null;
  sinSoloColor?: boolean;
  className?: string;
}

export function CeldaCalor({ valor, sinSoloColor = false, className }: PropiedadesCeldaCalor) {
  if (valor === null || !Number.isFinite(valor)) {
    return (
      <span
        className={cn(
          "tabular-nums inline-block rounded-[var(--radio-sm)] px-2 py-0.5 text-xs text-texto-3",
          className,
        )}
      >
        Sin dato
      </span>
    );
  }
  const pos = valor > 0.0005;
  const neg = valor < -0.0005;
  return (
    <span
      className={cn(
        "tabular-nums inline-flex items-center gap-1 rounded-[var(--radio-sm)] border px-2 py-0.5 text-xs font-medium",
        pos
          ? cn(
              "border-positivo-borde bg-positivo-fondo text-positivo",
              sinSoloColor ? "trama-positivo" : "",
            )
          : neg
            ? cn(
                "border-negativo-borde bg-negativo-fondo text-negativo",
                sinSoloColor ? "trama-negativo" : "",
              )
            : "border-neutral-borde bg-neutral-fondo text-neutral",
        className,
      )}
    >
      {variacion(valor)}
    </span>
  );
}
