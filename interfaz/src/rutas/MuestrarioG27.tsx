import { useState, type ReactNode } from "react";
import { LineaProcedencia } from "../dominio";
import { FranjaMiPlan } from "../dominio/FranjaMiPlan";
import type { TarjetaMiPlanApi } from "../funciones/miPlan";
import {
  GraficoAbanico,
  GraficoBarras,
  GraficoDesvioDivergente,
  GraficoDispersion,
  GraficoLineas,
} from "../graficos";
import { ControlesDecision } from "../pantallas/decidir/ControlesDecision";
import { LineaEstadoIA } from "../pantallas/decidir/LineaEstadoIA";
import type { EstadoLineaIA } from "../pantallas/decidir/useEstadoIA";
import { SinDato, Tarjeta, MultiSelector, type OpcionMultiSelector } from "../ui";

/**
 * Muestrario de G27 (parte 5.5): lo que las pruebas y las capturas miran de «Decidir hoy», la procedencia, los
 * gráficos con el cursor puesto y el «Sin dato» en sus tres tamaños. Cada estado lleva `data-forzar-estado` para que
 * una prueba lo encuentre sin depender de la pantalla real. Todo es dato de ejemplo, sin red.
 */

function Bloque({
  titulo,
  estado,
  ancho,
  children,
}: {
  titulo: string;
  estado?: string;
  ancho?: string;
  children: ReactNode;
}) {
  return (
    <section
      aria-label={titulo}
      data-forzar-estado={estado}
      className="flex min-w-0 flex-col gap-2"
    >
      <h4 className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2">
        {titulo}
      </h4>
      <div style={ancho ? { maxWidth: ancho } : undefined}>{children}</div>
    </section>
  );
}

const SIN_ACCION = () => undefined;

const OPCIONES_BROKERS: OpcionMultiSelector[] = [
  { id: "iol", etiqueta: "InvertirOnline", etiquetaCorta: "IOL", descripcion: "Tarifa del 19 dic" },
  {
    id: "ppi",
    etiqueta: "Portfolio Personal",
    etiquetaCorta: "PPI",
    descripcion: "Cargada por vos",
  },
];

const ESTADOS_IA: ReadonlyArray<{ clave: string; estado: EstadoLineaIA }> = [
  { clave: "cargando", estado: { tipo: "cargando" } },
  { clave: "sin-analisis", estado: { tipo: "sin_analisis" } },
  { clave: "en-curso", estado: { tipo: "en_curso", paso: 2, total: 5, porcentaje: 40 } },
  { clave: "listo", estado: { tipo: "listo", propuestas: 3, aplicadas: 0 } },
  {
    clave: "listo-con-avisos",
    estado: {
      tipo: "listo_con_avisos",
      propuestas: 2,
      aplicadas: 0,
      detalle: "El revisor tiene una observación",
    },
  },
  { clave: "error-trabajo", estado: { tipo: "error_trabajo" } },
  { clave: "error-carga", estado: { tipo: "error_carga" } },
  { clave: "cancelado", estado: { tipo: "cancelado" } },
];

const PLANES: TarjetaMiPlanApi[] = [
  {
    plan_id: 1,
    perfil: "moderado",
    horizonte: 6,
    desde: "2026-10-01",
    hasta: "2027-04-01",
    monto: 500000,
    estado: "en_curso",
    meses: [],
    meses_total: 6,
    meses_ganados: 2,
    acumulado_real: 0.012,
    avance: 0.5,
    esperado: 0.03,
    esperado_a_la_fecha: 0.015,
    p10: -0.02,
    p90: 0.07,
    revisar: [],
  },
  {
    plan_id: 2,
    perfil: "alto",
    horizonte: 3,
    desde: "2026-09-01",
    hasta: "2026-12-01",
    monto: 300000,
    estado: "terminado_gano",
    meses: [],
    meses_total: 3,
    meses_ganados: 3,
    acumulado_real: 0.034,
    avance: 1,
    esperado: 0.02,
    esperado_a_la_fecha: 0.02,
    p10: -0.03,
    p90: 0.08,
    revisar: [],
  },
  {
    plan_id: 3,
    perfil: "largo",
    horizonte: 6,
    desde: "2026-07-01",
    hasta: "2027-01-01",
    monto: 200000,
    estado: "para_revisar",
    meses: [],
    meses_total: 6,
    meses_ganados: 1,
    acumulado_real: -0.004,
    avance: 0.8,
    esperado: 0.03,
    esperado_a_la_fecha: 0.024,
    p10: -0.02,
    p90: 0.07,
    revisar: ["Perdió contra la inflación dos meses seguidos"],
  },
];

const SERIE_LINEAS = [
  {
    id: "plan",
    etiqueta: "Tu plan",
    puntos: [
      { fecha: "2026-09-01", valor: 100 },
      { fecha: "2026-10-01", valor: 102 },
      { fecha: "2026-11-01", valor: 104 },
      { fecha: "2026-12-01", valor: 107 },
    ],
  },
  {
    id: "inflacion",
    etiqueta: "Inflación",
    puntos: [
      { fecha: "2026-09-01", valor: 100 },
      { fecha: "2026-10-01", valor: 101 },
      { fecha: "2026-11-01", valor: 102.5 },
      { fecha: "2026-12-01", valor: 104 },
    ],
  },
];

