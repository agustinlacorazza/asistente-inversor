import { Command } from "cmdk";
import { Dialog } from "radix-ui";
import { useEffect } from "react";
import { TEXTOS } from "../textos";
import { Icono, type NombreIcono } from "./Icono";

export interface ComandoItem {
  id: string;
  etiqueta: string;
  grupo: string;
  icono?: NombreIcono;
  deshabilitado?: boolean;
  alEjecutar: () => void;
}

export interface PropiedadesPaletaComandos {
  abierta: boolean;
  alCambiarAbierta: (abierta: boolean) => void;
  comandos: ComandoItem[];
}

export function PaletaComandos({ abierta, alCambiarAbierta, comandos }: PropiedadesPaletaComandos) {
  useEffect(() => {
    const manejar = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        alCambiarAbierta(!abierta);
      }
    };
    window.addEventListener("keydown", manejar);
    return () => window.removeEventListener("keydown", manejar);
  }, [abierta, alCambiarAbierta]);

  const grupos = Array.from(new Set(comandos.map((c) => c.grupo)));

  return (
    <Dialog.Root open={abierta} onOpenChange={alCambiarAbierta}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-[var(--z-dialogo)] bg-[var(--scrim)]" />
        <Dialog.Content className="fixed left-1/2 top-20 z-[var(--z-dialogo)] w-[min(92vw,34rem)] -translate-x-1/2 overflow-hidden rounded-[var(--radio-lg)] border border-borde bg-superficie shadow-[var(--sombra-2)] outline-none">
          <Dialog.Title className="sr-only">Paleta de comandos</Dialog.Title>
          <Dialog.Description className="sr-only">
            Escribí para ir rápido a cualquier pantalla o acción.
          </Dialog.Description>
          <Command className="flex flex-col">
            <div className="flex items-center gap-2 border-b border-borde px-3 py-2.5">
              <Icono nombre="Search" size={16} className="text-texto-3" />
              <Command.Input
                placeholder="Ir a una pantalla o acción..."
                className="w-full border-0 bg-transparent text-sm text-texto outline-none placeholder:text-texto-3"
              />
            </div>
            <Command.List className="max-h-80 overflow-y-auto p-1.5">
              <Command.Empty className="px-3 py-6 text-center text-xs text-texto-3">
                {TEXTOS.estados.sinResultados}
              </Command.Empty>
              {grupos.map((grupo) => (
                <Command.Group
                  key={grupo}
                  heading={grupo}
                  className="px-1 py-1 text-xs font-medium text-texto-3"
                >
                  {comandos
                    .filter((c) => c.grupo === grupo)
                    .map((cmd) => (
                      <Command.Item
                        key={cmd.id}
                        disabled={cmd.deshabilitado}
                        onSelect={() => {
                          if (cmd.deshabilitado) return;
                          alCambiarAbierta(false);
                          cmd.alEjecutar();
                        }}
                        className="flex cursor-pointer items-center gap-2.5 rounded-[var(--radio-sm)] px-2.5 py-2 text-sm text-texto aria-selected:bg-elevado aria-disabled:cursor-not-allowed aria-disabled:opacity-45"
                      >
                        {cmd.icono ? (
                          <Icono nombre={cmd.icono} size={15} className="text-texto-2" />
                        ) : null}
                        <span>{cmd.etiqueta}</span>
                      </Command.Item>
                    ))}
                </Command.Group>
              ))}
            </Command.List>
          </Command>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
