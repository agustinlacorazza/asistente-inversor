import { useId, useState } from "react";
import { Cifra } from "../../dominio";
import { TEXTOS } from "../../textos";
import { Boton, BotonIcono, Esqueleto, Icono, Popover, PopoverCerrar, SinDato } from "../../ui";
import type { TarjetaModelo } from "./metricasTipos";

const T = TEXTOS.decidir.metricas;

const CLASE_TARJETA =
  "flex min-h-[148px] min-w-0 flex-col gap-2 rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie p-[var(--esp-tarjeta-metrica)]";
/**
 * La fila de la etiqueta reserva siempre dos renglones (2 × 16 = 32): así la cifra arranca a la misma altura en las
 * seis tarjetas aunque una etiqueta ocupe uno y otra dos. El texto completo está en el popover de detalle.
 */
const CLASE_ETIQUETA =
  "m-0 flex min-h-[32px] items-start justify-between gap-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2";
const CLASE_TEXTO_ETIQUETA = "min-w-0 line-clamp-2";

function DetalleMetrica({ modelo, idTitulo }: { modelo: TarjetaModelo; idTitulo: string }) {
  const d = modelo.detalle;
  return (
    <div className="flex flex-col gap-2 p-4 text-[length:var(--texto-cuerpo-sm)] leading-[20px]">
      <p id={idTitulo} className="m-0 font-semibold text-texto">
        {d.titulo}
      </p>
      {d.valorExacto ? (
        <p className="m-0 text-texto">
          {T.valorExacto}: <span className="font-semibold tabular-nums">{d.valorExacto}</span>
        </p>
      ) : null}
      <p className="m-0 text-texto-2">{d.queEs}</p>
      <ul className="m-0 flex list-none flex-col gap-2 p-0 text-texto-2">
        {d.lineas.map((linea) => (
          <li key={linea}>{linea}</li>
        ))}
      </ul>
      {d.procedencia ? <p className="m-0 text-texto-2">{d.procedencia}</p> : null}
      <p className="m-0 text-texto-2">{T.avisoEstimacion}</p>
      <PopoverCerrar asChild>
        <Boton variante="secundario" tamano="sm" className="self-end">
          {T.cerrarDetalle}
        </Boton>
      </PopoverCerrar>
    </div>
  );
}

/** Una tarjeta de la fila de resultados (G24 §1.2): etiqueta y detalle, cifra, contexto y procedencia. */
export function TarjetaMetrica({
  modelo,
  destacada,
  detalleAbiertoInicial = false,
}: {
  modelo: TarjetaModelo;
  destacada: boolean;
  /** Para el Muestrario: la tarjeta arranca con el detalle abierto. */
  detalleAbiertoInicial?: boolean;
}) {
  const idTitulo = useId();
  const [abierto, setAbierto] = useState(detalleAbiertoInicial);
  const tamano = destacada ? "metrica" : "kpi";
  const cifra = modelo.cifra;

  return (
    <div className={CLASE_TARJETA} data-metrica={modelo.id} data-estado={modelo.estado}>
      <dt className={CLASE_ETIQUETA}>
        <span className={CLASE_TEXTO_ETIQUETA}>{modelo.etiqueta}</span>
        <Popover
          abierto={abierto}
          alCambiar={setAbierto}
          idTitulo={idTitulo}
          lado="bottom"
          alinear="end"
          disparador={
            <BotonIcono
              icono="Info"
              tamanoIcono={14}
              etiqueta={T.verDetalle(modelo.etiqueta)}
              className="-mt-2 -mr-2 shrink-0"
            />
          }
        >
          <DetalleMetrica modelo={modelo} idTitulo={idTitulo} />
        </Popover>
      </dt>
      <dd className="m-0 flex min-w-0 flex-1 flex-col gap-1" data-procedencia={modelo.referencia}>
        {modelo.estado === "vacio" ? (
          <p className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
            {T.aporteVacio}
          </p>
        ) : modelo.estado === "sd" ? (
          <>
            <SinDato tamano="cifra" className={destacada ? "text-metrica" : undefined} />
            <p className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
              {modelo.motivo}
            </p>
          </>
        ) : (
          <>
            <div className="flex items-center gap-2">
              {modelo.icono ? (
                <Icono
                  nombre={modelo.icono}
                  size={20}
                  className="shrink-0 text-texto-2"
                  aria-hidden="true"
                />
              ) : null}
              <div aria-hidden="true" className="min-w-0 flex-1">
                {cifra ? (
                  <Cifra
                    valor={cifra.valor}
                    formato={cifra.formato}
                    signo={cifra.signo}
                    etiqueta={modelo.etiqueta}
                    tamano={tamano}
                  />
                ) : null}
              </div>
              <span className="sr-only">{modelo.lector}</span>
            </div>
            <p className="m-0 line-clamp-3 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
              {modelo.contexto}
            </p>
          </>
        )}
        {modelo.estado !== "vacio" ? (
          <p className="m-0 mt-auto truncate pt-1 text-[length:var(--texto-etiqueta)] leading-[16px] whitespace-nowrap text-texto-3">
            {modelo.procedencia}
          </p>
        ) : null}
      </dd>
    </div>
  );
}

/** La tarjeta mientras se calcula: la etiqueta real y esqueletos en lugar de cifra, contexto y procedencia. */
export function TarjetaMetricaCargando({ etiqueta }: { etiqueta: string }) {
  return (
    <div className={CLASE_TARJETA} data-estado="cargando">
      <dt className={CLASE_ETIQUETA}>
        <span className={CLASE_TEXTO_ETIQUETA}>{etiqueta}</span>
      </dt>
      <dd className="m-0 flex min-w-0 flex-1 flex-col gap-2">
        <Esqueleto retardoMs={0} className="h-7 w-[120px]" />
        <Esqueleto retardoMs={0} className="h-3 w-[160px] max-w-full" />
        <Esqueleto retardoMs={0} className="h-3 w-[100px] max-w-full" />
        <Esqueleto retardoMs={0} className="mt-auto h-3 w-24" />
      </dd>
    </div>
  );
}
