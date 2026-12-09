import { useQuery } from "@tanstack/react-query";
import { createRootRoute, createRoute, createRouter, Navigate } from "@tanstack/react-router";
import { lazy, Suspense } from "react";
import { api, extraerDatos } from "../api/cliente";
import { Esqueleto, EstadoVacio } from "../ui";
import { MarcoAplicacion } from "./__raiz";
import { EnConstruccion } from "./EnConstruccion";

const MuestrarioLazy = lazy(() => import("./Muestrario"));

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
    <Suspense fallback={<Esqueleto className="h-40 w-full" />}>
      <MuestrarioLazy />
    </Suspense>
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
    component: () => <EnConstruccion nombre="Este mes" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/informe",
    component: () => <EnConstruccion nombre="Informe del mes" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/informe/$corrida",
    component: () => <EnConstruccion nombre="Informe de corrida" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/actividad",
    component: () => <EnConstruccion nombre="Actividad" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/actividad/$trabajo",
    component: () => <EnConstruccion nombre="Detalle de actividad" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/costos",
    component: () => <EnConstruccion nombre="Costos y brokers" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/argentina",
    component: () => <EnConstruccion nombre="Argentina" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/mundo",
    component: () => <EnConstruccion nombre="Mundo" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/acciones",
    component: () => <EnConstruccion nombre="Acciones y CEDEARs" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/bonos",
    component: () => <EnConstruccion nombre="Bonos soberanos" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/pesos",
    component: () => <EnConstruccion nombre="Pesos y tasas" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/fondos",
    component: () => <EnConstruccion nombre="Fondos" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/planes",
    component: () => <EnConstruccion nombre="Planes 3 y 6 meses" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/planes/$id",
    component: () => <EnConstruccion nombre="Detalle del plan" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/proyecciones",
    component: () => <EnConstruccion nombre="Proyecciones" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/estrategias",
    component: () => <EnConstruccion nombre="Reglas y pruebas" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/historial",
    component: () => <EnConstruccion nombre="Historial" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/historial/$corrida",
    component: () => <EnConstruccion nombre="Detalle de corrida" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/cartera",
    component: () => <EnConstruccion nombre="Tenencias" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema",
    component: () => <EnConstruccion nombre="Configuración" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema/muestrario",
    component: MuestrarioCondicional,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/sistema/$seccion",
    component: () => <EnConstruccion nombre="Configuración" />,
  }),
  createRoute({
    getParentRoute: () => rutaRaiz,
    path: "/bienvenida",
    component: () => <EnConstruccion nombre="Bienvenida" />,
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
