import type { ReactNode } from "react";
import { Tabs } from "radix-ui";
import { cn } from "./cn";

export interface DefinicionPestana {
  valor: string;
  etiqueta: string;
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
      className={cn("flex flex-col gap-3", className)}
    >
      <Tabs.List className="flex gap-1 border-b border-borde">
        {pestanas.map((p) => (
          <Tabs.Trigger
            key={p.valor}
            value={p.valor}
            className="min-h-9 cursor-pointer border-b-2 border-transparent px-3 py-2 text-sm font-medium text-texto-2 transition-colors hover:text-texto data-[state=active]:border-primario-fondo data-[state=active]:text-texto"
          >
            {p.etiqueta}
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
