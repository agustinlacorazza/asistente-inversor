import { useQuery } from "@tanstack/react-query";
import {
  createRootRoute,
  createRoute,
  createRouter,
  Navigate,
  useParams,
} from "@tanstack/react-router";
import { lazy, Suspense, type ReactNode } from "react";
import { z } from "zod";
import { api, extraerDatos } from "../api/cliente";
import { Esqueleto, EstadoVacio } from "../ui";
import { MarcoAplicacion } from "./__raiz";

z.config({ jitless: true });

const DecidirHubLazy = lazy(() => import("../pantallas/hubs/DecidirHub"));
const CarteraHubLazy = lazy(() => import("../pantallas/hubs/CarteraHub"));
const MercadosHubLazy = lazy(() => import("../pantallas/hubs/MercadosHub"));
const EstrategiaHubLazy = lazy(() => import("../pantallas/hubs/EstrategiaHub"));
const ObservatorioHubLazy = lazy(() => import("../pantallas/hubs/ObservatorioSistemaHub"));
const InformeMesLazy = lazy(() => import("../pantallas/InformeMes"));
const PlanesLazy = lazy(() => import("../pantallas/Planes"));
const BienvenidaLazy = lazy(() => import("../pantallas/Bienvenida"));
const MuestrarioLazy = lazy(() => import("./Muestrario"));

const esquemaBuscarDecidir = z.object({
  panel: z.literal("informe").optional().catch(undefined),
});

const esquemaBuscarCartera = z.object({
  pestana: z.enum(["tenencias", "costos", "ordenes"]).optional().catch("tenencias"),
});

const esquemaBuscarMercados = z.object({
  pestana: z
    .enum(["argentina", "mundo", "acciones", "bonos", "pesos", "fondos"])
    .optional()
    .catch("argentina"),
});

const esquemaBuscarEstrategia = z.object({
  pestana: z.enum(["planes", "proyecciones", "reglas", "seguimiento"]).optional().catch("planes"),
  corrida: z.coerce.number().int().positive().optional().catch(undefined),
});

const esquemaBuscarObservatorio = z.object({
  pestana: z
    .enum(["hoy", "vision", "senales", "estudio", "agenda", "fuentes", "salud", "configuracion"])
    .optional()
    .catch("hoy"),
  seccion: z.string().optional().catch(undefined),
  trabajo: z.string().optional().catch(undefined),
});

function ConSuspense({ children }: { children: ReactNode }) {
  return <Suspense fallback={<Esqueleto className="h-64 w-full" />}>{children}</Suspense>;
}

