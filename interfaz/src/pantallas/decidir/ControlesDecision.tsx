import { useId, useState, type ReactNode } from "react";
import { Boton, CampoMonto, DialogoConfirmacion, Popover, Segmentado } from "../../ui";
import { TEXTOS } from "../../textos";
import { cn } from "../../ui/cn";
import { ContenidoMasOpciones } from "./MasOpciones";
import type { ModoVenta, NivelRiesgo, ObjetivoPlazo } from "./tipos";

const T = TEXTOS.decidir;
const Z = TEXTOS.decidir.zonas.barra;

export interface PropiedadesControles {
  /** `barra`: en un renglón, con «Más opciones» como popover. `cajon`: apilados, con las opciones a la vista. */
  variante: "barra" | "cajon";
  /** El `MultiSelector` de brokers ya armado por la pantalla (con su estado de carga y de error). */
  brokers: ReactNode;
  monto: number;
  alCambiarMonto: (v: number | null) => void;
  objetivo: ObjetivoPlazo;
  alCambiarObjetivo: (v: ObjetivoPlazo) => void;
  riesgo: NivelRiesgo;
  alCambiarRiesgo: (v: NivelRiesgo) => void;
  tieneTenencias: boolean;
  aporteInteligente: boolean;
  alCambiarAporteInteligente: (v: boolean) => void;
  modoRebalanceo: ModoVenta;
  alCambiarModo: (v: ModoVenta) => void;
}

const CLASE_ETIQUETA =
  "text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2 whitespace-nowrap";

/**
 * Los controles de la decisión (G27 §1.2): brokers, aporte, objetivo, riesgo y «Más opciones». Orden de Tab: ese mismo.
 * Elegir «Comprar y vender» a 3 o 6 meses pide confirmar el costo (G23 O10) antes de cambiar el modo.
 */
export function ControlesDecision(p: PropiedadesControles) {
  const [confirmarVenta, setConfirmarVenta] = useState(false);
  const [opcionesAbiertas, setOpcionesAbiertas] = useState(false);
  const idObjetivo = useId();
  const idRiesgo = useId();
  const plazoCorto = p.objetivo !== "largo";
  const ventaCaraVisible =
    p.aporteInteligente && p.tieneTenencias && p.modoRebalanceo === "comprar_vender" && plazoCorto;
  const barra = p.variante === "barra";

  const pedirModo = (modo: ModoVenta) => {
    if (modo === "comprar_vender" && plazoCorto) setConfirmarVenta(true);
    else p.alCambiarModo(modo);
  };

  const contenidoOpciones = (
    <ContenidoMasOpciones
      tieneTenencias={p.tieneTenencias}
      aporteInteligente={p.aporteInteligente}
      alCambiarAporteInteligente={p.alCambiarAporteInteligente}
      modoRebalanceo={p.modoRebalanceo}
      alPedirModo={pedirModo}
      ventaCaraVisible={ventaCaraVisible}
    />
  );
  const activas = p.aporteInteligente ? 1 : 0;

  return (
    <div
      className={cn(
        barra ? "flex items-end gap-2" : "flex flex-col gap-4",
        // Con riesgo oculto o no, «Más opciones» queda pegado al borde derecho: la barra no salta.
      )}
    >
      <div className={barra ? "w-[168px] shrink-0" : "w-full"}>{p.brokers}</div>

      <div className={barra ? "w-[136px] shrink-0" : "w-full"}>
        <CampoMonto
          etiqueta={Z.aporte}
          valor={p.monto}
          minimo={1}
          alCambiar={p.alCambiarMonto}
          error={p.monto > 0 ? undefined : Z.aporteInvalido}
          errorCompacto={barra}
          className={barra ? "gap-1" : undefined}
        />
      </div>

      <div className={cn("flex flex-col shrink-0", barra ? "gap-1" : "gap-2")}>
        <span id={idObjetivo} className={CLASE_ETIQUETA}>
          {Z.objetivo}
        </span>
        <Segmentado
          tamano="md"
          etiqueta={Z.objetivo}
          idEtiqueta={idObjetivo}
          valor={p.objetivo}
          alCambiar={(v) => p.alCambiarObjetivo(v as ObjetivoPlazo)}
          opciones={[
            { valor: "largo", etiqueta: Z.objetivoLargo },
            { valor: "6m", etiqueta: Z.objetivo6m },
            { valor: "3m", etiqueta: Z.objetivo3m },
          ]}
        />
      </div>

      {plazoCorto ? (
        <div className={cn("flex flex-col shrink-0", barra ? "gap-1" : "gap-2")}>
          <span id={idRiesgo} className={CLASE_ETIQUETA}>
            {Z.riesgo}
          </span>
          <Segmentado
            tamano="md"
            etiqueta={Z.riesgo}
            idEtiqueta={idRiesgo}
            valor={p.riesgo}
            alCambiar={(v) => p.alCambiarRiesgo(v as NivelRiesgo)}
            opciones={[
              { valor: "prudente", etiqueta: Z.riesgoPrudente },
              { valor: "alto", etiqueta: Z.riesgoAlto },
            ]}
          />
        </div>
      ) : null}

      {barra ? (
        <div className="ml-auto shrink-0">
          <Popover
            abierto={opcionesAbiertas}
            alCambiar={setOpcionesAbiertas}
            nombre={Z.masOpcionesTitulo}
            alinear="end"
            ancho="min(320px, calc(100vw - 16px))"
            capa="dialogo"
            disparador={
              <Boton variante="secundario" tamano="md" icono="SlidersHorizontal">
                {activas > 0 ? Z.masOpcionesActivas(activas) : Z.masOpciones}
              </Boton>
            }
          >
            {contenidoOpciones}
          </Popover>
        </div>
      ) : (
        <div className="w-full">{contenidoOpciones}</div>
      )}

      <DialogoConfirmacion
        abierto={confirmarVenta}
        alCerrar={() => setConfirmarVenta(false)}
        alConfirmar={() => {
          setConfirmarVenta(false);
          p.alCambiarModo("comprar_vender");
        }}
        titulo={T.avisos.ventaCostoConfirmarTitulo}
        textoConfirmar={T.avisos.ventaCostoConfirmarBoton}
      >
        {T.avisos.ventaCostoCuerpo}
      </DialogoConfirmacion>
    </div>
  );
}
