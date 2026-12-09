import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import {
  avisar,
  Boton,
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  Interruptor,
  Segmentado,
  Tarjeta,
} from "../ui";

type FiltroNivel = "ALL" | "ERROR" | "WARNING" | "INFO";

function varianteNivel(nivel: string): "negativo" | "cautela" | "info" | "neutral" {
  switch (nivel) {
    case "ERROR":
    case "CRITICAL":
      return "negativo";
    case "WARNING":
      return "cautela";
    case "INFO":
      return "info";
    default:
      return "neutral";
  }
}

function formatearHora(momento: string): string {
  if (!momento) return "s/d";
  const d = new Date(momento);
  if (Number.isNaN(d.getTime())) return momento;
  return d.toLocaleString("es-AR", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export default function Registros() {
  const [nivel, setNivel] = useState<FiltroNivel>("ALL");
  const [buscar, setBuscar] = useState("");
  const [enVivo, setEnVivo] = useState(true);

  const regQuery = useQuery({
    queryKey: ["sistema", "registros", nivel, buscar],
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/sistema/registros", {
          params: {
            query: {
              limite: 200,
              nivel: nivel === "ALL" ? undefined : nivel,
              buscar: buscar.trim() ? buscar.trim() : undefined,
            },
          },
        }),
      ),
    refetchInterval: enVivo ? 3_000 : false,
  });

  const items = regQuery.data?.items ?? [];

  const copiar = async () => {
    if (items.length === 0) {
      avisar.info("No hay registros visibles para copiar.");
      return;
    }
    const texto = items
      .map((it) => {
        const base = `[${it.momento || "s/d"}] ${it.nivel} ${it.modulo}: ${it.mensaje}`;
        return it.detalle ? `${base}\n${it.detalle}` : base;
      })
      .join("\n");
    try {
      await navigator.clipboard.writeText(texto);
      avisar.exito("Registros copiados al portapapeles.");
    } catch {
      avisar.info("No pudimos copiar al portapapeles en esta ventana.");
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <Tarjeta
        titulo="Registros técnicos"
        subtitulo={
          regQuery.data?.archivo
            ? `Archivo redactado: ${regQuery.data.archivo}`
            : "Eventos recientes del servidor local (claves y rutas ocultas)"
        }
        accion={
          <div className="flex flex-wrap items-center gap-2">
            <Boton
              variante="secundario"
              tamano="sm"
              icono="RefreshCw"
              onClick={() => void regQuery.refetch()}
              disabled={regQuery.isFetching}
            >
              Actualizar
            </Boton>
            <Boton variante="secundario" tamano="sm" icono="Copy" onClick={() => void copiar()}>
              Copiar
            </Boton>
          </div>
        }
      >
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-wrap items-center gap-3">
            <Segmentado
              etiqueta="Nivel"
              valor={nivel}
              alCambiar={setNivel}
              opciones={[
                { valor: "ALL", etiqueta: "Todos" },
                { valor: "ERROR", etiqueta: "Errores" },
                { valor: "WARNING", etiqueta: "Avisos" },
                { valor: "INFO", etiqueta: "Info" },
              ]}
            />
            <label className="flex items-center gap-2 rounded-[var(--radio-md)] border border-borde bg-fondo px-2.5 py-1.5 text-xs text-texto-2">
              <span className="sr-only">Buscar en registros</span>
              <input
                type="search"
                value={buscar}
                onChange={(e) => setBuscar(e.target.value)}
                placeholder="Filtrar módulo o mensaje..."
                className="w-48 bg-transparent text-xs text-texto outline-none placeholder:text-texto-3"
              />
            </label>
          </div>
          <Interruptor etiqueta="Actualizar en vivo" activo={enVivo} alCambiar={setEnVivo} />
        </div>
      </Tarjeta>

      {regQuery.isLoading ? (
        <div className="flex flex-col gap-2">
          <Esqueleto className="h-14 w-full" />
          <Esqueleto className="h-14 w-full" />
        </div>
      ) : regQuery.isError ? (
        <EstadoError error={regQuery.error} alReintentar={() => void regQuery.refetch()} />
      ) : items.length === 0 ? (
        <EstadoVacio
          icono="ScrollText"
          titulo="Sin registros para este filtro"
          descripcion="Todavía no se registraron eventos que coincidan con la búsqueda."
        />
      ) : (
        <div className="flex flex-col gap-2">
          {items.map((it, idx) => (
            <div
              key={`${it.momento}-${it.modulo}-${idx}`}
              className="rounded-[var(--radio-md)] border border-borde bg-superficie px-3.5 py-2.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex flex-wrap items-center gap-2">
                  <Chip tono={varianteNivel(it.nivel)}>{it.nivel}</Chip>
                  <span className="font-mono text-texto-2">{it.modulo}</span>
                  {it.paso ? <Chip tono="neutral">{it.paso}</Chip> : null}
                </div>
                <span className="font-mono text-texto-3 tabular-nums">
                  {formatearHora(it.momento)}
                </span>
              </div>
              <p className="m-0 mt-1.5 text-xs text-texto">{it.mensaje}</p>
              {it.detalle ? (
                <details className="mt-2">
                  <summary className="cursor-pointer text-xs text-texto-2 hover:text-texto">
                    Ver detalle técnico
                  </summary>
                  <pre className="m-0 mt-1.5 overflow-x-auto rounded-[var(--radio-sm)] bg-fondo p-2.5 font-mono text-xs text-texto-2">
                    {it.detalle}
                  </pre>
                </details>
              ) : null}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
