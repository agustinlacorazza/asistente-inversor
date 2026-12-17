import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { BrutoNeto, DesgloseCosto } from "../dominio";
import { GraficoBarras } from "../graficos";
import {
  Alerta,
  avisar,
  Boton,
  Campo,
  CampoMonto,
  Chip,
  Esqueleto,
  EstadoError,
  Selector,
  Tarjeta,
} from "../ui";

type ClaseCosto =
  "acciones_ar" | "cedear" | "bonos" | "letras" | "fci" | "caucion" | "dolar_mep" | "custodia";

export default function CostosBrokers() {
  const qc = useQueryClient();
  const [monto, setMonto] = useState<number | null>(500_000);
  const [clase, setClase] = useState<ClaseCosto>("cedear");
  const [lado, setLado] = useState<"compra" | "venta">("compra");
  const [verNeto, setVerNeto] = useState(true);

  const [brokerEdit, setBrokerEdit] = useState<"balanz" | "cocos" | "iol" | "bull" | "ppi" | "ieb">(
    "balanz",
  );
  const [pctPropia, setPctPropia] = useState("0.5");

  const comisionesQuery = useQuery({
    queryKey: ["costos", "catalogo"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/comisiones")),
  });

  const calculoQuery = useQuery({
    queryKey: ["costos", "calculo", monto, clase, lado],
    enabled: Boolean(monto && monto > 0),
    queryFn: async () =>
      extraerDatos(
        await api.POST("/api/v1/costos/calculo", {
          body: {
            monto_ars: String(monto ?? 500_000),
            clase,
            lado,
          },
        }),
      ),
  });

  const guardarPropia = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.PUT("/api/v1/comisiones/{broker}/{clase}", {
          params: { path: { broker: brokerEdit, clase } },
          body: {
            plan: "estandar",
            campo: "comision_pct",
            valor: pctPropia,
            desde: "2026-12-08",
            nota: "Cargada desde Costos y brokers",
          },
        }),
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["costos"] });
      avisar.exito("Comisión propia guardada y recalculada.");
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos guardar la comisión.");
    },
  });

  if (comisionesQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (comisionesQuery.isError) {
    return (
      <EstadoError
        error={comisionesQuery.error}
        alReintentar={() => void comisionesQuery.refetch()}
      />
    );
  }

  const desgloses = calculoQuery.data?.desgloses ?? [];
  const barrasCostos = desgloses
    .filter((d) => d.total_ars != null)
    .map((d) => ({
      etiqueta: `${d.broker.toUpperCase()} (${d.plan})`,
      valor: Number(d.total_ars ?? 0),
    }));

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Simulador de costos por operación"
        accion={<BrutoNeto neto={verNeto} alCambiar={setVerNeto} />}
      >
        <div className="grid gap-3 md:grid-cols-3">
          <CampoMonto etiqueta="Monto a operar (ARS)" valor={monto} alCambiar={setMonto} />
          <Selector
            etiqueta="Instrumento"
            valor={clase}
            alCambiar={(v) => setClase(v as ClaseCosto)}
            opciones={[
              { valor: "cedear", etiqueta: "CEDEARs" },
              { valor: "acciones_ar", etiqueta: "Acciones AR" },
              { valor: "bonos", etiqueta: "Bonos" },
              { valor: "letras", etiqueta: "Letras / Lecaps" },
              { valor: "fci", etiqueta: "FCI" },
              { valor: "dolar_mep", etiqueta: "Dólar MEP" },
            ]}
          />
          <Selector
            etiqueta="Lado"
            valor={lado}
            alCambiar={(v) => setLado(v as "compra" | "venta")}
            opciones={[
              { valor: "compra", etiqueta: "Compra" },
              { valor: "venta", etiqueta: "Venta" },
            ]}
          />
        </div>

        {calculoQuery.data?.mas_barato ? (
          <div className="mt-3">
            <Chip tono="positivo">{`Más conveniente estimado: ${calculoQuery.data.mas_barato.toUpperCase()}`}</Chip>
          </div>
        ) : (
          <Alerta variante="info" className="mt-3">
            Los valores faltantes o sin confirmar en el catálogo figuran como Sin dato.
          </Alerta>
        )}
      </Tarjeta>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {desgloses.map((d) => (
          <DesgloseCosto key={`${d.broker}-${d.plan}`} desglose={d} />
        ))}
      </div>

      <GraficoBarras
        titulo="Comparativa de costo total en pesos"
        items={barrasCostos}
        nombreArchivoCsv="costos_brokers.csv"
      />

      <Tarjeta
        titulo="Corregir comisión propia"
        subtitulo="Sobrescribe el catálogo para tus cuentas"
      >
        <div className="grid gap-3 sm:grid-cols-3 items-end">
          <Selector
            etiqueta="Broker"
            valor={brokerEdit}
            alCambiar={(v) => setBrokerEdit(v as typeof brokerEdit)}
            opciones={[
              { valor: "balanz", etiqueta: "Balanz" },
              { valor: "cocos", etiqueta: "Cocos" },
              { valor: "iol", etiqueta: "IOL" },
              { valor: "bull", etiqueta: "Bull Market" },
              { valor: "ppi", etiqueta: "PPI" },
              { valor: "ieb", etiqueta: "IEB+" },
            ]}
          />
          <Campo
            etiqueta="Comisión (%)"
            value={pctPropia}
            onChange={(e) => setPctPropia(e.target.value)}
          />
          <Boton
            variante="primario"
            cargando={guardarPropia.isPending}
            onClick={() => guardarPropia.mutate()}
          >
            Guardar comisión propia
          </Boton>
        </div>
      </Tarjeta>
    </div>
  );
}
