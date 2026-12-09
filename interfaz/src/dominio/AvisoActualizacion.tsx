import { useState } from "react";
import { Boton, BotonIcono, Dialogo, Icono } from "../ui";

export function AvisoActualizacion({
  version,
  listaParaInstalar,
  ocupado,
  notas,
  alReiniciarYActualizar,
}: {
  version: string;
  listaParaInstalar: boolean;
  ocupado: boolean;
  notas?: string | null;
  alReiniciarYActualizar: () => void;
}) {
  const [pospuesta, setPospuesta] = useState(false);
  const [oculta, setOculta] = useState(false);
  const [verNovedades, setVerNovedades] = useState(false);

  if (oculta) return null;

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-borde border-l-[3px] border-l-acento bg-superficie px-4 py-2 text-sm">
        <div className="flex items-center gap-2 text-texto">
          <Icono
            nombre={listaParaInstalar ? "RefreshCw" : "Download"}
            size={16}
            className="text-acento"
          />
          <span>
            {pospuesta
              ? `Inversor ${version} se va a instalar cuando cierres la aplicación.`
              : `Inversor ${version} está lista para instalar.`}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {!pospuesta ? (
            <>
              <Boton
                variante="primario"
                tamano="sm"
                disabled={ocupado}
                title={ocupado ? "Cuando termine el informe" : undefined}
                onClick={alReiniciarYActualizar}
              >
                Reiniciar y actualizar
              </Boton>
              {notas ? (
                <Boton variante="fantasma" tamano="sm" onClick={() => setVerNovedades(true)}>
                  Novedades
                </Boton>
              ) : null}
              <Boton variante="fantasma" tamano="sm" onClick={() => setPospuesta(true)}>
                Después
              </Boton>
            </>
          ) : (
            <BotonIcono icono="X" etiqueta="Cerrar aviso" onClick={() => setOculta(true)} />
          )}
        </div>
      </div>

      <Dialogo
        abierto={verNovedades}
        alCerrar={() => setVerNovedades(false)}
        titulo={`Novedades de la versión ${version}`}
        pie={
          <Boton variante="primario" onClick={() => setVerNovedades(false)}>
            Entendido
          </Boton>
        }
      >
        <p className="m-0 whitespace-pre-wrap text-sm text-texto-2">{notas}</p>
      </Dialogo>
    </>
  );
}
