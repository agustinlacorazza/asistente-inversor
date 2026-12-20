import { useUltimoInforme } from "../funciones/informe";
import { dolares, fechaCorta, numero, porcentaje } from "../formato";
import { GraficoDispersion, type PuntoDispersion } from "../graficos";
import {
  SinDato,
  conDato,
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

interface BonoRow {
  ticker: string;
  ley?: string;
  precio_usd?: number | null;
  tir?: number | null;
  duracion?: number | null;
  paridad?: number | null;
  volumen?: number | null;
  cronograma_verificado?: boolean;
}

export default function Bonos() {
  const infQuery = useUltimoInforme();
  if (infQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (infQuery.isError) {
    return <EstadoError error={infQuery.error} alReintentar={() => void infQuery.refetch()} />;
  }
  const inf = infQuery.data;
  if (!inf) {
    return (
      <EstadoVacio
        titulo="Sin análisis de bonos aún"
        descripcion="Generá un informe para ver TIR, duración y paridad."
      />
    );
  }

  const bonos = inf.bonos as unknown as BonoRow[];
  const puntos: PuntoDispersion[] = bonos
    .filter((b) => typeof b.duracion === "number" && typeof b.tir === "number")
    .map((b) => ({
      etiqueta: b.ticker,
      x: b.duracion as number,
      y: b.tir as number,
      serie: String(b.ley ?? "")
        .toLowerCase()
        .includes("ny")
        ? "ny"
        : "local",
    }));

  const columnas: ColumnaTabla<BonoRow>[] = [
    {
      clave: "ticker",
      titulo: "Bono",
      ordenarPor: (b) => b.ticker,
      renderizar: (b) => (
        <div className="flex items-center gap-2">
          <span className="font-semibold">{b.ticker}</span>
          {b.cronograma_verificado === false ? (
            <Chip tono="cautela">Cronograma sin verificar</Chip>
          ) : null}
        </div>
      ),
      textoCsv: (b) => b.ticker,
    },
    {
      clave: "ley",
      titulo: "Ley",
      renderizar: (b) => {
        const key = String(b.ley ?? "").toLowerCase();
        if (key === "local" || key === "ar") return "Local";
        if (key === "ny") return "Nueva York";
        return b.ley ?? <SinDato />;
      },
      textoCsv: (b) => b.ley ?? "",
    },
    {
      clave: "precio",
      titulo: "Precio (US$)",
      alineacion: "derecha",
      ordenarPor: (b) => b.precio_usd ?? null,
      renderizar: (b) => conDato(b.precio_usd, (v) => dolares(v)),
      textoCsv: (b) => String(b.precio_usd ?? ""),
    },
    {
      clave: "tir",
      titulo: "TIR",
      alineacion: "derecha",
      ordenarPor: (b) => b.tir ?? null,
      renderizar: (b) => conDato(b.tir, (v) => porcentaje(v, 1)),
      textoCsv: (b) => porcentaje(b.tir ?? null, 1),
    },
    {
      clave: "dur",
      titulo: "Duración",
      alineacion: "derecha",
      ordenarPor: (b) => b.duracion ?? null,
      renderizar: (b) => conDato(b.duracion, (v) => numero(v, 1)),
      textoCsv: (b) => String(b.duracion ?? ""),
    },
    {
      clave: "par",
      titulo: "Paridad",
      alineacion: "derecha",
      ordenarPor: (b) => b.paridad ?? null,
      renderizar: (b) => conDato(b.paridad, (v) => porcentaje(v, 1)),
      textoCsv: (b) => porcentaje(b.paridad ?? null, 1),
    },
  ];

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta titulo="Bonos soberanos" subtitulo={`Cierre al ${fechaCorta(inf.fecha)}`}>
        <Tabla
          incrustada
          filas={bonos}
          columnas={columnas}
          claveFila={(b) => b.ticker}
          nombreArchivoCsv="bonos_soberanos.csv"
          etiquetaTabla="Bonos soberanos"
        />
      </Tarjeta>

      <GraficoDispersion
        titulo="Curva TIR vs duración"
        etiquetaX="Duración (años)"
        etiquetaY="TIR anual"
        puntos={puntos}
        nombreArchivoCsv="curva_bonos.csv"
      />
    </div>
  );
}
