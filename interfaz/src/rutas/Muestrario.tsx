import { useState } from "react";
import { KpiCard } from "../dominio";
import { dolares, fechaCorta, pesos, porcentaje, variacion } from "../formato";
import { GraficoLineas } from "../graficos";
import { MuestrarioCifras } from "./MuestrarioCifras";
import { MuestrarioG26Componentes } from "./MuestrarioG26Componentes";
import { MuestrarioG26Escalas } from "./MuestrarioG26Escalas";
import { MuestrarioG26Superficies } from "./MuestrarioG26Superficies";
import {
  MuestrarioG26Cifras,
  MuestrarioG26Densidad,
  MuestrarioG26Tarjetas,
} from "./MuestrarioG26Tarjetas";
import { MuestrarioDecidir } from "./MuestrarioDecidir";
import { MuestrarioG27 } from "./MuestrarioG27";
import { MuestrarioMultiSelector } from "./MuestrarioMultiSelector";
import { MuestrarioTarifas } from "./MuestrarioTarifas";
import { MuestrarioProgreso } from "./MuestrarioProgreso";
import { MuestrarioFuentes } from "../pantallas/observatorio/fuentes/MuestrarioFuentes";
import {
  Alerta,
  avisar,
  Boton,
  BotonIcono,
  Campo,
  CampoMonto,
  Casilla,
  CeldaCalor,
  Chip,
  Dialogo,
  DialogoConfirmacion,
  EnlaceExterno,
  Esqueleto,
  EsqueletoKpi,
  EstadoError,
  EstadoVacio,
  Globo,
  Interruptor,
  PanelLateral,
  Pasos,
  Pestanas,
  Radio,
  Segmentado,
  Selector,
  TablaFinanciera,
  Tarjeta,
  TarjetaOpcion,
  TerminoGlosario,
  type ColumnaTabla,
} from "../ui";

interface FilaDemo {
  ticker: string;
  precio: number;
  varDia: number;
  tir: number | null;
}

const FILAS_DEMO: FilaDemo[] = [
  { ticker: "AL30", precio: 68.4, varDia: 0.024, tir: 0.148 },
  { ticker: "GD35", precio: 64.1, varDia: -0.013, tir: 0.121 },
  { ticker: "AAPL", precio: 224.5, varDia: 0.008, tir: null },
];

const COLUMNAS_DEMO: ColumnaTabla<FilaDemo>[] = [
  {
    clave: "ticker",
    titulo: "Especie",
    ordenarPor: (f) => f.ticker,
    renderizar: (f) => <span className="font-medium">{f.ticker}</span>,
    textoCsv: (f) => f.ticker,
  },
  {
    clave: "precio",
    titulo: "Precio",
    alineacion: "derecha",
    ordenarPor: (f) => f.precio,
    renderizar: (f) => dolares(f.precio),
    textoCsv: (f) => String(f.precio),
  },
  {
    clave: "var",
    titulo: "Variación",
    alineacion: "derecha",
    ordenarPor: (f) => f.varDia,
    renderizar: (f) => <CeldaCalor valor={f.varDia} sinSoloColor />,
    textoCsv: (f) => variacion(f.varDia),
  },
  {
    clave: "tir",
    titulo: "TIR",
    alineacion: "derecha",
    ordenarPor: (f) => f.tir,
    renderizar: (f) => porcentaje(f.tir),
    textoCsv: (f) => porcentaje(f.tir),
  },
];

