import type { ReactNode } from "react";
import { Tabs } from "radix-ui";
import { Chip } from "./Chip";
import { cn } from "./cn";

export interface DefinicionPestana {
  valor: string;
  etiqueta: string;
  contador?: number;
  contenido: ReactNode;
}

export interface PropiedadesPestanas {
  pestanas: DefinicionPestana[];
  valorPorDefecto?: string;
  valor?: string;
  alCambiar?: (valor: string) => void;
  className?: string;
}

export function Pestanas({
  pestanas,
  valorPorDefecto,
  valor,
  alCambiar,
  className,
}: PropiedadesPestanas) {
  const inicial = valorPorDefecto ?? pestanas[0]?.valor ?? "";
  return (
    <Tabs.Root
      defaultValue={valor === undefined ? inicial : undefined}
      value={valor}
      onValueChange={alCambiar}
      className={cn("flex flex-col gap-4", className)}
    >
      <Tabs.List className="flex flex-wrap gap-1 border-b border-borde">
        {pestanas.map((p) => (
          <Tabs.Trigger
            key={p.valor}
            value={p.valor}
            className="inline-flex h-10 cursor-pointer items-center gap-2 border-b-2 border-transparent px-3 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-medium text-texto-2 transition-colors duration-[var(--dur-base)] hover:text-texto data-[state=active]:border-acento data-[state=active]:text-texto"
          >
            <span>{p.etiqueta}</span>
            {p.contador !== undefined ? <Chip tono="neutral">{p.contador}</Chip> : null}
          </Tabs.Trigger>
        ))}
      </Tabs.List>
      {pestanas.map((p) => (
        <Tabs.Content key={p.valor} value={p.valor} className="outline-none">
          {p.contenido}
        </Tabs.Content>
      ))}
    </Tabs.Root>
  );
}
