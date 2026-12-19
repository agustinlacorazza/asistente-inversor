import { useState, type ReactNode } from "react";
import { CampoMonto, DialogoConfirmacion, Globo, Interruptor, Segmentado, Tarjeta } from "../../ui";
import { TEXTOS } from "../../textos";
import type { ModoVenta, NivelRiesgo, ObjetivoPlazo } from "./tipos";

const T = TEXTOS.decidir;

/**
 * Paso 1: brokers, aporte y objetivo (G24 §2.1). Orden de Tab: brokers → aporte → «tener en cuenta lo que ya
 * tengo» → objetivo de plazo → nivel de riesgo. Elegir «Comprar y vender» a 3 o 6 meses pide confirmar el costo
 * (G23 O10); mientras siga elegido se ve el aviso.
 */
export function PasoUno({
  brokers,
  aviso,
  montoEfectivo,
  alCambiarMonto,
  tieneTenencias,
  aporteInteligente,
  alCambiarAporteInteligente,
  modoRebalanceo,
  alCambiarModo,
  objetivoPlazo,
  alCambiarObjetivo,
  nivelRiesgo,
  alCambiarRiesgo,
}: {
  brokers: ReactNode;
  aviso: ReactNode;
  montoEfectivo: number;
  alCambiarMonto: (v: number | null) => void;
  tieneTenencias: boolean;
  aporteInteligente: boolean;
  alCambiarAporteInteligente: (v: boolean) => void;
  modoRebalanceo: ModoVenta;
  alCambiarModo: (v: ModoVenta) => void;
  objetivoPlazo: ObjetivoPlazo;
  alCambiarObjetivo: (v: ObjetivoPlazo) => void;
  nivelRiesgo: NivelRiesgo;
  alCambiarRiesgo: (v: NivelRiesgo) => void;
}) {
  const [confirmarVenta, setConfirmarVenta] = useState(false);
  const plazoCorto = objetivoPlazo !== "largo";
  const ventaCaraVisible =
    aporteInteligente && tieneTenencias && modoRebalanceo === "comprar_vender" && plazoCorto;

  return (
    <Tarjeta titulo={T.paso1Titulo}>
      <div className="flex flex-wrap items-start gap-4">
        {brokers}

        <div className="w-full sm:w-[200px]">
          <CampoMonto
            etiqueta={T.montoLabel}
            valor={montoEfectivo}
            minimo={1}
            alCambiar={alCambiarMonto}
          />
        </div>

        <div className="flex flex-col gap-2">
          <Globo contenido={tieneTenencias ? T.aporteInteligenteGlobo : T.cargarTenenciasGlobo}>
            <div>
              <Interruptor
                etiqueta={T.aporteInteligente}
                activo={aporteInteligente}
                disabled={!tieneTenencias}
                alCambiar={alCambiarAporteInteligente}
              />
            </div>
          </Globo>
          {aporteInteligente && tieneTenencias ? (
            <Segmentado
              tamano="sm"
              etiqueta="Modo de rebalanceo"
              valor={modoRebalanceo}
              alCambiar={(v) => {
                const modo = v as ModoVenta;
                if (modo === "comprar_vender" && plazoCorto) setConfirmarVenta(true);
                else alCambiarModo(modo);
              }}
              opciones={[
                { valor: "solo_comprar", etiqueta: T.soloComprar },
                { valor: "comprar_vender", etiqueta: T.comprarYVender },
              ]}
            />
          ) : null}
        </div>

        <div className="flex flex-wrap items-start gap-3">
          <Segmentado
            tamano="md"
            etiqueta="Objetivo de plazo"
            valor={objetivoPlazo}
            alCambiar={(v) => alCambiarObjetivo(v as ObjetivoPlazo)}
            opciones={[
              { valor: "largo", etiqueta: T.objetivoLargo },
              { valor: "6m", etiqueta: T.objetivo6m },
              { valor: "3m", etiqueta: T.objetivo3m },
            ]}
          />

          {plazoCorto ? (
            <Segmentado
              tamano="md"
              etiqueta="Nivel de riesgo"
              valor={nivelRiesgo}
              alCambiar={(v) => alCambiarRiesgo(v as NivelRiesgo)}
              opciones={[
                { valor: "prudente", etiqueta: T.riesgoPrudente },
                { valor: "alto", etiqueta: T.riesgoAlto },
              ]}
            />
          ) : null}
        </div>
      </div>

      {ventaCaraVisible ? (
        <p
          data-testid="aviso-venta-cuesta"
          className="m-0 mt-3 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2"
        >
          <strong className="font-semibold text-texto">{T.avisos.ventaCostoTitulo}. </strong>
          {T.avisos.ventaCostoCuerpo}
        </p>
      ) : null}
      {aviso}

      <DialogoConfirmacion
        abierto={confirmarVenta}
        alCerrar={() => setConfirmarVenta(false)}
        alConfirmar={() => {
          setConfirmarVenta(false);
          alCambiarModo("comprar_vender");
        }}
        titulo={T.avisos.ventaCostoConfirmarTitulo}
        textoConfirmar={T.avisos.ventaCostoConfirmarBoton}
      >
        {T.avisos.ventaCostoCuerpo}
      </DialogoConfirmacion>
    </Tarjeta>
  );
}
