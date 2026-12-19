import { TEXTOS } from "../../textos";
import { Alerta, Boton } from "../../ui";

/** El aviso de «Decisión aprobada», con el paso siguiente: armar el lote de órdenes para cargar a mano. */
export function AprobacionExitosa({
  planSeguido,
  aprobacionId,
  creandoLote,
  alPasarAOrdenes,
}: {
  planSeguido: { id: number | null; motivo: string } | null;
  aprobacionId: number | null;
  creandoLote: boolean;
  alPasarAOrdenes: () => void;
}) {
  return (
    <Alerta variante="exito" titulo="Decisión aprobada">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span>
          Registramos tu compra aprobada en el historial y la dejamos lista para cargar órdenes.
          {planSeguido?.id != null ? ` ${TEXTOS.decidir.planSeguido}` : null}
          {planSeguido && planSeguido.id == null && planSeguido.motivo
            ? ` ${TEXTOS.decidir.planNoSeguido} ${planSeguido.motivo}`
            : null}
        </span>
        {aprobacionId != null ? (
          <Boton variante="secundario" tamano="sm" cargando={creandoLote} onClick={alPasarAOrdenes}>
            {TEXTOS.decidir.pasarAOrdenes}
          </Boton>
        ) : null}
      </div>
    </Alerta>
  );
}
