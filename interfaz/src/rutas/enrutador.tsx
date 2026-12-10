import { useQuery } from "@tanstack/react-query";
import { createRootRoute, createRoute, createRouter, Navigate } from "@tanstack/react-router";
import { lazy, Suspense, type ReactNode } from "react";
import { api, extraerDatos } from "../api/cliente";
import { Esqueleto, EstadoVacio } from "../ui";
import { MarcoAplicacion } from "./__raiz";

const EsteMesLazy = lazy(() => import("../pantallas/EsteMes"));
const InformeMesLazy = lazy(() => import("../pantallas/InformeMes"));
const ActividadLazy = lazy(() => import("../pantallas/Actividad"));
const CostosBrokersLazy = lazy(() => import("../pantallas/CostosBrokers"));
const RegionLazy = lazy(() => import("../pantallas/ArgentinaMundo"));
const AccionesLazy = lazy(() => import("../pantallas/Acciones"));
const BonosLazy = lazy(() => import("../pantallas/Bonos"));
const PesosLazy = lazy(() => import("../pantallas/Pesos"));
const FondosLazy = lazy(() => import("../pantallas/Fondos"));
const ObservatorioLazy = lazy(() => import("../pantallas/Observatorio"));
const PlanesLazy = lazy(() => import("../pantallas/Planes"));
const ProyeccionesLazy = lazy(() => import("../pantallas/Proyecciones"));
const EstrategiasLazy = lazy(() => import("../pantallas/Estrategias"));
const HistorialLazy = lazy(() => import("../pantallas/Historial"));
const CarteraLazy = lazy(() => import("../pantallas/Cartera"));
const SistemaLazy = lazy(() => import("../pantallas/sistema/Sistema"));
const RegistrosLazy = lazy(() => import("../pantallas/Registros"));
const BienvenidaLazy = lazy(() => import("../pantallas/Bienvenida"));
const MuestrarioLazy = lazy(() => import("./Muestrario"));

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

const rutaRaiz = createRootRoute({
  component: MarcoAplicacion,
});

const rutasPantalla = [
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/",
    component: () => <Navigate to="/mes" replace />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/mes",
    component: () => (
      <ConSuspense>
        <EsteMesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/informe",
    component: () => (
      <ConSuspense>
        <InformeMesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/informe/$corrida",
    component: () => (
      <ConSuspense>
        <InformeMesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/actividad",
    component: () => (
      <ConSuspense>
        <ActividadLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/actividad/$trabajo",
    component: () => (
      <ConSuspense>
        <ActividadLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/costos",
    component: () => (
      <ConSuspense>
        <CostosBrokersLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/argentina",
    component: () => (
      <ConSuspense>
        <RegionLazy region="argentina" />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/mundo",
    component: () => (
      <ConSuspense>
        <RegionLazy region="mundo" />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/acciones",
    component: () => (
      <ConSuspense>
        <AccionesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/bonos",
    component: () => (
      <ConSuspense>
        <BonosLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/pesos",
    component: () => (
      <ConSuspense>
        <PesosLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/fondos",
    component: () => (
      <ConSuspense>
        <FondosLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/observatorio",
    component: () => (
      <ConSuspense>
        <ObservatorioLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/planes",
    component: () => (
      <ConSuspense>
        <PlanesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/planes/$id",
    component: () => (
      <ConSuspense>
        <PlanesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/proyecciones",
    component: () => (
      <ConSuspense>
        <ProyeccionesLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/estrategias",
    component: () => (
      <ConSuspense>
        <EstrategiasLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/historial",
    component: () => (
      <ConSuspense>
        <HistorialLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/historial/$corrida",
    component: () => (
      <ConSuspense>
        <HistorialLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/cartera",
    component: () => (
      <ConSuspense>
        <CarteraLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema",
    component: () => (
      <ConSuspense>
        <SistemaLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/registros",
    component: () => (
      <ConSuspense>
        <RegistrosLazy />
      </ConSuspense>
    ),
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema/muestrario",
    component: MuestrarioCondicional,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema/$seccion",
    component: () => (
      <ConSuspense>
        <SistemaLazy />
      </ConSuspense>
    ),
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
