import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type ChangeEvent } from "react";
import { api, extraerDatos } from "../../api/cliente";
import type { components } from "../../api/esquema";
import { ErrorApi } from "../../api/errores";
import {
  Alerta,
  Boton,
  Campo,
  Pasos,
  Selector,
  Tabla,
  type ColumnaTabla,
  type PasoItem,
} from "../../ui";

type PrevisualizarCsvResp = components["schemas"]["PrevisualizarCsvResp"];
type BrokerId = NonNullable<components["schemas"]["PrevisualizarCsvPedido"]["broker_defecto"]>;

const OPCIONES_BROKERS: { valor: BrokerId; etiqueta: string }[] = [
  { valor: "balanz", etiqueta: "Balanz" },
  { valor: "cocos", etiqueta: "Cocos" },
  { valor: "iol", etiqueta: "InvertirOnline" },
  { valor: "bull", etiqueta: "Bull Market" },
  { valor: "ppi", etiqueta: "PPI" },
  { valor: "ieb", etiqueta: "IEB+" },
  { valor: "otro", etiqueta: "Otro" },
];

const CAMPOS_DESTINO: { clave: string; etiqueta: string; obligatorio?: boolean }[] = [
  { clave: "ticker", etiqueta: "Ticker / Especie", obligatorio: true },
  { clave: "cantidad", etiqueta: "Cantidad", obligatorio: true },
  { clave: "moneda", etiqueta: "Moneda (ARS/USD)" },
  { clave: "fecha", etiqueta: "Fecha" },
  { clave: "broker", etiqueta: "Broker" },
  { clave: "precio_promedio", etiqueta: "Precio promedio" },
];

