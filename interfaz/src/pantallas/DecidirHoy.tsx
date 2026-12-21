import { useEffect, useState } from "react";
import { AvisoPlanDecision, type EvidenciaItem, PanelEvidencia, TarjetaMiPlan } from "../dominio";
import { nombreCortoBroker } from "../formato";
import { marcarPanelIAAcoplado } from "../funciones/panelIA";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import { TEXTOS } from "../textos";
import { cn, DialogoConfirmacion, EstadoError, type SalidaMultiSelector } from "../ui";
import { AprobacionExitosa } from "./decidir/AprobacionExitosa";
import { calcularAvisos } from "./decidir/avisos";
import { copiarListaDeCompras } from "./decidir/copiarLista";
import { armarControles } from "./decidir/armarControles";
import { BarraDecision } from "./decidir/BarraDecision";
import { SinInformeDecidir } from "./decidir/SinInformeDecidir";
import { EncabezadoDecidir } from "./decidir/EncabezadoDecidir";
import { resumirBrokers } from "./decidir/brokersTexto";
import { CargandoDecidir } from "./decidir/EstadosDecidir";
import { hoyBuenosAires } from "./decidir/fechas";
import { armarFilasCompra } from "./decidir/filasCompra";
import { Fundamentos } from "./decidir/Fundamentos";
import { LecturaIA } from "./decidir/LecturaIA";
import { LineaEstadoIA } from "./decidir/LineaEstadoIA";
import { ListaPropuestas } from "./decidir/ListaPropuestas";
import { armarMetricas } from "./decidir/metricas";
import { PanelIA } from "./decidir/PanelIA";
import { PasoBrokers } from "./decidir/PasoBrokers";
import { agruparPropuestas, barrasDeLimites, textoResumenAprobacion } from "./decidir/resumenes";
import { textoContexto, textoPie, textoPieIA, textoResumenBarra } from "./decidir/textosDecision";
import { modoDeAncho, useAnchoContenedor } from "./decidir/useAnchoContenedor";
import { useAprobacionDecision } from "./decidir/useAprobacionDecision";
import { useCalculoDecidir } from "./decidir/useCalculoDecidir";
import { useDatosDecidir } from "./decidir/useDatosDecidir";
import { esTrabajoIA, useEstadoLineaIA } from "./decidir/useEstadoIA";
import { usePanelIA } from "./decidir/usePanelIA";
import { useReintentoSeccion } from "./decidir/useReintentoSeccion";
import { ZonaResultado } from "./decidir/ZonaResultado";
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
  const [refZonas, anchoZonas] = useAnchoContenedor<HTMLDivElement>();

  const c = useCalculoDecidir({ inf, ctx, listaPropuestas });
  const aprobacion = useAprobacionDecision({
    inf,
    ctx,
    resultado: c.resultado,
    entradaMotor: c.entradaMotor,
    propuestasAplicadas: listaPropuestas
      .filter((p) => c.seleccionPropuestas[p.id])
      .map((p) => p.id),
  });
  const marcarRecalculo = () => {
    aprobacion.olvidar();
    setRecalculadoSeq((n) => n + 1);
  };
  const reintentarSeccion = useReintentoSeccion(inf, analisisQuery.data?.version ?? null);

  const grupos = agruparPropuestas(listaPropuestas, c.impactosPorId);
  const elegibles = grupos.aplicables.length + grupos.contradicen.length;
  const aplicadas = Object.values(c.seleccionPropuestas).filter(Boolean).length;
  const trabajoIA = esTrabajoIA(estadoTrabajo) ? estadoTrabajo : null;
  const estadoIA = useEstadoLineaIA({
    cargandoPropuestas: propuestasQuery.isLoading,
    errorPropuestas: propuestasQuery.isError || analisisQuery.isError,
    propuestas: elegibles,
    aplicadas,
    hayAnalisis: Boolean(inf?.analisis?.version),
    seccionesFallidas:
      analisisQuery.data?.secciones.filter((s) => s.estado === "fallida").length ?? 0,
    revisorObserva: propuestasQuery.data?.veredicto_revisor === "observar",
    trabajo: estadoTrabajo,
  });

  // El modo sale del ancho del contenido (no de la ventana): 1024 con el menú abierto y con el menú plegado difieren.
  const modo = modoDeAncho(anchoZonas);
  const acoplable = modo === "acoplado";
  const panel = usePanelIA(acoplable, elegibles > 0 || Boolean(trabajoIA?.enCurso));
  const panelAcopladoAbierto = acoplable && panel.abierto;
  useEffect(() => {
    marcarPanelIAAcoplado(panelAcopladoAbierto);
    return () => marcarPanelIAAcoplado(false);
  }, [panelAcopladoAbierto]);

  const abrirPanelInforme = (soloIA: boolean) => {
    setPanelModoIA(soloIA);
    setPanelAbierto(true);
  };

  const encabezado = (
    <EncabezadoDecidir
      inf={inf}
      alAbrirInforme={alAbrirInforme}
      alGenerarInforme={() => abrirPanelInforme(false)}
    />
  );

  if (infQuery.isLoading) {
    return (
      <>
        {encabezado}
        <CargandoDecidir />
      </>
    );
  }

  if (infQuery.isError) {
    return (
      <>
        {encabezado}
        <EstadoError
          error={infQuery.error}
          alReintentar={() => {
            void infQuery.refetch();
          }}
        />
      </>
    );
  }

  if (!inf) {
    return (
      <SinInformeDecidir
        encabezado={encabezado}
        panelAbierto={panelAbierto}
        alAbrirPanel={() => abrirPanelInforme(false)}
        alCerrarPanel={() => setPanelAbierto(false)}
      />
    );
  }

  const resultado = c.resultado;
  const filasTabla = armarFilasCompra(
    resultado?.compras.compras ?? [],
    resultado?.filas ?? [],
    inf.recomendacion.compras,
    c.montoEfectivo,
  );

  const catalogoBrokers = brokersQuery.data?.brokers ?? [];
  const nombresCortos = Object.fromEntries(
    catalogoBrokers.map((b) => [b.id, nombreCortoBroker(b.id, b.nombre)]),
  );
  const nombresCompletos = Object.fromEntries(catalogoBrokers.map((b) => [b.id, b.nombre]));
  const principal = ctx?.comisiones.principal ?? brokersQuery.data?.principal ?? null;
  const estadoBrokers =
    brokersQuery.isLoading || !c.brokersDecidir.cargado
      ? "cargando"
      : brokersQuery.isError
        ? "error"
        : "listo";

  const ventaCara =
    c.aporteInteligente &&
    c.tieneTenencias &&
    c.modoRebalanceo === "comprar_vender" &&
    c.objetivoPlazo !== "largo";

  const resumenBrokers = resultado
    ? resumirBrokers(resultado, nombresCortos, ctx?.comisiones)
    : null;
  const tarjetas = armarMetricas({
    resultado,
    aporte: c.montoEfectivo,
    plazoMeses: c.plazoMeses,
    fechaDato: inf.fecha,
    plan: c.planDeLaClave,
    nombresBrokers: nombresCortos,
    comisiones: ctx?.comisiones,
  });

  const brokers = (
    <PasoBrokers
      compacto
      catalogo={catalogoBrokers}
      principal={principal}
      comisiones={ctx?.comisiones}
      valor={c.brokersElegidos}
      estado={estadoBrokers}
      alReintentar={() => void brokersQuery.refetch()}
      alCambiar={(valor: SalidaMultiSelector) => {
        c.brokersDecidir.elegir(valor);
        marcarRecalculo();
      }}
    />
  );

  const reintentarIA = () => {
    if (estadoIA.tipo === "error_carga") {
      void propuestasQuery.refetch();
      void analisisQuery.refetch();
    } else abrirPanelInforme(true);
  };

  const lineaIA = panelAcopladoAbierto ? null : (
    <LineaEstadoIA
      variante="linea"
      estado={estadoIA}
      panelAbierto={panel.abierto}
      alVer={panel.abrir}
      alPedir={() => abrirPanelInforme(true)}
      alReintentar={reintentarIA}
    />
  );

  const panelIA = (
    <PanelIA
      modo={acoplable ? "acoplado" : "cajon"}
      abierto={panel.abierto}
      alCerrar={panel.cerrar}
      estado={estadoIA}
      trabajo={estadoTrabajo}
      cantidadPropuestas={elegibles}
      corridaId={inf.corrida}
      analisisVersion={inf.analisis?.version ?? null}
      textoPie={textoPieIA(analisisQuery.data)}
      alPedirAnalisis={() => abrirPanelInforme(true)}
      alReintentar={reintentarIA}
      listaPropuestas={
        <ListaPropuestas
          estado={estadoIA}
          aplicables={grupos.aplicables}
          contradicen={grupos.contradicen}
          noAplicables={grupos.noAplicables}
          seleccion={c.seleccionPropuestas}
          impactos={c.impactosPorId}
          enPesosReales={ctx?.planes[c.horizonteMotor]?.real?.en_pesos_reales === true}
          alCambiarSeleccion={(id, ap) => {
            c.setSeleccionPropuestas((prev) => ({ ...prev, [id]: ap }));
            marcarRecalculo();
          }}
          alAbrirEvidencia={setEvidenciaSel}
          alPedirAnalisis={() => abrirPanelInforme(true)}
          alReintentar={() => {
            void propuestasQuery.refetch();
            void analisisQuery.refetch();
          }}
        />
      }
    />
  );

  return (
    <div ref={refZonas} className="contenedor-zonas flex flex-col gap-4 pb-4">
      {encabezado}
      <BarraDecision
        modo={modo === "resumen" ? "resumen" : "linea"}
        resumen={textoResumenBarra({
          brokers: c.brokersElegidos,
          nombresCortos,
          aporte: c.montoEfectivo,
          objetivo: c.objetivoPlazo,
          riesgo: c.nivelRiesgo,
        })}
        controles={armarControles(c, brokers, marcarRecalculo)}
      />

      <div
        className={cn(
          "grid items-start gap-6",
          panelAcopladoAbierto ? "grid-cols-[minmax(0,1fr)_320px]" : "grid-cols-1",
        )}
      >
        <ZonaResultado
          contexto={textoContexto({
            aporte: c.montoEfectivo,
            objetivo: c.objetivoPlazo,
            riesgo: c.nivelRiesgo,
            plan: c.planDeLaClave,
            hayContexto: Boolean(ctx),
          })}
          lineaIA={lineaIA}
          avisoPlan={
            <AvisoPlanDecision
              clave={c.horizonteMotor}
              plan={c.planDeLaClave}
              hayContexto={Boolean(ctx)}
            />
          }
          ventaCara={ventaCara}
          aprobacionExitosa={
            aprobacion.exito ? (
              <AprobacionExitosa
                planSeguido={aprobacion.planSeguido}
                aprobacionId={aprobacion.aprobacionId}
                creandoLote={aprobacion.crearLote.isPending}
                alPasarAOrdenes={() => aprobacion.crearLote.mutate()}
              />
            ) : null
          }
          tarjetas={tarjetas}
          cargando={ctxQuery.isLoading}
          recalculadoSeq={recalculadoSeq}
          avisos={calcularAvisos(resultado, c.planDeLaClave, c.plazoMeses, hoyBuenosAires())}
          alGenerarInforme={() => abrirPanelInforme(false)}
          barras={barrasDeLimites(resultado, c.planDeLaClave)}
          resumenBrokers={resumenBrokers}
          filasCompra={filasTabla}
          puedePasarAOrdenes={aprobacion.aprobacionId !== null}
          creandoLote={aprobacion.crearLote.isPending}
          alCopiar={() => void copiarListaDeCompras(filasTabla)}
          alPasarAOrdenes={() => aprobacion.crearLote.mutate()}
          comparar={
            resultado && resultado.brokers.length >= 2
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
          resumenPie={textoPie({
            aplicadas,
            elegibles,
            objetivo: c.objetivoPlazo,
            riesgo: c.nivelRiesgo,
          })}
          aprobarDeshabilitado={!ctx || !resultado || c.montoEfectivo <= 0}
          alAprobar={() => aprobacion.setConfirmando(true)}
          fundamentos={<Fundamentos inf={inf} tesis={tesisObsQuery.data} />}
          franjaMiPlan={<TarjetaMiPlan variante="franja" />}
          lecturaIA={
            analisisQuery.data ? (
              <LecturaIA
                secciones={analisisQuery.data.secciones}
                proveedor={analisisQuery.data.proveedor}
                costoUsd={analisisQuery.data.costo_usd}
                alReintentar={(sec) => reintentarSeccion.mutate(sec)}
              />
            ) : null
          }
        />
        {acoplable ? panelIA : null}
      </div>
      {acoplable ? null : panelIA}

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
        {textoResumenAprobacion({
          etiquetaObjetivo: c.etiquetaObjetivo,
          aporte: c.montoEfectivo,
          instrumentos: filasTabla.length,
          propuestas: aplicadas,
          resultado,
          nombresBrokers: nombresCortos,
        })}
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
