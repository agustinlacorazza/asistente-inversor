export const TEXTOS = {
  app: {
    nombre: "Inversor",
    subtitulo: "Análisis local de cartera e inversiones",
    saltarContenido: "Saltar al contenido",
    pieLegal:
      "Información generada con fines informativos. No constituye asesoramiento financiero ni recomendación personalizada. Validá siempre con fuentes oficiales y tu perfil antes de operar.",
  },
  avisoLegal: {
    titulo: "Antes de empezar",
    cuerpo:
      "Inversor es software de uso personal, no un servicio. No es asesoramiento financiero ni una recomendación " +
      "personalizada. Sus autores no administran tu dinero, no ven tus datos y no están registrados ante la CNV. " +
      "Todo lo que hagas con el programa, incluidas las órdenes que confirmes o autorices, es tu decisión y tu " +
      "responsabilidad. Invertir implica riesgo de pérdida. El programa se entrega sin garantías.",
    casilla: "Leí y entendí este aviso",
    boton: "Leí y acepto",
  },
  navegacion: {
    grupos: {
      esteMes: "Resumen",
      mercados: "Mercados",
      analisis: "Análisis",
      observatorio: "Observatorio y sistema",
      estrategia: "Estrategia y futuro",
      miCartera: "Mi cartera",
      sistema: "Sistema",
    },
    items: {
      decidirHoy: "Decidir hoy",
      miCartera: "Mi cartera",
      mercados: "Mercados",
      estrategiaFuturo: "Estrategia y futuro",
      observatorioSistema: "Observatorio y sistema",
      inicioMes: "Decidir hoy",
      informeMes: "Informe completo",
      actividad: "Trabajos",
      costosBrokers: "Costos",
      argentina: "Argentina",
      mundo: "Mundo",
      acciones: "Acciones y CEDEARs",
      bonos: "Bonos en dólares",
      pesos: "Pesos, CER y ON",
      fondos: "Fondos",
      observatorio: "Observatorio y sistema",
      planes: "Planes",
      proyecciones: "Proyecciones",
      reglasPruebas: "Reglas",
      historial: "Seguimiento",
      tenencias: "Tenencias",
      ordenes: "Órdenes",
      configuracion: "Configuración",
      registros: "Registros",
      muestrario: "Muestrario UI",
    },
    colapsarMenu: "Colapsar menú",
    expandirMenu: "Expandir menú",
    abrirMenu: "Abrir menú",
    menuPrincipal: "Navegación principal",
    buscarPlaceholder: "Buscar o ir a…",
    buscarAtajo: "Ctrl K",
    rutaLabel: "Ubicación actual",
    temaClaro: "Tema claro",
    temaOscuro: "Tema oscuro",
    temaSistema: "Tema del sistema",
    densidadComoda: "Cómoda",
    densidadCompacta: "Compacta",
  },
  paleta: {
    titulo: "Paleta de comandos",
    descripcion: "Escribí para ir rápido a cualquier pantalla, acción o instrumento.",
    placeholder: "Ir a una pantalla o acción...",
    grupoIrA: "Ir a",
    grupoAcciones: "Acciones",
    grupoInstrumentos: "Instrumentos",
    cambiarTema: "Cambiar tema (claro / oscuro)",
  },
  cabecera: {
    sinCorrida: "Sin corrida reciente",
    datosDel: "Datos del",
    avisosLabel: "avisos",
    avisoLabel: "aviso",
    panelAvisosTitulo: "Avisos sobre los datos",
    panelAvisosDescripcion: "Controles de frescura, liquidez y calidad de la última corrida.",
    sinAvisos: "Todos los datos de la última corrida superaron los controles sin advertencias.",
    verFuentes: "Ir a fuentes y actualizaciones",
  },
  resumen: {
    titulo: "Resumen actual",
    generarInforme: "Generar informe",
    generandoBtn: "Generando",
    aprobarCorrida: "Aprobar corrida",
    corridaAprobada: "Corrida aprobada",
    confirmarAprobarTitulo: (corridaId: number) => `¿Aprobar la corrida #${corridaId}?`,
    confirmarAprobarCuerpo:
      "Marcás esta recomendación como revisada y aprobada en el historial de corridas.",
    kpiAporte: "Aporte a invertir",
    kpiRendimiento: "Rendimiento esperado",
    kpiPeoresCasos: "Pérdida en peores casos",
    kpiLiquidez: "Liquidez y reserva",
    queComprar: "Qué comprar ahora",
    composicion: "Composición",
    contextoMercado: "Contexto de mercado",
    fundamentos: "Fundamentos",
    visionObservatorio: "Visión del Observatorio",
    abrirObservatorio: "Abrir Observatorio →",
    explicacionIA: "Explicación con IA",
    sinLimites: "Ningún límite recortó la cartera",
    limitesVer: "Ver",
    copiarLista: "Copiar lista",
  },
  propuestas: {
    bandaInstrumento: (objetivo: string, banda: number) =>
      `Tu límite de seguridad permite mover como máximo ±${banda} pp en ${objetivo}`,
    bandaClase: (objetivo: string, banda: number) =>
      `Tu límite de seguridad permite mover como máximo ±${banda} pp en ${objetivo}`,
    maxPorInstrumento: (limite: number) =>
      `Ningún instrumento puede superar el ${limite} % de la cartera`,
    maxPorTema: (tema: string, limite: number) =>
      `${tema} no puede superar el ${limite} % entre todos sus instrumentos`,
    fueraDeCartera: (objetivo: string) =>
      `${objetivo} no está en tu reparto; agregalo al universo en Configuración`,
    sinRespaldo: "La IA no citó un dato verificable que lo respalde",
    revisorObservar: "El revisor pidió cambios",
    contradiceTesis: "Va contra la visión del Observatorio",
    grupoNoAplicables: (n: number) => `No se pueden aplicar (${n})`,
    verMas: "Ver más",
    verMenos: "Ver menos",
    ignorar: "Ignorar",
    aplicar: "Aplicar",
    soloReglasTitulo: "La recomendación se armó solo con reglas",
    soloReglasDesc:
      "Podés ajustar el monto, el objetivo o pedir un análisis con IA para sumar propuestas.",
    pedirAnalisis: "Pedir análisis con IA",
    impactoSinDato: "Impacto: sin dato",
  },
  decidir: {
    titulo: "Decidir hoy",
    subtitulo: "Ajustá tu aporte, revisá las propuestas de la IA y aprobá la compra en vivo.",
    verInforme: "Ver informe",
    generarInforme: "Generar informe",
    paso1Titulo: "1. Tu aporte y objetivo",
    paso2Titulo: "2. Propuestas de la IA",
    paso3Titulo: "3. Resultado en vivo",
    montoLabel: "Aporte a invertir (ARS)",
    aporteInteligente: "Tener en cuenta lo que ya tengo",
    aporteInteligenteGlobo:
      "Usa tus tenencias para comprar lo que está por debajo de tu reparto objetivo",
    cargarTenenciasGlobo: "Cargá tus tenencias en Mi cartera",
    soloComprar: "Solo comprar",
    comprarYVender: "Comprar y vender",
    objetivoLargo: "Crecer a largo plazo",
    objetivo6m: "Rendir en 6 meses",
    objetivo3m: "Rendir en 3 meses",
    riesgoPrudente: "Prudente",
    riesgoAlto: "Más riesgo",
    sinBroker: "Sin broker",
    brokerLabel: "Broker",
    kpiRinde: "Rinde esperado",
    kpiPeorCaso: "En un escenario muy malo",
    kpiCosto: "Costo estimado",
    kpiLiquidez: "Queda en liquidez",
    repartoLimitesTitulo: "Reparto por clase y límites",
    verComoTabla: "Ver como tabla",
    verComoBarras: "Ver como barras",
    enElLimite: "en el límite",
    queComprarAhora: "Qué comprar ahora",
    exportarCsv: "Exportar CSV",
    pasarAOrdenes: "Pasar a órdenes",
    aprobarCompra: "Aprobar esta compra",
    confirmarTitulo: "Confirmar compra aprobada",
    confirmarBoton: "Aprobar",
    recalculoAnuncio: "Resultado recalculado",
    contextoViejo:
      "Los datos de mercado cambiaron desde que abriste la pantalla. Actualizamos el contexto para vos.",
    calculoDistinto:
      "El cálculo oficial del servidor difiere del cliente. Revisá la tabla actualizada y volvé a aprobar.",
    aprobadaExito: "Decisión aprobada y guardada en el historial.",
    listaCopiada: "Lista copiada al portapapeles.",
    fundamentos: "Fundamentos de esta corrida",
    evidenciaTitulo: "Evidencia citada",
  },
  vacios: {
    resumenTitulo: "Todavía no hay un informe",
    resumenDesc:
      "Corré tu primer análisis bajo demanda para ver cartera objetivo, compras y costos.",
    resumenAccion: "Generar informe",
    tenenciasTitulo: "No cargaste tenencias",
    tenenciasDesc:
      "Importá un archivo CSV exportado desde tu broker para comparar contra el objetivo.",
    tenenciasAccion: "Importar CSV",
    observatorioTitulo: "Todavía no hay una lectura de noticias",
    observatorioDesc: "Actualizá las fuentes del Observatorio para resumir hechos y escenarios.",
    observatorioAccion: "Actualizar noticias",
    tablaTitulo: (texto: string) => `Ningún resultado para «${texto}»`,
    tablaAccion: "Limpiar filtros",
  },
  progreso: {
    verDetalle: "Ver detalle",
    cancelar: "Cancelar",
    minimizar: "Minimizar progreso",
    expandir: "Expandir progreso",
  },
  lineaTiempoIA: {
    titulo: "Línea de tiempo del análisis con IA",
    estimacionTitulo: "Tiempo estimado antes de empezar",
    calibrado: "Calibrado en tu equipo",
    priorHardware: "Estimación inicial por perfil",
    sinGpuTitulo: "Sin placa NVIDIA dedicada",
    razonamientoTitulo: "Modelo con razonamiento interno",
    estados: {
      hecha: "Hecha",
      en_curso: "En curso",
      pendiente: "Pendiente",
      fallida: "Fallida",
      omitida: "Omitida",
    },
  },
  consultasIA: {
    titulo: "Preguntale a la IA",
    subtitulo: "Consultá escenarios en porcentajes sin volver a bajar datos",
    placeholder: "Ej.: Si subo 5 % cobertura en dólares, ¿qué cambia?",
    enviar: "Preguntar",
    cancelar: "Cancelar",
    topeGlobo: (tope: string) => `Llegaste al tope de US$ ${tope} de este mes`,
    sinDato: "Sin dato",
    tarjetasAgregadas: (n: number) =>
      n === 1 ? "Se sumó 1 tarjeta nueva al riel" : `Se sumaron ${n} tarjetas nuevas al riel`,
    etapas: {
      leyendo_corrida: "Leyendo la corrida",
      pensando: "Pensando",
      verificando_cifras: "Verificando cifras",
    },
  },
  presupuestoIA: {
    titulo: "Presupuesto del mes y calidad",
    subtitulo: "Control de gasto mensual, respaldo y respaldo documental por modelo",
    gastado: "Gastado en el mes",
    proyeccion: "Proyección a fin de mes",
    sinDatoPrecio: "Sin dato de precio",
    alertaSinRespaldo: "Muchas propuestas sin respaldo con este modelo",
    tablaProveedorTitulo: "Uso, costos y esquema por proveedor y rol",
    tablaAnalisisTitulo: "Calidad documental por análisis",
  },
  estados: {
    enConstruccionTitulo: "Esta pantalla está en construcción",
    enConstruccionDetalle:
      "Estamos completando esta sección por etapas. Ya podés recorrer el marco de navegación y los controles base.",
    reintentar: "Reintentar",
    cerrar: "Cerrar",
    cancelar: "Cancelar",
    aceptar: "Aceptar",
    sinResultados: "No encontramos coincidencias.",
    sinDato: "s/d",
    cargando: "Cargando…",
  },
} as const;

