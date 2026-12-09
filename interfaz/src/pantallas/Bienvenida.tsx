import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { SelectorBrokers } from "../dominio";
import { useCatalogoBrokers } from "../funciones/informe";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import { Alerta, avisar, Boton, CampoMonto, Pasos, Radio, Tarjeta } from "../ui";

const REPARTOS_BASE = {
  prudente: { mercado_amplio: 20, refugio: 15, bonos_usd: 25, pesos: 10, dolares: 25, liquidez: 5 },
  equilibrado: {
    mercado_amplio: 30,
    refugio: 10,
    bonos_usd: 20,
    pesos: 10,
    dolares: 25,
    liquidez: 5,
  },
  riesgo: {
    mercado_amplio: 35,
    tecnologia_ia: 15,
    refugio: 5,
    bonos_usd: 25,
    dolares: 15,
    liquidez: 5,
  },
} as const;

export default function Bienvenida() {
  const qc = useQueryClient();
  const navegar = useNavigate();
  const brokersQuery = useCatalogoBrokers();
  const { lanzarTrabajo } = useTrabajoEnCurso();

  const [paso, setPaso] = useState(1);
  const [elegidos, setElegidos] = useState<string[]>(["balanz"]);
  const [principal, setPrincipal] = useState<string | null>("balanz");
  const [planesBroker, setPlanesBroker] = useState<Record<string, string>>({ balanz: "estandar" });
  const [aporte, setAporte] = useState<number | null>(500_000);
  const [puntoPartida, setPuntoPartida] = useState<keyof typeof REPARTOS_BASE>("equilibrado");

  const origenQuery = useQuery({
    queryKey: ["importacion", "origen"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/importacion/origen")),
    retry: false,
  });

  const guardarBrokersYPerfil = useMutation({
    mutationFn: async () => {
      const actual = extraerDatos(await api.GET("/api/v1/perfil"));
      const bkActual = (actual.brokers as Record<string, unknown> | undefined) ?? {};
      const actualizado = {
        ...actual,
        aporte_mensual_ars: aporte ?? 500_000,
        asignacion: REPARTOS_BASE[puntoPartida],
        brokers: {
          ...bkActual,
          seleccionados: elegidos,
          principal,
          planes: planesBroker,
        },
      };
      await api.PUT("/api/v1/perfil", { body: actualizado });
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["perfil"] });
      void qc.invalidateQueries({ queryKey: ["brokers"] });
      avisar.exito("Configuración inicial guardada.");
    },
  });

  const importarDatos = useMutation({
    mutationFn: async () =>
      extraerDatos(
        await api.POST("/api/v1/importacion", {
          body: { confirmado_reemplazo: false, reemplazar_accesos: true },
        }),
      ),
    onSuccess: (res) => {
      avisar.exito(`Listo: ${res.corridas} informes importados.`);
      setPaso(3);
    },
    onError: (err) => {
      avisar.error(err instanceof Error ? err.message : "No pudimos importar la carpeta anterior.");
    },
  });

  const catalogo = brokersQuery.data?.brokers ?? [];

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4">
      <Pasos
        items={[
          {
            id: "1",
            titulo: "1. Bienvenida y uso local",
            estado: paso > 1 ? "completo" : "en_curso",
          },
          {
            id: "2",
            titulo: "2. Tus datos anteriores",
            estado: paso > 2 ? "completo" : paso === 2 ? "en_curso" : "pendiente",
          },
          {
            id: "3",
            titulo: "3. Tus brokers",
            estado: paso > 3 ? "completo" : paso === 3 ? "en_curso" : "pendiente",
          },
          {
            id: "4",
            titulo: "4. Aporte y punto de partida",
            estado: paso > 4 ? "completo" : paso === 4 ? "en_curso" : "pendiente",
          },
          {
            id: "5",
            titulo: "5. Listo para empezar",
            estado: paso === 5 ? "en_curso" : "pendiente",
          },
        ]}
      />

      {paso === 1 ? (
        <Tarjeta
          titulo="Bienvenido a Inversor"
          subtitulo="Todo se calcula en tu computadora, sin enviar datos personales"
        >
          <Alerta variante="info">
            Esta aplicación es informativa y no ejecuta órdenes automáticas ni comparte tu
            patrimonio.
          </Alerta>
          <div className="mt-4 flex justify-end">
            <Boton variante="primario" onClick={() => setPaso(2)}>
              Empezar configuración
            </Boton>
          </div>
        </Tarjeta>
      ) : null}

      {paso === 2 ? (
        <Tarjeta titulo="Tus datos anteriores">
          {origenQuery.data?.encontrado ? (
            <div className="flex flex-col gap-3">
              <Alerta variante="exito" titulo="Encontramos datos de una versión anterior">
                {`${origenQuery.data.corridas} informes encontrados. Se copian; la carpeta original no se toca.`}
              </Alerta>
              <div className="flex flex-wrap gap-2">
                <Boton
                  variante="primario"
                  cargando={importarDatos.isPending}
                  onClick={() => importarDatos.mutate()}
                >
                  Importar mis datos
                </Boton>
                <Boton variante="secundario" onClick={() => setPaso(3)}>
                  Empezar de cero
                </Boton>
              </div>
            </div>
          ) : (
            <div className="flex flex-col gap-3">
              <p className="m-0 text-sm text-texto-2">
                No detectamos una carpeta de versión previa. Podés empezar de cero.
              </p>
              <div className="flex justify-end">
                <Boton variante="primario" onClick={() => setPaso(3)}>
                  Empezar de cero
                </Boton>
              </div>
            </div>
          )}
        </Tarjeta>
      ) : null}

      {paso === 3 ? (
        <Tarjeta titulo="Tus brokers">
          <SelectorBrokers
            catalogo={catalogo}
            elegidos={elegidos}
            principal={principal}
            planes={planesBroker}
            alCambiar={(s) => {
              setElegidos(s.elegidos);
              setPrincipal(s.principal);
              setPlanesBroker(s.planes);
            }}
          />
          <div className="mt-4 flex justify-between">
            <Boton variante="fantasma" onClick={() => setPaso(2)}>
              Volver
            </Boton>
            <Boton variante="primario" onClick={() => setPaso(4)}>
              Guardar brokers y seguir
            </Boton>
          </div>
        </Tarjeta>
      ) : null}

      {paso === 4 ? (
        <Tarjeta titulo="Aporte mensual y reparto inicial">
          <div className="flex flex-col gap-4">
            <CampoMonto
              etiqueta="Aporte mensual estimado (ARS)"
              valor={aporte}
              alCambiar={setAporte}
            />
            <Radio
              etiqueta="Punto de partida (editable después en Configuración)"
              valor={puntoPartida}
              comoTarjetas
              alCambiar={(v) => setPuntoPartida(v as keyof typeof REPARTOS_BASE)}
              opciones={[
                { valor: "prudente", etiqueta: "Prudente", descripcion: "Más liquidez y refugio" },
                {
                  valor: "equilibrado",
                  etiqueta: "Equilibrado",
                  descripcion: "Balance acciones y bonos",
                },
                {
                  valor: "riesgo",
                  etiqueta: "Más riesgo",
                  descripcion: "Mayor peso de renta variable",
                },
              ]}
            />
            <p className="m-0 text-xs text-texto-3">
              Es un punto de partida orientativo, no una recomendación personalizada.
            </p>
            <div className="flex justify-between">
              <Boton variante="fantasma" onClick={() => setPaso(3)}>
                Volver
              </Boton>
              <Boton
                variante="primario"
                cargando={guardarBrokersYPerfil.isPending}
                onClick={() => void guardarBrokersYPerfil.mutateAsync().then(() => setPaso(5))}
              >
                Guardar configuración
              </Boton>
            </div>
          </div>
        </Tarjeta>
      ) : null}

      {paso === 5 ? (
        <Tarjeta titulo="Todo listo">
          <p className="m-0 text-sm text-texto-2">
            Ya podés generar tu primer informe del mes o ir al inicio.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Boton
              variante="primario"
              icono="RefreshCw"
              onClick={() =>
                void lanzarTrabajo("informe_mensual", { descargar: false }).then(() =>
                  navegar({ to: "/mes" }),
                )
              }
            >
              Generar el primer informe
            </Boton>
            <Boton variante="secundario" onClick={() => void navegar({ to: "/mes" })}>
              Ir al inicio
            </Boton>
          </div>
        </Tarjeta>
      ) : null}
    </div>
  );
}
