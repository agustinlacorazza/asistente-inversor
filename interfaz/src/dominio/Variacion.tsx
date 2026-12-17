import { pp, variacion } from "../formato";
import { cn, Icono } from "../ui";

export interface PropiedadesVariacion {
  valor: number | null | undefined;
  modo?: "porcentaje" | "pp";
  sinSoloColor?: boolean;
  className?: string;
}

export function Variacion({
  valor,
  modo = "porcentaje",
  sinSoloColor = false,
  className,
}: PropiedadesVariacion) {
  if (valor === null || valor === undefined || !Number.isFinite(valor)) {
    return <span className={cn("tabular-nums text-xs text-texto-3", className)}>Sin dato</span>;
  }

  const positivo = valor > 0.0005;
  const negativo = valor < -0.0005;
  const texto = modo === "pp" ? pp(valor) : variacion(valor);

  return (
    <span
      className={cn(
        "tabular-nums inline-flex items-center gap-0.5 rounded-[var(--radio-sm)] px-1.5 py-0.5 text-xs font-medium",
        positivo
          ? cn("text-positivo bg-positivo-fondo/70", sinSoloColor ? "trama-positivo" : "")
          : negativo
            ? cn("text-negativo bg-negativo-fondo/70", sinSoloColor ? "trama-negativo" : "")
            : "text-texto-2 bg-neutral-fondo",
        className,
      )}
    >
      {positivo ? (
        <Icono nombre="ArrowUpRight" size={13} />
      ) : negativo ? (
        <Icono nombre="ArrowDownRight" size={13} />
      ) : null}
      <span>{texto}</span>
    </span>
  );
}
