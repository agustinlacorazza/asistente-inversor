import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Dialog } from "radix-ui";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { TEXTOS } from "../textos";
import { Boton } from "../ui/Boton";
import { Casilla } from "../ui/ControlesFormulario";

const VERSION_AVISO_LEGAL = "1";

export function AvisoLegalGate() {
  const qc = useQueryClient();
  const [leido, setLeido] = useState(false);
  const [guardando, setGuardando] = useState(false);

  const preferenciasQuery = useQuery({
    queryKey: ["preferencias"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/preferencias")),
    staleTime: 60_000,
    retry: false,
  });

  const aceptado = preferenciasQuery.data?.preferencias.aviso_legal_version === VERSION_AVISO_LEGAL;
  // Ante un error (por ejemplo sesión no establecida todavía) no se bloquea la app: se falla abierto,
  // nunca cerrado, porque este aviso es informativo y no un control de seguridad.
  if (preferenciasQuery.isLoading || preferenciasQuery.isError || aceptado) return null;

  const aceptar = async () => {
    setGuardando(true);
    try {
      await api.PUT("/api/v1/preferencias/{preferencia}", {
        params: { path: { preferencia: "aviso_legal_version" } },
        body: { valor: VERSION_AVISO_LEGAL },
      });
      await qc.invalidateQueries({ queryKey: ["preferencias"] });
    } finally {
      setGuardando(false);
    }
  };

  return (
    <Dialog.Root open onOpenChange={() => {}}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-[var(--z-dialogo)] bg-[var(--scrim)]" />
        <Dialog.Content
          onEscapeKeyDown={(e) => e.preventDefault()}
          onPointerDownOutside={(e) => e.preventDefault()}
          onInteractOutside={(e) => e.preventDefault()}
          className="fixed left-1/2 top-1/2 z-[var(--z-dialogo)] w-[min(92vw,34rem)] max-h-[85vh] -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-[var(--radio-lg)] border border-borde bg-superficie p-5 shadow-[var(--sombra-flotante)] outline-none"
        >
          <Dialog.Title className="m-0 text-seccion font-semibold text-texto">
            {TEXTOS.avisoLegal.titulo}
          </Dialog.Title>
          <Dialog.Description className="m-0 mt-3 text-sm text-texto-2">
            {TEXTOS.avisoLegal.cuerpo}
          </Dialog.Description>
          <div className="mt-4">
            <Casilla etiqueta={TEXTOS.avisoLegal.casilla} marcada={leido} alCambiar={setLeido} />
          </div>
          <div className="mt-4 flex justify-end">
            <Boton
              variante="primario"
              disabled={!leido || guardando}
              cargando={guardando}
              onClick={() => void aceptar()}
            >
              {TEXTOS.avisoLegal.boton}
            </Boton>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
