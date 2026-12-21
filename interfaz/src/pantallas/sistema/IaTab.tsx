import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { api, extraerDatos } from "../../api/cliente";
import {
  EstadoProveedorIA,
  nombreProveedor,
  PanelIALocal,
  PresupuestoIA,
  type ProveedorApi,
} from "../../dominio";
import { useEstadoIA } from "../../funciones/informe";
import { numero } from "../../formato";
import { etiquetaTareaIA } from "../../textos/etiquetas";
import {
  Alerta,
  avisar,
  Boton,
  Campo,
  Esqueleto,
  EstadoError,
  Interruptor,
  PanelLateral,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../../ui";

type IdProv = ProveedorApi["proveedor"];

function TarjetaProveedorConModelos({
  prov,
  modelosExtra,
  onModelos,
  alInvalidar,
}: {
  prov: ProveedorApi;
  modelosExtra: string[];
  onModelos: (proveedor: string, modelos: string[]) => void;
  alInvalidar: (proveedor: string) => void;
}) {
  const nombre = nombreProveedor(prov.proveedor);
  const modelosQuery = useQuery({
    queryKey: ["ia", "modelos", prov.proveedor],
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/ia/proveedores/{proveedor}/modelos", {
          params: { path: { proveedor: prov.proveedor as IdProv } },
        }),
      ),
    enabled: prov.activo || Boolean(prov.origen_clave),
    staleTime: 5 * 60_000,
    retry: false,
  });

  const modelosDisponibles = Array.from(
    new Set([...(modelosQuery.data?.modelos.map((m) => m.id) ?? []), ...modelosExtra]),
  );

  const ultimoAvisoAutoRef = useRef<string | null>(null);
  useEffect(() => {
    const nuevo = modelosQuery.data?.modelo_actualizado;
    if (nuevo && ultimoAvisoAutoRef.current !== nuevo) {
      ultimoAvisoAutoRef.current = nuevo;
      alInvalidar(prov.proveedor);
      avisar.info(`Modelo de ${nombre} actualizado automáticamente a ${nuevo}.`);
    }
  }, [modelosQuery.data?.modelo_actualizado, nombre, prov.proveedor, alInvalidar]);

  return (
    <EstadoProveedorIA
      proveedor={prov}
      modelosDisponibles={modelosDisponibles}
      cargandoModelos={modelosQuery.isFetching}
      alActualizarModelos={async () => {
        const res = await modelosQuery.refetch();
        if (res.data?.modelos?.length) {
          onModelos(
            prov.proveedor,
            res.data.modelos.map((m) => m.id),
          );
        }
        alInvalidar(prov.proveedor);
        if (res.data?.modelo_actualizado) {
          ultimoAvisoAutoRef.current = res.data.modelo_actualizado;
          avisar.exito(`Modelo de ${nombre} actualizado a ${res.data.modelo_actualizado}.`);
        } else if (res.data?.modelos?.length) {
          avisar.info(`Lista de modelos de ${nombre} actualizada (${res.data.modelos.length}).`);
        }
      }}
      alGuardarConfig={async (cambios) => {
        extraerDatos(
          await api.PUT("/api/v1/ia/proveedores/{proveedor}", {
            params: { path: { proveedor: prov.proveedor as IdProv } },
            body: cambios,
          }),
        );
        alInvalidar(prov.proveedor);
      }}
      alGuardarClave={async (clave) => {
        const res = extraerDatos(
          await api.PUT("/api/v1/ia/claves/{proveedor}", {
            params: { path: { proveedor: prov.proveedor as IdProv } },
            body: { clave, probar: true },
          }),
        );
        if (res.modelos_texto?.length) {
          onModelos(prov.proveedor, res.modelos_texto);
        }
        alInvalidar(prov.proveedor);
        avisar.exito(res.aviso ?? `Clave de ${nombre} guardada.`);
      }}
      alProbarConexion={async () => {
        const res = extraerDatos(
          await api.POST("/api/v1/ia/claves/{proveedor}/prueba", {
            params: { path: { proveedor: prov.proveedor as IdProv } },
          }),
        );
        if (res.modelos_texto?.length) {
          onModelos(prov.proveedor, res.modelos_texto);
        }
        if (res.ok) alInvalidar(prov.proveedor);
        const texto = res.aviso ?? (res.ok ? "Conexión correcta." : `Estado: ${res.estado}`);
        if (res.ok) avisar.exito(texto);
        else avisar.error(texto);
      }}
      alProbarGeneracion={async () => {
        const res = extraerDatos(
          await api.POST("/api/v1/ia/proveedores/{proveedor}/prueba-generacion", {
            params: { path: { proveedor: prov.proveedor as IdProv } },
          }),
        );
        if (res.modelos_texto?.length) {
          onModelos(prov.proveedor, res.modelos_texto);
        }
        alInvalidar(prov.proveedor);
        const texto = res.aviso ?? (res.ok ? "Generación verificada." : `Estado: ${res.estado}`);
        if (res.ok) avisar.exito(texto);
        else avisar.error(texto);
      }}
      alBorrarClave={async () => {
        await api.DELETE("/api/v1/ia/claves/{proveedor}", {
          params: { path: { proveedor: prov.proveedor as IdProv } },
        });
        alInvalidar(prov.proveedor);
        avisar.info(`Clave de ${nombre} eliminada.`);
      }}
    />
  );
}

