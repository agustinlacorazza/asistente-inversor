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
      observatorio: "Observatorio",
      estrategia: "Estrategia",
      miCartera: "Mi cartera",
      sistema: "Sistema",
    },
    items: {
      inicioMes: "Resumen actual",
      informeMes: "Informe completo",
      actividad: "Actividad",
      costosBrokers: "Costos y brokers",
      argentina: "Argentina",
      mundo: "Mundo",
      acciones: "Acciones y CEDEARs",
      bonos: "Bonos soberanos",
      pesos: "Pesos y tasas",
      fondos: "Fondos",
      observatorio: "Observatorio",
      planes: "Planes 3 y 6 meses",
      proyecciones: "Proyecciones",
      reglasPruebas: "Reglas y pruebas",
      historial: "Historial",
      tenencias: "Tenencias",
      ordenes: "Órdenes",
      configuracion: "Configuración",
      registros: "Registros",
      muestrario: "Muestrario UI",
    },
    colapsarMenu: "Colapsar menú",
    expandirMenu: "Expandir menú",
    abrirMenu: "Abrir menú",
    buscarAtajo: "Buscar o ir a... (Ctrl+K)",
    temaClaro: "Tema claro",
    temaOscuro: "Tema oscuro",
    temaSistema: "Tema del sistema",
    densidadComoda: "Cómoda",
    densidadCompacta: "Compacta",
  },
  estados: {
    enConstruccionTitulo: "Esta pantalla está en construcción",
    enConstruccionDetalle:
      "Estamos completando esta sección por etapas. Ya podés recorrer el marco de navegación y los controles base.",
    fueraDeAlcanceOrdenes:
      "El envío de órdenes a brokers quedó fuera de alcance en esta versión para evitar operaciones automáticas.",
    reintentar: "Reintentar",
    cerrar: "Cerrar",
    cancelar: "Cancelar",
    aceptar: "Aceptar",
    sinResultados: "No encontramos coincidencias.",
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