export default function Muestrario() {
  const [monto, setMonto] = useState<number | null>(500_000);
  const [texto, setTexto] = useState("Cartera mensual");
  const [horizonte, setHorizonte] = useState("6m");
  const [moneda, setMoneda] = useState<"ars" | "usd">("ars");
  const [activo, setActivo] = useState(true);
  const [confirmado, setConfirmado] = useState(true);
  const [riesgo, setRiesgo] = useState("moderado");
  const [dialogo, setDialogo] = useState(false);
  const [confirmacion, setConfirmacion] = useState(false);
  const [panel, setPanel] = useState(false);

  return (
    <div className="flex flex-col gap-6">
      <MuestrarioG26Escalas />
      <MuestrarioG26Superficies />
      <MuestrarioG26Componentes />
      <MuestrarioG26Cifras />
      <MuestrarioG26Tarjetas />
      <MuestrarioG26Densidad />

      <div className="grid gap-4 md:grid-cols-3">
        <KpiCard
          etiqueta="Aporte a invertir"
          valor={monto}
          formato="pesos"
          decimales={0}
          contexto="Editable en línea"
          serie={[350_000, 420_000, 480_000, monto ?? 500_000]}
          editable={{ alConfirmar: setMonto }}
          procedencia={{
            fuente: "usuario",
            referencia: "aporte",
            fecha_dato: null,
            obtenido: null,
            metodo: "directo",
          }}
        />
        <KpiCard
          etiqueta="Dólar CCL"
          valor={1512.3}
          formato="pesos"
          variacion={{ valor: 0.012, periodo: "Últimos 30 días" }}
          procedencia={{
            fuente: "BCRA",
            referencia: "Dólar CCL",
            fecha_dato: "2026-12-08",
            obtenido: null,
            metodo: "directo",
          }}
        />
        <KpiCard etiqueta="Sin dato demo" valor={null} formato="porcentaje" procedencia={null} />
      </div>

      <Tarjeta
        titulo="Acciones, campos y controles"
        subtitulo={`Ejemplo con ${pesos(monto)} al ${fechaCorta("2026-12-08")}`}
      >
        <div className="flex flex-wrap items-center gap-2">
          <Boton variante="primario" icono="RefreshCw" onClick={() => avisar.exito("Listo")}>
            Actualizar informe
          </Boton>
          <Boton variante="secundario" icono="Search" onClick={() => setDialogo(true)}>
            Abrir diálogo
          </Boton>
          <Boton variante="fantasma" icono="Info" onClick={() => setPanel(true)}>
            Abrir panel
          </Boton>
          <Boton variante="peligro" tamano="sm" onClick={() => setConfirmacion(true)}>
            Cancelar corrida
          </Boton>
          <Boton variante="enlace" tamano="sm" onClick={() => setPanel(true)}>
            Ver más detalle
          </Boton>
          <Globo contenido="Copiar resumen">
            <BotonIcono icono="Copy" etiqueta="Copiar resumen" />
          </Globo>
        </div>

        <div className="mt-4 grid gap-4 md:grid-cols-3">
          <Campo
            etiqueta="Etiqueta del plan"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
          />
          <CampoMonto
            etiqueta="Aporte mensual"
            valor={monto}
            alCambiar={setMonto}
            ayuda="Usá Flecha Arriba/Abajo para ajustar de a $ 10.000."
          />
          <Selector
            etiqueta="Horizonte"
            valor={horizonte}
            alCambiar={setHorizonte}
            opciones={[
              { valor: "3m", etiqueta: "3 meses" },
              { valor: "6m", etiqueta: "6 meses" },
              { valor: "12m", etiqueta: "12 meses" },
            ]}
          />
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-4">
          <Segmentado
            etiqueta="Moneda de lectura"
            valor={moneda}
            alCambiar={setMoneda}
            opciones={[
              { valor: "ars", etiqueta: "Pesos ($)" },
              { valor: "usd", etiqueta: "Dólares (US$)" },
            ]}
          />
          <Interruptor etiqueta="Sumar análisis con IA" activo={activo} alCambiar={setActivo} />
          <Casilla etiqueta="Incluir bonos CER" marcada={confirmado} alCambiar={setConfirmado} />
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-2">
          <Radio
            etiqueta="Perfil"
            valor={riesgo}
            alCambiar={setRiesgo}
            comoTarjetas
            opciones={[
              { valor: "conservador", etiqueta: "Conservador", descripcion: "Prioriza liquidez" },
              { valor: "moderado", etiqueta: "Moderado", descripcion: "Equilibrio renta/riesgo" },
            ]}
          />
          <TarjetaOpcion
            titulo="Opción destacada"
            descripcion="Ejemplo de tarjeta seleccionable con etiqueta de estado."
            seleccionada={activo}
            alElegir={() => setActivo((a) => !a)}
            extra={<Chip tono="info">Sugerida</Chip>}
          />
        </div>
      </Tarjeta>

      <Tarjeta titulo="Estados, alertas, pestañas y tabla">
        <div className="flex flex-wrap items-center gap-2">
          <Chip tono="positivo">Vigente</Chip>
          <Chip tono="cautela">Dato de ayer</Chip>
          <Chip tono="negativo">Falló fuente</Chip>
          <Chip tono="info">En pausa</Chip>
          <Chip tono="neutral">Sin movimientos</Chip>
          <TerminoGlosario clave="MEP" />
          <EnlaceExterno href="https://www.bcra.gob.ar">Fuente BCRA</EnlaceExterno>
        </div>

        <div className="mt-3 grid gap-2 md:grid-cols-2">
          <Alerta variante="info" titulo="Lectura local">
            Todo el cálculo corre en tu equipo.
          </Alerta>
          <Alerta variante="cautela" titulo="Cotización de cierre">
            Los bonos usan el cierre previo cuando el mercado está cerrado.
          </Alerta>
        </div>

        <div className="mt-4">
          <Pestanas
            pestanas={[
              {
                valor: "tabla",
                etiqueta: "Tabla ordenable",
                contenido: (
                  <TablaFinanciera
                    filas={FILAS_DEMO}
                    columnas={COLUMNAS_DEMO}
                    claveFila={(f) => f.ticker}
                    filtrable
                    nombreArchivoCsv="muestrario.csv"
                    etiquetaTabla="Tabla de demostración"
                  />
                ),
              },
              {
                valor: "grafico",
                etiqueta: "Gráfico con crosshair",
                contenido: (
                  <GraficoLineas
                    titulo="Serie de ejemplo"
                    subtitulo="Evolución reciente"
                    series={[
                      {
                        id: "ccl",
                        etiqueta: "CCL",
                        puntos: [
                          { fecha: "2026-12-01", valor: 1480 },
                          { fecha: "2026-12-04", valor: 1495 },
                          { fecha: "2026-12-08", valor: 1512.3 },
                        ],
                      },
                    ]}
                  />
                ),
              },
              {
                valor: "pasos",
                etiqueta: "Pasos y estados",
                contenido: (
                  <div className="grid gap-3 md:grid-cols-2">
                    <Pasos
                      items={[
                        { id: "1", titulo: "Bajar precios", estado: "completo" },
                        { id: "2", titulo: "Calcular cartera", estado: "en_curso" },
                        { id: "3", titulo: "Redactar informe", estado: "pendiente" },
                      ]}
                    />
                    <div className="flex flex-col gap-3">
                      <EsqueletoKpi />
                      <Esqueleto retardoMs={0} className="h-8 w-full" />
                      <EstadoVacio titulo="Sin novedades" descripcion="No hay avisos pendientes." />
                      <EstadoError error={new Error("Ejemplo controlado")} />
                    </div>
                  </div>
                ),
              },
            ]}
          />
        </div>
      </Tarjeta>

      <MuestrarioFuentes />

      <MuestrarioCifras />

      <MuestrarioMultiSelector />

      <MuestrarioProgreso />

      <MuestrarioDecidir />

      <MuestrarioG27 />

      <MuestrarioTarifas />

      <Dialogo abierto={dialogo} alCerrar={() => setDialogo(false)} titulo="Diálogo de prueba">
        <p className="m-0">Contenido accesible con foco atrapado y cierre con Escape.</p>
      </Dialogo>
      <DialogoConfirmacion
        abierto={confirmacion}
        alCerrar={() => setConfirmacion(false)}
        alConfirmar={() => {
          setConfirmacion(false);
          avisar.info("Confirmación aceptada");
        }}
        titulo="¿Cancelar corrida?"
        peligro
        textoConfirmar="Cancelar corrida"
      >
        Esta acción interrumpe el trabajo actual.
      </DialogoConfirmacion>
      <PanelLateral abierto={panel} alCerrar={() => setPanel(false)} titulo="Panel lateral">
        <p className="m-0">Detalle secundario en panel lateral de 480 px.</p>
      </PanelLateral>
    </div>
  );
}
