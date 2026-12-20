import { useEffect, useState, type HTMLAttributes } from "react";
import { cn } from "./cn";
import { clavesFijas } from "./claves";

export interface PropiedadesEsqueleto extends HTMLAttributes<HTMLDivElement> {
  retardoMs?: number;
  className?: string;
}

export function Esqueleto({ retardoMs = 150, className, ...resto }: PropiedadesEsqueleto) {
  const [visible, setVisible] = useState(retardoMs <= 0);

  useEffect(() => {
    if (retardoMs <= 0) {
      setVisible(true);
      return;
    }
    const id = window.setTimeout(() => setVisible(true), retardoMs);
    return () => window.clearTimeout(id);
  }, [retardoMs]);

  if (!visible) return null;

  return (
    <div
      aria-hidden="true"
      className={cn("anim-esqueleto rounded-[var(--radio-sm)] bg-elevado", className)}
      {...resto}
    />
  );
}

/** Con `incrustada` el esqueleto no dibuja caja propia: se usa dentro de una `Tarjeta` que ya es la superficie. */
export function EsqueletoKpi({ incrustada = false }: { incrustada?: boolean }) {
  return (
    <div
      aria-hidden="true"
      className={cn(
        "flex min-h-[112px] flex-col justify-between",
        incrustada
          ? ""
          : "rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie p-[var(--esp-tarjeta)]",
      )}
    >
      <Esqueleto className="h-3 w-24" />
      <Esqueleto className="mt-3 h-6 w-32" />
      <Esqueleto className="mt-2 h-3 w-40" />
    </div>
  );
}

export function EsqueletoTabla({
  filas = 8,
  retardoMs = 150,
  incrustada = false,
}: {
  filas?: number;
  retardoMs?: number;
  incrustada?: boolean;
}) {
  return (
    <div
      aria-hidden="true"
      className={cn(
        "overflow-hidden",
        incrustada ? "" : "rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie",
      )}
    >
      <div
        className={cn(
          "flex h-8 items-center justify-between border-b border-borde",
          incrustada ? "" : "px-[var(--esp-tarjeta)]",
        )}
      >
        <Esqueleto retardoMs={retardoMs} className="h-3 w-24" />
        <Esqueleto retardoMs={retardoMs} className="h-3 w-16" />
        <Esqueleto retardoMs={retardoMs} className="h-3 w-20" />
      </div>
      {clavesFijas("fila", filas).map((clave) => (
        <div
          key={clave}
          className={cn(
            "flex h-[var(--alto-fila)] items-center justify-between border-b border-borde last:border-b-0",
            incrustada ? "" : "px-[var(--esp-tarjeta)]",
          )}
        >
          <Esqueleto retardoMs={retardoMs} className="h-3 w-36" />
          <Esqueleto retardoMs={retardoMs} className="h-3 w-20" />
          <Esqueleto retardoMs={retardoMs} className="h-3 w-24" />
        </div>
      ))}
    </div>
  );
}

export function EsqueletoGrafico({
  retardoMs = 150,
  incrustada = false,
}: {
  retardoMs?: number;
  incrustada?: boolean;
}) {
  return (
    <div
      aria-hidden="true"
      className={cn(
        "flex flex-col gap-4",
        incrustada
          ? ""
          : "rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie p-[var(--esp-tarjeta)]",
      )}
    >
      <Esqueleto retardoMs={retardoMs} className="h-3 w-32" />
      <div className="relative flex h-[280px] flex-col justify-between py-4">
        {clavesFijas("linea", 5).map((clave) => (
          <div key={clave} className="h-px w-full bg-borde" />
        ))}
      </div>
    </div>
  );
}
