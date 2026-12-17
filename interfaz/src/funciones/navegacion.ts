import { TEXTOS } from "../textos";
import type { NombreIcono } from "../ui";

export interface ItemNavegacion {
  id: string;
  ruta: string;
  search?: Record<string, string>;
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
    id: "hubs",
    titulo: "",
    items: [
      {
        id: "decidir",
        ruta: "/decidir",
        etiqueta: TEXTOS.navegacion.items.decidirHoy,
        icono: "Target",
        tituloPagina: "Decidir hoy",
        subtituloPagina: "¿Qué compro con este aporte y por qué?",
      },
      {
        id: "cartera",
        ruta: "/cartera",
        etiqueta: TEXTOS.navegacion.items.miCartera,
        icono: "Wallet",
        tituloPagina: "Mi cartera",
        subtituloPagina: "¿Qué tengo, cuánto me cuesta mantenerlo y qué órdenes cargué?",
      },
      {
        id: "mercados",
        ruta: "/mercados",
        etiqueta: TEXTOS.navegacion.items.mercados,
        icono: "ChartCandlestick",
        tituloPagina: "Mercados",
        subtituloPagina: "¿Cómo está cada mercado hoy?",
      },
      {
        id: "estrategia",
        ruta: "/estrategia",
        etiqueta: TEXTOS.navegacion.items.estrategiaFuturo,
        icono: "Compass",
        tituloPagina: "Estrategia y futuro",
        subtituloPagina: "¿Qué puede pasar y cómo vienen funcionando las reglas y recomendaciones?",
      },
      {
        id: "observatorio",
        ruta: "/observatorio",
        etiqueta: TEXTOS.navegacion.items.observatorioSistema,
        icono: "Radar",
        tituloPagina: "Observatorio y sistema",
        subtituloPagina: "¿Qué está pasando en la economía y está todo sano?",
      },
    ],
  },
];

export const ITEMS_PIE_NAVEGACION: ItemNavegacion[] = [
  {
    id: "configuracion",
    ruta: "/observatorio",
    search: { pestana: "configuracion" },
    etiqueta: TEXTOS.navegacion.items.configuracion,
    icono: "Settings2",
    tituloPagina: "Configuración",
    subtituloPagina: "IA, perfil, fuentes de datos, apariencia y respaldos",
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

const ETIQUETA_PESTANA_HUB: Record<string, Record<string, string>> = {
  "/cartera": {
    tenencias: "Tenencias",
    costos: "Costos",
    ordenes: "Órdenes",
  },
  "/mercados": {
    argentina: "Argentina",
    mundo: "Mundo",
    acciones: "Acciones y CEDEARs",
    bonos: "Bonos en dólares",
    pesos: "Pesos, CER y ON",
    fondos: "Fondos",
  },
  "/estrategia": {
    planes: "Planes",
    proyecciones: "Proyecciones",
    reglas: "Reglas",
    seguimiento: "Seguimiento",
  },
  "/observatorio": {
    hoy: "Hoy",
    vision: "Visión",
    senales: "Señales",
    agenda: "Agenda",
    fuentes: "Fuentes",
    salud: "Salud",
    configuracion: "Configuración",
  },
};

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

export function buscarMetaRuta(
  rutaActual: string,
  busquedaStr = "",
): {
  grupo: string;
  titulo: string;
  subtitulo: string;
  etiqueta: string;
} {
  const params = new URLSearchParams(busquedaStr);
  const pestana = params.get("pestana") ?? "";

  if (rutaActual.startsWith("/decidir/informe")) {
    return {
      grupo: TEXTOS.navegacion.items.decidirHoy,
      titulo: TEXTOS.navegacion.items.informeMes,
      subtitulo: "Versión de lectura completa e imprimible del informe",
      etiqueta: TEXTOS.navegacion.items.informeMes,
    };
  }
  if (rutaActual.startsWith("/estrategia/planes")) {
    return {
      grupo: TEXTOS.navegacion.items.estrategiaFuturo,
      titulo: "Detalle de plan",
      subtitulo: "Parámetros, cartera objetivo y proyecciones del plan",
      etiqueta: "Planes",
    };
  }
  if (rutaActual.startsWith("/sistema/muestrario")) {
    const item = ITEMS_PIE_NAVEGACION.find((i) => i.id === "muestrario");
    return {
      grupo: TEXTOS.navegacion.grupos.sistema,
      titulo: item?.tituloPagina ?? "Muestrario de componentes",
      subtitulo: item?.subtituloPagina ?? "",
      etiqueta: item?.etiqueta ?? TEXTOS.navegacion.items.muestrario,
    };
  }
  if (rutaActual.startsWith("/bienvenida")) {
    return {
      grupo: "",
      titulo: "Bienvenida",
      subtitulo: "Configuración inicial de perfil y entorno",
      etiqueta: "Bienvenida",
    };
  }

  for (const item of GRUPOS_NAVEGACION.flatMap((g) => g.items)) {
    if (rutaActual === item.ruta || rutaActual.startsWith(`${item.ruta}/`)) {
      const subEtiqueta = ETIQUETA_PESTANA_HUB[item.ruta]?.[pestana];
      if (subEtiqueta) {
        return {
          grupo: item.etiqueta,
          titulo: subEtiqueta,
          subtitulo: item.subtituloPagina,
          etiqueta: subEtiqueta,
        };
      }
      return {
        grupo: "",
        titulo: item.tituloPagina,
        subtitulo: item.subtituloPagina,
        etiqueta: item.etiqueta,
      };
    }
  }

  return {
    grupo: "",
    titulo: TEXTOS.navegacion.items.decidirHoy,
    subtitulo: "Qué comprar hoy, con cuánto y por qué",
    etiqueta: TEXTOS.navegacion.items.decidirHoy,
  };
}