function MuestrarioCondicional() {
  const { data, isLoading } = useQuery({
    queryKey: ["salud"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/salud")),
    staleTime: 60_000,
    retry: false,
  });

  if (isLoading) {
    return <Esqueleto className="h-40 w-full" />;
  }
  if (!data?.depurar) {
    return (
      <EstadoVacio
        icono="LockKeyhole"
        titulo="Vista de depuración desactivada"
        descripcion="El muestrario solo está disponible cuando iniciás la aplicación en modo de depuración."
      />
    );
  }
  return (
    <ConSuspense>
      <MuestrarioLazy />
    </ConSuspense>
  );
}

function RedirigirInformeCorrida() {
  const { corrida } = useParams({ strict: false }) as { corrida: string };
  return <Navigate to="/decidir/informe/$corrida" params={{ corrida }} replace />;
}

function RedirigirActividadTrabajo() {
  const { trabajo } = useParams({ strict: false }) as { trabajo: string };
  return (
    <Navigate
      to="/observatorio"
      search={{ pestana: "salud", seccion: "trabajos", trabajo }}
      replace
    />
  );
}

function RedirigirPlanesId() {
  const { id } = useParams({ strict: false }) as { id: string };
  return <Navigate to="/estrategia/planes/$id" params={{ id }} replace />;
}

function RedirigirHistorialCorrida() {
  const { corrida } = useParams({ strict: false }) as { corrida: string };
  const n = Number(corrida);
  return (
    <Navigate
      to="/estrategia"
      search={{ pestana: "seguimiento", corrida: Number.isFinite(n) && n > 0 ? n : undefined }}
      replace
    />
  );
}

function RedirigirSistemaSeccion() {
  const { seccion } = useParams({ strict: false }) as { seccion: string };
  return <Navigate to="/observatorio" search={{ pestana: "configuracion", seccion }} replace />;
}

const rutaRaiz = createRootRoute({
  component: MarcoAplicacion,
});

const rutasPantalla = [
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/",
    component: () => <Navigate to="/decidir" replace />,
  }),
  // 5 hubs v4
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/decidir",
    validateSearch: (search) => esquemaBuscarDecidir.parse(search),
    component: () => (
      <ConSuspense>
        <DecidirHubLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/decidir/informe/$corrida",
    component: () => (
      <ConSuspense>
        <InformeMesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/cartera",
    validateSearch: (search) => esquemaBuscarCartera.parse(search),
    component: () => (
      <ConSuspense>
        <CarteraHubLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/mercados",
    validateSearch: (search) => esquemaBuscarMercados.parse(search),
    component: () => (
      <ConSuspense>
        <MercadosHubLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/estrategia",
    validateSearch: (search) => esquemaBuscarEstrategia.parse(search),
    component: () => (
      <ConSuspense>
        <EstrategiaHubLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/estrategia/planes/$id",
    component: () => (
      <ConSuspense>
        <PlanesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/observatorio",
    validateSearch: (search) => esquemaBuscarObservatorio.parse(search),
    component: () => (
      <ConSuspense>
        <ObservatorioHubLazy />
      </ConSuspense>
    ),
  }),
  // Vistas especiales
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema/muestrario",
    component: MuestrarioCondicional,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/bienvenida",
    component: () => (
      <ConSuspense>
        <BienvenidaLazy />
      </ConSuspense>
    ),
  }),
  // Redirecciones obligatorias v3 -> v4
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/mes",
    component: () => <Navigate to="/decidir" replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/informe",
    component: () => <Navigate to="/decidir" search={{ panel: "informe" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/informe/$corrida",
    component: RedirigirInformeCorrida,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/actividad",
    component: () => (
      <Navigate to="/observatorio" search={{ pestana: "salud", seccion: "trabajos" }} replace />
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/actividad/$trabajo",
    component: RedirigirActividadTrabajo,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/costos",
    component: () => <Navigate to="/cartera" search={{ pestana: "costos" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/argentina",
    component: () => <Navigate to="/mercados" search={{ pestana: "argentina" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/mundo",
    component: () => <Navigate to="/mercados" search={{ pestana: "mundo" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/acciones",
    component: () => <Navigate to="/mercados" search={{ pestana: "acciones" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/bonos",
    component: () => <Navigate to="/mercados" search={{ pestana: "bonos" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/pesos",
    component: () => <Navigate to="/mercados" search={{ pestana: "pesos" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/fondos",
    component: () => <Navigate to="/mercados" search={{ pestana: "fondos" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/planes",
    component: () => <Navigate to="/estrategia" search={{ pestana: "planes" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/planes/$id",
    component: RedirigirPlanesId,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/proyecciones",
    component: () => <Navigate to="/estrategia" search={{ pestana: "proyecciones" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/estrategias",
    component: () => <Navigate to="/estrategia" search={{ pestana: "reglas" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/historial",
    component: () => <Navigate to="/estrategia" search={{ pestana: "seguimiento" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/historial/$corrida",
    component: RedirigirHistorialCorrida,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema",
    component: () => <Navigate to="/observatorio" search={{ pestana: "configuracion" }} replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema/$seccion",
    component: RedirigirSistemaSeccion,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/registros",
    component: () => (
      <Navigate to="/observatorio" search={{ pestana: "salud", seccion: "registros" }} replace />
    ),
  }),
];

const arbolRutas = rutaRaiz.addChildren(rutasPantalla);

export const enrutador = createRouter({
  routeTree: arbolRutas,
  defaultPreload: "intent",
});

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof enrutador;
  }
}