export function IaTab() {
  const qc = useQueryClient();
  const iaQuery = useEstadoIA();
  const telemetriaQuery = useQuery({
    queryKey: ["ia", "telemetria"],
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/ia/telemetria", {
          params: { query: { periodo: "30d" } },
        }),
      ),
  });

  const [pinActual, setPinActual] = useState("");
  const [pinNuevo, setPinNuevo] = useState("");
  const [pinMigracion, setPinMigracion] = useState("");
  const [modelosPorProv, setModelosPorProv] = useState<Record<string, string[]>>({});
  const [localAbierto, setLocalAbierto] = useState(false);

  const inval = () => void qc.invalidateQueries({ queryKey: ["ia"] });

  const crearPin = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.PUT("/api/v1/seguridad/pin", {
          body: { pin_actual: pinActual || null, pin_nuevo: pinNuevo },
        }),
      ),
    onSuccess: () => {
      setPinActual("");
      setPinNuevo("");
      avisar.exito("PIN de seguridad guardado.");
    },
    onError: (err) => avisar.error(err instanceof Error ? err.message : "No pudimos crear el PIN."),
  });

  const migrarBoveda = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.POST("/api/v1/ia/boveda-vieja/migracion", {
          body: { pin: pinMigracion },
        }),
      ),
    onSuccess: () => {
      setPinMigracion("");
      inval();
      avisar.exito("Bóveda anterior migrada al almacén de Windows.");
    },
    onError: (err) =>
      avisar.error(err instanceof Error ? err.message : "No pudimos migrar la bóveda."),
  });

  if (iaQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (iaQuery.isError) {
    return <EstadoError error={iaQuery.error} alReintentar={() => void iaQuery.refetch()} />;
  }
  const estado = iaQuery.data;
  if (!estado) return null;

  const filasTel = telemetriaQuery.data ?? [];
  const colsTel: ColumnaTabla<(typeof filasTel)[number]>[] = [
    {
      clave: "prov",
      titulo: "Proveedor",
      renderizar: (f) => f.proveedor,
      textoCsv: (f) => f.proveedor,
    },
    { clave: "mod", titulo: "Modelo", renderizar: (f) => f.modelo, textoCsv: (f) => f.modelo },
    {
      clave: "ped",
      titulo: "Pedidos",
      alineacion: "derecha",
      renderizar: (f) => String(f.pedidos),
      textoCsv: (f) => String(f.pedidos),
    },
    {
      clave: "429",
      titulo: "Rechazos por cuota",
      alineacion: "derecha",
      renderizar: (f) => String(f.errores_429),
      textoCsv: (f) => String(f.errores_429),
    },
    {
      clave: "resp",
      titulo: "Respaldos",
      alineacion: "derecha",
      renderizar: (f) => String(f.respaldos),
      textoCsv: (f) => String(f.respaldos),
    },
    {
      clave: "usd",
      titulo: "Costo US$",
      alineacion: "derecha",
      renderizar: (f) => numero(Number(f.costo_usd), 4),
      textoCsv: (f) => String(f.costo_usd),
    },
  ];

  const rutasEntradas = Object.entries(estado.rutas);

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Política general de IA y gasto"
        subtitulo={`Gasto acumulado del mes: US$ ${estado.gasto_mes_usd} de US$ ${estado.tope_mensual_usd}`}
        accion={
          <Boton
            variante="secundario"
            tamano="sm"
            icono="Download"
            onClick={() => setLocalAbierto(true)}
          >
            Modelos locales gratis
          </Boton>
        }
      >
        <Interruptor
          etiqueta="Un respaldo pago puede entrar si el gratuito se satura"
          activo={estado.respaldo_puede_gastar}
          alCambiar={(v) =>
            void api.PUT("/api/v1/ia", { body: { respaldo_puede_gastar: v } }).then(inval)
          }
        />
      </Tarjeta>

      {estado.boveda_vieja === "pendiente" ? (
        <Alerta variante="cautela" titulo="Hay claves en la bóveda anterior (ia.bin)">
          <div className="mt-2 flex flex-wrap items-end gap-2">
            <Campo
              etiqueta="PIN anterior para migrar"
              type="password"
              autoComplete="off"
              value={pinMigracion}
              onChange={(e) => setPinMigracion(e.target.value)}
            />
            <Boton
              variante="primario"
              tamano="sm"
              cargando={migrarBoveda.isPending}
              onClick={() => migrarBoveda.mutate()}
            >
              Migrar claves
            </Boton>
          </div>
        </Alerta>
      ) : null}

      {estado.proveedores.map((prov) => (
        <TarjetaProveedorConModelos
          key={prov.proveedor}
          prov={prov}
          modelosExtra={modelosPorProv[prov.proveedor] ?? []}
          onModelos={(pid, mods) => setModelosPorProv((prev) => ({ ...prev, [pid]: mods }))}
          alInvalidar={(pid) => {
            inval();
            void qc.invalidateQueries({ queryKey: ["ia", "modelos", pid] });
          }}
        />
      ))}

      <PresupuestoIA />

      <Tarjeta
        titulo="Rutas de respaldo por tarea"
        subtitulo="Orden en que se intenta cada proveedor"
      >
        <ul className="m-0 flex list-none flex-col divide-y divide-borde p-0 text-sm">
          {rutasEntradas.map(([tarea, ruta]) => (
            <li
              key={tarea}
              className="flex flex-wrap items-center justify-between gap-2 py-2 first:pt-0 last:pb-0"
            >
              <span className="font-medium text-texto">{etiquetaTareaIA(tarea)}</span>
              <span className="text-xs text-texto-2">
                {ruta.destinos
                  .map((d) =>
                    typeof d === "string"
                      ? nombreProveedor(d)
                      : `${nombreProveedor(d.proveedor)} (${d.modelo})`,
                  )
                  .join(" → ")}
              </span>
            </li>
          ))}
        </ul>
      </Tarjeta>

      <Tarjeta titulo="Uso y costos por proveedor (últimos 30 días)">
        <Tabla
          incrustada
          filas={filasTel}
          columnas={colsTel}
          claveFila={(f) => `${f.proveedor}-${f.modelo}`}
          nombreArchivoCsv="uso_ia_30d.csv"
          etiquetaTabla="Telemetría IA"
        />
      </Tarjeta>

      <Tarjeta titulo="PIN de seguridad opcional">
        <div className="grid gap-3 md:grid-cols-2">
          <Campo
            etiqueta="PIN actual (si ya tenías uno)"
            type="password"
            value={pinActual}
            onChange={(e) => setPinActual(e.target.value)}
          />
          <Campo
            etiqueta="PIN nuevo (mín. 6 caracteres)"
            type="password"
            value={pinNuevo}
            onChange={(e) => setPinNuevo(e.target.value)}
          />
        </div>
        <div className="mt-3 flex justify-end">
          <Boton
            variante="secundario"
            cargando={crearPin.isPending}
            onClick={() => crearPin.mutate()}
          >
            Guardar PIN de seguridad
          </Boton>
        </div>
      </Tarjeta>

      <PanelLateral
        abierto={localAbierto}
        alCerrar={() => setLocalAbierto(false)}
        titulo="Modelos locales gratuitos (Ollama + GPU NVIDIA)"
        descripcion="Detecta modelos instalados en tu PC o descarga y configura el mejor con GPU sin gastar tokens"
      >
        <PanelIALocal />
      </PanelLateral>
    </div>
  );
}
