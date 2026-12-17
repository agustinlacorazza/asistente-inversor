import { TEXTOS } from "../textos";
import type { NombreIcono } from "../ui";

export interface ItemNavegacion {
  id: string;
  ruta: string;
  etiqueta: string;
  icono: NombreIcono;
  tituloPagina: string;
  subtituloPagina: string;
  soloDepuracion?: boolean;
}

export interface GrupoNavegacion {
  id: string;
  titulo: string;
  items: ItemNavegacion[];
}

export const GRUPOS_NAVEGACION: GrupoNavegacion[] = [
  {
    id: "principal",
    titulo: "",
    items: [
      {
        id: "mes",
        ruta: "/mes",
        etiqueta: TEXTOS.navegacion.items.inicioMes,
        icono: "CalendarCheck",
        tituloPagina: "Resumen actual",
        subtituloPagina: "Resumen operativo, cobertura y decisiones actuales a demanda",
      },
      {
        id: "informe",
        ruta: "/informe",
        etiqueta: TEXTOS.navegacion.items.informeMes,
        icono: "FileText",
        tituloPagina: "Informe completo",
        subtituloPagina: "Lectura completa y explicaciones de la IA a demanda",
      },
      {
        id: "actividad",
        ruta: "/actividad",
        etiqueta: TEXTOS.navegacion.items.actividad,
        icono: "Activity",
        tituloPagina: "Actividad",
        subtituloPagina: "Corridas en curso, pasos y tiempos",
      },
    ],
  },
  {
    id: "mercados",
    titulo: TEXTOS.navegacion.grupos.mercados,
    items: [
      {
        id: "argentina",
        ruta: "/argentina",
        etiqueta: TEXTOS.navegacion.items.argentina,
        icono: "Landmark",
        tituloPagina: "Argentina",
        subtituloPagina: "Dólares financieros, tasas BCRA e inflación",
      },
      {
        id: "mundo",
        ruta: "/mundo",
        etiqueta: TEXTOS.navegacion.items.mundo,
        icono: "Globe",
        tituloPagina: "Mundo",
        subtituloPagina: "Mercados internacionales, tasas y commodities",
      },
      {
        id: "acciones",
        ruta: "/acciones",
        etiqueta: TEXTOS.navegacion.items.acciones,
        icono: "ChartCandlestick",
        tituloPagina: "Acciones y CEDEARs",
        subtituloPagina: "Panel líder y activos locales y del exterior",
      },
      {
        id: "bonos",
        ruta: "/bonos",
        etiqueta: TEXTOS.navegacion.items.bonos,
        icono: "ScrollText",
        tituloPagina: "Bonos soberanos",
        subtituloPagina: "Curva, TIR, paridad y próximos pagos",
      },
      {
        id: "pesos",
        ruta: "/pesos",
        etiqueta: TEXTOS.navegacion.items.pesos,
        icono: "Banknote",
        tituloPagina: "Pesos y tasas",
        subtituloPagina: "Lecaps, Boncaps y plazos en moneda local",
      },
      {
        id: "fondos",
        ruta: "/fondos",
        etiqueta: TEXTOS.navegacion.items.fondos,
        icono: "Layers",
        tituloPagina: "Fondos",
        subtituloPagina: "Fondos comunes de inversión según tu perfil",
      },
    ],
  },
  {
    id: "analisis",
    titulo: TEXTOS.navegacion.grupos.analisis,
    items: [
      {
        id: "observatorio",
        ruta: "/observatorio",
        etiqueta: TEXTOS.navegacion.items.observatorio,
        icono: "Newspaper",
        tituloPagina: "Observatorio económico",
        subtituloPagina: "Noticias, lectura de la IA, escenarios y señales",
      },
      {
        id: "planes",
        ruta: "/planes",
        etiqueta: TEXTOS.navegacion.items.planes,
        icono: "Route",
        tituloPagina: "Planes 3 y 6 meses",
        subtituloPagina: "Objetivos y seguimiento de mediano plazo",
      },
      {
        id: "proyecciones",
        ruta: "/proyecciones",
        etiqueta: TEXTOS.navegacion.items.proyecciones,
        icono: "ChartSpline",
        tituloPagina: "Proyecciones",
        subtituloPagina: "Escenarios y bandas para tu horizonte",
      },
      {
        id: "estrategias",
        ruta: "/estrategias",
        etiqueta: TEXTOS.navegacion.items.reglasPruebas,
        icono: "FlaskConical",
        tituloPagina: "Reglas y pruebas",
        subtituloPagina: "Pruebas históricas antes de habilitar una regla",
      },
      {
        id: "historial",
        ruta: "/historial",
        etiqueta: TEXTOS.navegacion.items.historial,
        icono: "History",
        tituloPagina: "Historial",
        subtituloPagina: "Corridas guardadas y decisiones anteriores",
      },
    ],
  },
  {
    id: "mi-cartera",
    titulo: TEXTOS.navegacion.grupos.miCartera,
    items: [
      {
        id: "cartera",
        ruta: "/cartera",
        etiqueta: TEXTOS.navegacion.items.tenencias,
        icono: "Briefcase",
        tituloPagina: "Tenencias",
        subtituloPagina: "Posiciones reales y balanceo con aporte nuevo",
      },
      {
        id: "costos",
        ruta: "/costos",
        etiqueta: TEXTOS.navegacion.items.costosBrokers,
        icono: "Receipt",
        tituloPagina: "Costos y brokers",
        subtituloPagina: "Derechos de mercado, comisiones y gastos estimados",
      },
    ],
  },
];

