import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { useEstadoIALocal, type EstadoLocalApi } from "../funciones/informe";
import {
  Alerta,
  avisar,
  Boton,
  Chip,
  EnlaceExterno,
  Esqueleto,
  Interruptor,
  TarjetaOpcion,
} from "../ui";

export interface PropiedadesPanelIALocal {
  modeloSeleccionado?: string;
  alCambiarModelo?: (modelo: string) => void;
  usarGpu?: boolean;
  alCambiarUsarGpu?: (usar: boolean) => void;
  enEstado?: (estado: EstadoLocalApi | undefined) => void;
}

export function PanelIALocal({
  modeloSeleccionado,
  alCambiarModelo,
  usarGpu,
  alCambiarUsarGpu,
  enEstado,
}: PropiedadesPanelIALocal) {
  const qc = useQueryClient();
  const localQuery = useEstadoIALocal(true);
  const est = localQuery.data;

  const [modeloInterno, setModeloInterno] = useState("qwen3:14b");
  const [gpuInterno, setGpuInterno] = useState(true);
  const [inicializado, setInicializado] = useState(false);

  useEffect(() => {
    enEstado?.(est);
  }, [est, enEstado]);

  useEffect(() => {
    if (!est || inicializado) return;
    const instaladoTop = est.recomendados.find((r) => r.instalado)?.id;
    const inicialMod =
      est.modelo_configurado &&
      est.recomendados.some((r) => r.id.toLowerCase() === est.modelo_configurado?.toLowerCase())
        ? est.modelo_configurado
        : (instaladoTop ??
          est.actualizacion.modelo_sugerido ??
          est.recomendados[0]?.id ??
          "qwen3:14b");
    setModeloInterno(inicialMod);
    alCambiarModelo?.(inicialMod);
    const gpuInit = Boolean(est.gpu.tiene_nvidia ? est.usar_gpu_configurado : false);
    setGpuInterno(gpuInit);
    alCambiarUsarGpu?.(gpuInit);
    setInicializado(true);
  }, [est, inicializado, alCambiarModelo, alCambiarUsarGpu]);

  const modeloActivo = modeloSeleccionado ?? modeloInterno;
  const gpuActivo = usarGpu ?? gpuInterno;

  const seleccionarModelo = (mid: string) => {
    setModeloInterno(mid);
    alCambiarModelo?.(mid);
  };

  const cambiarGpu = (val: boolean) => {
    setGpuInterno(val);
    alCambiarUsarGpu?.(val);
  };

  const preparar = useMutation({
    mutationFn: async (modeloObjetivo?: string) => {
      const m = modeloObjetivo ?? modeloActivo;
      return extraerDatos(
        await api.POST("/api/v1/ia/local/preparar", {
          body: {
            modelo: m,
            usar_gpu: gpuActivo,
            contexto_tokens: 16384,
          },
        }),
      );
    },
    onSuccess: (nuevoEstado) => {
      qc.setQueryData(["ia", "local", "estado"], nuevoEstado);
      void qc.invalidateQueries({ queryKey: ["ia"] });
      if (nuevoEstado.descarga.en_curso) {
        avisar.info(
          `Descargando ${nuevoEstado.descarga.modelo ?? modeloActivo} en segundo plano...`,
        );
      } else {
        avisar.exito(
          `Modelo local ${nuevoEstado.modelo_configurado ?? modeloActivo} configurado (${nuevoEstado.usar_gpu_configurado ? "GPU NVIDIA" : "CPU"}).`,
        );
      }
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos preparar el modelo local.");
    },
  });

  if (localQuery.isLoading) {
    return <Esqueleto className="h-32 w-full" />;
  }
  if (!est) {
    return (
      <Alerta variante="cautela" titulo="No pudimos comprobar el entorno local">
        <div className="mt-1">
          <Boton tamano="sm" variante="secundario" onClick={() => void localQuery.refetch()}>
            Volver a comprobar
          </Boton>
        </div>
      </Alerta>
    );
  }

  const itemSel = est.recomendados.find((r) => r.id === modeloActivo);
  const selInstalado =
    Boolean(itemSel?.instalado) ||
    est.modelos_instalados.some((m) => m.toLowerCase() === modeloActivo.toLowerCase());

  return (
    <div className="mt-2 flex flex-col gap-3 rounded-[var(--radio-md)] border border-borde bg-hundido p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <Chip
            tono={est.ollama_corriendo ? "positivo" : est.ollama_instalado ? "info" : "cautela"}
          >
            {est.ollama_corriendo
              ? "Ollama activo"
              : est.ollama_instalado
                ? "Ollama instalado"
                : "Ollama no instalado"}
          </Chip>
          {est.gpu.tiene_nvidia ? (
            <Chip tono="info">
              {`GPU NVIDIA: ${est.gpu.nombre ?? "Detectada"}${est.gpu.vram_mb ? ` (${Math.round(est.gpu.vram_mb / 1024)} GB)` : ""}`}
            </Chip>
          ) : (
            <Chip tono="neutral">Modo CPU (sin NVIDIA)</Chip>
          )}
          {est.modelo_listo && est.modelo_configurado ? (
            <Chip tono="positivo">{`Listo: ${est.modelo_configurado}`}</Chip>
          ) : null}
        </div>
        <Boton
          tamano="sm"
          variante="fantasma"
          cargando={localQuery.isFetching}
          onClick={() => void localQuery.refetch()}
        >
          Volver a comprobar
        </Boton>
      </div>

      {!est.ollama_instalado ? (
        <Alerta variante="cautela" titulo="Falta instalar Ollama en tu PC">
          <p className="m-0 text-xs">
            Ollama permite correr modelos gratuitos y sin gastar tokens en tu PC (con aceleración
            GPU NVIDIA). Instalalo y después tocá “Volver a comprobar”.
          </p>
          <div className="mt-2">
            <EnlaceExterno href={est.url_descarga_ollama}>
              Descargar Ollama oficial para Windows
            </EnlaceExterno>
          </div>
        </Alerta>
      ) : null}

      {est.gpu.tiene_nvidia ? (
        <Interruptor
          etiqueta="Usar GPU NVIDIA (automático)"
          descripcion="Configura offload completo en GPU NVIDIA y ventana de 16K tokens."
          activo={gpuActivo}
          alCambiar={cambiarGpu}
        />
      ) : null}

      {est.actualizacion.disponible && est.actualizacion.modelo_sugerido ? (
        <Alerta variante="info" titulo="Hay un modelo gratuito superior recomendado">
          <p className="m-0 text-xs">{est.actualizacion.motivo}</p>
          <div className="mt-2">
            <Boton
              tamano="sm"
              variante="secundario"
              disabled={!est.ollama_instalado || est.descarga.en_curso || preparar.isPending}
              onClick={() => {
                const sug = est.actualizacion.modelo_sugerido ?? "qwen3:14b";
                seleccionarModelo(sug);
                preparar.mutate(sug);
              }}
            >
              {`Actualizar a ${est.actualizacion.modelo_sugerido}`}
            </Boton>
          </div>
        </Alerta>
      ) : null}

      <div className="flex flex-col gap-2">
        <p className="m-0 text-xs font-medium text-texto-2">
          Top 3 modelos gratuitos recomendados (sin tokens ni costo):
        </p>
        {est.recomendados.map((m) => (
          <TarjetaOpcion
            key={m.id}
            titulo={`${m.orden}. ${m.nombre} (${m.id})`}
            descripcion={`${m.descripcion} · ${m.tamano_gb} GB · Contexto ${Math.round(m.contexto_tokens / 1024)}K · ${m.licencia}`}
            seleccionada={modeloActivo === m.id}
            alElegir={() => seleccionarModelo(m.id)}
            extra={
              <div className="flex flex-wrap items-center gap-1">
                {m.cabe_en_gpu ? <Chip tono="info">Entra en tu GPU</Chip> : null}
                <Chip tono={m.instalado ? "positivo" : "neutral"}>
                  {m.instalado ? "Instalado" : "Pendiente"}
                </Chip>
              </div>
            }
          />
        ))}
      </div>

      {est.descarga.en_curso ? (
        <div className="flex flex-col gap-1.5 rounded-[var(--radio-sm)] border border-borde bg-superficie p-2.5">
          <div className="flex items-center justify-between text-xs text-texto">
            <span>{`Descargando ${est.descarga.modelo ?? modeloActivo}...`}</span>
            <span>{`${est.descarga.porcentaje}%`}</span>
          </div>
          <div
            role="progressbar"
            aria-label="Progreso de descarga del modelo local"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={est.descarga.porcentaje}
            className="h-2 w-full overflow-hidden rounded-full bg-borde"
          >
            <div
              className="h-full bg-acento transition-all"
              style={{ width: `${Math.max(4, est.descarga.porcentaje)}%` }}
            />
          </div>
          {est.descarga.detalle ? (
            <p className="m-0 text-[11px] text-texto-2">{est.descarga.detalle}</p>
          ) : null}
        </div>
      ) : null}

      {est.descarga.estado === "error" && est.descarga.error ? (
        <Alerta variante="peligro" titulo="Error al descargar el modelo">
          {est.descarga.error}
        </Alerta>
      ) : null}

      {est.ollama_instalado ? (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs text-texto-2">
            {selInstalado
              ? `${modeloActivo} ya está en tu equipo: se usará directo.`
              : `Descarga automática desde Ollama (~${itemSel?.tamano_gb ?? 9} GB).`}
          </span>
          <Boton
            tamano="sm"
            variante={selInstalado ? "secundario" : "primario"}
            cargando={preparar.isPending}
            disabled={est.descarga.en_curso}
            onClick={() => preparar.mutate(modeloActivo)}
          >
            {selInstalado ? `Usar ${modeloActivo}` : `Descargar y configurar ${modeloActivo}`}
          </Boton>
        </div>
      ) : null}
    </div>
  );
}
