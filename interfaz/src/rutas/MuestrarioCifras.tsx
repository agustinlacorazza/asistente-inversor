import { useState } from "react";
import { Cifra } from "../dominio";
import { pesosCompacto } from "../formato";
import { BotonIcono, Popover, PopoverCerrar, Tarjeta, Boton } from "../ui";

const VALORES: Array<[number, boolean]> = [
  [1_124_444, false],
  [-1_124_444, false],
  [1_250_000, true],
  [845_300, false],
  [25_500, false],
  [25_000, false],
  [999_600, false],
  [1_250_000_000, false],
  [999_999_999, false],
  [750, false],
];

function Titulo({ children }: { children: string }) {
  return (
    <h3 className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
      {children}
    </h3>
  );
}

/** Muestrario de la cifra compacta y del popover de detalle (G24 §1.3 y §1.5). */
export function MuestrarioCifras() {
  const [abierto, setAbierto] = useState(true);
  return (
    <Tarjeta
      titulo="Cifra compacta y popover de detalle"
      subtitulo="El modo automático mide el contenedor: la misma cifra se ve completa o compacta según el ancho"
    >
      <div className="flex flex-col gap-6">
        <section aria-label="Formatos de la cifra" className="flex flex-col gap-2">
          <Titulo>Completa y compacta</Titulo>
          <div className="grid grid-cols-[repeat(3,max-content)] gap-x-6 gap-y-1 text-[length:var(--texto-cuerpo-sm)] leading-[20px]">
            {VALORES.map(([valor, signo]) => (
              <div key={valor} className="contents">
                <Cifra valor={valor} formato="pesos" signo={signo} compacta="no" />
                <Cifra valor={valor} formato="pesos" signo={signo} compacta="si" />
                <span className="text-texto-3">{pesosCompacto(valor, { signo })}</span>
              </div>
            ))}
          </div>
        </section>

        <section aria-label="Cifra automática por ancho" className="flex flex-col gap-2">
          <Titulo>Automática: la decide el ancho del contenedor</Titulo>
          <div className="flex flex-wrap items-start gap-4">
            {[144, 176, 240].map((ancho) => (
              <div
                key={ancho}
                style={{ width: ancho }}
                className="flex flex-col gap-1 rounded-[var(--radio-lg)] border border-borde bg-superficie p-4"
              >
                <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
                  {`${ancho} px`}
                </span>
                <div className="min-w-0 text-[length:var(--texto-kpi)] leading-[32px] font-semibold">
                  <Cifra valor={-1_124_444} formato="pesos" etiqueta="Escenario muy malo" />
                </div>
              </div>
            ))}
          </div>
        </section>

        <section aria-label="Popover de detalle" className="flex flex-col gap-2">
          <Titulo>Popover de detalle (abierto)</Titulo>
          <div>
            <Popover
              abierto={abierto}
              alCambiar={setAbierto}
              idTitulo="muestrario-detalle-titulo"
              disparador={
                <BotonIcono
                  icono="Info"
                  tamanoIcono={14}
                  etiqueta="Ver detalle de Ganancia esperada"
                />
              }
            >
              <div className="flex flex-col gap-2 p-4 text-[length:var(--texto-cuerpo-sm)] leading-[20px]">
                <h4
                  id="muestrario-detalle-titulo"
                  className="m-0 text-[length:var(--texto-cuerpo-sm)] font-semibold"
                >
                  Ganancia esperada
                </h4>
                <p className="m-0 text-texto-2">Valor exacto: +$ 25.000</p>
                <p className="m-0 text-texto-2">Es una estimación, no una promesa.</p>
                <PopoverCerrar asChild>
                  <Boton variante="secundario" tamano="sm" className="self-end">
                    Cerrar detalle
                  </Boton>
                </PopoverCerrar>
              </div>
            </Popover>
          </div>
        </section>
      </div>
    </Tarjeta>
  );
}
