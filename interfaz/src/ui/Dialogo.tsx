import type { ReactNode } from "react";
import { Dialog } from "radix-ui";
import { BotonIcono } from "./BotonIcono";
import { TEXTOS } from "../textos";

export interface PropiedadesDialogo {
  abierto: boolean;
  alCerrar: () => void;
  titulo: string;
  descripcion?: string;
  children: ReactNode;
  pie?: ReactNode;
}

export function Dialogo({
  abierto,
  alCerrar,
  titulo,
  descripcion,
  children,
  pie,
}: PropiedadesDialogo) {
  return (
    <Dialog.Root open={abierto} onOpenChange={(o) => !o && alCerrar()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-[var(--z-dialogo)] bg-[var(--scrim)]" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-[var(--z-dialogo)] w-[min(92vw,32rem)] -translate-x-1/2 -translate-y-1/2 rounded-[var(--radio-lg)] border border-borde bg-superficie p-5 shadow-[var(--sombra-2)] outline-none">
          <div className="mb-3 flex items-start justify-between gap-2">
            <div>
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
          </div>
          <div className="text-sm text-texto">{children}</div>
          {pie ? <div className="mt-4 flex justify-end gap-2">{pie}</div> : null}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
