import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, extraerDatos } from "../api/cliente";
import { useCatalogoBrokers } from "./informe";

/** Lo que se guarda en la preferencia `decidir_brokers`: la palabra «todos» o una lista de ids de broker. */
export type BrokersGuardados = string[] | "todos";

export const CLAVE_PREFERENCIA_BROKERS = "decidir_brokers";

/**
 * Lee el valor crudo de la preferencia. `null` si no existe o no tiene forma válida (así el perfil manda);
 * una lista vacía equivale a «todos» (en el contrato, vacío = todos).
 */
export function leerBrokersGuardados(crudo: unknown): BrokersGuardados | null {
  if (crudo === "todos") return "todos";
  if (!Array.isArray(crudo)) return null;
  const ids = [...new Set(crudo.filter((x): x is string => typeof x === "string" && x.length > 0))];
  return ids.length === 0 ? "todos" : ids;
}

/**
 * Valor inicial de «Decidir hoy» (G24 §2.4): la preferencia manda sobre el perfil; si no hay preferencia se usa
 * `perfil.brokers.seleccionados`, y si está vacío, «todos».
 */
export function resolverBrokersDecidir(
  preferencia: BrokersGuardados | null,
  seleccionadosPerfil: readonly string[] | null | undefined,
): { valor: BrokersGuardados; origen: "preferencia" | "perfil" | "todos" } {
  if (preferencia !== null) return { valor: preferencia, origen: "preferencia" };
  if (seleccionadosPerfil && seleccionadosPerfil.length > 0) {
    return { valor: [...seleccionadosPerfil], origen: "perfil" };
  }
  return { valor: "todos", origen: "todos" };
}

interface CachePreferencias {
  preferencias?: Record<string, unknown>;
}

/**
 * Brokers que se comparan en «Decidir hoy»: lectura y escritura de la preferencia `decidir_brokers`
 * (`GET`/`PUT /api/v1/preferencias`). Elegir acá no cambia el perfil. El cambio se ve al instante y se guarda
 * en el servidor; si el guardado falla se vuelve a leer lo que había.
 */
export function useBrokersDecidir() {
  const qc = useQueryClient();
  const prefs = useQuery({
    queryKey: ["preferencias"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/preferencias")),
    retry: false,
  });
  const catalogo = useCatalogoBrokers();

  const guardada = leerBrokersGuardados(prefs.data?.preferencias?.[CLAVE_PREFERENCIA_BROKERS]);
  const { valor, origen } = resolverBrokersDecidir(guardada, catalogo.data?.seleccionados);

  const guardar = useMutation({
    mutationFn: async (nuevo: BrokersGuardados) => {
      extraerDatos(
        await api.PUT("/api/v1/preferencias/{preferencia}", {
          params: { path: { preferencia: CLAVE_PREFERENCIA_BROKERS } },
          body: { valor: nuevo },
        }),
      );
    },
    onMutate: async (nuevo) => {
      await qc.cancelQueries({ queryKey: ["preferencias"] });
      qc.setQueryData<CachePreferencias>(["preferencias"], (previo) => ({
        ...previo,
        preferencias: { ...previo?.preferencias, [CLAVE_PREFERENCIA_BROKERS]: nuevo },
      }));
    },
    onError: () => void qc.invalidateQueries({ queryKey: ["preferencias"] }),
  });

  return {
    /** Ya respondieron las preferencias y el catálogo (con éxito o con error). */
    cargado: !prefs.isLoading && !catalogo.isLoading,
    /** Listo para pasarle al `MultiSelector`. */
    valor,
    /** De dónde sale el valor: la preferencia, el perfil o el «todos» por defecto. */
    origen,
    elegir: (nuevo: BrokersGuardados) => guardar.mutate(nuevo),
    guardando: guardar.isPending,
    errorAlGuardar: guardar.error,
  };
}
