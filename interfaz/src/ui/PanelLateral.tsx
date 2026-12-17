import type { ReactNode } from "react";
import { Dialog } from "radix-ui";
import { TEXTOS } from "../textos";
import { BotonIcono } from "./BotonIcono";
import { cn } from "./cn";

export interface PropiedadesPanelLateral {
  abierto: boolean;
  alCerrar: () => void;
  titulo: string;
  descripcion?: string;
  ancho?: "normal" | "amplio";
  children: ReactNode;
  pie?: ReactNode;
}

export function PanelLateral({
  abierto,
  alCerrar,
  titulo,
  descripcion,
  ancho = "normal",
  children,
  pie,
}: PropiedadesPanelLateral) {
  return (
    <Dialog.Root open={abierto} onOpenChange={(o) => !o && alCerrar()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-[var(--z-panel)] bg-[var(--scrim)]" />
        <Dialog.Content
          className={cn(
            "anim-panel fixed bottom-0 right-0 top-0 z-[var(--z-panel)] flex flex-col border-l border-borde-fuerte bg-elevado shadow-[var(--sombra-flotante)] outline-none",
            ancho === "amplio"
              ? "w-[min(100vw,720px)]"
              : "w-[min(100vw,400px)] xl:w-[min(100vw,480px)]",
          )}
        >
          <header className="flex min-h-14 items-start justify-between gap-2 border-b border-borde px-6 py-4">
            <div className="min-w-0">
              <Dialog.Title className="m-0 text-[length:var(--texto-titulo-seccion)] leading-[22px] font-semibold text-texto">
                {titulo}
              </Dialog.Title>
              {descripcion ? (
                <Dialog.Description className="m-0 mt-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                  {descripcion}
                </Dialog.Description>
              ) : null}
            </div>
            <Dialog.Close asChild>
              <BotonIcono icono="X" etiqueta={TEXTOS.estados.cerrar} />
            </Dialog.Close>
          </header>
          <div className="flex-1 overflow-y-auto p-6 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto">
            {children}
          </div>
          {pie ? (
            <footer className="flex min-h-16 items-center justify-end gap-2 border-t border-borde px-6 py-4">
              {pie}
            </footer>
          ) : null}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
