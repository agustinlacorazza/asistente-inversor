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
        <label
          htmlFor={id}
          className="text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-medium text-texto cursor-pointer"
        >
          {etiqueta}
        </label>
        {descripcion ? (
          <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
            {descripcion}
          </span>
        ) : null}
      </div>
      <Switch.Root
        id={id}
        checked={activo}
        onCheckedChange={alCambiar}
        disabled={disabled}
        className="relative mt-1 h-6 w-10 shrink-0 cursor-pointer rounded-[var(--radio-pill)] ring-1 ring-inset ring-borde-campo bg-hundido transition-colors duration-[var(--dur-rapida)] data-[state=checked]:bg-primario-fondo disabled:cursor-not-allowed disabled:bg-transparent disabled:ring-0 disabled:outline disabled:outline-1 disabled:-outline-offset-1 disabled:outline-dashed disabled:outline-borde-fuerte disabled:data-[state=checked]:bg-transparent"
      >
        <Switch.Thumb className="block h-4 w-4 translate-x-1 translate-y-1 rounded-[var(--radio-pill)] bg-texto transition-transform duration-[var(--dur-rapida)] data-[state=checked]:translate-x-5 data-[state=checked]:bg-primario-texto data-[disabled]:bg-texto-3" />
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
    <div className="inline-flex min-h-6 items-center gap-2">
      <Checkbox.Root
        id={id}
        checked={marcada}
        onCheckedChange={(v) => alCambiar(Boolean(v))}
        disabled={disabled}
        className="flex h-4 w-4 items-center justify-center rounded-[var(--radio-sm)] border border-borde-campo bg-hundido text-primario-texto transition-colors duration-[var(--dur-rapida)] data-[state=checked]:bg-primario-fondo cursor-pointer"
      >
        <Checkbox.Indicator>
          <Icono nombre="Check" size={12} />
        </Checkbox.Indicator>
      </Checkbox.Root>
      <label
        htmlFor={id}
        className="text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto cursor-pointer select-none"
      >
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
              "flex items-start gap-3 cursor-pointer",
              comoTarjetas
                ? cn(
                    "rounded-[var(--radio-md)] border p-3 transition-colors duration-[var(--dur-rapida)]",
                    seleccionada
                      ? "border-acento bg-info-fondo"
                      : "border-borde bg-superficie hover:border-borde-fuerte",
                  )
                : "",
            )}
          >
            <RadioGroup.Item
              value={op.valor}
              className="mt-1 flex h-4 w-4 shrink-0 items-center justify-center rounded-full border border-borde-campo bg-hundido data-[state=checked]:border-acento"
            >
              <RadioGroup.Indicator className="h-2 w-2 rounded-full bg-acento" />
            </RadioGroup.Item>
            <span className="flex flex-col">
              <span className="text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-medium text-texto">
                {op.etiqueta}
              </span>
              {op.descripcion ? (
                <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                  {op.descripcion}
                </span>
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
        "flex w-full items-start justify-between gap-3 rounded-[var(--radio-md)] border p-3 text-left transition-colors duration-[var(--dur-rapida)] cursor-pointer",
        seleccionada
          ? "border-acento bg-info-fondo"
          : "border-borde bg-superficie hover:border-borde-fuerte",
      )}
    >
      <span className="flex flex-col gap-1">
        <span className="text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
          {titulo}
        </span>
        {descripcion ? (
          <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
            {descripcion}
          </span>
        ) : null}
      </span>
      {extra}
    </button>
  );
}
