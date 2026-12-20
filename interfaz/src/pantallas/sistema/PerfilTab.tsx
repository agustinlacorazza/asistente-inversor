import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../../api/cliente";
import { ErrorApi } from "../../api/errores";
import { BarraAsignacion, nombreClase, SelectorBrokers } from "../../dominio";
import { useCatalogoBrokers } from "../../funciones/informe";
import { TEXTOS } from "../../textos";
import { BrokersUsados } from "./BrokersUsados";
import { TarifasBrokers } from "./tarifas/TarifasBrokers";
import {
  Alerta,
  avisar,
  Boton,
  Campo,
  CampoMonto,
  Esqueleto,
  EstadoError,
  Icono,
  Tarjeta,
} from "../../ui";

export function PerfilTab() {
  const qc = useQueryClient();
  const brokersQuery = useCatalogoBrokers();
  const perfilQuery = useQuery({
    queryKey: ["perfil"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/perfil")),
  });

  const [aporte, setAporte] = useState<number | null>(500_000);
  const [asignacion, setAsignacion] = useState<Record<string, number>>({});
  const [topeIA, setTopeIA] = useState("5");
  const [errorPerfil, setErrorPerfil] = useState<string | null>(null);
  const [elegidos, setElegidos] = useState<string[]>([]);
  const [principal, setPrincipal] = useState<string | null>(null);
  const [planes, setPlanes] = useState<Record<string, string>>({});
  const [maxPorOrden, setMaxPorOrden] = useState("");
  const [maxMensual, setMaxMensual] = useState("");
  const [toleranciaMax, setToleranciaMax] = useState("");

  useEffect(() => {
    const p = perfilQuery.data as Record<string, unknown> | undefined;
    if (!p) return;
    setAporte(Number(p.aporte_mensual_ars ?? 500_000));
    const obj = (p.asignacion ?? {}) as Record<string, number>;
    setAsignacion({ ...obj });
    const ia = (p.ia ?? {}) as Record<string, unknown>;
    if (ia.tope_mensual_usd != null) setTopeIA(String(ia.tope_mensual_usd));
    const bk = (p.brokers ?? {}) as Record<string, unknown>;
    if (bk.planes && typeof bk.planes === "object") {
      setPlanes(bk.planes as Record<string, string>);
    }
    const lo = (p.limites_ordenes ?? null) as Record<string, unknown> | null;
    if (lo) {
      setMaxPorOrden(lo.max_por_orden_ars != null ? String(lo.max_por_orden_ars) : "");
      setMaxMensual(lo.max_mensual_ars != null ? String(lo.max_mensual_ars) : "");
      setToleranciaMax(lo.tolerancia_max_pct != null ? String(lo.tolerancia_max_pct) : "");
    } else {
      setMaxPorOrden("");
      setMaxMensual("");
      setToleranciaMax("");
    }
  }, [perfilQuery.data]);

  useEffect(() => {
    if (!brokersQuery.data) return;
    setElegidos(brokersQuery.data.seleccionados ?? []);
    setPrincipal(brokersQuery.data.principal ?? null);
  }, [brokersQuery.data]);

  const suma = Object.values(asignacion).reduce((a, b) => a + (Number.isFinite(b) ? b : 0), 0);

  const guardar = useMutation({
    mutationFn: async () => {
      if (Math.round(suma) !== 100) {
        throw new Error(`La asignación por clase suma ${suma}% y debe sumar 100%.`);
      }
      const camposLimites = [maxPorOrden.trim(), maxMensual.trim(), toleranciaMax.trim()];
      const algunoCargado = camposLimites.some((v) => v.length > 0);
      let limitesOrdenes: {
        max_por_orden_ars: number;
        max_mensual_ars: number;
        tolerancia_max_pct: number;
      } | null = null;
      if (algunoCargado) {
        const nOrden = Number(maxPorOrden);
        const nMes = Number(maxMensual);
        const nTol = Number(toleranciaMax || "2");
        if (
          !Number.isFinite(nOrden) ||
          nOrden <= 0 ||
          !Number.isFinite(nMes) ||
          nMes <= 0 ||
          !Number.isFinite(nTol) ||
          nTol <= 0 ||
          nTol > 20
        ) {
          throw new Error(
            "Los límites de órdenes deben ser positivos (tolerancia máxima hasta 20 %).",
          );
        }
        limitesOrdenes = {
          max_por_orden_ars: nOrden,
          max_mensual_ars: nMes,
          tolerancia_max_pct: nTol,
        };
      }
      const actual = (perfilQuery.data ?? {}) as Record<string, unknown>;
      const iaActual = (actual.ia as Record<string, unknown> | undefined) ?? {};
      const bkActual = (actual.brokers as Record<string, unknown> | undefined) ?? {};
      const nuevoPerfil = {
        ...actual,
        aporte_mensual_ars: aporte ?? 500_000,
        asignacion,
        ia: { ...iaActual, tope_mensual_usd: Number(topeIA) || 5 },
        brokers: {
          ...bkActual,
          seleccionados: elegidos,
          principal,
          planes,
        },
        limites_ordenes: limitesOrdenes,
      };
      extraerDatos(await api.PUT("/api/v1/perfil", { body: nuevoPerfil }));
    },
    onSuccess: () => {
      setErrorPerfil(null);
      void qc.invalidateQueries({ queryKey: ["perfil"] });
      void qc.invalidateQueries({ queryKey: ["brokers"] });
      void qc.invalidateQueries({ queryKey: ["ordenes"] });
      avisar.exito("Perfil y brokers guardados (se creó respaldo previo).");
    },
    onError: (err) => {
      const msg =
        err instanceof ErrorApi
          ? (err.campos?.perfil ?? err.message)
          : err instanceof Error
            ? err.message
            : "No pudimos guardar el perfil.";
      setErrorPerfil(msg);
    },
  });

  if (perfilQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (perfilQuery.isError) {
    return (
      <EstadoError error={perfilQuery.error} alReintentar={() => void perfilQuery.refetch()} />
    );
  }

  // La lista guardada vacía significa «todos»: así la ve también el selector por broker.
  const idsCatalogo = (brokersQuery.data?.brokers ?? []).map((b) => b.id);

  const segmentos = Object.entries(asignacion).map(([clase, peso]) => ({
    clase,
    peso: peso / 100,
  }));

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta titulo="Aporte, reparto y tope de IA">
        <div className="grid gap-4 md:grid-cols-2">
          <CampoMonto etiqueta="Aporte mensual base (ARS)" valor={aporte} alCambiar={setAporte} />
          <Campo
            etiqueta="Tope mensual de IA (US$)"
            value={topeIA}
            onChange={(e) => setTopeIA(e.target.value)}
          />
        </div>

        <div className="mt-4">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-sm font-medium text-texto">
              Asignación objetivo por clase (%)
            </span>
            <span
              className={
                Math.round(suma) === 100
                  ? "inline-flex items-center gap-1 text-xs font-semibold text-positivo"
                  : "inline-flex items-center gap-1 text-xs font-semibold text-negativo"
              }
            >
              <Icono
                nombre={Math.round(suma) === 100 ? "CircleCheck" : "TriangleAlert"}
                size={12}
                className="shrink-0"
              />
              {`Suma actual: ${suma}%`}
              {Math.round(suma) === 100 ? null : <span className="sr-only">: no suma 100%</span>}
            </span>
          </div>
          <BarraAsignacion segmentos={segmentos} />
          <div className="mt-3 grid gap-2 sm:grid-cols-2 md:grid-cols-3">
            {Object.entries(asignacion).map(([clase, valor]) => (
              <Campo
                key={clase}
                etiqueta={nombreClase(clase)}
                type="number"
                min={0}
                max={100}
                value={String(valor)}
                error={Math.round(suma) !== 100 ? "Ajustá los pesos para sumar 100%" : undefined}
                onChange={(e) => {
                  const n = Number(e.target.value);
                  setAsignacion((prev) => ({ ...prev, [clase]: Number.isFinite(n) ? n : 0 }));
                }}
              />
            ))}
          </div>
        </div>

        {errorPerfil ? (
          <Alerta variante="peligro" titulo="Revisá el perfil" className="mt-3">
            {errorPerfil}
          </Alerta>
        ) : null}

        <div className="mt-4 flex justify-end">
          <Boton variante="primario" cargando={guardar.isPending} onClick={() => guardar.mutate()}>
            Guardar perfil
          </Boton>
        </div>
      </Tarjeta>

      <Tarjeta titulo={TEXTOS.decidir.brokers.configuracion.tusBrokers}>
        <div className="mb-4">
          <BrokersUsados
            catalogo={brokersQuery.data?.brokers ?? []}
            elegidos={elegidos}
            principal={principal}
            estado={brokersQuery.isLoading ? "cargando" : brokersQuery.isError ? "error" : "listo"}
            alReintentar={() => void brokersQuery.refetch()}
            alCambiar={(siguiente) => {
              setElegidos(siguiente);
              // El principal siempre es uno de los que usás: si se destilda, pasa al primero que queda.
              if (siguiente.length > 0 && principal && !siguiente.includes(principal)) {
                setPrincipal(siguiente[0] ?? null);
              }
            }}
          />
        </div>
        <SelectorBrokers
          soloElegidos
          catalogo={brokersQuery.data?.brokers ?? []}
          elegidos={elegidos.length === 0 ? idsCatalogo : elegidos}
          principal={principal}
          planes={planes}
          alCambiar={(s) => {
            setElegidos(s.elegidos);
            setPrincipal(s.principal);
            setPlanes(s.planes);
          }}
        />
      </Tarjeta>

      <TarifasBrokers />

      <Tarjeta
        titulo="Límites de órdenes"
        subtitulo="Topes necesarios para habilitar la confirmación manual de órdenes"
      >
        <div className="grid gap-3 md:grid-cols-3">
          <Campo
            etiqueta="Máximo por orden (ARS)"
            type="number"
            min={1}
            value={maxPorOrden}
            placeholder="Ej.: 1000000"
            onChange={(e) => setMaxPorOrden(e.target.value)}
          />
          <Campo
            etiqueta="Máximo mensual (ARS)"
            type="number"
            min={1}
            value={maxMensual}
            placeholder="Ej.: 3000000"
            onChange={(e) => setMaxMensual(e.target.value)}
          />
          <Campo
            etiqueta="Tolerancia máxima (%)"
            type="number"
            min={0.1}
            max={20}
            step="0.1"
            value={toleranciaMax}
            placeholder="Ej.: 2"
            onChange={(e) => setToleranciaMax(e.target.value)}
          />
        </div>
        <div className="mt-4 flex justify-end">
          <Boton variante="primario" cargando={guardar.isPending} onClick={() => guardar.mutate()}>
            Guardar límites
          </Boton>
        </div>
      </Tarjeta>
    </div>
  );
}