export const ITEMS_PIE_NAVEGACION: ItemNavegacion[] = [
  {
    id: "sistema",
    ruta: "/sistema",
    etiqueta: TEXTOS.navegacion.items.configuracion,
    icono: "Settings2",
    tituloPagina: "Configuración",
    subtituloPagina: "IA, perfil, actualizaciones y diagnóstico",
  },
  {
    id: "registros",
    ruta: "/registros",
    etiqueta: TEXTOS.navegacion.items.registros,
    icono: "ScrollText",
    tituloPagina: "Registros",
    subtituloPagina: "Registro técnico en vivo con redacción automática",
  },
  {
    id: "muestrario",
    ruta: "/sistema/muestrario",
    etiqueta: TEXTOS.navegacion.items.muestrario,
    icono: "LayoutDashboard",
    tituloPagina: "Muestrario de componentes",
    subtituloPagina: "Vista interna de verificación de diseño y accesibilidad",
    soloDepuracion: true,
  },
];

export function todosLosItemsNavegacion(): Array<ItemNavegacion & { grupoTitulo: string }> {
  const principales = GRUPOS_NAVEGACION.flatMap((g) =>
    g.items.map((item) => ({ ...item, grupoTitulo: g.titulo || TEXTOS.paleta.grupoIrA })),
  );
  const pie = ITEMS_PIE_NAVEGACION.map((item) => ({
    ...item,
    grupoTitulo: TEXTOS.navegacion.grupos.sistema,
  }));
  return [...principales, ...pie];
}

export function buscarMetaRuta(rutaActual: string): {
  grupo: string;
  titulo: string;
  subtitulo: string;
  etiqueta: string;
} {
  for (const item of ITEMS_PIE_NAVEGACION) {
    if (
      rutaActual === item.ruta ||
      (item.ruta !== "/" &&
        rutaActual.startsWith(`${item.ruta}/`) &&
        !(item.ruta === "/sistema" && rutaActual.startsWith("/sistema/muestrario")))
    ) {
      return {
        grupo: TEXTOS.navegacion.grupos.sistema,
        titulo: item.tituloPagina,
        subtitulo: item.subtituloPagina,
        etiqueta: item.etiqueta,
      };
    }
  }
  for (const grupo of GRUPOS_NAVEGACION) {
    for (const item of grupo.items) {
      if (
        rutaActual === item.ruta ||
        (item.ruta !== "/" && rutaActual.startsWith(`${item.ruta}/`))
      ) {
        return {
          grupo: grupo.titulo,
          titulo: item.tituloPagina,
          subtitulo: item.subtituloPagina,
          etiqueta: item.etiqueta,
        };
      }
    }
  }
  if (rutaActual.startsWith("/bienvenida")) {
    return {
      grupo: "",
      titulo: "Bienvenida",
      subtitulo: "Configuración inicial de perfil y entorno",
      etiqueta: "Bienvenida",
    };
  }
  return {
    grupo: "",
    titulo: TEXTOS.navegacion.items.inicioMes,
    subtitulo: TEXTOS.app.subtitulo,
    etiqueta: TEXTOS.navegacion.items.inicioMes,
  };
}
