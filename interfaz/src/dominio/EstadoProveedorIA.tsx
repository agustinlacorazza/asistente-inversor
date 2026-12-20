import { useState } from "react";
import type { components } from "../api/esquema";
import { Alerta, Boton, Campo, Chip, Interruptor, Selector, Tarjeta } from "../ui";

const AVISO_CONTEXTO_OLLAMA =
  "Ollama usa por defecto un contexto corto. Para el Observatorio configurá OLLAMA_CONTEXT_LENGTH " +
  "en 16384 o más y reiniciá Ollama.";

export type ProveedorApi = components["schemas"]["EstadoProveedor"];

const NOMBRES_PROVEEDOR: Record<string, string> = {
  gemini: "Google Gemini",
  claude: "Anthropic Claude",
  openai: "OpenAI",
  openrouter: "OpenRouter",
  local: "Servidor local (Ollama)",
};

export function nombreProveedor(id: string): string {
  return NOMBRES_PROVEEDOR[id] ?? id;
}

export interface PropiedadesEstadoProveedorIA {
  proveedor: ProveedorApi;
  modelosDisponibles?: string[];
  alGuardarConfig: (cambios: {
    activo: boolean;
    nivel: ProveedorApi["nivel"];
    modelo_principal: string | null;
    modelo_economico: string | null;
  }) => Promise<void>;
  alGuardarClave: (clave: string) => Promise<void>;
  alProbarConexion: () => Promise<void>;
  alProbarGeneracion: () => Promise<void>;
  alBorrarClave: () => Promise<void>;
  alActualizarModelos?: () => Promise<void>;
  cargandoModelos?: boolean;
}

const ETIQUETA_ESTADO: Record<
  string,
  { texto: string; tono: "positivo" | "cautela" | "negativo" | "neutral" }
> = {
  listo: { texto: "Listo", tono: "positivo" },
  sin_clave: { texto: "Sin clave", tono: "neutral" },
  clave_rechazada: { texto: "Clave rechazada", tono: "negativo" },
  cuota_agotada: { texto: "Sin cuota hoy", tono: "cautela" },
  saturado: { texto: "Saturado", tono: "cautela" },
  limitado: { texto: "Limitado", tono: "cautela" },
  sin_conexion: { texto: "Sin conexión", tono: "cautela" },
  sin_precio: { texto: "Sin precio", tono: "cautela" },
  desactivado: { texto: "Desactivado", tono: "neutral" },
  no_instalado: { texto: "No instalado", tono: "neutral" },
};

