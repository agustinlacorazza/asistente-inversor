/** Textos de «Tarifas de brokers» en Configuración → Perfil y brokers (G25). */

export const TEXTOS_TARIFAS = {
  titulo: "Tarifas de brokers",
  subtitulo:
    "Las comisiones que leemos de la página de cada broker. Lo que cargues vos siempre manda sobre lo que leemos.",
  actualizar: "Actualizar tarifas",
  buscando: "Buscando…",
  buscandoAnuncio: "Buscando las tarifas de los brokers…",
  sinBrokersLegibles: "Ningún broker se puede leer de forma automática.",
  cargando: "Cargando las tarifas…",
  errorCarga: "No pudimos cargar las tarifas de los brokers.",
  errorActualizar: "No pudimos actualizar las tarifas. Probá de nuevo en un rato.",
  errorConfirmar: (nombre: string) =>
    `No pudimos confirmar la tarifa de ${nombre}. Probá de nuevo en un rato.`,
  yaNoHayNada: (nombre: string) => `${nombre} ya no tiene una tarifa pendiente de confirmar.`,
  resultadoTitulo: "Resultado de la búsqueda de tarifas",
  resultadoLinea: (nombre: string, texto: string) => `${nombre}: ${texto}`,
  resultadoOk: "tarifa al día.",
  resultadoRetenida: "la lectura cambió mucho y quedó retenida: confirmala abajo para usarla.",
  noPudimosLeer: "no pudimos leer la página",
  fallo: "falló la lectura",
  resultadoSigueLaAnterior: (causa: string) =>
    `${causa}; se sigue usando la última tarifa guardada.`,
  resultadoNoSeUsa: "se leyó, pero no se usa.",
  lecturaDe: (fecha: string) => `Tarifa del ${fecha}`,
  vigenteDesde: (fecha: string) => `rige desde el ${fecha}`,
  ultimoIntento: (fecha: string, motivo: string | null) =>
    motivo ? `Último intento ${fecha}: ${motivo}` : `Último intento ${fecha}.`,
  orientativo: "Orientativo: su página no aclara si incluye IVA ni derechos.",
  sinDato: "Sin dato",
  sinLectura: "Todavía no se leyó ninguna tarifa.",
  sinMotivo: "No se puede leer esta página de forma automática.",
  /**
   * El motivo por el que un broker no se puede leer, en lenguaje llano. La API lo manda con jerga técnica («HTML
   * simple», «HTTP 403», «hace falta un ADR»): acá se reemplaza por una frase que entiende cualquiera. Un motivo que
   * ya viene en llano se muestra tal cual.
   */
  motivosNoLegible: {
    balanz: "La página de Balanz no muestra sus tarifas de forma que podamos leerlas.",
    cocos: "El sitio de Cocos no deja que un programa lea sus tarifas.",
    ieb: "IEB publica sus tarifas en un archivo PDF y todavía no sabemos leer ese formato.",
  } as Readonly<Record<string, string>>,
  cargarVos: "Podés cargar tu propia comisión en Cartera → Costos: lo que cargues manda.",
  jergaDeMotivo: /HTML simple|JavaScript|HTTP \d{3}|\bADR\b|dependencia/i,
  hacePuedeCambiar: (dias: number) =>
    `${dias === 1 ? "Hace 1 día" : `Hace ${dias} días`}: puede haber cambiado.`,
  estados: {
    usada: "Usada",
    vieja: "Vieja",
    vencida: "Vencida",
    sin_lectura: "Sin lectura",
    no_legible: "No legible",
    retenida: "Retenida",
  },
  retenida: {
    titulo: "Lectura retenida: esperando tu confirmación",
    quePasa: "Mientras no la confirmes, se sigue usando la tarifa anterior.",
    queEsConfirmar:
      "Confirmar significa que revisaste la página del broker y aceptás esta lectura: desde ahí se usa y queda registrado.",
    confirmar: "Confirmar",
    confirmando: "Confirmando…",
    confirmarEtiqueta: (nombre: string) => `Confirmar la tarifa retenida de ${nombre}`,
    noConfirmable: "Esta lectura no se puede confirmar. Volvé a buscar las tarifas más tarde.",
    anterior: (valor: string) => `antes ${valor}`,
    nuevo: (valor: string) => `ahora ${valor}`,
    confirmada: (nombre: string) => `Confirmaste la tarifa de ${nombre}: desde ahora se usa.`,
  },
  lista: "Tarifas por broker",
};
