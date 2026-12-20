import type { components } from "../api/esquema";
import { pesos, porcentaje } from "../formato";
import { Chip, Interruptor, SinDato, Tarjeta } from "../ui";
import { Cifra } from "./Cifra";

export type DesgloseCostoApi = components["schemas"]["DesgloseCostoAPI"];

export function DesgloseCosto({ desglose }: { desglose: DesgloseCostoApi }) {
  return (
    <Tarjeta
      titulo={`${desglose.broker.toUpperCase()} (${desglose.plan})`}
      subtitulo={`${desglose.clase} · ${desglose.lado}`}
      accion={
        desglose.incierto ? (
          <Chip tono="cautela">Puede ser menor</Chip>
        ) : (
          <Chip tono="positivo">Confirmado</Chip>
        )
      }
    >
      <dl className="m-0 grid grid-cols-2 gap-y-2 text-xs">
        <dt className="text-texto-2">Comisión</dt>
        <dd className="m-0 text-right">
          <Cifra
            valor={desglose.comision.valor_ars}
            formato="pesos"
            procedencia={desglose.comision.procedencia}
          />
        </dd>
        <dt className="text-texto-2">Derechos de mercado</dt>
        <dd className="m-0 text-right">
          <Cifra
            valor={desglose.derechos.valor_ars}
            formato="pesos"
            procedencia={desglose.derechos.procedencia}
          />
        </dd>
        <dt className="text-texto-2">IVA</dt>
        <dd className="m-0 text-right">
          <Cifra
            valor={desglose.iva.valor_ars}
            formato="pesos"
            procedencia={desglose.iva.procedencia}
          />
        </dd>
        <dt className="font-semibold text-texto">Total estimado</dt>
        <dd className="tabular-nums m-0 text-right font-semibold text-texto">
          {desglose.total_ars != null ? (
            `${pesos(Number(desglose.total_ars))} (${porcentaje(desglose.total_fraccion, 2)})`
          ) : (
            <SinDato />
          )}
        </dd>
      </dl>
      {desglose.motivo_sd ? (
        <p className="m-0 mt-2 text-xs text-cautela">{desglose.motivo_sd}</p>
      ) : null}
    </Tarjeta>
  );
}

export function BrutoNeto({
  neto,
  alCambiar,
}: {
  neto: boolean;
  alCambiar: (neto: boolean) => void;
}) {
  return (
    <div className="flex items-center gap-3">
      <Interruptor
        etiqueta={neto ? "Rendimiento neto de costos" : "Rendimiento bruto"}
        activo={neto}
        alCambiar={alCambiar}
      />
    </div>
  );
}
