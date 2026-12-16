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

const ETIQUETAS_ETAPA: Record<string, string> = {
  descargando_ollama: "Descargando instalador oficial de Ollama",
  instalando_ollama: "Instalando Ollama en tu equipo",
  iniciando_ollama: "Iniciando servicio local",
  descargando_modelo: "Descargando modelo gratuito",
  configurando: "Aplicando configuración",
  listo: "Listo",
  error: "Error",
};

function formatearTamanoMB(bytes: number): string | null {
  if (!Number.isFinite(bytes) || bytes <= 0) return null;
  if (bytes >= 1024 * 1024 * 1024) {
    return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  }
  return `${Math.round(bytes / (1024 * 1024))} MB`;
}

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
  const [verCatalogoCompleto, setVerCatalogoCompleto] = useState(false);

  useEffect(() => {
    enEstado?.(est);
  }, [est, enEstado]);

  useEffect(() => {
    if (!est || inicializado) return;
    const instaladoTop = est.recomendados.find((r) => r.instalado)?.id;
    const configuradoValido =
      est.modelo_configurado &&
      (est.recomendados.some((r) => r.id.toLowerCase() === est.modelo_configurado?.toLowerCase()) ||
        (est.catalogo_completo ?? []).some(
          (r) => r.id.toLowerCase() === est.modelo_configurado?.toLowerCase(),
        ));
    const inicialMod = configuradoValido
      ? (est.modelo_configurado as string)
      : (instaladoTop ??
        est.actualizacion.modelo_sugerido ??
        est.recomendados[0]?.id ??
        "qwen3:8b");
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
      const ctxRec = est?.contexto_recomendado ?? (est?.gpu.tiene_nvidia ? 16384 : 8192);
      return extraerDatos(
        await api.POST("/api/v1/ia/local/preparar", {
          body: {
            modelo: m,
            usar_gpu: gpuActivo,
            contexto_tokens: ctxRec,
            instalar_ollama_auto: true,
          },
        }),
      );
    },
    onSuccess: (nuevoEstado) => {
      qc.setQueryData(["ia", "local", "estado"], nuevoEstado);
      void qc.invalidateQueries({ queryKey: ["ia"] });
      if (nuevoEstado.descarga.en_curso) {
        avisar.info(
          nuevoEstado.ollama_instalado
            ? `Descargando ${nuevoEstado.descarga.modelo ?? modeloActivo} en segundo plano...`
            : `Instalando Ollama y descargando ${nuevoEstado.descarga.modelo ?? modeloActivo}...`,
        );
      } else {
        avisar.exito(
          `Modelo local ${nuevoEstado.modelo_configurado ?? modeloActivo} configurado (${nuevoEstado.usar_gpu_configurado ? "GPU NVIDIA" : "Modo CPU"}).`,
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

  const catalogoComp = est.catalogo_completo ?? [];
  const listaVisible =
    verCatalogoCompleto && catalogoComp.length > 0 ? catalogoComp : est.recomendados;

  const itemSel =
    est.recomendados.find((r) => r.id === modeloActivo) ??
    (est.catalogo_completo ?? []).find((r) => r.id === modeloActivo);
  const selInstalado =
    Boolean(itemSel?.instalado) ||
    est.modelos_instalados.some((m) => m.toLowerCase() === modeloActivo.toLowerCase());

  const etapaLegible =
    ETIQUETAS_ETAPA[est.descarga.etapa ?? ""] ??
    `Preparando ${est.descarga.modelo ?? modeloActivo}`;
  const tamanoComp = formatearTamanoMB(est.descarga.bytes_descargados ?? 0);
  const tamanoTot = formatearTamanoMB(est.descarga.bytes_totales ?? 0);
  const textoBtnPrincipal = !est.ollama_instalado
    ? `Instalar Ollama y descargar ${modeloActivo}`
    : selInstalado
      ? `Usar ${modeloActivo}`
      : `Descargar y configurar ${modeloActivo}`;

  return (
    <div className="mt-2 flex flex-col gap-3 rounded-[var(--radio-md)] border border-borde bg-hundido p-3.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <Chip
            tono={est.ollama_corriendo ? "positivo" : est.ollama_instalado ? "info" : "neutral"}
          >
            {est.ollama_corriendo
              ? "Ollama activo"
              : est.ollama_instalado
                ? "Ollama instalado"
                : "Ollama automático (1 clic)"}
          </Chip>
          {est.gpu.tiene_nvidia ? (
            <Chip tono="info">
              {`GPU NVIDIA: ${est.gpu.nombre ?? "Detectada"}${est.gpu.vram_mb ? ` (${Math.round(est.gpu.vram_mb / 1024)} GB)` : ""}`}
            </Chip>
          ) : (
            <Chip tono="neutral">{est.etiqueta_perfil || "Modo CPU"}</Chip>
          )}
          <Chip tono="neutral">{`Contexto ${Math.round((est.contexto_recomendado ?? est.contexto_tokens) / 1024)}K`}</Chip>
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

      {est.gpu.tiene_nvidia ? (
        <Interruptor
          etiqueta="Usar GPU NVIDIA (automático)"
          descripcion="Activa aceleración por GPU y ventana de contexto ampliada sin tocar la configuración."
          activo={gpuActivo}
          alCambiar={cambiarGpu}
        />
      ) : (
        <p className="m-0 rounded-[var(--radio-sm)] border border-borde bg-superficie px-3 py-2 text-xs text-texto-2">
          Sin GPU NVIDIA dedicada: elegimos modelos livianos (4B–8B) pensados para correr fluidos en
          CPU y 16 GB de RAM.
        </p>
      )}

      {!est.ollama_instalado ? (
        <Alerta variante="info" titulo="Instalación automática en 1 clic disponible">
          <p className="m-0 text-xs">
            Tocando el botón de abajo Inversor descarga e instala Ollama en tu usuario, descarga el
            modelo elegido y lo deja listo sin costo de tokens.{" "}
            <EnlaceExterno href={est.url_descarga_ollama}>
              Prefiero bajarlo manualmente
            </EnlaceExterno>
          </p>
        </Alerta>
      ) : null}

      {est.actualizacion.disponible && est.actualizacion.modelo_sugerido ? (
        <Alerta variante="info" titulo="Hay un modelo gratuito superior recomendado">
          <p className="m-0 text-xs">{est.actualizacion.motivo}</p>
          <div className="mt-2">
            <Boton
              tamano="sm"
              variante="secundario"
              disabled={est.descarga.en_curso || preparar.isPending}
              onClick={() => {
                const sug = est.actualizacion.modelo_sugerido ?? "qwen3:8b";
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
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="m-0 text-xs font-medium text-texto-2">
            {verCatalogoCompleto
              ? "Catálogo completo (GPU NVIDIA y CPU):"
              : `Top 3 gratuitos recomendados para tu equipo (${est.etiqueta_perfil}):`}
          </p>
          {(est.catalogo_completo?.length ?? 0) > est.recomendados.length ? (
            <Boton
              tamano="sm"
              variante="fantasma"
              onClick={() => setVerCatalogoCompleto((v) => !v)}
            >
              {verCatalogoCompleto ? "Ver solo Top 3" : "Ver todos (GPU/CPU)"}
            </Boton>
          ) : null}
        </div>
        {listaVisible.map((m) => (
          <TarjetaOpcion
            key={m.id}
            titulo={`${m.orden}. ${m.nombre} (${m.id})`}
            descripcion={`${m.descripcion} · ${m.tamano_gb} GB · Contexto ${Math.round(m.contexto_tokens / 1024)}K · ${m.licencia}`}
            seleccionada={modeloActivo === m.id}
            alElegir={() => seleccionarModelo(m.id)}
            extra={
              <div className="flex flex-wrap items-center gap-1">
                {est.gpu.tiene_nvidia && m.cabe_en_gpu ? (
                  <Chip tono="info">Entra en tu GPU</Chip>
                ) : !est.gpu.tiene_nvidia && m.vram_min_mb === 0 ? (
                  <Chip tono="info">Óptimo CPU</Chip>
                ) : null}
                <Chip tono={m.instalado ? "positivo" : "neutral"}>
                  {m.instalado ? "Instalado" : "Pendiente"}
                </Chip>
              </div>
            }
          />
        ))}
      </div>

      {est.descarga.en_curso ? (
        <div className="flex flex-col gap-2 rounded-[var(--radio-md)] border border-borde bg-superficie p-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-texto">
            <span className="font-medium">
              {(est.descarga.pasos_totales ?? 0) > 1
                ? `Paso ${est.descarga.paso_actual} de ${est.descarga.pasos_totales} · ${etapaLegible}`
                : etapaLegible}
            </span>
            <span className="tabular-nums font-semibold">
              {tamanoComp && tamanoTot
                ? `${est.descarga.porcentaje}% (${tamanoComp} / ${tamanoTot})`
                : `${est.descarga.porcentaje}%`}
            </span>
          </div>
          <div
            role="progressbar"
            aria-label="Progreso de instalación y descarga de IA local"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={est.descarga.porcentaje}
            className="h-2 w-full overflow-hidden rounded-full bg-borde"
          >
            <div
              className="h-full bg-acento transition-all duration-300"
              style={{ width: `${Math.max(4, est.descarga.porcentaje)}%` }}
            />
          </div>
          {est.descarga.detalle ? (
            <p className="m-0 text-[11px] text-texto-2">{est.descarga.detalle}</p>
          ) : null}
        </div>
      ) : null}

      {est.descarga.estado === "error" && est.descarga.error ? (
        <Alerta variante="peligro" titulo="Error al preparar IA local">
          {est.descarga.error}
        </Alerta>
      ) : null}

      <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
        <span className="text-xs text-texto-2">
          {selInstalado && est.ollama_instalado
            ? `${modeloActivo} ya está en tu equipo: se usará directo.`
            : !est.ollama_instalado
              ? `Descarga automática (~${itemSel?.tamano_gb ?? 5} GB + Ollama).`
              : `Descarga automática desde Ollama (~${itemSel?.tamano_gb ?? 5} GB).`}
        </span>
        <Boton
          tamano="sm"
          variante={selInstalado && est.ollama_instalado ? "secundario" : "primario"}
          cargando={preparar.isPending}
          disabled={est.descarga.en_curso}
          onClick={() => preparar.mutate(modeloActivo)}
        >
          {textoBtnPrincipal}
        </Boton>
      </div>
    </div>
  );
}
