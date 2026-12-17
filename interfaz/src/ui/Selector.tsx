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
  className,
}: PropiedadesSelector) {
  const labelId = useId();

  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <span
        id={labelId}
        className="text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2"
      >
        {etiqueta}
      </span>
      <Select.Root value={valor} onValueChange={alCambiar} disabled={disabled}>
        <Select.Trigger
          aria-labelledby={labelId}
          className={cn(
            "inline-flex w-full items-center justify-between gap-2 rounded-[var(--radio-md)] border border-borde-fuerte bg-hundido px-2.5 text-texto transition-colors duration-[var(--dur-rapida)] hover:border-texto-3 cursor-pointer disabled:opacity-50",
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
                  className="relative flex cursor-pointer select-none items-center justify-between gap-2 rounded-[var(--radio-sm)] px-2.5 py-1.5 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto outline-none data-[highlighted]:bg-superficie data-[disabled]:opacity-40"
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
