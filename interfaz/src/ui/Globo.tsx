import type { ReactNode } from "react";
import { Tooltip } from "radix-ui";

export interface PropiedadesGlobo {
  contenido: string;
  children: ReactNode;
  lado?: "top" | "right" | "bottom" | "left";
  delayDuration?: number;
}

export function Globo({
  contenido,
  children,
  lado = "top",
  delayDuration = 400,
}: PropiedadesGlobo) {
  return (
    <Tooltip.Provider delayDuration={delayDuration}>
      <Tooltip.Root>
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
