/** Textos de «Decidir hoy» en tres zonas (G27 E7). Voseo, frases cortas. */

const propuestas = (n: number) =>
  n === 0 ? "sin propuestas" : n === 1 ? "1 propuesta" : `${n} propuestas`;
const aplicadas = (n: number) =>
  n === 0 ? "ninguna aplicada" : n === 1 ? "1 aplicada" : `${n} aplicadas`;

export const TEXTOS_ZONAS = {
  barra: {
    region: "Tu decisión",
    brokers: "Brokers",
    aporte: "Aporte (ARS)",
    aporteLargo: "Aporte a invertir (ARS)",
    objetivo: "Objetivo",
    riesgo: "Riesgo",
    objetivoLargo: "Largo plazo",
    objetivo6m: "6 meses",
    objetivo3m: "3 meses",
    riesgoPrudente: "Prudente",
    riesgoAlto: "Más riesgo",
    masOpciones: "Más opciones",
    masOpcionesActivas: (n: number) => `Más opciones (${n})`,
    masOpcionesTitulo: "Más opciones",
    cambiar: "Cambiar",
    cajonTitulo: "Tu decisión",
    cajonDescripcion: "Los cambios se aplican al instante en el resultado.",
    cajonListo: "Listo",
    resumen: (brokers: string, aporte: string, objetivo: string, riesgo: string | null) =>
      [brokers, aporte, objetivo, riesgo].filter(Boolean).join(" · "),
    brokersResumen: (nombres: readonly string[]) =>
      nombres.length <= 2
        ? nombres.join(", ")
        : `${nombres[0]}, ${nombres[1]} y ${nombres.length - 2} más`,
    todosLosBrokers: "Todos los brokers",
    aporteInvalido: "Ingresá un aporte mayor que cero.",
    tenerEnCuenta: "Tener en cuenta lo que ya tengo",
    sinTenencias: "Cargá tus tenencias en Mi cartera.",
    modoRebalanceo: "Modo de rebalanceo",
  },
  resultado: {
    region: "Resultado",
    contexto: (aporte: string, plazo: string, riesgo: string | null) =>
      riesgo
        ? `Resultado para ${aporte} a ${plazo}, con riesgo ${riesgo}.`
        : `Resultado para ${aporte} a ${plazo}.`,
    contextoLargo: (aporte: string) =>
      `Resultado para ${aporte} a largo plazo. Sigue tu asignación estratégica: el nivel de riesgo no cambia nada acá.`,
    plazoMeses: (n: 3 | 6) => `${n} meses`,
    pieResumen: (aplicadasN: number, total: number, objetivo: string) =>
      `${aplicadasN} de ${total} propuestas aplicadas · ${objetivo}`,
    pasarAOrdenesMotivo: "Aprobá esta compra primero para armar el lote manual.",
    lecturaTitulo: "Lectura de la IA",
    lecturaMostrar: (n: number) => `Mostrar la lectura completa (${n} secciones)`,
    lecturaOcultar: "Ocultar la lectura",
  },
  ia: {
    region: "Análisis de IA",
    prefijo: "Análisis de IA",
    ver: "Ver",
    verNombre: "Ver el análisis de IA",
    cerrarPanel: "Cerrar panel de IA",
    cajonDescripcion: "Propuestas y consultas sobre esta corrida",
    sinAnalisis: "sin análisis · Las compras salen solo de las reglas.",
    enCurso: (paso: number, total: number, pct: string, eta?: string) =>
      `en curso · paso ${paso} de ${total} · ${pct}${eta ? ` · ${eta}` : ""}`,
    listo: (n: number, a: number) => `listo · ${propuestas(n)}${n > 0 ? `, ${aplicadas(a)}` : ""}`,
    listoConAvisos: (detalle: string) => `listo con avisos · ${detalle}`,
    avisoSeccionesFallidas: (n: number) =>
      n === 1 ? "1 sección sin redactar" : `${n} secciones sin redactar`,
    avisoRevisor: "el revisor tiene observaciones",
    error: "no se pudo completar",
    errorCarga: "no pudimos cargar las propuestas",
    cancelado: "cancelado",
    cargando: "cargando…",
    pedir: "Pedir análisis",
    pedirDeNuevo: "Pedir de nuevo",
    reintentar: "Reintentar",
    anuncioEnCurso: "Análisis de IA: en curso.",
    anuncioListo: (n: number) => `Análisis de IA: listo, ${propuestas(n)}.`,
    anuncioError: "Análisis de IA: no se pudo completar.",
    avanceNombre: "Avance del análisis de IA",
    tabPropuestas: (n: number) => `Propuestas (${n})`,
    tabPreguntale: "Preguntale",
    pasosTitulo: "Pasos del análisis",
    pasosResumen: (hechos: number, total: number, duracion: string) =>
      `${hechos} de ${total} listos · ${duracion}`,
    leerAnalisisCompleto: "Leer el análisis completo",
    vacioTitulo: "Todavía no hay análisis de IA",
    vacioDesc:
      "Las compras salen solo de las reglas. Si pedís un análisis, sumamos propuestas que podés aplicar o ignorar.",
    vacioAccion: "Pedir análisis con IA",
    sinCambiosTitulo: "La IA no propuso cambios",
    sinCambiosDesc: "El análisis ya está hecho: las compras salen de las reglas.",
    errorCargaTitulo: "No pudimos cargar las propuestas",
    errorCargaDesc: "Revisá la conexión y probá de nuevo.",
    cargandoPropuestas: "Cargando propuestas…",
    aplicada: "Aplicada",
    noAplicables: (n: number) =>
      n === 1 ? "1 propuesta que no se puede aplicar" : `${n} propuestas que no se pueden aplicar`,
    noAplicablesVer: "Ver",
    noAplicablesOcultar: "Ocultar",
    /** `perdidaPp` es la magnitud («1,2») y `sentido` si la pérdida sube o baja: el signo se dice en palabras. */
    impacto: (
      esperadoPp: string,
      enPesosReales: boolean,
      perdidaPp: string,
      sentido: "mas" | "menos" | "igual",
    ) => {
      const rendimiento = enPesosReales
        ? "el rendimiento real esperado"
        : "el rendimiento esperado en dólares";
      const perdida =
        sentido === "igual"
          ? ", sin cambio"
          : ` perderías ${perdidaPp} pp ${sentido === "mas" ? "más" : "menos"}`;
      return `Con esto, ${rendimiento} cambia ${esperadoPp} y en el escenario muy malo${perdida}.`;
    },
    impactoSinDato: "Sin dato del impacto.",
    topeYMotor: (proveedor: string, costo: string) => `IA: ${proveedor} · ${costo}`,
    preguntaleSubtitulo: "Consultá escenarios en porcentajes sin volver a bajar datos.",
  },
  miPlan: {
    region: "Mi plan",
    fila: (perfil: string, horizonte: number, desde: string) =>
      `Mi plan · ${perfil}, ${horizonte} meses · desde el ${desde}`,
    acumulado: (valor: string) => `${valor} sobre la inflación.`,
    ganados: (g: number, t: number) =>
      t === 0
        ? "Todavía no terminó ningún mes."
        : `Le ganaste a la inflación ${g} de ${t} ${t === 1 ? "mes" : "meses"}.`,
    verSeguimiento: "Ver seguimiento",
    verSeguimientoNombre: "Ver seguimiento de Mi plan",
    masPlanes: (n: number) => `y ${n} más en Seguimiento`,
  },
  procedencia: {
    calculoPropio: "cálculo propio",
    cargadoPorVos: "cargado por vos",
    sinDato: "sin dato",
    tarifarioDe: (broker: string) => `tarifario de ${broker}`,
    haceDias: (n: number) => `hace ${n} días`,
    orientativo: "orientativo",
    supuesto: "supuesto",
    prefijoLector: "Fuente: ",
  },
  brokersComparar: {
    /** Los brokers sin costo que comparten el mismo motivo: una sola línea (G27-3). */
    sinCosto: (nombres: string, motivo: string) =>
      `No podemos calcular el costo en ${nombres}. ${motivo}`,
  },
} as const;
