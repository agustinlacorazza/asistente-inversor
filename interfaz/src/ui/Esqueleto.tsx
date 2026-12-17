import { useEffect, useState, type HTMLAttributes } from "react";
import { cn } from "./cn";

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

export function EsqueletoKpi() {
  return (
    <div
      aria-hidden="true"
      className="flex min-h-[112px] flex-col justify-between rounded-[var(--radio-lg)] border border-borde bg-superficie p-5"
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
}: {
  filas?: number;
  retardoMs?: number;
}) {
  return (
    <div
      aria-hidden="true"
      className="overflow-hidden rounded-[var(--radio-lg)] border border-borde bg-superficie"
    >
      <div className="flex h-8 items-center justify-between border-b border-borde px-5">
        <Esqueleto retardoMs={retardoMs} className="h-3 w-24" />
        <Esqueleto retardoMs={retardoMs} className="h-3 w-16" />
        <Esqueleto retardoMs={retardoMs} className="h-3 w-20" />
      </div>
      {Array.from({ length: filas }, (_, idx) => (
        <div
          key={idx}
          className="flex h-10 items-center justify-between border-b border-borde px-5 last:border-b-0"
        >
          <Esqueleto retardoMs={retardoMs} className="h-3 w-36" />
          <Esqueleto retardoMs={retardoMs} className="h-3 w-20" />
          <Esqueleto retardoMs={retardoMs} className="h-3 w-24" />
        </div>
      ))}
    </div>
  );
}

export function EsqueletoGrafico({ retardoMs = 150 }: { retardoMs?: number }) {
  return (
    <div
      aria-hidden="true"
      className="flex flex-col gap-4 rounded-[var(--radio-lg)] border border-borde bg-superficie p-5"
    >
      <Esqueleto retardoMs={retardoMs} className="h-3 w-32" />
      <div className="relative flex h-[280px] flex-col justify-between py-4">
        {Array.from({ length: 5 }, (_, i) => (
          <div key={i} className="h-px w-full bg-borde" />
        ))}
      </div>
    </div>
  );
}
