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
  disabled?: boolean;
  className?: string;
}

export function Selector({
  etiqueta,
  valor,
  opciones,
  alCambiar,
  marcador = "Elegí una opción",
  disabled = false,
  className,
}: PropiedadesSelector) {
  const labelId = useId();

  return (
    <div className={cn("flex flex-col gap-1", className)}>
      <span id={labelId} className="text-xs font-medium text-texto-2">
        {etiqueta}
      </span>
      <Select.Root value={valor} onValueChange={alCambiar} disabled={disabled}>
        <Select.Trigger
          aria-labelledby={labelId}
          className="inline-flex h-9 w-full items-center justify-between gap-2 rounded-[var(--radio-md)] border border-borde bg-superficie px-3 text-sm text-texto transition-colors hover:border-borde-fuerte cursor-pointer disabled:opacity-50"
        >
          <Select.Value placeholder={marcador} />
          <Select.Icon>
            <Icono nombre="ChevronDown" size={16} className="text-texto-3" />
          </Select.Icon>
        </Select.Trigger>
        <Select.Portal>
          <Select.Content
            position="popper"
            sideOffset={4}
            className="z-[var(--z-dialogo)] min-w-[var(--radix-select-trigger-width)] overflow-hidden rounded-[var(--radio-md)] border border-borde bg-superficie p-1 shadow-[var(--sombra-2)]"
          >
            <Select.Viewport>
              {opciones.map((op) => (
                <Select.Item
                  key={op.valor}
                  value={op.valor}
                  disabled={op.deshabilitada}
                  className="relative flex cursor-pointer select-none items-center justify-between gap-2 rounded-[var(--radio-sm)] px-2.5 py-1.5 text-sm text-texto outline-none data-[highlighted]:bg-elevado data-[disabled]:opacity-40"
                >
                  <Select.ItemText>{op.etiqueta}</Select.ItemText>
                  <Select.ItemIndicator>
                    <Icono nombre="Check" size={15} className="text-acento" />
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
