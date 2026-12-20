import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import type { components } from "../api/esquema";
import { Cifra } from "../dominio";
import { dolares, numero, pesos, porcentaje } from "../formato";
import { GraficoDesvioDivergente } from "../graficos";
import { TEXTOS } from "../textos";
import {
  SinDato,
  Alerta,
  Boton,
  Campo,
  CampoMonto,
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Interruptor,
  Selector,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";
import { AsistenteImportarCsv } from "./cartera/AsistenteImportarCsv";

type PosicionValuadaAPI = components["schemas"]["PosicionValuadaAPI"];
type CompraSugeridaAPI = components["schemas"]["CompraSugeridaAPI"];
type ResultadoCorridaAPI = components["schemas"]["ResultadoCorridaAPI"];
type BrokerId = NonNullable<components["schemas"]["AltaTenenciaPedido"]["broker"]>;

export default function Cartera() {
  const qc = useQueryClient();
  const [aporteCustom, setAporteCustom] = useState<number | null>(null);
  const [permitirVentas, setPermitirVentas] = useState(false);
  const [simulacionReb, setSimulacionReb] = useState<
    components["schemas"]["EstadoCarteraAPI"] | null
  >(null);

  const [fechaAlta, setFechaAlta] = useState("2026-12-08");
  const [brokerAlta, setBrokerAlta] = useState<BrokerId>("balanz");
  const [tickerAlta, setTickerAlta] = useState("");
  const [cantAlta, setCantAlta] = useState("");
  const [monedaAlta, setMonedaAlta] = useState<"ARS" | "USD">("ARS");
  const [precioAlta, setPrecioAlta] = useState("");

  const carteraQuery = useQuery({
    queryKey: ["cartera"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/cartera")),
  });

  const mutRebalanceo = useMutation({
    mutationFn: async (ventas: boolean) =>
      extraerDatos(
        await api.POST("/api/v1/cartera/rebalanceo", {
          body: {
            aporte_ars:
              aporteCustom !== null
                ? String(aporteCustom)
                : (carteraQuery.data?.aporte_ars ?? null),
            permitir_ventas: ventas,
          },
        }),
      ),
    onSuccess: (datos) => setSimulacionReb(datos),
  });

  const mutAlta = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.POST("/api/v1/cartera/tenencias", {
          body: {
            fecha: fechaAlta,
            broker: brokerAlta,
            ticker: tickerAlta.trim().toUpperCase(),
            cantidad: Number(cantAlta.replace(",", ".")),
            moneda: monedaAlta,
            precio_promedio: precioAlta.trim() ? precioAlta.trim().replace(",", ".") : null,
          },
        }),
      ),
    onSuccess: () => {
      setTickerAlta("");
      setCantAlta("");
      setPrecioAlta("");
      setSimulacionReb(null);
      void qc.invalidateQueries({ queryKey: ["cartera"] });
    },
  });

  const mutEliminar = useMutation({
    mutationFn: async (id: number) =>
      extraerDatos(
        await api.DELETE("/api/v1/cartera/tenencias/{tenencia_id}", {
          params: { path: { tenencia_id: id } },
        }),
      ),
    onSuccess: () => {
      setSimulacionReb(null);
      void qc.invalidateQueries({ queryKey: ["cartera"] });
    },
  });

  if (carteraQuery.isLoading) return <Esqueleto className="h-72 w-full" />;
  if (carteraQuery.isError) {
    return (
      <EstadoError error={carteraQuery.error} alReintentar={() => void carteraQuery.refetch()} />
    );
  }

  const estado = simulacionReb ?? carteraQuery.data;
  if (!estado) return null;

  const aporteMostrado = aporteCustom ?? Math.round(Number(estado.aporte_ars || 0));

  const colsTenencias: ColumnaTabla<PosicionValuadaAPI>[] = [
    {
      clave: "ticker",
      titulo: "Ticker",
      renderizar: (p) => (
        <div className="flex items-center gap-2">
          <span className="font-semibold text-texto">{p.ticker}</span>
          {!p.en_universo ? <Chip tono="cautela">Fuera de universo</Chip> : null}
        </div>
      ),
      textoCsv: (p) => p.ticker,
    },
    { clave: "broker", titulo: "Broker", renderizar: (p) => p.broker, textoCsv: (p) => p.broker },
    {
      clave: "cantidad",
      titulo: "Cantidad",
      alineacion: "derecha",
      renderizar: (p) => numero(Number(p.cantidad), 2),
      textoCsv: (p) => String(p.cantidad),
    },
    {
      clave: "valor_ars",
      titulo: "Valor ARS",
      alineacion: "derecha",
      renderizar: (p) =>
        p.valor_ars !== null ? (
          <Cifra
            valor={pesos(Number(p.valor_ars))}
            procedencia={{
              fuente: p.procedencia.fuente,
              referencia: p.procedencia.referencia,
              fecha_dato: p.procedencia.fecha_dato ?? null,
              metodo: p.procedencia.metodo,
            }}
          />
        ) : (
          <SinDato />
        ),
      textoCsv: (p) => p.valor_ars ?? TEXTOS.estados.sinDato,
    },
    {
      clave: "valor_usd",
      titulo: "Valor USD",
      alineacion: "derecha",
      renderizar: (p) => (p.valor_usd !== null ? dolares(Number(p.valor_usd)) : <SinDato />),
      textoCsv: (p) => p.valor_usd ?? TEXTOS.estados.sinDato,
    },
    {
      clave: "accion",
      titulo: "Acción",
      renderizar: (p) =>
        p.id !== null ? (
          <Boton
            variante="fantasma"
            tamano="sm"
            icono="Trash2"
            onClick={() => mutEliminar.mutate(p.id as number)}
          >
            Quitar
          </Boton>
        ) : null,
    },
  ];

  const colsRebalanceo: ColumnaTabla<CompraSugeridaAPI>[] = [
    {
      clave: "nombre",
      titulo: "Clase",
      renderizar: (r) => <span className="font-medium">{r.nombre}</span>,
    },
    {
      clave: "actual",
      titulo: "Actual",
      alineacion: "derecha",
      renderizar: (r) => porcentaje(r.peso_actual_pct / 100, 1),
    },
    {
      clave: "objetivo",
      titulo: "Objetivo",
      alineacion: "derecha",
      renderizar: (r) => porcentaje(r.peso_objetivo_pct / 100, 1),
    },
    {
      clave: "compra_ars",
      titulo: "Comprar (ARS)",
      alineacion: "derecha",
      renderizar: (r) => pesos(Number(r.compra_ars)),
    },
    ...(estado.permitir_ventas
      ? ([
          {
            clave: "venta_ars",
            titulo: "Vender (ARS)",
            alineacion: "derecha",
            renderizar: (r) =>
              Number(r.venta_ars) > 0
                ? `${pesos(Number(r.venta_ars))} (costo est. ${pesos(Number(r.costo_venta_ars ?? 0))})`
                : "—",
          },
        ] as ColumnaTabla<CompraSugeridaAPI>[])
      : []),
    {
      clave: "peso_final",
      titulo: "Peso final",
      alineacion: "derecha",
      renderizar: (r) => porcentaje(r.peso_final_pct / 100, 1),
    },
  ];

  const colsResultados: ColumnaTabla<ResultadoCorridaAPI>[] = [
    { clave: "fecha", titulo: "Corrida", renderizar: (r) => `#${r.corrida_id} · ${r.fecha}` },
    ...(["1m", "3m", "6m", "12m"] as const).map((h) => ({
      clave: h,
      titulo: h,
      alineacion: "derecha" as const,
      renderizar: (r: ResultadoCorridaAPI) => {
        const dato = r.horizontes[h];
        if (!dato || dato.recomendado_pct === null) return <SinDato />;
        const diff =
          dato.diferencia_pp !== null
            ? ` (${dato.diferencia_pp >= 0 ? "+" : ""}${numero(dato.diferencia_pp, 1)} pp)`
            : "";
        return `${porcentaje(dato.recomendado_pct / 100, 1)}${diff}`;
      },
    })),
  ];

  return (
    <div className="flex flex-col gap-5">
      <Alerta variante="info" titulo="Privacidad de tus tenencias">
        Tus cantidades y tenencias se calculan únicamente en esta computadora: nunca se envían a la
        IA ni salen en registros.
      </Alerta>

      <div className="grid gap-4 md:grid-cols-3">
        <Tarjeta titulo="Total valuado (ARS)" subtitulo="Solo instrumentos del universo">
          <div className="text-kpi font-semibold text-texto tabular-nums">
            {pesos(Number(estado.total_ars))}
          </div>
        </Tarjeta>
        <Tarjeta titulo="Total valuado (USD)" subtitulo="Convertido al dólar CCL vigente">
          <div className="text-kpi font-semibold text-texto tabular-nums">
            {dolares(Number(estado.total_usd))}
          </div>
        </Tarjeta>
        <Tarjeta titulo="Dólar CCL de referencia">
          <div className="text-kpi font-semibold text-texto tabular-nums">
            {estado.ccl_ars ? pesos(Number(estado.ccl_ars)) : <SinDato />}
          </div>
        </Tarjeta>
      </div>

      <Tarjeta titulo="Tenencias reales" subtitulo="Carga manual o importación desde CSV">
        <div className="mb-4 grid gap-3 border-t border-borde pt-4 md:grid-cols-6">
          <Campo
            etiqueta="Fecha"
            value={fechaAlta}
            onChange={(e) => setFechaAlta(e.target.value)}
          />
          <Selector
            etiqueta="Broker"
            valor={brokerAlta}
            opciones={[
              { valor: "balanz", etiqueta: "Balanz" },
              { valor: "cocos", etiqueta: "Cocos" },
              { valor: "iol", etiqueta: "IOL" },
              { valor: "bull", etiqueta: "Bull" },
              { valor: "ppi", etiqueta: "PPI" },
              { valor: "ieb", etiqueta: "IEB+" },
              { valor: "otro", etiqueta: "Otro" },
            ]}
            alCambiar={(v) => setBrokerAlta(v as BrokerId)}
          />
          <Campo
            etiqueta="Ticker"
            value={tickerAlta}
            onChange={(e) => setTickerAlta(e.target.value)}
            placeholder="Ej. SPY"
          />
          <Campo
            etiqueta="Cantidad"
            value={cantAlta}
            onChange={(e) => setCantAlta(e.target.value)}
            placeholder="10"
          />
          <Selector
            etiqueta="Moneda"
            valor={monedaAlta}
            opciones={[
              { valor: "ARS", etiqueta: "ARS" },
              { valor: "USD", etiqueta: "USD" },
            ]}
            alCambiar={(v) => setMonedaAlta(v as "ARS" | "USD")}
          />
          <div className="flex items-end">
            <Boton
              variante="primario"
              icono="Plus"
              disabled={!tickerAlta.trim() || !cantAlta.trim()}
              cargando={mutAlta.isPending}
              onClick={() => mutAlta.mutate()}
              className="w-full"
            >
              Agregar
            </Boton>
          </div>
        </div>

        {estado.tenencias.length === 0 ? (
          <EstadoVacio
            incrustada
            icono="Briefcase"
            titulo="Todavía no cargaste tenencias"
            descripcion="Sumá una posición arriba o importá el CSV de tu broker más abajo."
          />
        ) : (
          <Tabla
            incrustada
            filas={estado.tenencias}
            columnas={colsTenencias}
            claveFila={(f) => String(f.id ?? `${f.ticker}-${f.fecha}`)}
            etiquetaTabla="Tabla de tenencias reales"
            nombreArchivoCsv="tenencias-reales.csv"
          />
        )}
      </Tarjeta>

      <GraficoDesvioDivergente desvios={estado.desvios} />

      <Tarjeta
        titulo="Aporte inteligente y rebalanceo"
        subtitulo="El aporte compra primero lo que está por debajo del objetivo"
      >
        <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <CampoMonto
            etiqueta="Aporte a invertir (ARS)"
            valor={aporteMostrado}
            alCambiar={(v) => setAporteCustom(v ?? 0)}
            className="max-w-xs"
          />
          <Interruptor
            etiqueta="Rebalancear también vendiendo"
            descripcion="Apagado por defecto: solo usa el aporte nuevo sin sugerir ventas"
            activo={permitirVentas}
            alCambiar={(v) => {
              setPermitirVentas(v);
              mutRebalanceo.mutate(v);
            }}
          />
          <Boton
            variante="secundario"
            icono="RefreshCw"
            cargando={mutRebalanceo.isPending}
            onClick={() => mutRebalanceo.mutate(permitirVentas)}
          >
            Recalcular aporte
          </Boton>
        </div>
        <Tabla
          incrustada
          filas={estado.rebalanceo}
          columnas={colsRebalanceo}
          claveFila={(f) => f.clase}
          etiquetaTabla="Sugerencia de aporte por clase"
        />
      </Tarjeta>

      <Tarjeta
        titulo="Importar CSV desde tu broker"
        subtitulo="Elegí el archivo, mapeá las columnas y revisá antes de guardar"
      >
        <AsistenteImportarCsv alCompletar={() => setSimulacionReb(null)} />
      </Tarjeta>

      <Tarjeta
        titulo="Resultados de recomendaciones (1, 3, 6 y 12 meses)"
        subtitulo="Rendimiento realizado contra la asignación fija del perfil"
      >
        {estado.resultados.length === 0 ? (
          <EstadoVacio
            incrustada
            titulo="Sin corridas históricas suficientes"
            descripcion="Cuando acumules corridas con precios posteriores vas a ver los resultados por horizonte."
          />
        ) : (
          <Tabla
            incrustada
            filas={estado.resultados}
            columnas={colsResultados}
            claveFila={(f) => String(f.corrida_id)}
            etiquetaTabla="Resultados a 1, 3, 6 y 12 meses"
          />
        )}
      </Tarjeta>
    </div>
  );
}