export function EstadoProveedorIA({
  proveedor,
  modelosDisponibles = [],
  alGuardarConfig,
  alGuardarClave,
  alProbarConexion,
  alProbarGeneracion,
  alBorrarClave,
  alActualizarModelos,
  cargandoModelos = false,
}: PropiedadesEstadoProveedorIA) {
  const [claveBorrador, setClaveBorrador] = useState("");
  const [ocupado, setOcupado] = useState(false);

  const metaEstado = ETIQUETA_ESTADO[proveedor.estado] ?? {
    texto: proveedor.texto || proveedor.estado,
    tono: "neutral" as const,
  };
  const nombre = nombreProveedor(proveedor.proveedor);
  const tieneClave = Boolean(proveedor.origen_clave);

  const listaModelos = Array.from(
    new Set(
      [proveedor.modelo_principal, proveedor.modelo_economico, ...modelosDisponibles].filter(
        (m): m is string => Boolean(m),
      ),
    ),
  );

  const manejarGuardarClave = async () => {
    const limpia = claveBorrador.trim();
    if (!limpia) return;
    setOcupado(true);
    try {
      await alGuardarClave(limpia);
      setClaveBorrador("");
    } finally {
      setOcupado(false);
    }
  };

  return (
    <Tarjeta
      titulo={nombre}
      subtitulo={`Nivel ${proveedor.nivel} · ${
        tieneClave ? `Clave en ${proveedor.origen_clave}` : "Sin clave guardada"
      }`}
      accion={
        <div className="flex items-center gap-2">
          {alActualizarModelos && (tieneClave || proveedor.proveedor === "local") ? (
            <Boton
              variante="fantasma"
              tamano="sm"
              cargando={cargandoModelos}
              onClick={() => void alActualizarModelos()}
            >
              Actualizar modelos
            </Boton>
          ) : null}
          {metaEstado.tono === "neutral" ? (
            <Chip tono="neutral" conIcono>
              {metaEstado.texto}
            </Chip>
          ) : (
            <Chip tono={metaEstado.tono}>{metaEstado.texto}</Chip>
          )}
          <Interruptor
            etiqueta="Activo"
            activo={proveedor.activo}
            alCambiar={(activo) =>
              void alGuardarConfig({
                activo,
                nivel: proveedor.nivel,
                modelo_principal: proveedor.modelo_principal ?? null,
                modelo_economico: proveedor.modelo_economico ?? null,
              })
            }
          />
        </div>
      }
    >
      <div className="grid gap-3 md:grid-cols-3">
        <Selector
          etiqueta="Nivel"
          valor={proveedor.nivel}
          opciones={[
            { valor: "free_tier", etiqueta: "Gratuito" },
            { valor: "paid_tier", etiqueta: "Pago" },
            { valor: "local", etiqueta: "Local" },
          ]}
          alCambiar={(v) =>
            void alGuardarConfig({
              activo: proveedor.activo,
              nivel: v as ProveedorApi["nivel"],
              modelo_principal: proveedor.modelo_principal ?? null,
              modelo_economico: proveedor.modelo_economico ?? null,
            })
          }
        />
        <Selector
          etiqueta="Modelo principal"
          valor={proveedor.modelo_principal ?? ""}
          opciones={listaModelos.map((m) => ({ valor: m, etiqueta: m }))}
          alCambiar={(m) =>
            void alGuardarConfig({
              activo: proveedor.activo,
              nivel: proveedor.nivel,
              modelo_principal: m,
              modelo_economico: proveedor.modelo_economico ?? null,
            })
          }
        />
        <Selector
          etiqueta="Modelo económico"
          valor={proveedor.modelo_economico ?? ""}
          opciones={listaModelos.map((m) => ({ valor: m, etiqueta: m }))}
          alCambiar={(m) =>
            void alGuardarConfig({
              activo: proveedor.activo,
              nivel: proveedor.nivel,
              modelo_principal: proveedor.modelo_principal ?? null,
              modelo_economico: m,
            })
          }
        />
      </div>

      {proveedor.proveedor !== "local" ? (
        <div className="mt-3 flex flex-wrap items-end gap-2">
          <div className="min-w-56 flex-1">
            <Campo
              etiqueta={`Pegar clave de API (${nombre})`}
              type="password"
              autoComplete="off"
              placeholder={tieneClave ? "•••••••• (guardada en bóveda)" : "Pegá tu clave de API"}
              value={claveBorrador}
              onChange={(e) => setClaveBorrador(e.target.value)}
            />
          </div>
          <Boton
            variante="primario"
            icono="KeyRound"
            cargando={ocupado}
            onClick={() => void manejarGuardarClave()}
          >
            Probar y guardar
          </Boton>
          <Boton variante="secundario" onClick={() => void alProbarConexion()}>
            Probar conexión
          </Boton>
          <Boton variante="fantasma" onClick={() => void alProbarGeneracion()}>
            Probar generación
          </Boton>
          {tieneClave ? (
            <Boton variante="peligro" tamano="sm" onClick={() => void alBorrarClave()}>
              Borrar clave
            </Boton>
          ) : null}
        </div>
      ) : (
        <div className="mt-3 flex flex-col gap-2">
          <Boton
            variante="secundario"
            className="self-start"
            onClick={() => void alProbarConexion()}
          >
            Probar servidor local
          </Boton>
          {proveedor.activo ? <Alerta variante="info">{AVISO_CONTEXTO_OLLAMA}</Alerta> : null}
        </div>
      )}
    </Tarjeta>
  );
}
