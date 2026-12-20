import type { components } from "../api/esquema";
import { numero, pesos, porcentaje } from "../formato";
import { TEXTOS } from "../textos";
import { SinDato, avisar, Boton, Tabla, Tarjeta, type ColumnaTabla } from "../ui";

export type CompraApi = components["schemas"]["CompraAPI"];

export interface PropiedadesListaCompras {
  compras: CompraApi[];
  sinAsignar?: string | number | null;
  titulo?: string;
}

export function ListaCompras({
  compras,
  sinAsignar,
  titulo = "Qué comprar ahora",
}: PropiedadesListaCompras) {
  const total = compras.reduce((acc, c) => acc + Number(c.monto || 0), 0);

  const copiarLista = async () => {
    const lineas = compras.map(
      (c) =>
        `${c.ticker}: ${c.cantidad ?? TEXTOS.estados.sinDato} u · ref ${pesos(c.precio ? Number(c.precio) : null)} · total ${pesos(Number(c.monto))}`,
    );
    try {
      await navigator.clipboard.writeText(lineas.join("\n"));
      avisar.exito("Lista de compras copiada al portapapeles.");
    } catch {
      avisar.info("No pudimos copiar al portapapeles en esta ventana.");
    }
  };

  const columnas: ColumnaTabla<CompraApi>[] = [
    {
      clave: "ticker",
      titulo: "Instrumento",
      ordenarPor: (c) => c.ticker,
      renderizar: (c) => (
        <div>
          <span className="font-semibold text-texto">{c.ticker}</span>
          {c.nota ? <span className="ml-2 text-xs text-texto-3">{c.nota}</span> : null}
        </div>
      ),
      textoCsv: (c) => c.ticker,
    },
    {
      clave: "cantidad",
      titulo: "Cantidad",
      alineacion: "derecha",
      ordenarPor: (c) =>
        c.cantidad === null || c.cantidad === undefined ? null : Number(c.cantidad),
      renderizar: (c) =>
        c.cantidad === null || c.cantidad === undefined ? (
          <SinDato />
        ) : (
          numero(Number(c.cantidad), Number.isInteger(Number(c.cantidad)) ? 0 : 2)
        ),
      textoCsv: (c) => (c.cantidad != null ? String(c.cantidad) : TEXTOS.estados.sinDato),
    },
    {
      clave: "precio",
      titulo: "Precio ref.",
      alineacion: "derecha",
      ordenarPor: (c) => (c.precio ? Number(c.precio) : null),
      renderizar: (c) => (c.precio ? pesos(Number(c.precio)) : <SinDato />),
      textoCsv: (c) => (c.precio != null ? String(c.precio) : TEXTOS.estados.sinDato),
    },
    {
      clave: "monto",
      titulo: "Monto",
      alineacion: "derecha",
      ordenarPor: (c) => Number(c.monto),
      renderizar: (c) => <span className="font-medium">{pesos(Number(c.monto))}</span>,
      textoCsv: (c) => String(c.monto),
    },
    {
      clave: "peso",
      titulo: "Peso",
      alineacion: "derecha",
      ordenarPor: (c) => (total > 0 ? Number(c.monto) / total : 0),
      renderizar: (c) => porcentaje(total > 0 ? Number(c.monto) / total : 0, 1),
      textoCsv: (c) => porcentaje(total > 0 ? Number(c.monto) / total : 0, 1),
    },
  ];

  const pieTexto = `Total asignado: ${pesos(total)} · Sin asignar / redondeo: ${pesos(
    sinAsignar != null ? Number(sinAsignar) : 0,
  )}`;

  return (
    <Tarjeta titulo={titulo} subtitulo={pieTexto}>
      <Tabla
        incrustada
        filas={compras}
        columnas={columnas}
        claveFila={(c) => `${c.ticker}-${c.monto}`}
        nombreArchivoCsv="compras_mes.csv"
        etiquetaTabla={titulo}
        accionesCabecera={
          compras.length > 0 ? (
            <Boton variante="fantasma" tamano="sm" icono="Copy" onClick={() => void copiarLista()}>
              Copiar lista
            </Boton>
          ) : null
        }
      />
    </Tarjeta>
  );
}
