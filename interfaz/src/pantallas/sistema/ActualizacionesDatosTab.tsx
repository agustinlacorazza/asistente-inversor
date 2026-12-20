import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, extraerDatos } from "../../api/cliente";
import { useActualizacionEstado } from "../../funciones/informe";
import { TEXTOS } from "../../textos";
import { Alerta, avisar, Boton, Campo, Chip, Dialogo, Tarjeta } from "../../ui";

export function ActualizacionesDatosTab() {
  const qc = useQueryClient();
  const actQuery = useActualizacionEstado();
  const saludQuery = useQuery({
    queryKey: ["salud"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/salud")),
  });

  const [abrirBorrado, setAbrirBorrado] = useState(false);
  const [confirmacionBorrar, setConfirmacionBorrar] = useState("");

  const buscarAct = useMutation({
    mutationFn: async () => extraerDatos(await api.POST("/api/v1/app/actualizacion/busqueda")),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["app", "actualizacion"] });
      avisar.info("Búsqueda de actualizaciones completada.");
    },
    onError: (err) =>
      avisar.error(err instanceof Error ? err.message : "No pudimos buscar actualizaciones."),
  });

  const borrarTodo = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.POST("/api/v1/sistema/borrado-total", {
          body: { confirmacion: confirmacionBorrar, guardar_respaldo: true },
        }),
      ),
    onSuccess: () => {
      setAbrirBorrado(false);
      setConfirmacionBorrar("");
      void qc.invalidateQueries();
      avisar.exito("Datos y claves locales eliminados.");
    },
    onError: (err) =>
      avisar.error(err instanceof Error ? err.message : "No pudimos completar el borrado."),
  });

  const act = actQuery.data;

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo="Actualizaciones de la aplicación"
        accion={act ? <Chip tono="info">{act.estado}</Chip> : null}
      >
        {act?.modo === "desarrollo" ? (
          <Alerta variante="info">
            Estás usando la versión del repositorio en modo desarrollo: no se actualiza sola.
          </Alerta>
        ) : (
          <div className="flex items-center justify-between gap-2">
            <span className="text-sm text-texto-2">{`Versión instalada: ${act?.version ?? TEXTOS.estados.sinDato}`}</span>
            <Boton
              variante="secundario"
              cargando={buscarAct.isPending}
              onClick={() => buscarAct.mutate()}
            >
              Buscar actualizaciones
            </Boton>
          </div>
        )}
      </Tarjeta>

      <Tarjeta titulo="Carpeta de datos local">
        <div className="flex flex-wrap gap-2">
          <Boton variante="secundario" onClick={() => void api.POST("/api/v1/app/abrir-datos")}>
            Abrir carpeta de datos
          </Boton>
          <Boton variante="secundario" onClick={() => void api.POST("/api/v1/app/abrir-descargas")}>
            Abrir descargas
          </Boton>
        </div>
      </Tarjeta>

      <Tarjeta
        titulo="Acerca de Inversor"
        subtitulo={`Versión ${saludQuery.data?.version ?? TEXTOS.estados.sinDato} · Modo ${saludQuery.data?.modo ?? "local"}`}
      >
        <p className="m-0 text-xs text-texto-2">{TEXTOS.app.pieLegal}</p>
      </Tarjeta>

      <Tarjeta
        titulo="Borrar datos y claves"
        subtitulo="Zona irreversible: limpia corridas, perfil y credenciales guardadas"
      >
        <Boton variante="peligro" onClick={() => setAbrirBorrado(true)}>
          Borrar mis datos y claves
        </Boton>
      </Tarjeta>

      <Dialogo
        abierto={abrirBorrado}
        alCerrar={() => setAbrirBorrado(false)}
        titulo="Confirmar borrado total"
        descripcion="Se crea un respaldo automático de seguridad antes de limpiar la base activa."
        pie={
          <>
            <Boton variante="secundario" onClick={() => setAbrirBorrado(false)}>
              Cancelar
            </Boton>
            <Boton
              variante="peligro"
              disabled={confirmacionBorrar !== "BORRAR"}
              cargando={borrarTodo.isPending}
              onClick={() => borrarTodo.mutate()}
            >
              Confirmar borrado
            </Boton>
          </>
        }
      >
        <Campo
          etiqueta="Escribí BORRAR en mayúsculas para confirmar"
          value={confirmacionBorrar}
          onChange={(e) => setConfirmacionBorrar(e.target.value)}
        />
      </Dialogo>
    </div>
  );
}
