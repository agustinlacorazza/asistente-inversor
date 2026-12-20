import { TEXTOS } from "../../../textos";
import { Boton, Chip, Icono } from "../../../ui";
import { chipDeEstado, lineaUltimoIntento, lineasDeBroker } from "./estadoTarifa";
import type { TarifarioBroker } from "./tipos";

const T = TEXTOS.tarifas;
const LINEA = "m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2";

/** Lo que se retuvo (cambió más de la cuenta) y el botón para aceptarlo: hasta entonces se usa la tarifa anterior. */
function LecturaRetenida({
  broker,
  confirmando,
  alConfirmar,
}: {
  broker: TarifarioBroker;
  confirmando: boolean;
  alConfirmar: () => void;
}) {
  const r = broker.retenida;
  if (!r) return null;
  return (
    <div
      className="mt-2 flex flex-col gap-2 rounded-[var(--radio-md)] border border-cautela-borde bg-cautela-fondo p-3"
      data-testid={`retenida-${broker.broker}`}
    >
      <p className="m-0 flex items-start gap-2 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
        <Icono nombre="TriangleAlert" size={16} className="mt-1 shrink-0 text-cautela" />
        <span>{T.retenida.titulo}</span>
      </p>
      <p className={LINEA}>{r.mensaje}</p>
      {r.hallazgos && r.hallazgos.length > 0 ? (
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
          {r.hallazgos.map((h) => (
            <li key={`${h.codigo}-${h.campo}`}>
              {h.detalle}
              {h.anterior != null && h.nuevo != null
                ? ` (${T.retenida.anterior(h.anterior)}, ${T.retenida.nuevo(h.nuevo)})`
                : ""}
            </li>
          ))}
        </ul>
      ) : null}
      <p className={LINEA}>{T.retenida.quePasa}</p>
      <p className={LINEA}>{T.retenida.queEsConfirmar}</p>
      <div>
        <Boton
          variante="secundario"
          tamano="sm"
          cargando={confirmando}
          aria-label={T.retenida.confirmarEtiqueta(broker.nombre)}
          motivoDeshabilitado={r.confirmable ? undefined : T.retenida.noConfirmable}
          onClick={alConfirmar}
        >
          {confirmando ? T.retenida.confirmando : T.retenida.confirmar}
        </Boton>
      </div>
    </div>
  );
}

/** Un broker: su estado con ícono y texto, de cuándo es la tarifa, los avisos y, si hay, la lectura retenida. */
export function FilaTarifaBroker({
  broker,
  confirmando,
  alConfirmar,
}: {
  broker: TarifarioBroker;
  confirmando: boolean;
  alConfirmar: () => void;
}) {
  const chip = chipDeEstado(broker.estado);
  const ultimo = lineaUltimoIntento(broker);
  return (
    <li
      data-broker={broker.broker}
      className="flex flex-col gap-1 border-b border-borde py-3 first:pt-0 last:border-b-0 last:pb-0"
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[length:var(--texto-cuerpo)] leading-[20px] font-semibold text-texto">
          {broker.nombre}
        </span>
        {chip.tono === "neutral" ? (
          <Chip tono="neutral" conIcono>
            {chip.texto}
          </Chip>
        ) : (
          <Chip tono={chip.tono}>{chip.texto}</Chip>
        )}
        {broker.retenida ? <Chip tono="cautela">{T.estados.retenida}</Chip> : null}
      </div>
      {lineasDeBroker(broker).map((linea) => (
        <p key={linea} className={LINEA}>
          {linea}
        </p>
      ))}
      {ultimo ? <p className={LINEA}>{ultimo}</p> : null}
      {(broker.avisos ?? []).map((aviso) => (
        <p key={aviso} className={LINEA}>
          {aviso}
        </p>
      ))}
      <LecturaRetenida broker={broker} confirmando={confirmando} alConfirmar={alConfirmar} />
    </li>
  );
}
