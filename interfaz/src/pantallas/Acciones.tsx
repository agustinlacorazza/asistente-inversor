import { useState } from "react";
import { useUltimoInforme } from "../funciones/informe";
import { dolares, fechaCorta, porcentaje } from "../formato";
import {
  SinDato,
  conDato,
  CeldaCalor,
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  PanelLateral,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

interface FilaAccion {
  ticker: string;
  nombre?: string;
  clase?: string;
  precio?: number | null;
  r1m?: number | null;
  r3m?: number | null;
  r6m?: number | null;
  r12m?: number | null;
  volatilidad?: number | null;
  drawdown?: number | null;
  sobre_mm200?: boolean | null;
}

export default function Acciones() {
  const infQuery = useUltimoInforme();
  const [detalle, setDetalle] = useState<FilaAccion | null>(null);

  if (infQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (infQuery.isError) {
    return <EstadoError error={infQuery.error} alReintentar={() => void infQuery.refetch()} />;
  }
  const inf = infQuery.data;
  if (!inf) {
    return (
      <EstadoVacio
        titulo="Sin datos de acciones y CEDEARs"
        descripcion="Generá un informe para ver métricas de renta variable."
      />
    );
  }

  const filas: FilaAccion[] = [
    ...(inf.renta_variable as unknown as FilaAccion[]),
    ...(inf.acciones_ar as unknown as FilaAccion[]),
  ];

  const columnas: ColumnaTabla<FilaAccion>[] = [
    {
      clave: "ticker",
      titulo: "Instrumento",
      ordenarPor: (f) => f.ticker,
      renderizar: (f) => (
        <button
          type="button"
          onClick={() => setDetalle(f)}
          className="border-0 bg-transparent p-0 font-semibold text-acento hover:underline cursor-pointer"
        >
          {f.ticker}
        </button>
      ),
      textoCsv: (f) => f.ticker,
    },
    {
      clave: "precio",
      titulo: "Precio",
      alineacion: "derecha",
      ordenarPor: (f) => f.precio ?? null,
      renderizar: (f) => conDato(f.precio, (v) => dolares(v)),
      textoCsv: (f) => String(f.precio ?? ""),
    },
    {
      clave: "r1m",
      titulo: "1 m",
      alineacion: "derecha",
      ordenarPor: (f) => f.r1m ?? null,
      renderizar: (f) => <CeldaCalor valor={f.r1m ?? null} />,
      textoCsv: (f) => porcentaje(f.r1m ?? null),
    },
    {
      clave: "r3m",
      titulo: "3 m",
      alineacion: "derecha",
      ordenarPor: (f) => f.r3m ?? null,
      renderizar: (f) => <CeldaCalor valor={f.r3m ?? null} />,
      textoCsv: (f) => porcentaje(f.r3m ?? null),
    },
    {
      clave: "r6m",
      titulo: "6 m",
      alineacion: "derecha",
      ordenarPor: (f) => f.r6m ?? null,
      renderizar: (f) => <CeldaCalor valor={f.r6m ?? null} />,
      textoCsv: (f) => porcentaje(f.r6m ?? null),
    },
    {
      clave: "r12m",
      titulo: "12 m",
      alineacion: "derecha",
      ordenarPor: (f) => f.r12m ?? null,
      renderizar: (f) => <CeldaCalor valor={f.r12m ?? null} />,
      textoCsv: (f) => porcentaje(f.r12m ?? null),
    },
    {
      clave: "mm200",
      titulo: "Tendencia MM200",
      renderizar: (f) =>
        f.sobre_mm200 === true ? (
          <Chip tono="positivo">Sobre MM200</Chip>
        ) : f.sobre_mm200 === false ? (
          <Chip tono="negativo">Debajo MM200</Chip>
        ) : (
          <SinDato />
        ),
      textoCsv: (f) => (f.sobre_mm200 ? "Sobre MM200" : "Debajo MM200"),
    },
  ];

  return (
    <>
      <Tarjeta titulo="Acciones y CEDEARs" subtitulo={`Actualizado al ${fechaCorta(inf.fecha)}`}>
        <Tabla
          incrustada
          filas={filas}
          columnas={columnas}
          claveFila={(f) => f.ticker}
          nombreArchivoCsv="acciones_cedears.csv"
          etiquetaTabla="Acciones y CEDEARs"
        />
      </Tarjeta>

      <PanelLateral
        abierto={detalle !== null}
        alCerrar={() => setDetalle(null)}
        titulo={detalle ? `${detalle.ticker}` : ""}
        descripcion={detalle?.nombre}
      >
        {detalle ? (
          <dl className="m-0 grid grid-cols-2 gap-y-2 text-sm">
            <dt className="text-texto-2">Clase</dt>
            <dd className="m-0 text-right font-medium">{detalle.clase ?? <SinDato />}</dd>
            <dt className="text-texto-2">Volatilidad anual</dt>
            <dd className="tabular-nums m-0 text-right">
              {porcentaje(detalle.volatilidad ?? null)}
            </dd>
            <dt className="text-texto-2">Caída desde máximo</dt>
            <dd className="tabular-nums m-0 text-right">{porcentaje(detalle.drawdown ?? null)}</dd>
          </dl>
        ) : null}
      </PanelLateral>
    </>
  );
}
