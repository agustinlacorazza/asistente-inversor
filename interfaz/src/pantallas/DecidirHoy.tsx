import { useState } from "react";
import { AvisoPlanDecision, BloqueIA, type EvidenciaItem, PanelEvidencia } from "../dominio";
import { fechaCorta, nombreCortoBroker } from "../formato";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import { TEXTOS } from "../textos";
import {
  avisar,
  Boton,
  Chip,
  DialogoConfirmacion,
  EstadoError,
  EstadoVacio,
  type SalidaMultiSelector,
} from "../ui";
import { AprobacionExitosa } from "./decidir/AprobacionExitosa";
import { calcularAvisos } from "./decidir/avisos";
import { CargandoDecidir } from "./decidir/EstadosDecidir";
import {
  agruparPropuestas,
  barrasDeLimites,
  textoListaCompras,
  textoResumenAprobacion,
} from "./decidir/resumenes";
import { armarFilasCompra } from "./decidir/filasCompra";
import { Fundamentos } from "./decidir/Fundamentos";
import { hoyBuenosAires } from "./decidir/fechas";
import { resumirBrokers } from "./decidir/brokersTexto";
import { armarMetricas } from "./decidir/metricas";
import { PasoBrokers } from "./decidir/PasoBrokers";
import { PasoPropuestas } from "./decidir/PasoPropuestas";
import { PasoUno } from "./decidir/PasoUno";
import { PasoResultado } from "./decidir/PasoResultado";
import { useReintentoSeccion } from "./decidir/useReintentoSeccion";
import { useCalculoDecidir } from "./decidir/useCalculoDecidir";
import { useAprobacionDecision } from "./decidir/useAprobacionDecision";
import { useDatosDecidir } from "./decidir/useDatosDecidir";
import { PanelGenerarInforme } from "./PanelGenerarInforme";

