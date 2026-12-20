import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, extraerDatos } from "../../../api/cliente";
import { aErrorApi } from "../../../api/errores";
import { TEXTOS } from "../../../textos";
import { avisar, clavesFijas, Esqueleto, EstadoError, EstadoVacio, Tarjeta } from "../../../ui";
import { FormularioFuente } from "./FormularioFuente";
import { GrupoFuentes } from "./GrupoFuentes";
import {
  agruparFuentes,
  estadoDeLectura,
  resultadoDePrueba,
  type Fuente,
  type ResultadoPrueba,
} from "./modeloFuentes";

const T = TEXTOS.fuentes;
const CLAVE = ["observatorio", "fuentes"] as const;

function sumar(conjunto: ReadonlySet<string>, id: string): Set<string> {
  return new Set(conjunto).add(id);
}

function quitar(conjunto: ReadonlySet<string>, id: string): Set<string> {
  const copia = new Set(conjunto);
  copia.delete(id);
  return copia;
}

export interface PropiedadesTabFuentes {
  /** Reloj fijo para pruebas y capturas; por defecto, la hora actual. */
  ahora?: Date;
}

/** Pestaña «Fuentes» del Observatorio: lista agrupada, probar, activar y alta de fuentes propias. */
export function TabFuentes({ ahora }: PropiedadesTabFuentes = {}) {
  const qc = useQueryClient();
  const consulta = useQuery({
    queryKey: CLAVE,
    queryFn: async () => extraerDatos(await api.GET("/api/v1/observatorio/fuentes")),
  });
  const [pruebas, setPruebas] = useState<Record<string, ResultadoPrueba>>({});
  const [probando, setProbando] = useState<ReadonlySet<string>>(new Set());
  const [cambiando, setCambiando] = useState<ReadonlySet<string>>(new Set());
  const [anuncio, setAnuncio] = useState("");
  const [focoPendiente, setFocoPendiente] = useState<string | null>(null);
  const botonesActivar = useRef(new Map<string, HTMLButtonElement>());
  // «Hoy» y «ayer» se recalculan cada vez que llegan datos nuevos.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const reloj = useMemo(() => ahora ?? new Date(), [ahora, consulta.dataUpdatedAt]);

  const registrarBotonActivar = useCallback((id: string, nodo: HTMLButtonElement | null) => {
    if (nodo) botonesActivar.current.set(id, nodo);
    else botonesActivar.current.delete(id);
  }, []);

  // La fila se reubica al activar o desactivar: el foco vuelve al botón de esa misma fila (T6).
  useEffect(() => {
    if (!focoPendiente) return;
    botonesActivar.current.get(focoPendiente)?.focus();
    setFocoPendiente(null);
  }, [focoPendiente, consulta.dataUpdatedAt]);

  function reemplazarEnCache(fuente: Fuente) {
    qc.setQueryData<Fuente[]>(CLAVE, (previas) =>
      (previas ?? []).map((f) => (f.id === fuente.id ? fuente : f)),
    );
  }

  async function probar(fuente: Fuente) {
    setProbando((c) => sumar(c, fuente.id));
    try {
      const respuesta = extraerDatos(
        await api.POST("/api/v1/observatorio/fuentes/{fuente_id}/probar", {
          params: { path: { fuente_id: fuente.id } },
        }),
      );
      reemplazarEnCache(respuesta.fuente);
      setPruebas((p) => ({ ...p, [fuente.id]: resultadoDePrueba(respuesta) }));
    } catch {
      setPruebas((p) => ({ ...p, [fuente.id]: { tipo: "app" } }));
    } finally {
      setProbando((c) => quitar(c, fuente.id));
    }
  }

  async function alternar(fuente: Fuente) {
    setCambiando((c) => sumar(c, fuente.id));
    try {
      const actualizada = extraerDatos(
        await api.PATCH("/api/v1/observatorio/fuentes/{fuente_id}", {
          params: { path: { fuente_id: fuente.id } },
          body: { activa: !fuente.activa },
        }),
      );
      reemplazarEnCache(actualizada);
      setAnuncio(
        actualizada.activa
          ? T.activar.anuncioActiva(actualizada.nombre)
          : T.activar.anuncioInactiva(actualizada.nombre),
      );
      setFocoPendiente(fuente.id);
      void qc.invalidateQueries({
        queryKey: ["observatorio"],
        predicate: (q) => q.queryKey[1] !== "fuentes",
      });
    } catch (err) {
      const error = aErrorApi(err);
      avisar.error(
        error.codigo === "observatorio_fuente_sin_url"
          ? T.activar.errorSinUrl
          : T.activar.errorGeneral,
      );
    } finally {
      setCambiando((c) => quitar(c, fuente.id));
    }
  }

  const fuentes = useMemo(() => consulta.data ?? [], [consulta.data]);
  const grupos = useMemo(() => agruparFuentes(fuentes), [fuentes]);
  const activas = fuentes.filter((f) => f.activa).length;
  const sinLeer = fuentes.filter((f) => estadoDeLectura(f.salud, reloj).tipo === "sin_leer").length;
  // Si ninguna se leyó nunca, se dice una vez arriba y no en cada fila (G27-7); si hay mezcla, cada fila cuenta.
  const sinLeerEnResumen = fuentes.length >= 2 && sinLeer === fuentes.length;

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta titulo={T.titulo} className="@container">
        {consulta.isLoading ? (
          <div className="flex flex-col gap-4" data-testid="fuentes-cargando">
            {clavesFijas("fuente", 3).map((clave) => (
              <div key={clave} className="flex flex-col gap-2">
                <Esqueleto retardoMs={0} className="h-5 w-40" />
                <Esqueleto retardoMs={0} className="h-14 w-full" />
              </div>
            ))}
          </div>
        ) : consulta.isError ? (
          <EstadoError
            incrustada
            error={consulta.error}
            titulo={T.lista.errorCarga}
            alReintentar={() => void consulta.refetch()}
          />
        ) : fuentes.length === 0 ? (
          <EstadoVacio
            incrustada
            icono="Newspaper"
            titulo={T.lista.vacioTitulo}
            descripcion={T.lista.vacioDescripcion}
          />
        ) : (
          <div className="flex flex-col gap-6">
            <p className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
              {T.resumenGeneral(activas, fuentes.length)}
              {sinLeerEnResumen ? ` ${T.resumenSinLeer}` : ""}
            </p>
            {grupos.map((g) => (
              <GrupoFuentes
                key={g.clave}
                grupo={g}
                ahora={reloj}
                pruebas={pruebas}
                probando={probando}
                cambiando={cambiando}
                alProbar={(f) => void probar(f)}
                alAlternar={(f) => void alternar(f)}
                sinLeerEnResumen={sinLeerEnResumen}
                registrarBotonActivar={registrarBotonActivar}
              />
            ))}
          </div>
        )}
        <div role="status" className="sr-only">
          {anuncio}
        </div>
      </Tarjeta>

      <FormularioFuente />
    </div>
  );
}