export function AsistenteImportarCsv({ alCompletar }: { alCompletar: () => void }) {
  const qc = useQueryClient();
  const [paso, setPaso] = useState<1 | 2 | 3>(1);
  const [csvTexto, setCsvTexto] = useState("");
  const [brokerDefecto, setBrokerDefecto] = useState<BrokerId>("balanz");
  const [mapeo, setMapeo] = useState<Record<string, string>>({});
  const [nombreMapeoGuardar, setNombreMapeoGuardar] = useState("");
  const [prev, setPrev] = useState<PrevisualizarCsvResp | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [resultadoMsg, setResultadoMsg] = useState<string | null>(null);

  const mapeosQuery = useQuery({
    queryKey: ["cartera-mapeos"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/cartera/mapeos")),
  });

  const mutPrevisualizar = useMutation({
    mutationFn: async (conMapeo?: Record<string, string>) =>
      extraerDatos(
        await api.POST("/api/v1/cartera/importar/previsualizar", {
          body: {
            contenido_csv: csvTexto,
            mapeo: conMapeo ?? null,
            broker_defecto: brokerDefecto,
          },
        }),
      ),
    onSuccess: (datos) => {
      setPrev(datos);
      setMapeo(datos.mapeo_sugerido);
      setErrorMsg(null);
      setPaso(2);
    },
    onError: (err) => setErrorMsg(err instanceof ErrorApi ? err.message : String(err)),
  });

  const mutConfirmar = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.POST("/api/v1/cartera/importar/confirmar", {
          body: {
            contenido_csv: csvTexto,
            mapeo,
            broker_defecto: brokerDefecto,
            guardar_mapeo_nombre: nombreMapeoGuardar.trim() || null,
          },
        }),
      ),
    onSuccess: (res) => {
      setErrorMsg(null);
      setResultadoMsg(
        `Importamos ${res.filas_importadas} tenencias. Del archivo solo guardamos su huella de verificación.`,
      );
      setCsvTexto("");
      setPrev(null);
      setPaso(1);
      void qc.invalidateQueries({ queryKey: ["cartera"] });
      void qc.invalidateQueries({ queryKey: ["cartera-mapeos"] });
      alCompletar();
    },
    onError: (err) => setErrorMsg(err instanceof ErrorApi ? err.message : String(err)),
  });

  const leerArchivo = async (e: ChangeEvent<HTMLInputElement>) => {
    const archivo = e.target.files?.[0];
    if (!archivo) return;
    const texto = await archivo.text();
    setCsvTexto(texto);
    setResultadoMsg(null);
  };

  const itemsPasos: PasoItem[] = [
    {
      id: "elegir",
      titulo: "1. Elegir archivo CSV",
      estado: paso > 1 ? "completo" : mutPrevisualizar.isPending ? "en_curso" : "actual",
    },
    {
      id: "mapear",
      titulo: "2. Mapear columnas",
      estado: paso === 2 ? "actual" : paso > 2 ? "completo" : "pendiente",
    },
    {
      id: "confirmar",
      titulo: "3. Revisar y confirmar",
      estado: paso === 3 ? (mutConfirmar.isPending ? "en_curso" : "actual") : "pendiente",
    },
  ];

  const opcionesCol = [
    { valor: "__ninguna__", etiqueta: "Sin asignar" },
    ...(prev?.cabeceras.map((c) => ({ valor: c, etiqueta: c })) ?? []),
  ];

  type FilaValida = PrevisualizarCsvResp["filas_validas"][number];
  const colsPreview: ColumnaTabla<FilaValida>[] = [
    { clave: "ticker", titulo: "Ticker", renderizar: (f) => f.ticker },
    { clave: "cantidad", titulo: "Cantidad", alineacion: "derecha", renderizar: (f) => f.cantidad },
    { clave: "moneda", titulo: "Moneda", renderizar: (f) => f.moneda },
    { clave: "broker", titulo: "Broker", renderizar: (f) => f.broker },
    { clave: "fecha", titulo: "Fecha", renderizar: (f) => f.fecha },
  ];

  return (
    <div className="flex flex-col gap-4">
      <Pasos items={itemsPasos} />

      {resultadoMsg ? (
        <Alerta variante="exito" titulo="Importación confirmada">
          {resultadoMsg}
        </Alerta>
      ) : null}

      {errorMsg ? (
        <Alerta variante="peligro" titulo="No se pudo procesar el archivo">
          {errorMsg}
        </Alerta>
      ) : null}

      {paso === 1 ? (
        <div className="flex flex-col gap-3 rounded-[var(--radio-md)] border border-borde bg-hundido p-3">
          <p className="m-0 text-xs text-texto-2">
            Formato propio recomendado:{" "}
            <code>fecha;broker;ticker;cantidad;moneda;precio_promedio</code>. Las columnas con
            nombre, cuenta o CUIT se descartan antes de guardar.
          </p>
          <div className="grid gap-3 md:grid-cols-2">
            <label className="flex flex-col gap-1 text-xs font-medium text-texto-2">
              Archivo CSV de tenencias
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => void leerArchivo(e)}
                className="block w-full rounded-[var(--radio-md)] border border-borde bg-superficie px-3 py-2 text-sm text-texto"
              />
            </label>
            <Selector
              etiqueta="Broker por defecto (si el CSV no lo trae)"
              valor={brokerDefecto}
              opciones={OPCIONES_BROKERS}
              alCambiar={(v) => setBrokerDefecto(v as BrokerId)}
            />
          </div>
          <div className="flex justify-end">
            <Boton
              variante="primario"
              icono="Upload"
              disabled={!csvTexto.trim()}
              cargando={mutPrevisualizar.isPending}
              onClick={() => mutPrevisualizar.mutate(undefined)}
            >
              Analizar columnas
            </Boton>
          </div>
        </div>
      ) : null}

      {paso === 2 && prev ? (
        <div className="flex flex-col gap-3">
          {(mapeosQuery.data?.items.length ?? 0) > 0 ? (
            <Selector
              etiqueta="Aplicar un mapeo guardado"
              valor="__manual__"
              opciones={[
                { valor: "__manual__", etiqueta: "Elegir mapeo guardado..." },
                ...(mapeosQuery.data?.items.map((m) => ({
                  valor: String(m.id),
                  etiqueta: m.nombre,
                })) ?? []),
              ]}
              alCambiar={(idStr) => {
                const enc = mapeosQuery.data?.items.find((m) => String(m.id) === idStr);
                if (enc) {
                  setMapeo(enc.columnas);
                }
              }}
            />
          ) : null}

          <div className="grid gap-3 md:grid-cols-3">
            {CAMPOS_DESTINO.map((campo) => (
              <Selector
                key={campo.clave}
                etiqueta={campo.obligatorio ? `${campo.etiqueta} *` : campo.etiqueta}
                valor={mapeo[campo.clave] ?? "__ninguna__"}
                opciones={opcionesCol}
                alCambiar={(val) =>
                  setMapeo((ant) => {
                    if (val === "__ninguna__") {
                      return Object.fromEntries(
                        Object.entries(ant).filter(([k]) => k !== campo.clave),
                      );
                    }
                    return { ...ant, [campo.clave]: val };
                  })
                }
              />
            ))}
          </div>

          <div className="flex flex-wrap justify-between gap-2">
            <Boton variante="secundario" onClick={() => setPaso(1)}>
              Volver al archivo
            </Boton>
            <div className="flex gap-2">
              <Boton
                variante="secundario"
                cargando={mutPrevisualizar.isPending}
                onClick={() => mutPrevisualizar.mutate(mapeo)}
              >
                Actualizar vista previa
              </Boton>
              <Boton
                variante="primario"
                disabled={!mapeo.ticker || !mapeo.cantidad}
                onClick={async () => {
                  await mutPrevisualizar.mutateAsync(mapeo);
                  setPaso(3);
                }}
              >
                Revisar filas ({prev.filas_validas.length})
              </Boton>
            </div>
          </div>
        </div>
      ) : null}

      {paso === 3 && prev ? (
        <div className="flex flex-col gap-3">
          {prev.advertencias.length > 0 ? (
            <Alerta variante="cautela" titulo="Filas con observaciones">
              <ul className="m-0 list-disc pl-4 text-xs">
                {prev.advertencias.map((adv, i) => (
                  <li key={i}>{adv}</li>
                ))}
              </ul>
            </Alerta>
          ) : null}

          <Tabla
            incrustada
            filas={prev.filas_validas}
            columnas={colsPreview}
            claveFila={(f) => `${f.fila_origen}-${f.ticker}`}
            etiquetaTabla="Vista previa de tenencias a importar"
          />

          <Campo
            etiqueta="Guardar este mapeo para próximas veces (opcional)"
            value={nombreMapeoGuardar}
            onChange={(e) => setNombreMapeoGuardar(e.target.value)}
            placeholder="Por ejemplo: Balanz tenencias"
          />

          <div className="flex justify-between gap-2">
            <Boton variante="secundario" onClick={() => setPaso(2)}>
              Ajustar columnas
            </Boton>
            <Boton
              variante="primario"
              icono="Check"
              disabled={prev.filas_validas.length === 0}
              cargando={mutConfirmar.isPending}
              onClick={() => mutConfirmar.mutate()}
            >
              Confirmar importación ({prev.filas_validas.length})
            </Boton>
          </div>
        </div>
      ) : null}
    </div>
  );
}
