import { useQuery } from "@tanstack/react-query";
import { api, extraerDatos } from "../../api/cliente";
import { SinDato, Chip, Esqueleto, EstadoError, Tabla, Tarjeta, type ColumnaTabla } from "../../ui";

interface FuenteRow {
  nombre: string;
  estado?: string;
  fecha_dato?: string;
  uso_copia?: boolean;
  ms?: number | null;
}

export function FuentesTab() {
  const query = useQuery({
    queryKey: ["fuentes"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/fuentes")),
  });

  if (query.isLoading) return <Esqueleto className="h-48 w-full" />;
  if (query.isError)
    return <EstadoError error={query.error} alReintentar={() => void query.refetch()} />;

  const fuentes = ((query.data as { fuentes?: FuenteRow[] })?.fuentes ?? []) as FuenteRow[];
  const cols: ColumnaTabla<FuenteRow>[] = [
    { clave: "nombre", titulo: "Fuente", renderizar: (f) => f.nombre, textoCsv: (f) => f.nombre },
    {
      clave: "estado",
      titulo: "Estado",
      renderizar: (f) => (
        <Chip tono={f.uso_copia ? "cautela" : "positivo"}>
          {f.uso_copia ? "Usó copia local" : (f.estado ?? "Al día")}
        </Chip>
      ),
      textoCsv: (f) => f.estado ?? "",
    },
    {
      clave: "fecha",
      titulo: "Dato del",
      renderizar: (f) => f.fecha_dato ?? <SinDato />,
      textoCsv: (f) => f.fecha_dato ?? "",
    },
    {
      clave: "ms",
      titulo: "Latencia (ms)",
      alineacion: "derecha",
      renderizar: (f) => (f.ms != null ? String(f.ms) : <SinDato />),
      textoCsv: (f) => String(f.ms ?? ""),
    },
  ];

  return (
    <Tarjeta titulo="Estado de las fuentes externas">
      <Tabla
        incrustada
        filas={fuentes}
        columnas={cols}
        claveFila={(f) => f.nombre}
        nombreArchivoCsv="salud_fuentes.csv"
        etiquetaTabla="Fuentes de mercado"
      />
    </Tarjeta>
  );
}
