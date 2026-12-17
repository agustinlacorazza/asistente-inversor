import { Toaster as SonnerToaster, toast } from "sonner";
import { reportarErrorCliente } from "../api/registroCliente";

export function ContenedorAvisos() {
  return (
    <SonnerToaster
      position="bottom-left"
      visibleToasts={3}
      toastOptions={{
        className:
          "!w-[min(92vw,360px)] !rounded-[var(--radio-lg)] !border !border-borde-fuerte !bg-elevado !text-[length:var(--texto-cuerpo-sm)] !leading-[20px] !text-texto !shadow-[var(--sombra-flotante)]",
      }}
    />
  );
}

export const avisar = {
  exito: (mensaje: string) => toast.success(mensaje, { duration: 4000 }),
  error: (mensaje: string) => {
    reportarErrorCliente("aviso", mensaje);
    return toast.error(mensaje, { duration: 8000 });
  },
  info: (mensaje: string) => toast.info(mensaje, { duration: 4000 }),
};
