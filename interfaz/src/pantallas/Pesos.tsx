import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import type { components } from "../api/esquema";
import { numero, pesos, porcentaje } from "../formato";
import { GraficoBarras } from "../graficos";
import { useUltimoInforme } from "../funciones/informe";
import { TEXTOS } from "../textos";
import {
  SinDato,
  conDato,
  Alerta,
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  PanelLateral,
  Segmentado,
  Tabla,
  TablaFinanciera,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

type InstrumentoItem = components["schemas"]["InstrumentoMercadoAPI"];
type FlujoItem = components["schemas"]["FlujoInstrumentoAPI"];

interface LetraRow {
  ticker: string;
  vence?: string;
  dias?: number | null;
  precio?: number | null;
  tem?: number | null;
  tna?: number | null;
}

const TIPOS_MAPA: Record<string, string> = TEXTOS.rentaFijaAmpliada.tipos;

const FILTROS_TIPO = [
  { valor: "todos", etiqueta: TEXTOS.rentaFijaAmpliada.tipos.todos },
  { valor: "bono_cer", etiqueta: TEXTOS.rentaFijaAmpliada.tipos.bono_cer },
  { valor: "bono_tamar", etiqueta: TEXTOS.rentaFijaAmpliada.tipos.bono_tamar },
  { valor: "bono_dual", etiqueta: TEXTOS.rentaFijaAmpliada.tipos.bono_dual },
  { valor: "bono_dl", etiqueta: TEXTOS.rentaFijaAmpliada.tipos.bono_dl },
  { valor: "on", etiqueta: TEXTOS.rentaFijaAmpliada.tipos.on },
  { valor: "bopreal", etiqueta: TEXTOS.rentaFijaAmpliada.tipos.bopreal },
  { valor: "letra", etiqueta: TEXTOS.rentaFijaAmpliada.tipos.letra },
] as const;

export default function Pesos() {
  const infQuery = useUltimoInforme();
  const [tipoFiltro, setTipoFiltro] = useState<string>("todos");
  const [tickerSeleccionado, setTickerSeleccionado] = useState<string | null>(null);

  const instQuery = useQuery({
    queryKey: ["mercado", "instrumentos"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/mercado/instrumentos")),
  });

  const flujosQuery = useQuery({
    queryKey: ["mercado", "instrumentos", "flujos", tickerSeleccionado],
    enabled: Boolean(tickerSeleccionado),
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/mercado/instrumentos/{ticker}/flujos", {
          params: { path: { ticker: tickerSeleccionado ?? "" } },
        }),
      ),
  });

  const itemsAmpliados = useMemo(() => {
    const base = (instQuery.data?.items ?? []).filter((it) => it.tipo !== "bono_usd");
    if (tipoFiltro === "todos") return base;
    return base.filter((it) => it.tipo === tipoFiltro);
  }, [instQuery.data, tipoFiltro]);

  if (infQuery.isLoading && instQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (infQuery.isError && instQuery.isError) {
    return (
      <EstadoError
        error={instQuery.error ?? infQuery.error}
        alReintentar={() => {
          void instQuery.refetch();
          void infQuery.refetch();
        }}
      />
    );
  }

  const inf = infQuery.data;
  const datosPesos = (inf?.pesos ?? {}) as {
    letras?: LetraRow[];
    plazos_fijos?: Array<Record<string, unknown>>;
  };
  const letras = datosPesos.letras ?? [];

  const columnasAmpliadas: ColumnaTabla<InstrumentoItem>[] = [
    {
      clave: "ticker",
      titulo: "Instrumento",
      renderizar: (it) => (
        <div className="flex flex-col">
          <span className="font-semibold text-texto">{it.ticker}</span>
          <span className="text-xs text-texto-2">{it.emisor}</span>
        </div>
      ),
      textoCsv: (it) => it.ticker,
    },
    {
      clave: "tipo",
      titulo: "Tipo",
      renderizar: (it) => <Chip tono="neutral">{TIPOS_MAPA[it.tipo] ?? it.tipo}</Chip>,
      textoCsv: (it) => TIPOS_MAPA[it.tipo] ?? it.tipo,
    },
    {
      clave: "tir",
      titulo: "TIR",
      alineacion: "derecha",
      mono: true,
      renderizar: (it) => (it.tir != null ? porcentaje(it.tir, 2) : <SinDato />),
      textoCsv: (it) => (it.tir != null ? porcentaje(it.tir, 2) : TEXTOS.consultasIA.sinDato),
    },
    {
      clave: "duracion",
      titulo: "Duración",
      alineacion: "derecha",
      mono: true,
      renderizar: (it) => (it.duracion != null ? `${numero(it.duracion, 2)} años` : <SinDato />),
      textoCsv: (it) => (it.duracion != null ? numero(it.duracion, 2) : ""),
    },
    {
      clave: "paridad",
      titulo: "Paridad",
      alineacion: "derecha",
      mono: true,
      renderizar: (it) => (it.paridad != null ? porcentaje(it.paridad, 1) : <SinDato />),
      textoCsv: (it) => (it.paridad != null ? porcentaje(it.paridad, 1) : ""),
    },
    {
      clave: "vencimiento",
      titulo: "Vencimiento",
      renderizar: (it) => it.vencimiento ?? <SinDato />,
      textoCsv: (it) => it.vencimiento ?? "",
    },
    {
      clave: "volumen",
      titulo: "Volumen",
      alineacion: "derecha",
      mono: true,
      renderizar: (it) => (it.volumen != null ? pesos(it.volumen) : <SinDato />),
      textoCsv: (it) => (it.volumen != null ? String(it.volumen) : ""),
    },
    {
      clave: "estado",
      titulo: "Estado",
      renderizar: (it) => {
        if (it.estado === "analizado") {
          return <Chip tono="positivo">{TEXTOS.rentaFijaAmpliada.analizado}</Chip>;
        }
        if (it.estado === "sin_cronograma") {
          return <Chip tono="cautela">{TEXTOS.rentaFijaAmpliada.sinCronograma}</Chip>;
        }
        return (
          <Chip tono="neutral" conIcono>
            {TEXTOS.rentaFijaAmpliada.sinPrecio}
          </Chip>
        );
      },
      textoCsv: (it) => it.aviso ?? it.estado,
    },
  ];

  const columnasLetras: ColumnaTabla<LetraRow>[] = [
    {
      clave: "ticker",
      titulo: "Letra",
      renderizar: (l) => <span className="font-semibold">{l.ticker}</span>,
      textoCsv: (l) => l.ticker,
    },
    {
      clave: "vence",
      titulo: "Vencimiento",
      renderizar: (l) => l.vence ?? <SinDato />,
      textoCsv: (l) => l.vence ?? "",
    },
    {
      clave: "dias",
      titulo: "Días",
      alineacion: "derecha",
      renderizar: (l) => conDato(l.dias, (v) => numero(v, 0)),
      textoCsv: (l) => String(l.dias ?? ""),
    },
    {
      clave: "precio",
      titulo: "Precio",
      alineacion: "derecha",
      renderizar: (l) => conDato(l.precio, (v) => pesos(v)),
      textoCsv: (l) => String(l.precio ?? ""),
    },
    {
      clave: "tem",
      titulo: "TEM",
      alineacion: "derecha",
      renderizar: (l) => conDato(l.tem, (v) => porcentaje(v, 2)),
      textoCsv: (l) => porcentaje(l.tem ?? null, 2),
    },
    {
      clave: "tna",
      titulo: "TNA",
      alineacion: "derecha",
      renderizar: (l) => conDato(l.tna, (v) => porcentaje(v, 1)),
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

  const flujosDetalle = flujosQuery.data?.flujos ?? [];
  const maxFlujo = flujosDetalle.reduce((m, f) => Math.max(m, f.monto), 0) || 1;

  const columnasFlujos: ColumnaTabla<FlujoItem>[] = [
    {
      clave: "fecha",
      titulo: "Fecha",
      renderizar: (f) => f.fecha,
      textoCsv: (f) => f.fecha,
    },
    {
      clave: "interes",
      titulo: TEXTOS.rentaFijaAmpliada.interes,
      alineacion: "derecha",
      mono: true,
      renderizar: (f) => numero(f.interes, 2),
      textoCsv: (f) => String(f.interes),
    },
    {
      clave: "capital",
      titulo: TEXTOS.rentaFijaAmpliada.amortizacion,
      alineacion: "derecha",
      mono: true,
      renderizar: (f) => numero(f.capital, 2),
      textoCsv: (f) => String(f.capital),
    },
    {
      clave: "monto",
      titulo: "Total",
      alineacion: "derecha",
      mono: true,
      renderizar: (f) => `${numero(f.monto, 2)} ${f.moneda}`,
      textoCsv: (f) => String(f.monto),
    },
    {
      clave: "procedencia",
      titulo: TEXTOS.rentaFijaAmpliada.procedencia,
      renderizar: (f) => <span className="text-xs text-texto-2">{f.procedencia.referencia}</span>,
      textoCsv: (f) => f.procedencia.fuente,
    },
  ];

  if (!inf && itemsAmpliados.length === 0) {
    return (
      <EstadoVacio
        titulo="Sin datos de instrumentos en pesos"
        descripcion="Generá un informe para ver Lecaps, CER, TAMAR, duales y ON."
      />
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo={TEXTOS.rentaFijaAmpliada.titulo}
        subtitulo={TEXTOS.rentaFijaAmpliada.subtitulo}
      >
        <div className="mb-3 overflow-x-auto">
          <Segmentado
            etiqueta={TEXTOS.rentaFijaAmpliada.filtroEtiqueta}
            valor={tipoFiltro}
            alCambiar={setTipoFiltro}
            tamano="sm"
            opciones={FILTROS_TIPO}
          />
        </div>
        <TablaFinanciera
          incrustada
          filas={itemsAmpliados}
          columnas={columnasAmpliadas}
          claveFila={(it) => it.ticker}
          alElegirFila={(it) => setTickerSeleccionado(it.ticker)}
          nombreArchivoCsv="renta_fija_pesos_y_on.csv"
          etiquetaTabla={TEXTOS.rentaFijaAmpliada.titulo}
          compacta
        />
      </Tarjeta>

      {letras.length > 0 ? (
        <>
          <Tarjeta titulo="Letras del Tesoro en pesos">
            <Tabla
              incrustada
              filas={letras}
              columnas={columnasLetras}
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
        </>
      ) : null}

      <PanelLateral
        abierto={Boolean(tickerSeleccionado)}
        alCerrar={() => setTickerSeleccionado(null)}
        ancho="amplio"
        titulo={tickerSeleccionado ? TEXTOS.rentaFijaAmpliada.flujosTitulo(tickerSeleccionado) : ""}
        descripcion={flujosQuery.data?.fuente_prospecto ?? undefined}
      >
        {flujosQuery.isLoading ? <Esqueleto className="h-48 w-full" /> : null}
        {flujosQuery.data?.aviso ? (
          <Alerta variante="cautela" className="mb-3">
            {flujosQuery.data.aviso}
          </Alerta>
        ) : null}
        {flujosDetalle.length > 0 ? (
          <div className="flex flex-col gap-4">
            <Tarjeta titulo={TEXTOS.rentaFijaAmpliada.barrasTitulo}>
              <div className="flex flex-col gap-2">
                {flujosDetalle.slice(0, 12).map((fl) => {
                  const pctInt = (fl.interes / maxFlujo) * 100;
                  const pctCap = (fl.capital / maxFlujo) * 100;
                  return (
                    <div
                      key={fl.fecha}
                      className="grid grid-cols-[88px_1fr_72px] items-center gap-2 text-xs"
                    >
                      <span className="tabular-nums text-texto-2">{fl.fecha}</span>
                      <div className="flex h-3 w-full overflow-hidden rounded-[var(--radio-sm)] bg-hundido">
                        <div className="bg-[var(--s1)]" style={{ width: `${pctInt}%` }} />
                        <div className="bg-[var(--s2)]" style={{ width: `${pctCap}%` }} />
                      </div>
                      <span className="tabular-nums text-right text-texto">
                        {numero(fl.monto, 2)}
                      </span>
                    </div>
                  );
                })}
                <div className="flex gap-4 pt-1 text-xs text-texto-2">
                  <span className="inline-flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full bg-[var(--s1)]" />
                    {TEXTOS.rentaFijaAmpliada.interes}
                  </span>
                  <span className="inline-flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full bg-[var(--s2)]" />
                    {TEXTOS.rentaFijaAmpliada.amortizacion}
                  </span>
                </div>
              </div>
            </Tarjeta>
            <TablaFinanciera
              filas={flujosDetalle}
              columnas={columnasFlujos}
              claveFila={(f) => f.fecha}
              etiquetaTabla="Detalle de pagos y procedencia"
              compacta
            />
          </div>
        ) : !flujosQuery.isLoading ? (
          <EstadoVacio
            titulo={TEXTOS.rentaFijaAmpliada.sinCronograma}
            descripcion="No inventamos pagos ni amortizaciones sin un prospecto o aviso de pago verificado."
          />
        ) : null}
      </PanelLateral>
    </div>
  );
}
