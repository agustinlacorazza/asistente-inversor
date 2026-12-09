import { Toaster as SonnerToaster, toast } from "sonner";
import { reportarErrorCliente } from "../api/registroCliente";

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
  error: (mensaje: string) => {
    reportarErrorCliente("aviso", mensaje);
    return toast.error(mensaje);
  },
  info: (mensaje: string) => toast.info(mensaje),
};
