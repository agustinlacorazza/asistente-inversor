import { Toaster as SonnerToaster, toast } from "sonner";

export function ContenedorAvisos() {
  return (
    <SonnerToaster
      position="bottom-right"
      toastOptions={{
        className:
          "!rounded-[var(--radio-md)] !border !border-borde !bg-superficie !text-texto !shadow-[var(--sombra-2)]",
      }}
    />
  );
}

export const avisar = {
  exito: (mensaje: string) => toast.success(mensaje),
  error: (mensaje: string) => toast.error(mensaje),
  info: (mensaje: string) => toast.info(mensaje),
};
