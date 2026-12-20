import { TEXTOS } from "../../../textos";
import { Boton, Esqueleto, EstadoError, Icono, Tarjeta } from "../../../ui";
import { lineaDeResultado } from "./estadoTarifa";
import { FilaTarifaBroker } from "./FilaTarifaBroker";
import type { ResultadoLecturaTarifa, TarifarioBroker } from "./tipos";

const T = TEXTOS.tarifas;

export interface PropiedadesTarifasVista {
  brokers: readonly TarifarioBroker[];
  cargando: boolean;
  error: unknown;
  /** «Actualizar tarifas» en curso: el pedido es síncrono. */
  buscando: boolean;
  resultados: readonly ResultadoLecturaTarifa[] | null;
  confirmado: string | null;
  errorTexto: string | null;
  confirmandoId: string | null;
  /** Ningún broker se puede leer: el botón queda deshabilitado con su motivo. */
  sinLegibles: boolean;
  alActualizar: () => void;
  alConfirmar: (broker: TarifarioBroker) => void;
  alReintentar: () => void;
}

/** La tarjeta «Tarifas de brokers» sin red: la usa la pantalla y también el Muestrario UI. */
export function TarifasBrokersVista(p: PropiedadesTarifasVista) {
  const boton = (
    <Boton
      variante="secundario"
      icono="RefreshCw"
      cargando={p.buscando}
      motivoDeshabilitado={p.sinLegibles ? T.sinBrokersLegibles : undefined}
      onClick={p.alActualizar}
    >
      {p.buscando ? T.buscando : T.actualizar}
    </Boton>
  );

  return (
    <Tarjeta titulo={T.titulo} subtitulo={T.subtitulo} accion={boton}>
      <div
        role="status"
        aria-live="polite"
        aria-label={T.resultadoTitulo}
        className="mb-3 empty:hidden"
      >
        {p.buscando ? (
          <p className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
            {T.buscandoAnuncio}
          </p>
        ) : p.confirmado ? (
          <p className="m-0 flex items-start gap-2 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto">
            <Icono nombre="CircleCheck" size={16} className="mt-1 shrink-0 text-positivo" />
            <span>{p.confirmado}</span>
          </p>
        ) : p.resultados ? (
          <ul className="m-0 flex list-none flex-col gap-1 p-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto">
            {p.resultados.map((r) => (
              <li key={r.broker}>{lineaDeResultado(r)}</li>
            ))}
          </ul>
        ) : null}
      </div>
      {p.errorTexto ? (
        <p
          role="alert"
          className="m-0 mb-3 flex items-start gap-2 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto"
        >
          <Icono nombre="OctagonAlert" size={16} className="mt-1 shrink-0 text-negativo" />
          <span>{p.errorTexto}</span>
        </p>
      ) : null}
      {p.cargando ? (
        <Esqueleto className="h-40 w-full" />
      ) : p.error ? (
        <EstadoError error={p.error} titulo={T.errorCarga} alReintentar={p.alReintentar} />
      ) : (
        <ul aria-label={T.lista} className="m-0 flex list-none flex-col p-0">
          {p.brokers.map((b) => (
            <FilaTarifaBroker
              key={b.broker}
              broker={b}
              confirmando={p.confirmandoId === b.broker}
              alConfirmar={() => p.alConfirmar(b)}
            />
          ))}
        </ul>
      )}
    </Tarjeta>
  );
}
