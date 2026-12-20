import { useState, type ReactNode } from "react";
import { Tooltip } from "radix-ui";

export interface PropiedadesGlobo {
  contenido: string;
  children: ReactNode;
  lado?: "top" | "right" | "bottom" | "left";
  delayDuration?: number;
  /**
   * Si se pasa, el globo es controlado: en `false` no se abre nunca y el árbol no cambia (por ejemplo, un chip cuyo
   * texto entra entero). Sin la prop, el globo se abre siempre que corresponda.
   */
  activo?: boolean;
}

export function Globo({
  contenido,
  children,
  lado = "top",
  delayDuration = 400,
  activo,
}: PropiedadesGlobo) {
  const [abierto, setAbierto] = useState(false);
  return (
    <Tooltip.Provider delayDuration={delayDuration}>
      <Tooltip.Root
        {...(activo === undefined ? {} : { open: activo && abierto, onOpenChange: setAbierto })}
      >
        <Tooltip.Trigger asChild>{children}</Tooltip.Trigger>
        <Tooltip.Portal>
          <Tooltip.Content
            side={lado}
            sideOffset={6}
            className="anim-popover z-[var(--z-globo)] max-w-[280px] rounded-[var(--radio-md)] border border-borde-fuerte bg-elevado px-3 py-2 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto shadow-[var(--sombra-flotante)]"
          >
            {contenido}
            <Tooltip.Arrow className="fill-elevado" />
          </Tooltip.Content>
        </Tooltip.Portal>
      </Tooltip.Root>
    </Tooltip.Provider>
  );
}