export default function DecidirHoy({ alAbrirInforme }: { alAbrirInforme?: () => void } = {}) {
  const {
    infQuery,
    inf,
    ctxQuery,
    ctx,
    propuestasQuery,
    listaPropuestas,
    brokersQuery,
    analisisQuery,
    tesisObsQuery,
  } = useDatosDecidir();
  const { estado: estadoTrabajo } = useTrabajoEnCurso();
  const [panelAbierto, setPanelAbierto] = useState(false);
  const [panelModoIA, setPanelModoIA] = useState(false);
  const [evidenciaSel, setEvidenciaSel] = useState<EvidenciaItem | null>(null);

  const [recalculadoSeq, setRecalculadoSeq] = useState(0);
  const {
    brokersDecidir,
    brokersElegidos,
    setAporte,
    objetivoPlazo,
    setObjetivoPlazo,
    nivelRiesgo,
    setNivelRiesgo,
    aporteInteligente,
    setAporteInteligente,
    modoRebalanceo,
    setModoRebalanceo,
    seleccionPropuestas,
    setSeleccionPropuestas,
    montoEfectivo,
    tieneTenencias,
    horizonteMotor,
    planDeLaClave,
    plazoMeses,
    etiquetaObjetivo,
    entradaMotor,
    resultado,
    impactosPorId,
  } = useCalculoDecidir({ inf, ctx, listaPropuestas });

  const aprobacion = useAprobacionDecision({
    inf,
    ctx,
    resultado,
    entradaMotor,
    propuestasAplicadas: listaPropuestas.filter((p) => seleccionPropuestas[p.id]).map((p) => p.id),
  });

  const marcarRecalculo = () => {
    aprobacion.olvidar();
    setRecalculadoSeq((n) => n + 1);
  };

  const reintentarSeccion = useReintentoSeccion(inf, analisisQuery.data?.version ?? null);

  if (infQuery.isLoading) return <CargandoDecidir />;

  if (infQuery.isError) {
    return (
      <EstadoError
        error={infQuery.error}
        alReintentar={() => {
          void infQuery.refetch();
        }}
      />
    );
  }

  if (!inf) {
    return (
      <>
        <EstadoVacio
          icono="Sparkles"
          titulo={TEXTOS.vacios.resumenTitulo}
          descripcion={TEXTOS.vacios.resumenDesc}
          accion={
            <Boton
              variante="primario"
              onClick={() => {
                setPanelModoIA(false);
                setPanelAbierto(true);
              }}
            >
              {TEXTOS.vacios.resumenAccion}
            </Boton>
          }
        />
        <PanelGenerarInforme
          abierto={panelAbierto}
          alCerrar={() => setPanelAbierto(false)}
          corridaActualId={null}
        />
      </>
    );
  }

  const {
    aplicables: propuestasAplicables,
    contradicen: propuestasContradicen,
    noAplicables: propuestasNoAplicables,
  } = agruparPropuestas(listaPropuestas, impactosPorId);

  const filasTabla = armarFilasCompra(
    resultado?.compras.compras ?? [],
    resultado?.filas ?? [],
    inf.recomendacion.compras,
    montoEfectivo,
  );

  const copiarLista = async () => {
    try {
      await navigator.clipboard.writeText(textoListaCompras(filasTabla));
      avisar.exito(TEXTOS.decidir.listaCopiada);
    } catch {
      avisar.info("No pudimos copiar al portapapeles en esta ventana.");
    }
  };

  const catalogoBrokers = brokersQuery.data?.brokers ?? [];
  const nombresCortos = Object.fromEntries(
    catalogoBrokers.map((b) => [b.id, nombreCortoBroker(b.id, b.nombre)]),
  );
  const nombresCompletos = Object.fromEntries(catalogoBrokers.map((b) => [b.id, b.nombre]));
  const principal = ctx?.comisiones.principal ?? brokersQuery.data?.principal ?? null;
  const estadoBrokers =
    brokersQuery.isLoading || !brokersDecidir.cargado
      ? "cargando"
      : brokersQuery.isError
        ? "error"
        : "listo";

  const cargandoResultados = ctxQuery.isLoading;
  const tarjetas = armarMetricas({
    resultado,
    aporte: montoEfectivo,
    plazoMeses,
    fechaDato: inf.fecha,
    plan: planDeLaClave,
    nombresBrokers: nombresCortos,
    comisiones: ctx?.comisiones,
  });
  const avisos = calcularAvisos(resultado, planDeLaClave, plazoMeses, hoyBuenosAires());
  const resumenBrokers = resultado
    ? resumirBrokers(resultado, nombresCortos, ctx?.comisiones)
    : null;
  const seleccionarMasDeUno = (resultado?.brokers.length ?? 0) >= 2;

  const aplicadasCount = Object.values(seleccionPropuestas).filter(Boolean).length;
  const elegiblesCount = propuestasAplicables.length + propuestasContradicen.length;
  const mostrarTimelineIA =
    Boolean(estadoTrabajo) &&
    (estadoTrabajo?.enCurso ||
      estadoTrabajo?.pasoActual === "ia" ||
      (estadoTrabajo?.etapas?.length ?? 0) > 0);

  const resumenAprobacion = textoResumenAprobacion({
    etiquetaObjetivo,
    aporte: montoEfectivo,
    instrumentos: filasTabla.length,
    propuestas: aplicadasCount,
    resultado,
    nombresBrokers: nombresCortos,
  });

  const abrirPanel = (soloIA: boolean) => {
    setPanelModoIA(soloIA);
    setPanelAbierto(true);
  };

  return (
    <div className="flex flex-col gap-5 pb-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2 text-[length:var(--texto-cuerpo-sm)] text-texto-2">
          <Chip tono={inf.aprobada ? "positivo" : "info"}>
            {inf.aprobada ? `Aprobada el ${fechaCorta(inf.aprobada)}` : `Corrida #${inf.corrida}`}
          </Chip>
          <span>{fechaCorta(inf.fecha)}</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {alAbrirInforme ? (
            <Boton variante="secundario" tamano="sm" onClick={alAbrirInforme}>
              {TEXTOS.decidir.verInforme}
            </Boton>
          ) : null}
          <Boton variante="fantasma" tamano="sm" onClick={() => abrirPanel(false)}>
            {TEXTOS.decidir.generarInforme}
          </Boton>
        </div>
      </div>

      {aprobacion.exito ? (
        <AprobacionExitosa
          planSeguido={aprobacion.planSeguido}
          aprobacionId={aprobacion.aprobacionId}
          creandoLote={aprobacion.crearLote.isPending}
          alPasarAOrdenes={() => aprobacion.crearLote.mutate()}
        />
      ) : null}

      <PasoUno
        brokers={
          <PasoBrokers
            catalogo={catalogoBrokers}
            principal={principal}
            comisiones={ctx?.comisiones}
            valor={brokersElegidos}
            estado={estadoBrokers}
            alReintentar={() => void brokersQuery.refetch()}
            alCambiar={(valor: SalidaMultiSelector) => {
              brokersDecidir.elegir(valor);
              marcarRecalculo();
            }}
          />
        }
        aviso={
          <AvisoPlanDecision
            clave={horizonteMotor}
            plan={planDeLaClave}
            hayContexto={Boolean(ctx)}
          />
        }
        montoEfectivo={montoEfectivo}
        alCambiarMonto={(v) => {
          setAporte(v);
          marcarRecalculo();
        }}
        tieneTenencias={tieneTenencias}
        aporteInteligente={aporteInteligente}
        alCambiarAporteInteligente={(v) => {
          setAporteInteligente(v);
          marcarRecalculo();
        }}
        modoRebalanceo={modoRebalanceo}
        alCambiarModo={(v) => {
          setModoRebalanceo(v);
          marcarRecalculo();
        }}
        objetivoPlazo={objetivoPlazo}
        alCambiarObjetivo={(v) => {
          setObjetivoPlazo(v);
          marcarRecalculo();
        }}
        nivelRiesgo={nivelRiesgo}
        alCambiarRiesgo={(v) => {
          setNivelRiesgo(v);
          marcarRecalculo();
        }}
      />

      {/* Grilla principal: Paso 2 (4 col) + Paso 3 (8 col) */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <PasoPropuestas
          cargando={propuestasQuery.isLoading}
          propuestasAplicables={propuestasAplicables}
          propuestasContradicen={propuestasContradicen}
          propuestasNoAplicables={propuestasNoAplicables}
          seleccion={seleccionPropuestas}
          impactos={impactosPorId}
          revisorObserva={propuestasQuery.data?.veredicto_revisor === "observar"}
          estadoTrabajo={estadoTrabajo}
          mostrarTimelineIA={mostrarTimelineIA}
          corridaId={inf.corrida}
          analisisVersion={inf.analisis?.version ?? null}
          alCambiarSeleccion={(id, ap) => {
            setSeleccionPropuestas((prev) => ({ ...prev, [id]: ap }));
            marcarRecalculo();
          }}
          alAbrirEvidencia={setEvidenciaSel}
          alPedirAnalisis={() => abrirPanel(true)}
        />

        <PasoResultado
          tarjetas={tarjetas}
          cargando={cargandoResultados}
          recalculadoSeq={recalculadoSeq}
          avisos={avisos}
          alGenerarInforme={() => abrirPanel(false)}
          barras={barrasDeLimites(resultado, planDeLaClave)}
          resumenBrokers={resumenBrokers}
          filasCompra={filasTabla}
          puedePasarAOrdenes={aprobacion.aprobacionId !== null}
          creandoLote={aprobacion.crearLote.isPending}
          alCopiar={() => void copiarLista()}
          alPasarAOrdenes={() => aprobacion.crearLote.mutate()}
          comparar={
            resultado && seleccionarMasDeUno
              ? {
                  filas: resultado.costosPorBroker,
                  modo: resultado.brokersModo,
                  empatados: resultado.brokersEmpatados,
                  principal,
                  nombres: nombresCompletos,
                  comisiones: ctx?.comisiones,
                }
              : null
          }
          resumenPie={`${aplicadasCount} de ${elegiblesCount} propuestas aplicadas · ${
            objetivoPlazo === "largo"
              ? etiquetaObjetivo
              : `${etiquetaObjetivo} · ${
                  nivelRiesgo === "prudente"
                    ? TEXTOS.decidir.riesgoPrudente
                    : TEXTOS.decidir.riesgoAlto
                }`
          }`}
          aprobarDeshabilitado={!ctx || !resultado || montoEfectivo <= 0}
          alAprobar={() => aprobacion.setConfirmando(true)}
        />
      </div>

      <Fundamentos inf={inf} tesis={tesisObsQuery.data} />

      {analisisQuery.data ? (
        <BloqueIA
          secciones={analisisQuery.data.secciones}
          proveedor={analisisQuery.data.proveedor}
          costoUsd={analisisQuery.data.costo_usd}
          alReintentar={(sec) => reintentarSeccion.mutate(sec)}
        />
      ) : null}

      <PanelEvidencia
        evidencia={evidenciaSel}
        abierto={Boolean(evidenciaSel)}
        alCerrar={() => setEvidenciaSel(null)}
      />

      <DialogoConfirmacion
        abierto={aprobacion.confirmando}
        alCerrar={() => aprobacion.setConfirmando(false)}
        alConfirmar={() => aprobacion.aprobar.mutate()}
        titulo={TEXTOS.decidir.confirmarTitulo}
        textoConfirmar={TEXTOS.decidir.confirmarBoton}
        cargando={aprobacion.aprobar.isPending}
      >
        {resumenAprobacion}
      </DialogoConfirmacion>

      <PanelGenerarInforme
        abierto={panelAbierto}
        alCerrar={() => setPanelAbierto(false)}
        corridaActualId={inf.corrida}
        modoInicial={panelModoIA ? "solo_ia" : "todo"}
        usarIAInicial={panelModoIA}
      />
    </div>
  );
}
