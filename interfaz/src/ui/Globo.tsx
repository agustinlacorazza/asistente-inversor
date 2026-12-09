import type { ReactNode } from "react";
import { Tooltip } from "radix-ui";

export interface PropiedadesGlobo {
  contenido: string;
  children: ReactNode;
  lado?: "top" | "right" | "bottom" | "left";
}

export function Globo({ contenido, children, lado = "top" }: PropiedadesGlobo) {
  return (
    <Tooltip.Provider delayDuration={400}>
      <Tooltip.Root>
        <Tooltip.Trigger asChild>{children}</Tooltip.Trigger>
        <Tooltip.Portal>
          <Tooltip.Content
            side={lado}
            sideOffset={6}
            className="z-[var(--z-globo)] max-w-64 rounded-[var(--radio-md)] border border-borde bg-elevado px-2.5 py-1.5 text-xs text-texto shadow-[var(--sombra-2)]"
          >
            {contenido}
            <Tooltip.Arrow className="fill-elevado" />
          </Tooltip.Content>
        </Tooltip.Portal>
      </Tooltip.Root>
    </Tooltip.Provider>
  );
}
