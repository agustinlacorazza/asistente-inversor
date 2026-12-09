import { useUltimoInforme } from "../funciones/informe";
import { numero, pesos, porcentaje } from "../formato";
import { GraficoBarras } from "../graficos";
import { Esqueleto, EstadoError, EstadoVacio, Tabla, Tarjeta, type ColumnaTabla } from "../ui";

interface LetraRow {
  ticker: string;
  vence?: string;
  dias?: number | null;
  precio?: number | null;
  tem?: number | null;
  tna?: number | null;
}

export default function Pesos() {
  const infQuery = useUltimoInforme();
  if (infQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (infQuery.isError) {
    return <EstadoError error={infQuery.error} alReintentar={() => void infQuery.refetch()} />;
  }
  const inf = infQuery.data;
  if (!inf) {
    return (
      <EstadoVacio
        titulo="Sin datos de instrumentos en pesos"
        descripcion="Generá un informe mensual para ver Lecaps, cauciones y plazos fijos."
      />
    );
  }

  const datosPesos = inf.pesos as {
    letras?: LetraRow[];
    plazos_fijos?: Array<Record<string, unknown>>;
  };
  const letras = datosPesos.letras ?? [];

  const columnas: ColumnaTabla<LetraRow>[] = [
    {
      clave: "ticker",
      titulo: "Letra",
      renderizar: (l) => <span className="font-semibold">{l.ticker}</span>,
      textoCsv: (l) => l.ticker,
    },
    {
      clave: "vence",
      titulo: "Vencimiento",
      renderizar: (l) => l.vence ?? "s/d",
      textoCsv: (l) => l.vence ?? "",
    },
    {
      clave: "dias",
      titulo: "Días",
      alineacion: "derecha",
      renderizar: (l) => numero(l.dias ?? null, 0),
      textoCsv: (l) => String(l.dias ?? ""),
    },
    {
      clave: "precio",
      titulo: "Precio",
      alineacion: "derecha",
      renderizar: (l) => pesos(l.precio ?? null),
      textoCsv: (l) => String(l.precio ?? ""),
    },
    {
      clave: "tem",
      titulo: "TEM",
      alineacion: "derecha",
      renderizar: (l) => porcentaje(l.tem ?? null, 2),
      textoCsv: (l) => porcentaje(l.tem ?? null, 2),
    },
    {
      clave: "tna",
      titulo: "TNA",
      alineacion: "derecha",
      renderizar: (l) => porcentaje(l.tna ?? null, 1),
      textoCsv: (l) => porcentaje(l.tna ?? null, 1),
    },
  ];

  const barrasTem = letras
    .filter((l) => typeof l.tem === "number")
    .slice(0, 8)
    .map((l) => ({
      etiqueta: l.ticker,
      valor: (l.tem as number) * 100,
      textoValor: porcentaje(l.tem ?? null, 2),
    }));

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta titulo="Letras del Tesoro en pesos">
        <Tabla
          filas={letras}
          columnas={columnas}
          claveFila={(l) => l.ticker}
          nombreArchivoCsv="letras_pesos.csv"
          etiquetaTabla="Letras en pesos"
        />
      </Tarjeta>

      <GraficoBarras
        titulo="Tasa efectiva mensual (TEM) por vencimiento"
        items={barrasTem}
        nombreArchivoCsv="tem_letras.csv"
      />
    </div>
  );
}
