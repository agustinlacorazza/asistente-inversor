import { useUltimoInforme } from "../funciones/informe";
import { numero, porcentaje } from "../formato";
import {
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

interface ReglaRow {
  nombre: string;
  aprobada?: boolean;
  sharpe?: number | null;
  retorno_anual?: number | null;
  max_caida?: number | null;
  motivo?: string;
}

export default function Estrategias() {
  const infQuery = useUltimoInforme();
  if (infQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (infQuery.isError) {
    return <EstadoError error={infQuery.error} alReintentar={() => void infQuery.refetch()} />;
  }
  const inf = infQuery.data;
  if (!inf) {
    return (
      <EstadoVacio
        titulo="Sin pruebas históricas disponibles"
        descripcion="Generá un informe para ver qué reglas aprobaron las 4 condiciones históricas."
      />
    );
  }

  const bt = inf.backtests as { reglas?: ReglaRow[]; total_probadas?: number };
  const reglas = bt.reglas ?? [];

  const columnas: ColumnaTabla<ReglaRow>[] = [
    {
      clave: "nombre",
      titulo: "Regla",
      renderizar: (r) => <span className="font-medium">{r.nombre}</span>,
      textoCsv: (r) => r.nombre,
    },
    {
      clave: "estado",
      titulo: "Criterio histórico",
      renderizar: (r) =>
        r.aprobada ? (
          <Chip tono="positivo" conIcono>
            Aprobada
          </Chip>
        ) : (
          <Chip tono="neutral">No aprobó</Chip>
        ),
      textoCsv: (r) => (r.aprobada ? "Aprobada" : "No aprobó"),
    },
    {
      clave: "sharpe",
      titulo: "Sharpe",
      alineacion: "derecha",
      renderizar: (r) => numero(r.sharpe ?? null, 2),
      textoCsv: (r) => String(r.sharpe ?? ""),
    },
    {
      clave: "ret",
      titulo: "Retorno anual",
      alineacion: "derecha",
      renderizar: (r) => porcentaje(r.retorno_anual ?? null, 1),
      textoCsv: (r) => porcentaje(r.retorno_anual ?? null, 1),
    },
    {
      clave: "dd",
      titulo: "Caída máx.",
      alineacion: "derecha",
      renderizar: (r) => porcentaje(r.max_caida ?? null, 1),
      textoCsv: (r) => porcentaje(r.max_caida ?? null, 1),
    },
  ];

  return (
    <Tarjeta
      titulo="Reglas y pruebas históricas"
      subtitulo={
        bt.total_probadas != null
          ? `Se probaron ${bt.total_probadas} reglas desde el inicio.`
          : "Una regla solo entra en la recomendación si aprueba todas las condiciones."
      }
    >
      <Tabla
        filas={reglas}
        columnas={columnas}
        claveFila={(r) => r.nombre}
        nombreArchivoCsv="reglas_pruebas.csv"
        etiquetaTabla="Reglas evaluadas"
      />
    </Tarjeta>
  );
}