export interface EntradaGlosario {
  termino: string;
  definicion: string;
}

export const GLOSARIO: Record<string, EntradaGlosario> = {
  MEP: {
    termino: "Dólar MEP",
    definicion:
      "Tipo de cambio que surge de comprar un bono en pesos y venderlo en dólares dentro del mercado local.",
  },
  CCL: {
    termino: "Dólar CCL",
    definicion:
      "Contado con liquidación: surge de operar un activo local y liquidarlo en el exterior en dólares.",
  },
  CER: {
    termino: "CER",
    definicion:
      "Coeficiente de Estabilización de Referencia calculado por el BCRA a partir de la inflación minorista.",
  },
  TAMAR: {
    termino: "TAMAR",
    definicion:
      "Tasa de interés promedio de plazos fijos mayoristas de bancos privados publicada por el BCRA.",
  },
  TIR: {
    termino: "TIR",
    definicion:
      "Tasa interna de retorno anualizada asumiendo cobro puntual de todos los cupones y amortizaciones.",
  },
  Duration: {
    termino: "Duración modificada",
    definicion:
      "Sensibilidad aproximada del precio de un bono ante cambios de un punto porcentual en su rendimiento.",
  },
  Sharpe: {
    termino: "Ratio de Sharpe",
    definicion: "Retorno excedente por unidad de volatilidad observada en el período evaluado.",
  },
  Drawdown: {
    termino: "Caída máxima (Drawdown)",
    definicion:
      "Mayor retroceso desde un máximo previo hasta el piso posterior dentro de una serie.",
  },
  Bono: {
    termino: "Bono",
    definicion: "Título de deuda con fechas pactadas de pago de intereses y capital.",
  },
  CEDEAR: {
    termino: "CEDEAR",
    definicion:
      "Certificado que cotiza localmente en pesos o dólares y representa acciones del exterior.",
  },
  FCI: {
    termino: "FCI",
    definicion: "Fondo común de inversión administrado que agrupa cartera diversificada.",
  },
  TNA: {
    termino: "TNA",
    definicion: "Tasa nominal anual sin capitalización de intereses.",
  },
  TEA: {
    termino: "TEA",
    definicion: "Tasa efectiva anual considerando la capitalización periódica.",
  },
};
