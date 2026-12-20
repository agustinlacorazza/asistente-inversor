import { useState, type ReactNode } from "react";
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
  /**
   * Todas las pestañas quedan montadas y la inactiva se oculta (`hidden`): lo que tenga estado propio (una suscripción,
   * un trabajo en curso) no se pierde al cambiar de pestaña.
   */
  montarSiempre?: boolean;
  /** Clases del contenido de cada pestaña (por ejemplo, para que sea la región que se desplaza). */
  classNameContenido?: string;
  /** Nombre accesible de la lista de pestañas. */
  nombre?: string;
}

export function Pestanas({
  pestanas,
  valorPorDefecto,
  valor,
  alCambiar,
  className,
  montarSiempre = false,
  classNameContenido,
  nombre,
}: PropiedadesPestanas) {
  const inicial = valorPorDefecto ?? pestanas[0]?.valor ?? "";
  const [interno, setInterno] = useState(inicial);
  const actual = valor ?? interno;
  const cambiar = (siguiente: string) => {
    setInterno(siguiente);
    alCambiar?.(siguiente);
  };
  return (
    <Tabs.Root
      value={actual}
      onValueChange={cambiar}
      className={cn("flex flex-col gap-4", className)}
    >
      <Tabs.List aria-label={nombre} className="flex flex-wrap gap-1 border-b border-borde">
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
        <Tabs.Content
          key={p.valor}
          value={p.valor}
          // `hidden: undefined` pisaría el `hidden` que Radix pone a la pestaña inactiva y dejaría un div vacío visible.
          {...(montarSiempre ? { forceMount: true as const, hidden: p.valor !== actual } : {})}
          className={cn(
            montarSiempre ? "data-[state=inactive]:hidden" : "outline-none",
            classNameContenido,
          )}
        >
          {p.contenido}
        </Tabs.Content>
      ))}
    </Tabs.Root>
  );
}
