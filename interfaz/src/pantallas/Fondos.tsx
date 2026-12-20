import { useUltimoInforme } from "../funciones/informe";
import { grande, porcentaje } from "../formato";
import {
  SinDato,
  conDato,
  CeldaCalor,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

interface FondoRow {
  nombre: string;
  categoria?: string;
  r1m?: number | null;
  r3m?: number | null;
  r12m?: number | null;
  patrimonio?: number | null;
}

export default function Fondos() {
  const infQuery = useUltimoInforme();
  if (infQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (infQuery.isError) {
    return <EstadoError error={infQuery.error} alReintentar={() => void infQuery.refetch()} />;
  }
  const inf = infQuery.data;
  if (!inf) {
    return (
      <EstadoVacio
        titulo="Sin fondos comunes disponibles"
        descripcion="Generá un informe para ver la tabla de FCI."
      />
    );
  }

  const fondos = inf.fondos as unknown as FondoRow[];
  const columnas: ColumnaTabla<FondoRow>[] = [
    {
      clave: "nombre",
      titulo: "Fondo",
      renderizar: (f) => <span className="font-medium">{f.nombre}</span>,
      textoCsv: (f) => f.nombre,
    },
    {
      clave: "cat",
      titulo: "Categoría",
      renderizar: (f) => f.categoria ?? <SinDato />,
      textoCsv: (f) => f.categoria ?? "",
    },
    {
      clave: "r1m",
      titulo: "1 m",
      alineacion: "derecha",
      renderizar: (f) => <CeldaCalor valor={f.r1m ?? null} />,
      textoCsv: (f) => porcentaje(f.r1m ?? null),
    },
    {
      clave: "r3m",
      titulo: "3 m",
      alineacion: "derecha",
      renderizar: (f) => <CeldaCalor valor={f.r3m ?? null} />,
      textoCsv: (f) => porcentaje(f.r3m ?? null),
    },
    {
      clave: "r12m",
      titulo: "12 m",
      alineacion: "derecha",
      renderizar: (f) => <CeldaCalor valor={f.r12m ?? null} />,
      textoCsv: (f) => porcentaje(f.r12m ?? null),
    },
    {
      clave: "pat",
      titulo: "Patrimonio",
      alineacion: "derecha",
      renderizar: (f) => conDato(f.patrimonio, (v) => grande(v)),
      textoCsv: (f) => String(f.patrimonio ?? ""),
    },
  ];

  return (
    <Tarjeta titulo="Fondos comunes de inversión">
      <Tabla
        incrustada
        filas={fondos}
        columnas={columnas}
        claveFila={(f) => f.nombre}
        nombreArchivoCsv="fondos_fci.csv"
        etiquetaTabla="Fondos comunes"
      />
    </Tarjeta>
  );
}