export function MuestrarioG27() {
  const [monto, setMonto] = useState(500000);
  const [brokers, setBrokers] = useState<"todos" | string[]>("todos");
  const controles = (variante: "barra" | "cajon", montoInicial: number) => (
    <ControlesDecision
      variante={variante}
      brokers={
        <MultiSelector
          etiqueta="Brokers"
          opciones={OPCIONES_BROKERS}
          valor={brokers}
          alCambiar={(v) => setBrokers(v)}
          compacto
        />
      }
      monto={montoInicial}
      alCambiarMonto={(v) => setMonto(v ?? 0)}
      objetivo="largo"
      alCambiarObjetivo={SIN_ACCION}
      riesgo="prudente"
      alCambiarRiesgo={SIN_ACCION}
      tieneTenencias
      aporteInteligente
      alCambiarAporteInteligente={SIN_ACCION}
      modoRebalanceo="solo_comprar"
      alCambiarModo={SIN_ACCION}
    />
  );

  return (
    <Tarjeta
      titulo="G27: Decidir hoy, procedencia, gráficos y «Sin dato»"
      subtitulo="Los estados que las pruebas y las capturas de la etapa miran (datos de ejemplo)"
    >
      <div className="flex flex-col gap-6" data-muestrario="g27">
        <Bloque titulo="Barra de decisión: en una línea" estado="barra-linea">
          {controles("barra", monto)}
        </Bloque>
        <Bloque titulo="Barra de decisión: aporte inválido (cero)" estado="barra-aporte-invalido">
          {controles("barra", 0)}
        </Bloque>
        <Bloque titulo="Barra de decisión: cajón apilado" estado="barra-cajon" ancho="360px">
          {controles("cajon", monto)}
        </Bloque>

        <Bloque titulo="Panel de IA: los ocho estados de la línea" estado="panel-ia-estados">
          <div className="grid gap-3 md:grid-cols-2">
            {ESTADOS_IA.map(({ clave, estado }) => (
              <div key={clave} data-forzar-estado={`ia-${clave}`} className="min-w-0">
                <LineaEstadoIA
                  estado={estado}
                  variante="linea"
                  alVer={SIN_ACCION}
                  alPedir={SIN_ACCION}
                  alReintentar={SIN_ACCION}
                  anunciar={false}
                />
              </div>
            ))}
          </div>
        </Bloque>

        {[1, 2, 3].map((n) => (
          <Bloque
            key={`mi-plan-${n}`}
            titulo={`Franja de Mi plan: ${n === 1 ? "un plan" : `${n} planes`}`}
            estado={`mi-plan-${n}`}
          >
            <FranjaMiPlan tarjetas={PLANES.slice(0, n)} />
          </Bloque>
        ))}

        <Bloque titulo="Procedencia: las formas de la línea" estado="procedencia" ancho="320px">
          <div className="flex flex-col gap-2">
            <LineaProcedencia texto="cálculo propio" />
            <LineaProcedencia texto="cargado por vos" />
            <LineaProcedencia texto="BCRA · 18 dic" />
            <LineaProcedencia texto="tarifario de IOL · 19 dic · orientativo" />
            <LineaProcedencia texto="sin dato" />
            <LineaProcedencia texto="Instituto Nacional de Estadística y Censos de la República Argentina · 18 dic 2026 · hace 12 días" />
          </div>
        </Bloque>

        <Bloque titulo="Sin dato: los tres tamaños" estado="sin-dato-tamanos">
          <div className="flex flex-wrap items-center gap-6">
            <SinDato tamano="etiqueta" />
            <SinDato tamano="cuerpo" motivo="Todavía no se leyó ninguna tarifa" />
            <SinDato tamano="cifra" />
          </div>
        </Bloque>

        <Bloque titulo="Gráficos con el cursor puesto" estado="graficos-cursor">
          <div className="grid gap-4 xl:grid-cols-2">
            <GraficoLineas
              titulo="Tu plan contra la inflación"
              series={SERIE_LINEAS}
              cursorInicial={2}
            />
            <GraficoAbanico
              titulo="Abanico de proyección"
              cursorInicial={1}
              puntos={[
                { etiqueta: "Mes 0", x: 0, p10: 100, p25: 100, p50: 100, p75: 100, p90: 100 },
                { etiqueta: "Mes 3", x: 3, p10: 92, p25: 97, p50: 104, p75: 110, p90: 118 },
                { etiqueta: "Mes 6", x: 6, p10: 88, p25: 96, p50: 108, p75: 119, p90: 133 },
              ]}
            />
            <GraficoBarras
              titulo="Costo por broker"
              cursorInicial={1}
              items={[
                { etiqueta: "IOL", valor: 1.2 },
                { etiqueta: "PPI", valor: 0.8 },
                { etiqueta: "Balanz", valor: 1.5 },
              ]}
            />
            <GraficoDispersion
              titulo="Recomendada contra asignación fija"
              etiquetaX="Asignación fija (%)"
              etiquetaY="Recomendada (%)"
              cursorInicial={1}
              diagonal
              puntos={[
                { etiqueta: "Ene", x: 1.2, y: 1.5, serie: "otro" },
                { etiqueta: "Feb", x: 2.1, y: 1.8, serie: "otro" },
                { etiqueta: "Mar", x: 3.4, y: 3.9, serie: "otro" },
              ]}
            />
            <GraficoDesvioDivergente
              desvios={
                [
                  {
                    clase: "pesos",
                    nombre: "Pesos",
                    peso_actual_pct: 30,
                    peso_objetivo_pct: 20,
                    desvio_pp: 10,
                  },
                  {
                    clase: "mercado_amplio",
                    nombre: "Mercado amplio",
                    peso_actual_pct: 20,
                    peso_objetivo_pct: 35,
                    desvio_pp: -15,
                  },
                ] as never
              }
            />
          </div>
        </Bloque>
      </div>
    </Tarjeta>
  );
}
