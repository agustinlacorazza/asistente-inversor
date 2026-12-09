import type { ReactNode } from "react";
import { Dialog } from "radix-ui";
import { BotonIcono } from "./BotonIcono";
import { TEXTOS } from "../textos";

export interface PropiedadesPanelLateral {
  abierto: boolean;
  alCerrar: () => void;
  titulo: string;
  descripcion?: string;
  children: ReactNode;
  pie?: ReactNode;
}

export function PanelLateral({
  abierto,
  alCerrar,
  titulo,
  descripcion,
  children,
  pie,
}: PropiedadesPanelLateral) {
  return (
    <Dialog.Root open={abierto} onOpenChange={(o) => !o && alCerrar()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-[var(--z-panel)] bg-[var(--scrim)]" />
        <Dialog.Content className="fixed bottom-0 right-0 top-0 z-[var(--z-panel)] flex w-[min(100vw,30rem)] flex-col border-l border-borde bg-superficie shadow-[var(--sombra-2)] outline-none">
          <header className="flex items-start justify-between gap-2 border-b border-borde px-5 py-4">
            <div className="min-w-0">
              <Dialog.Title className="m-0 text-base font-semibold text-texto">
                {titulo}
              </Dialog.Title>
              {descripcion ? (
                <Dialog.Description className="m-0 mt-1 text-xs text-texto-2">
                  {descripcion}
                </Dialog.Description>
              ) : null}
            </div>
            <Dialog.Close asChild>
              <BotonIcono icono="X" etiqueta={TEXTOS.estados.cerrar} />
            </Dialog.Close>
          </header>
          <div className="flex-1 overflow-y-auto px-5 py-4 text-sm text-texto">{children}</div>
          {pie ? (
            <footer className="flex justify-end gap-2 border-t border-borde px-5 py-3">
              {pie}
            </footer>
          ) : null}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
