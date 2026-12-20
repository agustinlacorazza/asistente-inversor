import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { ListaCompras, TarjetaMiPlan } from "../dominio";
import { fechaCorta } from "../formato";
import { useInformePorId } from "../funciones/informe";
import Seguimiento from "./Seguimiento";
import {
  Boton,
  Chip,
  Esqueleto,
  EstadoError,
  EstadoVacio,
  PanelLateral,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

export default function Historial({
  corridaInicial = null,
}: { corridaInicial?: number | null } = {}) {
  const [corridaSeleccionada, setCorridaSeleccionada] = useState<number | null>(corridaInicial);

  useEffect(() => {
    if (corridaInicial !== null) {
      setCorridaSeleccionada(corridaInicial);
    }
  }, [corridaInicial]);

  const listaQuery = useQuery({
    queryKey: ["informes", "lista"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/informes")),
  });

  const detalleQuery = useInformePorId(corridaSeleccionada);

  if (listaQuery.isLoading) return <Esqueleto className="h-64 w-full" />;
  if (listaQuery.isError) {
    return <EstadoError error={listaQuery.error} alReintentar={() => void listaQuery.refetch()} />;
  }

  const items = listaQuery.data?.items ?? [];
  if (items.length === 0) {
    return (
      <EstadoVacio
        icono="History"
        titulo="Sin historial todavía"
        descripcion="Cuando generes tu primer informe va a quedar guardado acá."
      />
    );
  }

  const columnas: ColumnaTabla<(typeof items)[number]>[] = [
    {
      clave: "id",
      titulo: "Corrida",
      ordenarPor: (i) => i.id,
      renderizar: (i) => (
        <Boton variante="fantasma" tamano="sm" onClick={() => setCorridaSeleccionada(i.id)}>
          {`#${i.id} · ${fechaCorta(i.fecha)}`}
        </Boton>
      ),
      textoCsv: (i) => `${i.id}`,
    },
    {
      clave: "estado",
      titulo: "Estado",
      renderizar: (i) => (
        <Chip tono={i.estado === "completa" ? "positivo" : "cautela"}>{i.estado}</Chip>
      ),
      textoCsv: (i) => i.estado,
    },
    {
      clave: "aprobada",
      titulo: "Aprobada",
      renderizar: (i) =>
        i.aprobada ? (
          <Chip tono="positivo">{fechaCorta(i.aprobada)}</Chip>
        ) : (
          <span className="text-texto-3">No</span>
        ),
      textoCsv: (i) => i.aprobada ?? "",
    },
    {
      clave: "ia",
      titulo: "Análisis IA",
      renderizar: (i) =>
        i.analisis ? (
          <Chip tono="info">{i.analisis.proveedor ?? "Con IA"}</Chip>
        ) : (
          <span className="text-texto-3">Sin IA</span>
        ),
      textoCsv: (i) => i.analisis?.proveedor ?? "",
    },
  ];

  return (
    <div className="flex flex-col gap-4">
      <TarjetaMiPlan />
      <Seguimiento />
      <Tarjeta titulo="Historial de informes">
        <Tabla
          incrustada
          filas={items}
          columnas={columnas}
          claveFila={(i) => String(i.id)}
          nombreArchivoCsv="historial_informes.csv"
          etiquetaTabla="Historial de informes"
        />
      </Tarjeta>

      <PanelLateral
        abierto={corridaSeleccionada !== null && Boolean(detalleQuery.data)}
        alCerrar={() => setCorridaSeleccionada(null)}
        ancho="amplio"
        titulo={detalleQuery.data ? `Corrida #${detalleQuery.data.corrida}` : "Detalle de corrida"}
        descripcion={detalleQuery.data ? fechaCorta(detalleQuery.data.fecha) : undefined}
      >
        {detalleQuery.data ? (
          <ListaCompras
            compras={detalleQuery.data.recomendacion.compras}
            sinAsignar={detalleQuery.data.recomendacion.sin_asignar}
            titulo={`Detalle corrida #${detalleQuery.data.corrida} (${fechaCorta(detalleQuery.data.fecha)})`}
          />
        ) : null}
      </PanelLateral>
    </div>
  );
}
