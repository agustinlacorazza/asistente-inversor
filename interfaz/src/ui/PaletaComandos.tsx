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
  atajo?: string;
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
        <Dialog.Content className="anim-dialogo fixed left-1/2 top-[15vh] z-[var(--z-dialogo)] w-[min(92vw,640px)] -translate-x-1/2 overflow-hidden rounded-[var(--radio-xl)] border border-borde-fuerte bg-elevado shadow-[var(--sombra-flotante)] outline-none">
          <Dialog.Title className="sr-only">{TEXTOS.paleta.titulo}</Dialog.Title>
          <Dialog.Description className="sr-only">{TEXTOS.paleta.descripcion}</Dialog.Description>
          <Command className="flex flex-col">
            <div className="flex h-12 items-center gap-2 border-b border-borde px-4">
              <Icono nombre="Search" size={16} className="shrink-0 text-texto-3" />
              <Command.Input
                placeholder={TEXTOS.paleta.placeholder}
                className="w-full border-0 bg-transparent text-[length:var(--texto-cuerpo)] leading-[20px] text-texto outline-none placeholder:text-texto-3 focus:shadow-none"
              />
            </div>
            <Command.List className="max-h-80 overflow-y-auto p-2">
              <Command.Empty className="px-3 py-6 text-center text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
                {TEXTOS.estados.sinResultados}
              </Command.Empty>
              {grupos.map((grupo) => (
                <Command.Group
                  key={grupo}
                  heading={grupo}
                  className="px-1 py-1 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-3"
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
                        className="flex h-9 cursor-pointer items-center justify-between gap-2 rounded-[var(--radio-md)] px-3 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto aria-selected:bg-hover-elevado aria-disabled:cursor-not-allowed aria-disabled:text-texto-3"
                      >
                        <span className="flex min-w-0 items-center gap-3">
                          {cmd.icono ? (
                            <Icono nombre={cmd.icono} size={16} className="shrink-0 text-texto-2" />
                          ) : null}
                          <span className="truncate">{cmd.etiqueta}</span>
                        </span>
                        {cmd.atajo ? (
                          <kbd className="rounded-[var(--radio-sm)] border border-borde-fuerte bg-hundido px-1 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-3 fuente-mono">
                            {cmd.atajo}
                          </kbd>
                        ) : null}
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
