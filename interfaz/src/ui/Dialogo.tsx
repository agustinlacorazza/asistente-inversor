import { useRef, type ReactNode } from "react";
import { Dialog } from "radix-ui";
import { TEXTOS } from "../textos";
import { Boton } from "./Boton";
import { BotonIcono } from "./BotonIcono";
import { cn } from "./cn";

export interface PropiedadesDialogo {
  abierto: boolean;
  alCerrar: () => void;
  titulo: string;
  descripcion?: string;
  anchoMax?: "sm" | "md";
  children: ReactNode;
  pie?: ReactNode;
}

export function Dialogo({
  abierto,
  alCerrar,
  titulo,
  descripcion,
  anchoMax = "md",
  children,
  pie,
}: PropiedadesDialogo) {
  return (
    <Dialog.Root open={abierto} onOpenChange={(o) => !o && alCerrar()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-[var(--z-dialogo)] bg-[var(--scrim)]" />
        <Dialog.Content
          className={cn(
            "anim-dialogo fixed left-1/2 top-1/2 z-[var(--z-dialogo)] -translate-x-1/2 -translate-y-1/2 rounded-[var(--radio-xl)] border border-borde-fuerte bg-elevado p-6 shadow-[var(--sombra-flotante)] outline-none",
            anchoMax === "sm" ? "w-[min(92vw,480px)]" : "w-[min(92vw,512px)]",
          )}
        >
          <div className="mb-4 flex items-start justify-between gap-3">
            <div className="min-w-0">
              <Dialog.Title className="m-0 text-[length:var(--texto-titulo-seccion)] leading-[22px] font-semibold text-texto">
                {titulo}
              </Dialog.Title>
              {descripcion ? (
                <Dialog.Description className="m-0 mt-1 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
                  {descripcion}
                </Dialog.Description>
              ) : null}
            </div>
            <Dialog.Close asChild>
              <BotonIcono icono="X" etiqueta={TEXTOS.estados.cerrar} />
            </Dialog.Close>
          </div>
          <div className="text-[length:var(--texto-cuerpo)] leading-[20px] text-texto-2">
            {children}
          </div>
          {pie ? <div className="mt-6 flex justify-end gap-2">{pie}</div> : null}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export interface PropiedadesDialogoConfirmacion {
  abierto: boolean;
  alCerrar: () => void;
  alConfirmar: () => void;
  titulo: string;
  textoConfirmar: string;
  textoCancelar?: string;
  peligro?: boolean;
  cargando?: boolean;
  children: ReactNode;
}

export function DialogoConfirmacion({
  abierto,
  alCerrar,
  alConfirmar,
  titulo,
  textoConfirmar,
  textoCancelar = TEXTOS.estados.cancelar,
  peligro = false,
  cargando = false,
  children,
}: PropiedadesDialogoConfirmacion) {
  const refCancelar = useRef<HTMLButtonElement>(null);

  return (
    <Dialog.Root open={abierto} onOpenChange={(o) => !o && alCerrar()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-[var(--z-dialogo)] bg-[var(--scrim)]" />
        <Dialog.Content
          onOpenAutoFocus={(ev) => {
            if (peligro && refCancelar.current) {
              ev.preventDefault();
              refCancelar.current.focus();
            }
          }}
          className="anim-dialogo fixed left-1/2 top-1/2 z-[var(--z-dialogo)] w-[min(92vw,480px)] -translate-x-1/2 -translate-y-1/2 rounded-[var(--radio-xl)] border border-borde-fuerte bg-elevado p-6 shadow-[var(--sombra-flotante)] outline-none"
        >
          <Dialog.Title className="m-0 text-[length:var(--texto-titulo-seccion)] leading-[22px] font-semibold text-texto">
            {titulo}
          </Dialog.Title>
          <Dialog.Description className="m-0 mt-2 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto-2">
            {children}
          </Dialog.Description>
          <div className="mt-6 flex justify-end gap-2">
            <Boton ref={refCancelar} variante="secundario" onClick={alCerrar} disabled={cargando}>
              {textoCancelar}
            </Boton>
            <Boton
              variante={peligro ? "peligro" : "primario"}
              cargando={cargando}
              onClick={alConfirmar}
            >
              {textoConfirmar}
            </Boton>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
