export type CodigoError =
  | "sesion_requerida"
  | "host_invalido"
  | "origen_invalido"
  | "token_control_invalido"
  | "cuerpo_demasiado_grande"
  | "validacion"
  | "confirmacion_requerida"
  | "no_encontrado"
  | "carril_ocupado"
  | "paquete_viejo"
  | "sin_informe"
  | "ya_aprobada"
  | "estado_invalido"
  | "modo_desarrollo"
  | "operacion_en_curso"
  | "ia_desactivada"
  | "proveedor_no_instalado"
  | "clave_rechazada"
  | "proveedor_no_disponible"
  | "demasiados_intentos"
  | "pin_requerido"
  | "pin_incorrecto"
  | "boveda_no_legible"
  | "ordenes_apagadas"
  | "fuera_de_horario"
  | "sin_precio_del_dia"
  | "fuera_de_limite"
  | "desvio_de_precio"
  | "previsualizacion_vencida"
  | "orden_desconocida_pendiente"
  | "observatorio_ingesta_reciente"
  | "observatorio_fuente_invalida"
  | "observatorio_fuente_sin_url"
  | "observatorio_fuente_no_es_feed"
  | "observatorio_fuente_no_legible"
  | "observatorio_documento_no_encontrado"
  | "observatorio_sin_dossier"
  | "observatorio_sin_tesis"
  | "resultado_distinto"
  | "contexto_viejo"
  | "privacidad_pregunta"
  | "tope_mensual"
  | "interno";

export interface CandidatoFeed {
  url: string;
  titulo: string | null;
}

export interface Problema {
  type: string;
  title: string;
  status: number;
  detail: string;
  codigo: CodigoError;
  campos?: Record<string, string> | null;
  reintentar_en_s?: number | null;
  trabajo_id?: string | null;
  candidatos?: CandidatoFeed[] | null;
}

const MENSAJES_POR_CODIGO: Partial<Record<CodigoError, string>> = {
  sesion_requerida: "Tu sesión venció o no se inició. Volvé a abrir la aplicación.",
  carril_ocupado: "Ya hay una tarea corriendo en ese carril. Esperá a que termine.",
  paquete_viejo: "Esa recomendación es de un paquete anterior. Generá un informe nuevo.",
  sin_informe: "Todavía no hay un informe guardado.",
  pin_requerido: "Necesitás ingresar tu PIN para usar las claves guardadas.",
  pin_incorrecto: "El PIN no coincide. Revisalo e intentá de nuevo.",
  demasiados_intentos: "Hiciste demasiados intentos seguidos. Esperá unos segundos.",
  clave_rechazada: "El proveedor rechazó la clave configurada.",
  proveedor_no_disponible: "El proveedor de IA no respondió en este momento.",
  ia_desactivada: "El análisis con IA está apagado en tu configuración.",
};

export class ErrorApi extends Error {
  readonly codigo: CodigoError | "red";
  readonly status: number;
  readonly titulo: string;
  readonly campos?: Record<string, string>;
  readonly reintentarEnS?: number;
  readonly trabajoId?: string;
  readonly candidatos?: CandidatoFeed[];

  constructor(
    codigo: CodigoError | "red",
    status: number,
    titulo: string,
    detalle: string,
    extra?: {
      campos?: Record<string, string>;
      reintentarEnS?: number;
      trabajoId?: string;
      candidatos?: CandidatoFeed[];
    },
  ) {
    super(detalle);
    this.name = "ErrorApi";
    this.codigo = codigo;
    this.status = status;
    this.titulo = titulo;
    this.campos = extra?.campos;
    this.reintentarEnS = extra?.reintentarEnS;
    this.trabajoId = extra?.trabajoId;
    this.candidatos = extra?.candidatos;
  }
}

function esProblema(valor: unknown): valor is Problema {
  if (typeof valor !== "object" || valor === null) return false;
  const v = valor as Record<string, unknown>;
  return (
    typeof v.codigo === "string" &&
    typeof v.title === "string" &&
    typeof v.detail === "string" &&
    typeof v.status === "number"
  );
}

export function aErrorApi(error: unknown, fallbackStatus = 0): ErrorApi {
  if (error instanceof ErrorApi) return error;
  if (esProblema(error)) {
    const detalle = error.detail || MENSAJES_POR_CODIGO[error.codigo] || error.title;
    return new ErrorApi(error.codigo, error.status, error.title, detalle, {
      campos: error.campos ?? undefined,
      reintentarEnS: error.reintentar_en_s ?? undefined,
      trabajoId: error.trabajo_id ?? undefined,
      candidatos: error.candidatos ?? undefined,
    });
  }
  if (error instanceof Error) {
    return new ErrorApi(
      "red",
      fallbackStatus,
      "No pudimos conectar con Inversor",
      error.message || "Revisá si la aplicación sigue abierta y volvé a intentar.",
    );
  }
  return new ErrorApi(
    "red",
    fallbackStatus,
    "Ocurrió un problema inesperado",
    "No pudimos completar la operación. Volvé a intentar.",
  );
}
