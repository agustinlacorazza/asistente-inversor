import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { nombreProveedor, PanelIALocal } from "../dominio";
import { useEstadoIA, type EstadoLocalApi } from "../funciones/informe";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import { TEXTOS } from "../textos";
import {
  Alerta,
  avisar,
  Boton,
  Campo,
  Chip,
  Interruptor,
  PanelLateral,
  Radio,
  TarjetaOpcion,
} from "../ui";

type ModoGeneracion = "todo" | "recalcular" | "solo_ia";

export function PanelGenerarInforme({
  abierto,
  alCerrar,
  corridaActualId,
  modoInicial,
  usarIAInicial,
}: {
  abierto: boolean;
  alCerrar: () => void;
  corridaActualId?: number | null;
  modoInicial?: ModoGeneracion;
  usarIAInicial?: boolean;
}) {
  const qc = useQueryClient();
  const iaQuery = useEstadoIA();
  const { lanzarTrabajo, lanzarAnalisisIA, estado } = useTrabajoEnCurso();

  const [modo, setModo] = useState<ModoGeneracion>("todo");
  const [usarIA, setUsarIA] = useState(false);
  const [proveedorElegido, setProveedorElegido] = useState<string>("gemini");
  const [claveRapida, setClaveRapida] = useState("");
  const [modeloLocalSel, setModeloLocalSel] = useState<string>("qwen3:14b");
  const [usarGpuLocal, setUsarGpuLocal] = useState<boolean>(true);
  const [estadoLocal, setEstadoLocal] = useState<EstadoLocalApi | undefined>(undefined);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!abierto) return;
    setErrorMsg(null);
    const modoResuelto =
      modoInicial === "solo_ia" && !corridaActualId ? "todo" : (modoInicial ?? "todo");
    setModo(modoResuelto);
    setUsarIA(Boolean(usarIAInicial || modoResuelto === "solo_ia"));
  }, [abierto, modoInicial, usarIAInicial, corridaActualId]);

  const guardarClaveRapida = useMutation({
    mutationFn: async () => {
      const pid = proveedorElegido as "gemini" | "claude" | "openai" | "openrouter";
      extraerDatos(
        await api.PUT("/api/v1/ia/claves/{proveedor}", {
          params: { path: { proveedor: pid } },
          body: { clave: claveRapida.trim(), probar: true },
        }),
      );
    },
    onSuccess: () => {
      setClaveRapida("");
      void qc.invalidateQueries({ queryKey: ["ia"] });
      avisar.exito("Clave probada y guardada.");
    },
    onError: (err) => {
      setErrorMsg(err instanceof Error ? err.message : "No pudimos validar la clave.");
    },
  });

  const proveedores = iaQuery.data?.proveedores ?? [];
  const provSeleccionado = proveedores.find((p) => p.proveedor === proveedorElegido);
  const gastoMes = iaQuery.data?.gasto_mes_usd ?? "0";
  const topeMes = iaQuery.data?.tope_mensual_usd ?? "5";
  const modeloEstimado =
    proveedorElegido === "local"
      ? modeloLocalSel
      : (provSeleccionado?.modelo_principal ?? undefined);
  const estimacionQuery = useQuery({
    queryKey: [
      "ia",
      "estimacion",
      corridaActualId ?? null,
      proveedorElegido,
      modeloEstimado ?? null,
      modo,
    ],
    enabled: abierto && (usarIA || modo === "solo_ia"),
    retry: false,
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/ia/estimacion", {
          params: {
            query: {
              corrida_id: corridaActualId ?? undefined,
              proveedor: proveedorElegido as
                "gemini" | "claude" | "openai" | "openrouter" | "local",
              modelo: modeloEstimado,
              forzar: modo === "solo_ia",
            },
          },
        }),
      ),
  });
  const estimacion = estimacionQuery.data;

  const ejecutar = async () => {
    setErrorMsg(null);
    try {
      const prov =
        usarIA || modo === "solo_ia"
          ? (proveedorElegido as "gemini" | "claude" | "openai" | "openrouter" | "local")
          : null;
      if (prov === "local") {
        if (estadoLocal?.descarga?.en_curso) {
          setErrorMsg(
            `Preparando IA local (${estadoLocal.descarga.porcentaje}%): ${estadoLocal.descarga.detalle ?? "esperá a que termine"}.`,
          );
          return;
        }
        const ctxRec = estadoLocal?.contexto_recomendado ?? (usarGpuLocal ? 16384 : 8192);
        const yaInstalado = estadoLocal?.modelos_instalados?.some(
          (m) => m.toLowerCase() === modeloLocalSel.toLowerCase(),
        );
        if (estadoLocal && (!estadoLocal.ollama_instalado || !yaInstalado)) {
          const respPrep = extraerDatos(
            await api.POST("/api/v1/ia/local/preparar", {
              body: {
                modelo: modeloLocalSel,
                usar_gpu: usarGpuLocal,
                contexto_tokens: ctxRec,
                instalar_ollama_auto: true,
              },
            }),
          );
          qc.setQueryData(["ia", "local", "estado"], respPrep);
          avisar.info(
            !estadoLocal.ollama_instalado
              ? `Instalando Ollama y descargando ${modeloLocalSel} en automático. Cuando termine podés generar el informe.`
              : `Descarga automática de ${modeloLocalSel} iniciada. Cuando termine podés generar el informe sin gastar tokens.`,
          );
          return;
        }
        if (
          estadoLocal &&
          (estadoLocal.modelo_configurado !== modeloLocalSel ||
            estadoLocal.usar_gpu_configurado !== usarGpuLocal)
        ) {
          await api.POST("/api/v1/ia/local/preparar", {
            body: {
              modelo: modeloLocalSel,
              usar_gpu: usarGpuLocal,
              contexto_tokens: ctxRec,
              instalar_ollama_auto: true,
            },
          });
          void qc.invalidateQueries({ queryKey: ["ia"] });
        }
      }
      if (modo === "solo_ia" && corridaActualId) {
        await lanzarAnalisisIA(corridaActualId, { proveedor: prov, forzar: true });
      } else {
        await lanzarTrabajo("informe_mensual", {
          descargar: modo === "todo",
          ia: prov,
        });
      }
      alCerrar();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No pudimos iniciar el informe.");
    }
  };

  return (
    <PanelLateral
      abierto={abierto}
      alCerrar={alCerrar}
      titulo="Generar informe a demanda"
      descripcion="Elegí qué actualizar y si sumás análisis con IA."
      pie={
        <>
          <Boton variante="secundario" onClick={alCerrar}>
            Cancelar
          </Boton>
          <Boton
            variante="primario"
            icono="RefreshCw"
            disabled={Boolean(estado?.enCurso)}
            onClick={() => void ejecutar()}
          >
            Generar informe
          </Boton>
        </>
      }
    >
      <div className="flex flex-col gap-4">
        <Radio
          etiqueta="Qué querés actualizar"
          valor={modo}
          alCambiar={(v) => setModo(v as ModoGeneracion)}
          opciones={[
            {
              valor: "todo",
              etiqueta: "Todo (bajar datos y recalcular)",
              descripcion: "Actualiza cotizaciones, dólar, bonos y tasas (1 a 2 min).",
            },
            {
              valor: "recalcular",
              etiqueta: "Recalcular sin descargar",
              descripcion: "Usa los últimos datos guardados (unos segundos).",
            },
            ...(corridaActualId
              ? [
                  {
                    valor: "solo_ia",
                    etiqueta: "Solo el análisis con IA",
                    descripcion: "Relee contexto sin recalcular precios.",
                  },
                ]
              : []),
          ]}
        />

        <Interruptor
          etiqueta="Sumar análisis con IA"
          descripcion={`Gasto del mes: US$ ${gastoMes} de US$ ${topeMes}`}
          activo={usarIA || modo === "solo_ia"}
          disabled={modo === "solo_ia"}
          alCambiar={setUsarIA}
        />

        {usarIA || modo === "solo_ia" ? (
          <div className="flex flex-col gap-2">
            {proveedores.map((p) => (
              <TarjetaOpcion
                key={p.proveedor}
                titulo={nombreProveedor(p.proveedor)}
                descripcion={`Nivel ${p.nivel} · ${p.modelo_principal ?? "predeterminado"}`}
                seleccionada={proveedorElegido === p.proveedor}
                alElegir={() => setProveedorElegido(p.proveedor)}
                extra={
                  <Chip tono={p.estado === "listo" ? "positivo" : "cautela"}>
                    {p.estado === "listo" ? "Listo" : p.texto || p.estado}
                  </Chip>
                }
              />
            ))}

            {provSeleccionado?.proveedor === "local" ? (
              <PanelIALocal
                modeloSeleccionado={modeloLocalSel}
                alCambiarModelo={setModeloLocalSel}
                usarGpu={usarGpuLocal}
                alCambiarUsarGpu={setUsarGpuLocal}
                enEstado={setEstadoLocal}
              />
            ) : null}

            {estimacion ? (
              <div className="rounded-[var(--radio-md)] border border-borde bg-hundido p-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-texto">
                    {TEXTOS.lineaTiempoIA.estimacionTitulo}
                  </span>
                  <Chip tono="info">{estimacion.etiqueta_rango}</Chip>
                </div>
                <p className="mt-1.5 mb-0 text-texto-2">{estimacion.nota_transparencia}</p>
                <p className="mt-1 mb-0 text-texto-3">
                  {`${estimacion.desglose.llamadas_totales} llamadas pendientes`}
                  {estimacion.desglose.lectores_observatorio > 0
                    ? ` (${estimacion.desglose.lectores_observatorio} ejes del Observatorio)`
                    : ""}
                  {estimacion.desglose.llamadas_cacheadas > 0
                    ? ` · ${estimacion.desglose.llamadas_cacheadas} en caché`
                    : ""}
                </p>
                {estimacion.advertencia_cpu ? (
                  <div className="mt-2">
                    <Alerta variante="cautela" titulo={TEXTOS.lineaTiempoIA.sinGpuTitulo}>
                      {estimacion.advertencia_cpu}
                    </Alerta>
                  </div>
                ) : null}
                {estimacion.nota_razonamiento ? (
                  <p className="mt-2 mb-0 text-texto-2">
                    <strong className="font-medium text-texto">{`${TEXTOS.lineaTiempoIA.razonamientoTitulo}: `}</strong>
                    {estimacion.nota_razonamiento}
                  </p>
                ) : null}
              </div>
            ) : null}

            {provSeleccionado &&
            !provSeleccionado.origen_clave &&
            provSeleccionado.proveedor !== "local" ? (
              <div className="mt-2 rounded-[var(--radio-md)] border border-borde bg-hundido p-3">
                <Campo
                  etiqueta={`Pegá tu clave de ${nombreProveedor(provSeleccionado.proveedor)}`}
                  type="password"
                  autoComplete="off"
                  value={claveRapida}
                  onChange={(e) => setClaveRapida(e.target.value)}
                />
                <div className="mt-2">
                  <Boton
                    variante="secundario"
                    tamano="sm"
                    cargando={guardarClaveRapida.isPending}
                    onClick={() => guardarClaveRapida.mutate()}
                  >
                    Probar y guardar
                  </Boton>
                </div>
              </div>
            ) : null}
          </div>
        ) : null}

        {errorMsg ? (
          <Alerta variante="peligro" titulo="No se pudo iniciar">
            {errorMsg}
          </Alerta>
        ) : null}
      </div>
    </PanelLateral>
  );
}
