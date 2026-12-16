import { porcentaje } from "../formato";
import { PALETA_SERIES } from "../graficos";
import { cn } from "../ui";

export interface SegmentoAsignacion {
  clase: string;
  etiqueta?: string;
  peso: number;
}

const ETIQUETAS_CLASE: Record<string, string> = {
  mercado_amplio: "Mercado amplio",
  tecnologia_ia: "Tecnología e IA",
  energia: "Energía",
  refugio: "Refugio",
  cripto: "Cripto",
  acciones_ar: "Acciones AR",
  bonos_usd: "Bonos USD",
  pesos: "Pesos y tasas",
  dolares: "Dólares",
  liquidez: "Liquidez",
};

export function nombreClase(clase: string): string {
  return ETIQUETAS_CLASE[clase] ?? clase.replace(/_/g, " ");
}

export function BarraAsignacion({
  segmentos,
  compacta = false,
  className,
}: {
  segmentos: SegmentoAsignacion[];
  compacta?: boolean;
  className?: string;
}) {
  const activos = segmentos.filter((s) => s.peso > 0.001);
  const total = activos.reduce((acc, s) => acc + s.peso, 0) || 1;

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      <div
        role="img"
        aria-label="Distribución de cartera por clase"
        className={cn(
          "flex w-full gap-1 overflow-hidden rounded-[var(--radio-pill)] bg-hundido p-0.5",
          compacta ? "h-3" : "h-4",
        )}
      >
        {activos.map((s, idx) => {
          const pct = (s.peso / total) * 100;
          const color = PALETA_SERIES[idx % PALETA_SERIES.length] ?? "var(--s1)";
          return (
            <div
              key={s.clase}
              title={`${s.etiqueta ?? nombreClase(s.clase)}: ${porcentaje(s.peso, 1)}`}
              style={{ width: `${pct}%`, backgroundColor: color }}
              className="h-full rounded-[var(--radio-pill)]"
            />
          );
        })}
      </div>

      {!compacta ? (
        <ul className="m-0 grid list-none grid-cols-1 gap-x-4 gap-y-1.5 p-0 text-xs text-texto-2 sm:grid-cols-2">
          {activos.map((s, idx) => {
            const color = PALETA_SERIES[idx % PALETA_SERIES.length] ?? "var(--s1)";
            return (
              <li
                key={s.clase}
                className="flex items-center justify-between gap-2 rounded-[var(--radio-sm)] px-1.5 py-0.5 tabular-nums hover:bg-hundido/60"
              >
                <span className="inline-flex min-w-0 items-center gap-1.5">
                  <span
                    aria-hidden="true"
                    className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: color }}
                  />
                  <span className="truncate">{s.etiqueta ?? nombreClase(s.clase)}</span>
                </span>
                <strong className="shrink-0 font-semibold text-texto">
                  {porcentaje(s.peso, 0)}
                </strong>
              </li>
            );
          })}
        </ul>
      ) : null}
    </div>
  );
}
