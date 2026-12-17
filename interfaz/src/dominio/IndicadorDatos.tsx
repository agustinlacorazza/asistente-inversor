import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { fechaCorta } from "../formato";
import { TEXTOS } from "../textos";
import { Boton, Chip, cn, PanelLateral } from "../ui";

export function useSaludDatos() {
  return useQuery({
    queryKey: ["salud", "datos"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/salud/datos")),
    staleTime: 30_000,
    retry: false,
  });
}

function textoEstadoFuente(estado: "ok" | "vieja" | "error" | "pendiente", texto?: string | null) {
  if (texto) return texto;
  switch (estado) {
    case "ok":
      return "Al día";
    case "vieja":
      return "Dato anterior";
    case "error":
      return "Sin respuesta";
    default:
      return "Pendiente";
  }
}

export function IndicadorDatos({
  fechaFallback,
  avisosFallbackCount = 0,
}: {
  fechaFallback?: string | null;
  avisosFallbackCount?: number;
}) {
  const [abierto, setAbierto] = useState(false);
  const saludDatosQuery = useSaludDatos();
  const datos = saludDatosQuery.data;

  const estado =
    datos?.estado ??
    (avisosFallbackCount > 0 ? "con_avisos" : fechaFallback ? "al_dia" : "con_avisos");
  const fechaRef = datos?.fecha_datos ?? fechaFallback;
  const avisos = datos?.avisos ?? [];
  const cantAvisos = datos ? avisos.length : avisosFallbackCount;

  let etiquetaChip: string = TEXTOS.cabecera.sinCorrida;
  let colorPunto = "bg-texto-3";
  let bordeChip = "border-borde bg-hundido text-texto-2";

  if (estado === "critico") {
    etiquetaChip = "Faltan datos críticos";
    colorPunto = "bg-negativo";
    bordeChip = "border-negativo-borde bg-negativo-fondo text-negativo";
  } else if (fechaRef && estado === "con_avisos") {
    etiquetaChip =
      cantAvisos > 0
        ? `Datos al ${fechaCorta(fechaRef)} · ${cantAvisos} ${cantAvisos === 1 ? "aviso" : "avisos"}`
        : `Datos al ${fechaCorta(fechaRef)} · con avisos`;
    colorPunto = "bg-cautela";
    bordeChip = "border-cautela-borde bg-cautela-fondo text-texto";
  } else if (fechaRef) {
    etiquetaChip = `Datos al ${fechaCorta(fechaRef)}`;
    colorPunto = "bg-positivo";
    bordeChip = "border-borde bg-hundido text-texto-2";
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setAbierto(true)}
        className={cn(
          "inline-flex h-6 items-center gap-1.5 rounded-[var(--radio-sm)] border px-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium transition-colors duration-[var(--dur-rapida)] hover:border-borde-fuerte cursor-pointer",
          bordeChip,
        )}
      >
        <span aria-hidden="true" className={cn("h-1.5 w-1.5 shrink-0 rounded-full", colorPunto)} />
        <span className="truncate">{etiquetaChip}</span>
      </button>

      <PanelLateral
        abierto={abierto}
        alCerrar={() => setAbierto(false)}
        titulo="Salud de datos"
        descripcion={
          fechaRef
            ? `Controles de frescura y fuentes del ${fechaCorta(fechaRef)}.`
            : "Estado de las fuentes locales y avisos de calidad."
        }
        pie={
          <div className="flex w-full items-center justify-between gap-2">
            <Link
              to="/observatorio"
              search={{ pestana: "fuentes" }}
              onClick={() => setAbierto(false)}
              className="text-[length:var(--texto-cuerpo-sm)] font-medium text-acento no-underline hover:underline"
            >
              {TEXTOS.cabecera.verFuentes}
            </Link>
            <Boton variante="secundario" tamano="sm" onClick={() => setAbierto(false)}>
              {TEXTOS.estados.cerrar}
            </Boton>
          </div>
        }
      >
        <div className="flex flex-col gap-5">
          <section className="flex flex-col gap-2">
            <h3 className="m-0 text-xs font-semibold text-texto-2">Fuentes de mercado</h3>
            {(datos?.fuentes ?? []).length === 0 ? (
              <p className="m-0 text-xs text-texto-3">
                Todavía no hay registro de descarga de fuentes para mostrar.
              </p>
            ) : (
              <ul className="m-0 flex list-none flex-col gap-2 p-0">
                {(datos?.fuentes ?? []).map((f) => (
                  <li
                    key={f.id}
                    className="flex items-center justify-between gap-3 rounded-[var(--radio-md)] border border-borde bg-superficie px-3 py-2 text-sm"
                  >
                    <div className="min-w-0">
                      <p className="m-0 font-medium text-texto">{f.nombre}</p>
                      <p className="m-0 text-xs text-texto-3">
                        {f.ultimo_dato ? `Último dato: ${fechaCorta(f.ultimo_dato)}` : "Sin fecha"}
                      </p>
                    </div>
                    <Chip
                      tono={
                        f.estado === "ok"
                          ? "positivo"
                          : f.estado === "error"
                            ? "negativo"
                            : f.estado === "vieja"
                              ? "cautela"
                              : "neutral"
                      }
                    >
                      {textoEstadoFuente(f.estado, f.texto)}
                    </Chip>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="flex flex-col gap-2">
            <h3 className="m-0 text-xs font-semibold text-texto-2">Avisos de calidad</h3>
            {avisos.length === 0 ? (
              <p className="m-0 text-xs text-texto-2">{TEXTOS.cabecera.sinAvisos}</p>
            ) : (
              <ul className="m-0 flex list-none flex-col gap-2 p-0">
                {avisos.map((av, idx) => (
                  <li
                    key={`${idx}-${av.texto.slice(0, 24)}`}
                    className="flex items-start gap-2 rounded-[var(--radio-md)] border border-borde bg-superficie p-3 text-xs text-texto"
                  >
                    <span
                      aria-hidden="true"
                      className={cn(
                        "mt-1 h-1.5 w-1.5 shrink-0 rounded-full",
                        av.nivel === "negativo" ? "bg-negativo" : "bg-cautela",
                      )}
                    />
                    <div className="min-w-0">
                      {av.instrumento ? (
                        <strong className="mr-1.5 font-mono text-texto">{av.instrumento}</strong>
                      ) : null}
                      <span className="text-texto-2">{av.texto}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </PanelLateral>
    </>
  );
}
