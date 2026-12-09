import { cn } from "./cn";

export interface OpcionSegmentado<T extends string> {
  valor: T;
  etiqueta: string;
}

export interface PropiedadesSegmentado<T extends string> {
  etiqueta: string;
  valor: T;
  opciones: readonly OpcionSegmentado<T>[];
  alCambiar: (valor: T) => void;
  className?: string;
}

export function Segmentado<T extends string>({
  etiqueta,
  valor,
  opciones,
  alCambiar,
  className,
}: PropiedadesSegmentado<T>) {
  return (
    <div
      role="radiogroup"
      aria-label={etiqueta}
      className={cn(
        "inline-flex rounded-[var(--radio-md)] border border-borde bg-hundido p-0.5",
        className,
      )}
    >
      {opciones.map((op) => {
        const activo = op.valor === valor;
        return (
          <button
            key={op.valor}
            type="button"
            role="radio"
            aria-checked={activo}
            onClick={() => alCambiar(op.valor)}
            className={cn(
              "min-h-7 rounded-[calc(var(--radio-md)-2px)] px-2.5 text-xs font-medium transition-colors cursor-pointer",
              activo
                ? "bg-superficie text-texto shadow-[var(--sombra-1)]"
                : "text-texto-2 hover:text-texto",
            )}
          >
            {op.etiqueta}
          </button>
        );
      })}
    </div>
  );
}
