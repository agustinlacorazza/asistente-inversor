import { useQuery } from "@tanstack/react-query";
import { api, extraerDatos } from "../api/cliente";
import { numero, porcentaje } from "../formato";
import { useUltimoInforme } from "../funciones/informe";
import { TEXTOS } from "../textos";
import {
  Chip,
  conDato,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

interface ReglaRow {
  clave?: string;
  nombre: string;
  estado?: string;
  aprobada?: boolean;
  sharpe?: number | null;
  retorno_anual?: number | null;
  max_caida?: number | null;
  motivo?: string;
}

export default function Estrategias() {
  const infQuery = useUltimoInforme();
  const estQuery = useQuery({
    queryKey: ["estrategias", "ampliadas"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/estrategias")),
    retry: false,
  });

  if (infQuery.isLoading && estQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (infQuery.isError && estQuery.isError) {
    return (
      <EstadoError
        error={infQuery.error ?? estQuery.error}
        alReintentar={() => {
          void infQuery.refetch();
          void estQuery.refetch();
        }}
      />
    );
  }
  const inf = infQuery.data;
  const ampliadas = estQuery.data?.estrategias ?? [];
  if (!inf && ampliadas.length === 0) {
    return (
      <EstadoVacio
        titulo="Sin pruebas históricas disponibles"
        descripcion="Generá un informe para ver qué reglas aprobaron las 4 condiciones históricas."
      />
    );
  }

  const bt = (inf?.backtests ?? {}) as { reglas?: ReglaRow[]; total_probadas?: number };
  const reglasClasicas: ReglaRow[] = bt.reglas ?? [];
  const clavesClasicas = new Set(reglasClasicas.map((r) => r.clave ?? r.nombre));
  const reglasExtras: ReglaRow[] = ampliadas
    .filter((e) => !clavesClasicas.has(e.clave) && !clavesClasicas.has(e.nombre))
    .map((e) => ({
      clave: e.clave,
      nombre: e.nombre,
      estado: e.estado,
      aprobada: e.estado === "aprobada",
      sharpe: e.sharpe ?? null,
      retorno_anual: e.cagr ?? null,
      max_caida: e.caida ?? null,
    }));
  const reglas = [...reglasClasicas, ...reglasExtras];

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
      renderizar: (r) => {
        if (r.aprobada) {
          return <Chip tono="positivo">{TEXTOS.estrategias.aprobada}</Chip>;
        }
        if (r.estado === "referencia") {
          return <Chip tono="neutral">{TEXTOS.estrategias.referencia}</Chip>;
        }
        return (
          <Chip tono="neutral" conIcono>
            {TEXTOS.estrategias.informativa}
          </Chip>
        );
      },
      textoCsv: (r) =>
        r.aprobada
          ? TEXTOS.estrategias.aprobada
          : r.estado === "referencia"
            ? TEXTOS.estrategias.referencia
            : TEXTOS.estrategias.informativa,
    },
    {
      clave: "sharpe",
      titulo: "Sharpe",
      alineacion: "derecha",
      renderizar: (r) => conDato(r.sharpe, (v) => numero(v, 2)),
      textoCsv: (r) => String(r.sharpe ?? ""),
    },
    {
      clave: "ret",
      titulo: "Retorno anual",
      alineacion: "derecha",
      renderizar: (r) => conDato(r.retorno_anual, (v) => porcentaje(v, 1)),
      textoCsv: (r) => porcentaje(r.retorno_anual ?? null, 1),
    },
    {
      clave: "dd",
      titulo: "Caída máx.",
      alineacion: "derecha",
      renderizar: (r) => conDato(r.max_caida, (v) => porcentaje(v, 1)),
      textoCsv: (r) => porcentaje(r.max_caida ?? null, 1),
    },
  ];

  const totalProbadas = estQuery.data?.total_reglas_evaluadas || bt.total_probadas;

  return (
    <Tarjeta
      titulo="Reglas y pruebas históricas"
      subtitulo={
        totalProbadas != null
          ? `Se probaron ${totalProbadas} reglas desde el inicio (las no aprobadas quedan informativas).`
          : "Una regla solo entra en la recomendación si aprueba todas las condiciones."
      }
    >
      <Tabla
        incrustada
        filas={reglas}
        columnas={columnas}
        claveFila={(r) => r.clave ?? r.nombre}
        nombreArchivoCsv="reglas_pruebas.csv"
        etiquetaTabla="Reglas evaluadas"
      />
    </Tarjeta>
  );
}
