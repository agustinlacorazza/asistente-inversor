import { useId } from "react";
import { Select } from "radix-ui";
import { cn } from "./cn";
import { Icono } from "./Icono";

export interface OpcionSelector {
  valor: string;
  etiqueta: string;
  deshabilitada?: boolean;
}

export interface PropiedadesSelector {
  etiqueta: string;
  valor: string;
  opciones: OpcionSelector[];
  alCambiar: (valor: string) => void;
  marcador?: string;
  tamano?: "sm" | "md";
  disabled?: boolean;
  /** La etiqueta sigue siendo el nombre accesible pero no se ve (un selector dentro de una fila). */
  ocultarEtiqueta?: boolean;
  className?: string;
}

export function Selector({
  etiqueta,
  valor,
  opciones,
  alCambiar,
  marcador = "Elegí una opción",
  tamano = "md",
  disabled = false,
  ocultarEtiqueta = false,
  className,
}: PropiedadesSelector) {
  const labelId = useId();

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      <span
        id={labelId}
        className={
          ocultarEtiqueta
            ? "sr-only"
            : "text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2"
        }
      >
        {etiqueta}
      </span>
      <Select.Root value={valor} onValueChange={alCambiar} disabled={disabled}>
        <Select.Trigger
          aria-labelledby={labelId}
          className={cn(
            "inline-flex w-full items-center justify-between gap-2 rounded-[var(--radio-md)] border border-borde-campo bg-hundido px-3 text-texto transition-colors duration-[var(--dur-rapida)] hover:border-texto-3 cursor-pointer disabled:cursor-not-allowed disabled:border-dashed disabled:bg-transparent disabled:text-texto-3 disabled:hover:border-borde-campo",
            tamano === "sm"
              ? "h-7 text-[length:var(--texto-etiqueta)] leading-[16px]"
              : "h-8 text-[length:var(--texto-cuerpo-sm)] leading-[20px]",
          )}
        >
          <Select.Value placeholder={marcador} />
          <Select.Icon>
            <Icono nombre="ChevronDown" size={14} className="text-texto-3" />
          </Select.Icon>
        </Select.Trigger>
        <Select.Portal>
          <Select.Content
            position="popper"
            sideOffset={4}
            className="anim-popover z-[var(--z-dialogo)] min-w-[var(--radix-select-trigger-width)] overflow-hidden rounded-[var(--radio-md)] border border-borde-fuerte bg-elevado p-1 shadow-[var(--sombra-flotante)]"
          >
            <Select.Viewport>
              {opciones.map((op) => (
                <Select.Item
                  key={op.valor}
                  value={op.valor}
                  disabled={op.deshabilitada}
                  className="relative flex cursor-pointer select-none items-center justify-between gap-2 rounded-[var(--radio-sm)] px-3 py-2 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto outline-none data-[highlighted]:bg-hover-elevado data-[disabled]:opacity-40"
                >
                  <Select.ItemText>{op.etiqueta}</Select.ItemText>
                  <Select.ItemIndicator>
                    <Icono nombre="Check" size={14} className="text-acento" />
                  </Select.ItemIndicator>
                </Select.Item>
              ))}
            </Select.Viewport>
          </Select.Content>
        </Select.Portal>
      </Select.Root>
    </div>
  );
}
