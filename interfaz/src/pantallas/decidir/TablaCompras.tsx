import { numero, pesos, porcentaje } from "../../formato";
import { TEXTOS } from "../../textos";
import { etiquetaClase } from "../../textos/etiquetas";
import { Boton, Chip, TablaFinanciera, type ColumnaTabla } from "../../ui";
import type { FilaCompraTabla } from "./tipos";

const COLUMNAS: ColumnaTabla<FilaCompraTabla>[] = [
  {
    clave: "ticker",
    titulo: "Instrumento",
    ordenarPor: (f) => f.ticker,
    renderizar: (f) => (
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-mono text-cuerpo-sm font-semibold text-texto">
          {f.ticker === "LIQUIDEZ" ? "Liquidez" : f.ticker}
        </span>
        {f.lado === "venta" ? <Chip tono="cautela">Vender</Chip> : null}
        {f.nota ? <span className="text-etiqueta text-texto-3">{f.nota}</span> : null}
      </div>
    ),
    textoCsv: (f) => f.ticker,
  },
  {
    clave: "clase",
    titulo: "Clase",
    ordenarPor: (f) => etiquetaClase(f.clase),
    renderizar: (f) => <span className="text-texto-2">{etiquetaClase(f.clase)}</span>,
    textoCsv: (f) => etiquetaClase(f.clase),
  },
  {
    clave: "cantidad",
    titulo: "Cantidad",
    alineacion: "derecha",
    mono: true,
    ordenarPor: (f) => f.cantidad ?? -1,
    renderizar: (f) =>
      f.cantidad !== null ? (
        <span>
          {f.lado === "venta" ? `−${numero(Math.abs(f.cantidad), 0)}` : numero(f.cantidad, 0)}
        </span>
      ) : (
        <Chip tono="neutral">Sin dato</Chip>
      ),
    textoCsv: (f) => (f.cantidad !== null ? String(f.cantidad) : ""),
  },
  {
    clave: "precio",
    titulo: "Precio límite sugerido",
    alineacion: "derecha",
    mono: true,
    ordenarPor: (f) => (f.precio ? Number(f.precio) : -1),
    renderizar: (f) => (f.precio ? pesos(Number(f.precio)) : <Chip tono="neutral">Sin dato</Chip>),
    textoCsv: (f) => f.precio ?? "",
  },
  {
    clave: "monto",
    titulo: "Monto",
    alineacion: "derecha",
    mono: true,
    ordenarPor: (f) => f.monto,
    renderizar: (f) => (
      <span className="font-semibold text-texto">
        {f.lado === "venta" ? `−${pesos(f.monto)}` : pesos(f.monto)}
      </span>
    ),
    textoCsv: (f) => f.monto.toFixed(2).replace(".", ","),
  },
  {
    clave: "peso",
    titulo: "Peso",
    alineacion: "derecha",
    mono: true,
    ordenarPor: (f) => f.pesoPct,
    renderizar: (f) => porcentaje(f.pesoPct / 100, 1),
    textoCsv: (f) => f.pesoPct.toFixed(1).replace(".", ","),
  },
];

/** «Qué comprar ahora» con sus acciones (copiar la lista y pasar a órdenes). */
export function TablaCompras({
  filas,
  puedePasarAOrdenes,
  creandoLote,
  alCopiar,
  alPasarAOrdenes,
}: {
  filas: FilaCompraTabla[];
  puedePasarAOrdenes: boolean;
  creandoLote: boolean;
  alCopiar: () => void;
  alPasarAOrdenes: () => void;
}) {
  return (
    <TablaFinanciera
      titulo={TEXTOS.decidir.queComprarAhora}
      filas={filas}
      claveFila={(f) => f.clave}
      columnas={COLUMNAS}
      nombreArchivoCsv="compras_decidir.csv"
      etiquetaTabla={TEXTOS.decidir.queComprarAhora}
      accionesCabecera={
        <div className="flex flex-wrap items-center gap-2">
          <Boton variante="fantasma" tamano="sm" onClick={alCopiar}>
            {TEXTOS.resumen.copiarLista}
          </Boton>
          <Boton
            variante="secundario"
            tamano="sm"
            disabled={!puedePasarAOrdenes || creandoLote}
            cargando={creandoLote}
            title={
              !puedePasarAOrdenes
                ? "Aprobá esta compra primero para armar el lote manual"
                : undefined
            }
            onClick={alPasarAOrdenes}
          >
            {TEXTOS.decidir.pasarAOrdenes}
          </Boton>
        </div>
      }
    />
  );
}
