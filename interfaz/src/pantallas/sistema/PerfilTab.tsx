import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../../api/cliente";
import { ErrorApi } from "../../api/errores";
import { BarraAsignacion, nombreClase, SelectorBrokers } from "../../dominio";
import { useCatalogoBrokers } from "../../funciones/informe";
import {
  Alerta,
  avisar,
  Boton,
  Campo,
  CampoMonto,
  Esqueleto,
  EstadoError,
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
      };
      extraerDatos(await api.PUT("/api/v1/perfil", { body: nuevoPerfil }));
    },
    onSuccess: () => {
      setErrorPerfil(null);
      void qc.invalidateQueries({ queryKey: ["perfil"] });
      void qc.invalidateQueries({ queryKey: ["brokers"] });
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
                  ? "text-xs font-semibold text-positivo"
                  : "text-xs font-semibold text-negativo"
              }
            >
              {`Suma actual: ${suma}%`}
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

      <Tarjeta titulo="Tus brokers elegidos">
        <SelectorBrokers
          catalogo={brokersQuery.data?.brokers ?? []}
          elegidos={elegidos}
          principal={principal}
          planes={planes}
          alCambiar={(s) => {
            setElegidos(s.elegidos);
            setPrincipal(s.principal);
            setPlanes(s.planes);
          }}
        />
      </Tarjeta>
    </div>
  );
}
