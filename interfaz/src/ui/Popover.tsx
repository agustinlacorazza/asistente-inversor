import { useRef, type KeyboardEvent, type ReactNode, type Ref } from "react";
import { Popover as PopoverRadix } from "radix-ui";
import { cn } from "./cn";

export interface PropiedadesPopover {
  /** Con `abierto` el popover es controlado; sin él maneja su propio estado. */
  abierto?: boolean;
  alCambiar?: (abierto: boolean) => void;
  /** Un solo elemento (por ejemplo, un `BotonIcono`): recibe el clic, el foco y los atributos ARIA. */
  disparador: ReactNode;
  children: ReactNode;
  /** Nombre accesible del diálogo (si no hay un título al que apuntar con `idTitulo`). */
  nombre?: string;
  /** Id del título dentro del contenido: lo toma `aria-labelledby`. */
  idTitulo?: string;
  lado?: "top" | "bottom";
  alinear?: "start" | "center" | "end";
  /** Ancho CSS del contenido. Por defecto, `min(304px, 100vw − 16px)`. */
  ancho?: string;
  /** Alto máximo CSS del contenido. */
  altoMaximo?: string;
  /** Capa: el detalle de una cifra flota como un globo; el selector, como un diálogo. */
  capa?: "globo" | "dialogo";
  className?: string;
  /** Al abrir, el foco va al contenedor (`tabIndex=-1`). Pasá `alAbrirFoco` para mandarlo a otro lado. */
  alAbrirFoco?: (evento: Event) => void;
  /** Al cerrar, el foco vuelve al disparador. Llamá `evento.preventDefault()` para manejarlo vos. */
  alCerrarFoco?: (evento: Event) => void;
  /** `Esc`: llamá `evento.preventDefault()` para que no cierre (por ejemplo, para borrar antes un texto). */
  alEscape?: (evento: globalThis.KeyboardEvent) => void;
  alTeclado?: (evento: KeyboardEvent<HTMLDivElement>) => void;
  refContenido?: Ref<HTMLDivElement>;
}

/**
 * Popover no modal sobre Radix (G24 §1.5 y §2.3). No es un `Globo`: el contenido puede ser cualquier cosa,
 * se abre con Enter, Espacio o clic, se recorre con teclado y sirve en una pantalla táctil. Se cierra con
 * `Esc` o con un clic afuera, y el foco vuelve al disparador.
 */
export function Popover({
  abierto,
  alCambiar,
  disparador,
  children,
  nombre,
  idTitulo,
  lado = "bottom",
  alinear = "start",
  ancho = "min(304px, calc(100vw - 16px))",
  altoMaximo,
  capa = "globo",
  className,
  alAbrirFoco,
  alCerrarFoco,
  alEscape,
  alTeclado,
  refContenido,
}: PropiedadesPopover) {
  const propio = useRef<HTMLDivElement | null>(null);
  const asignarRef = (nodo: HTMLDivElement | null) => {
    propio.current = nodo;
    if (typeof refContenido === "function") refContenido(nodo);
    else if (refContenido) refContenido.current = nodo;
  };

  return (
    <PopoverRadix.Root open={abierto} onOpenChange={alCambiar}>
      <PopoverRadix.Trigger asChild>{disparador}</PopoverRadix.Trigger>
      <PopoverRadix.Portal>
        <PopoverRadix.Content
          ref={asignarRef}
          side={lado}
          align={alinear}
          sideOffset={6}
          collisionPadding={8}
          avoidCollisions
          tabIndex={-1}
          aria-label={idTitulo ? undefined : nombre}
          aria-labelledby={idTitulo}
          onOpenAutoFocus={(evento) => {
            if (alAbrirFoco) {
              alAbrirFoco(evento);
              return;
            }
            evento.preventDefault();
            propio.current?.focus();
          }}
          onCloseAutoFocus={alCerrarFoco}
          onEscapeKeyDown={alEscape}
          onKeyDown={alTeclado}
          style={{ width: ancho, maxWidth: "calc(100vw - 16px)", maxHeight: altoMaximo }}
          className={cn(
            "anim-popover flex flex-col rounded-[var(--radio-md)] border border-borde-fuerte bg-elevado text-texto shadow-[var(--sombra-flotante)] outline-none",
            capa === "dialogo" ? "z-[var(--z-dialogo)]" : "z-[var(--z-globo)]",
            className,
          )}
        >
          {children}
        </PopoverRadix.Content>
      </PopoverRadix.Portal>
    </PopoverRadix.Root>
  );
}

/** Cierra el popover que lo contiene (un botón «Cerrar detalle», por ejemplo). */
export const PopoverCerrar = PopoverRadix.Close;
