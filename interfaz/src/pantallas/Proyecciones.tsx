import { useMutation } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { dolares } from "../formato";
import { useUltimoInforme } from "../funciones/informe";
import { GraficoAbanico, type PuntoAbanico } from "../graficos";
import {
  SinDato,
  Boton,
  Campo,
  CampoMonto,
  Esqueleto,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

interface FilaEstres {
  episodio?: string;
  nombre?: string;
  caida?: number | null;
  meses_recuperacion?: number | null;
}

export default function Proyecciones() {
  const infQuery = useUltimoInforme();
  const inf = infQuery.data;

  const [inicial, setInicial] = useState<number | null>(1_000_000);
  const [aporte, setAporte] = useState<number | null>(500_000);
  const [anios, setAnios] = useState(10);
  const [meta, setMeta] = useState<number | null>(50_000);
  const [simResult, setSimResult] = useState<Record<string, unknown> | null>(null);

  const simular = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.POST("/api/v1/simulaciones", {
          body: {
            pesos: { mercado_amplio: 0.35, bonos_usd: 0.25, refugio: 0.15, dolares: 0.25 },
            aporte: String(aporte ?? 0),
            inicial: String(inicial ?? 0),
            anios,
            meta: meta !== null ? String(meta) : null,
          },
        }),
      ),
    onSuccess: (res) => {
      setSimResult(res);
    },
  });

  useEffect(() => {
    if (inf?.proyeccion && !simResult) {
      setSimResult(inf.proyeccion);
    }
  }, [inf, simResult]);

  if (infQuery.isLoading) return <Esqueleto className="h-64 w-full" />;

  const serie = (simResult?.trayectoria ?? simResult?.anios ?? []) as Array<Record<string, number>>;
  const puntosAbanico: PuntoAbanico[] = serie.map((s, i) => ({
    etiqueta: `Año ${s.anio ?? i + 1}`,
    x: s.anio ?? i + 1,
    p10: Number(s.p10 ?? 0),
    p25: Number(s.p25 ?? s.p10 ?? 0),
    p50: Number(s.p50 ?? 0),
    p75: Number(s.p75 ?? s.p90 ?? 0),
    p90: Number(s.p90 ?? 0),
  }));

  const filasEstres = (inf?.estres ?? []) as FilaEstres[];
  const colsEstres: ColumnaTabla<FilaEstres>[] = [
    {
      clave: "ep",
      titulo: "Episodio histórico",
      renderizar: (f) => f.episodio ?? f.nombre ?? "Escenario",
      textoCsv: (f) => f.episodio ?? f.nombre ?? "",
    },
    {
      clave: "caida",
      titulo: "Caída máxima",
      alineacion: "derecha",
      renderizar: (f) =>
        typeof f.caida === "number" ? `${(f.caida * 100).toFixed(1)}%` : <SinDato />,
      textoCsv: (f) => String(f.caida ?? ""),
    },
    {
      clave: "rec",
      titulo: "Meses de recuperación",
      alineacion: "derecha",
      renderizar: (f) =>
        f.meses_recuperacion != null ? String(f.meses_recuperacion) : <SinDato />,
      textoCsv: (f) => String(f.meses_recuperacion ?? ""),
    },
  ];

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-4 lg:grid-cols-12">
        <div className="lg:col-span-4">
          <Tarjeta titulo="Parámetros de proyección">
            <div className="flex flex-col gap-3">
              <CampoMonto etiqueta="Capital inicial (ARS)" valor={inicial} alCambiar={setInicial} />
              <CampoMonto etiqueta="Aporte mensual (ARS)" valor={aporte} alCambiar={setAporte} />
              <Campo
                etiqueta="Horizonte (años)"
                type="number"
                min={1}
                max={30}
                value={String(anios)}
                onChange={(e) => setAnios(Math.max(1, Math.min(30, Number(e.target.value) || 10)))}
              />
              <CampoMonto
                etiqueta="Meta estimada (US$)"
                valor={meta}
                alCambiar={setMeta}
                paso={5000}
              />
              <Boton
                variante="primario"
                cargando={simular.isPending}
                onClick={() => simular.mutate()}
              >
                Simular escenario
              </Boton>
            </div>
          </Tarjeta>
        </div>

        <div className="lg:col-span-8">
          <GraficoAbanico
            titulo="Abanico de proyección (P10–P90)"
            puntos={puntosAbanico}
            meta={meta}
            formatearY={(v) => dolares(v)}
            nombreArchivoCsv="proyeccion_abanico.csv"
          />
        </div>
      </div>

      <Tarjeta titulo="Escenarios históricos de estrés">
        <Tabla
          incrustada
          filas={filasEstres}
          columnas={colsEstres}
          claveFila={(f) => f.episodio ?? f.nombre ?? JSON.stringify(f)}
          nombreArchivoCsv="estres_historico.csv"
          etiquetaTabla="Escenarios de estrés"
        />
      </Tarjeta>
    </div>
  );
}
