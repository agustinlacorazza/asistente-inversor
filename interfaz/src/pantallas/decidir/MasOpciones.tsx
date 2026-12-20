import { Interruptor, Segmentado } from "../../ui";
import { TEXTOS } from "../../textos";
import type { ModoVenta } from "./tipos";

const T = TEXTOS.decidir;
const Z = TEXTOS.decidir.zonas.barra;

export interface PropiedadesMasOpciones {
  tieneTenencias: boolean;
  aporteInteligente: boolean;
  alCambiarAporteInteligente: (v: boolean) => void;
  modoRebalanceo: ModoVenta;
  /** Pide el cambio de modo; quien lo recibe decide si antes confirma el costo de vender. */
  alPedirModo: (v: ModoVenta) => void;
  /** Se ve el aviso de que vender tiene costo (aporte inteligente, tenencias, «Comprar y vender» y plazo corto). */
  ventaCaraVisible: boolean;
}

/**
 * Lo que no entra en la barra: «Tener en cuenta lo que ya tengo» y, si está activo, el modo de rebalanceo (G27 §1.2).
 * Es el mismo contenido en el popover de la barra y en el cajón del modo resumen.
 */
export function ContenidoMasOpciones(p: PropiedadesMasOpciones) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-col gap-1">
        <Interruptor
          etiqueta={T.aporteInteligente}
          descripcion={p.tieneTenencias ? T.aporteInteligenteGlobo : Z.sinTenencias}
          activo={p.aporteInteligente}
          disabled={!p.tieneTenencias}
          alCambiar={p.alCambiarAporteInteligente}
        />
      </div>
      {p.aporteInteligente && p.tieneTenencias ? (
        <Segmentado
          tamano="sm"
          etiqueta={Z.modoRebalanceo}
          valor={p.modoRebalanceo}
          alCambiar={(v) => p.alPedirModo(v as ModoVenta)}
          opciones={[
            { valor: "solo_comprar", etiqueta: T.soloComprar },
            { valor: "comprar_vender", etiqueta: T.comprarYVender },
          ]}
        />
      ) : null}
      {p.ventaCaraVisible ? (
        <p className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          <strong className="font-semibold text-texto">{T.avisos.ventaCostoTitulo}. </strong>
          {T.avisos.ventaCostoCuerpo}
        </p>
      ) : null}
    </div>
  );
}
