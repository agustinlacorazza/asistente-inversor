import { useId, type ReactNode } from "react";
import { Checkbox, RadioGroup, Switch } from "radix-ui";
import { cn } from "./cn";
import { Icono } from "./Icono";

export interface PropiedadesInterruptor {
  etiqueta: string;
  descripcion?: string;
  activo: boolean;
  alCambiar: (activo: boolean) => void;
  disabled?: boolean;
}

export function Interruptor({
  etiqueta,
  descripcion,
  activo,
  alCambiar,
  disabled = false,
}: PropiedadesInterruptor) {
  const id = useId();
  return (
    <div className="flex items-start justify-between gap-3">
      <div className="flex flex-col">
        <label htmlFor={id} className="text-sm font-medium text-texto cursor-pointer">
          {etiqueta}
        </label>
        {descripcion ? <span className="text-xs text-texto-3">{descripcion}</span> : null}
      </div>
      <Switch.Root
        id={id}
        checked={activo}
        onCheckedChange={alCambiar}
        disabled={disabled}
        className="relative h-6 w-11 shrink-0 cursor-pointer rounded-full border border-borde bg-hundido transition-colors data-[state=checked]:border-primario-fondo data-[state=checked]:bg-primario-fondo disabled:opacity-50"
      >
        <Switch.Thumb className="block h-5 w-5 translate-x-0.5 rounded-full bg-superficie shadow-[var(--sombra-1)] transition-transform data-[state=checked]:translate-x-5" />
      </Switch.Root>
    </div>
  );
}

export interface PropiedadesCasilla {
  etiqueta: string;
  marcada: boolean;
  alCambiar: (marcada: boolean) => void;
  disabled?: boolean;
}

export function Casilla({ etiqueta, marcada, alCambiar, disabled = false }: PropiedadesCasilla) {
  const id = useId();
  return (
    <div className="inline-flex items-center gap-2 min-h-6">
      <Checkbox.Root
        id={id}
        checked={marcada}
        onCheckedChange={(v) => alCambiar(Boolean(v))}
        disabled={disabled}
        className="flex h-5 w-5 items-center justify-center rounded-[var(--radio-sm)] border border-borde-fuerte bg-superficie text-primario-texto transition-colors data-[state=checked]:border-primario-fondo data-[state=checked]:bg-primario-fondo cursor-pointer"
      >
        <Checkbox.Indicator>
          <Icono nombre="Check" size={14} />
        </Checkbox.Indicator>
      </Checkbox.Root>
      <label htmlFor={id} className="text-sm text-texto cursor-pointer select-none">
        {etiqueta}
      </label>
    </div>
  );
}

export interface OpcionRadio {
  valor: string;
  etiqueta: string;
  descripcion?: string;
}

export interface PropiedadesRadio {
  etiqueta: string;
  valor: string;
  opciones: OpcionRadio[];
  alCambiar: (valor: string) => void;
  comoTarjetas?: boolean;
}

export function Radio({
  etiqueta,
  valor,
  opciones,
  alCambiar,
  comoTarjetas = false,
}: PropiedadesRadio) {
  return (
    <RadioGroup.Root
      aria-label={etiqueta}
      value={valor}
      onValueChange={alCambiar}
      className={cn(comoTarjetas ? "grid gap-2 sm:grid-cols-2" : "flex flex-col gap-2")}
    >
      {opciones.map((op) => {
        const seleccionada = valor === op.valor;
        return (
          <label
            key={op.valor}
            className={cn(
              "flex items-start gap-2.5 cursor-pointer",
              comoTarjetas
                ? cn(
                    "rounded-[var(--radio-md)] border p-3 transition-colors",
                    seleccionada
                      ? "border-acento bg-info-fondo/40"
                      : "border-borde bg-superficie hover:border-borde-fuerte",
                  )
                : "",
            )}
          >
            <RadioGroup.Item
              value={op.valor}
              className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full border border-borde-fuerte bg-superficie data-[state=checked]:border-primario-fondo"
            >
              <RadioGroup.Indicator className="h-2 w-2 rounded-full bg-primario-fondo" />
            </RadioGroup.Item>
            <span className="flex flex-col">
              <span className="text-sm font-medium text-texto">{op.etiqueta}</span>
              {op.descripcion ? (
                <span className="text-xs text-texto-2">{op.descripcion}</span>
              ) : null}
            </span>
          </label>
        );
      })}
    </RadioGroup.Root>
  );
}

export interface PropiedadesTarjetaOpcion {
  titulo: string;
  descripcion?: string;
  seleccionada: boolean;
  alElegir: () => void;
  extra?: ReactNode;
}

export function TarjetaOpcion({
  titulo,
  descripcion,
  seleccionada,
  alElegir,
  extra,
}: PropiedadesTarjetaOpcion) {
  return (
    <button
      type="button"
      aria-pressed={seleccionada}
      onClick={alElegir}
      className={cn(
        "flex w-full items-start justify-between gap-3 rounded-[var(--radio-md)] border p-3 text-left transition-colors cursor-pointer",
        seleccionada
          ? "border-acento bg-info-fondo/40"
          : "border-borde bg-superficie hover:border-borde-fuerte",
      )}
    >
      <span className="flex flex-col gap-0.5">
        <span className="text-sm font-semibold text-texto">{titulo}</span>
        {descripcion ? <span className="text-xs text-texto-2">{descripcion}</span> : null}
      </span>
      {extra}
    </button>
  );
}
