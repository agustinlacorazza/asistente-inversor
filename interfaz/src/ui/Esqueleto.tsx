import { cn } from "./cn";

export interface PropiedadesEsqueleto {
  className?: string;
}

export function Esqueleto({ className }: PropiedadesEsqueleto) {
  return (
    <div
      aria-hidden="true"
      className={cn("animate-pulse rounded-[var(--radio-sm)] bg-elevado", className)}
    />
  );
}
