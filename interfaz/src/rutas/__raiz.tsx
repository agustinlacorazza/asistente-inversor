import { useQuery } from "@tanstack/react-query";
import { Link, Outlet, useNavigate, useRouterState } from "@tanstack/react-router";
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { AvisoActualizacion, AvisoLegalGate, FrescuraDatos, TarjetaProgreso } from "../dominio";
import { useActualizacionEstado, useUltimoInforme } from "../funciones/informe";
import {
  buscarMetaRuta,
  GRUPOS_NAVEGACION,
  ITEMS_PIE_NAVEGACION,
  todosLosItemsNavegacion,
} from "../funciones/navegacion";
import {
  aplicarPreferenciasIniciales,
  guardarPreferencia,
  type TemaPreferencia,
} from "../funciones/preferencias";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import { TEXTOS } from "../textos";
import {
  BotonIcono,
  cn,
  ContenedorAvisos,
  EncabezadoPagina,
  Globo,
  Icono,
  PaletaComandos,
  PanelLateral,
  type ComandoItem,
} from "../ui";

const prefsIniciales = aplicarPreferenciasIniciales();
const CLAVE_BARRA_LATERAL = "inversor.barraLateral";
const PanelGenerarInformeLazy = lazy(() =>
  import("../pantallas/PanelGenerarInforme").then((m) => ({ default: m.PanelGenerarInforme })),
);

// Las rutas se irán quitando de este fallback a medida que adopten su propio EncabezadoPagina en Fase 3.
const RUTAS_CON_ENCABEZADO_PROPIO = new Set<string>([]);

function leerBarraColapsadaInicial(): boolean {
  try {
    const guardada = window.localStorage.getItem(CLAVE_BARRA_LATERAL);
    if (guardada === "colapsada") return true;
    if (guardada === "expandida") return false;
    return window.innerWidth >= 1024 && window.innerWidth < 1200;
  } catch {
    return false;
  }
}

function esCampoEditable(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  const tag = target.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable;
}

export function MarcoAplicacion() {
  const navegar = useNavigate();
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const [colapsada, setColapsada] = useState<boolean>(leerBarraColapsadaInicial);
  const [menuMovil, setMenuMovil] = useState(false);
  const [paletaAbierta, setPaletaAbierta] = useState(false);
  const [avisosAbiertos, setAvisosAbiertos] = useState(false);
  const [generarAbierto, setGenerarAbierto] = useState(false);
  const [tema, setTema] = useState<TemaPreferencia>(prefsIniciales.tema);
  const secuenciaGDesdeRef = useRef<number>(0);

  const saludQuery = useQuery({
    queryKey: ["salud"],
    queryFn: async () => extraerDatos(await api.GET("/api/v1/salud")),
    staleTime: 60_000,
    retry: false,
  });
  const actQuery = useActualizacionEstado();
  const ultimoQuery = useUltimoInforme();
  const { estado: estadoTrabajo, cancelarTrabajo } = useTrabajoEnCurso();

  const esDepuracion = Boolean(saludQuery.data?.depurar);
  const esBienvenida = pathname.startsWith("/bienvenida");
  const meta = buscarMetaRuta(pathname);

  const alternarColapso = useCallback(() => {
    setColapsada((prev) => {
      const siguiente = !prev;
      try {
        window.localStorage.setItem(CLAVE_BARRA_LATERAL, siguiente ? "colapsada" : "expandida");
      } catch {
        // Almacenamiento local no disponible
      }
      return siguiente;
    });
  }, []);

  useEffect(() => {
    const manejarTeclado = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || esCampoEditable(e.target)) return;
      const ahora = Date.now();
      const tecla = e.key.toLowerCase();

      if (e.key === "[" && !esBienvenida) {
        e.preventDefault();
        alternarColapso();
        return;
      }

      if (secuenciaGDesdeRef.current && ahora - secuenciaGDesdeRef.current <= 800) {
        secuenciaGDesdeRef.current = 0;
        if (tecla === "r") {
          e.preventDefault();
          void navegar({ to: "/mes" });
          return;
        }
        if (tecla === "o") {
          e.preventDefault();
          void navegar({ to: "/observatorio" });
          return;
        }
      }

      if (tecla === "g") {
        secuenciaGDesdeRef.current = ahora;
        return;
      }

      if (tecla === "n" && !estadoTrabajo?.enCurso) {
        e.preventDefault();
        setGenerarAbierto(true);
      }
    };

    window.addEventListener("keydown", manejarTeclado);
    return () => window.removeEventListener("keydown", manejarTeclado);
  }, [alternarColapso, esBienvenida, estadoTrabajo?.enCurso, navegar]);

  const comandos: ComandoItem[] = useMemo(() => {
    const rutas = todosLosItemsNavegacion()
      .filter((item) => !item.soloDepuracion || esDepuracion)
      .map((item) => ({
        id: item.id,
        etiqueta: item.etiqueta,
        grupo: item.grupoTitulo,
        icono: item.icono,
        alEjecutar: () => {
          void navegar({ to: item.ruta });
        },
      }));

    const acciones: ComandoItem[] = [
      {
        id: "accion-generar",
        etiqueta: TEXTOS.resumen.generarInforme,
        grupo: TEXTOS.paleta.grupoAcciones,
        icono: "RefreshCw",
        deshabilitado: Boolean(estadoTrabajo?.enCurso),
        alEjecutar: () => {
          setGenerarAbierto(true);
        },
      },
      {
        id: "accion-tema",
        etiqueta: TEXTOS.paleta.cambiarTema,
        grupo: TEXTOS.paleta.grupoAcciones,
        icono: "SunMoon",
        alEjecutar: () => {
          const siguiente: TemaPreferencia =
            tema === "claro" ? "oscuro" : tema === "oscuro" ? "sistema" : "claro";
          setTema(siguiente);
          void guardarPreferencia("tema", siguiente);
        },
      },
      {
        id: "accion-barra",
        etiqueta: colapsada ? TEXTOS.navegacion.expandirMenu : TEXTOS.navegacion.colapsarMenu,
        grupo: TEXTOS.paleta.grupoAcciones,
        icono: colapsada ? "PanelLeftOpen" : "PanelLeftClose",
        alEjecutar: alternarColapso,
      },
    ];

    return [...rutas, ...acciones];
  }, [alternarColapso, colapsada, esDepuracion, estadoTrabajo?.enCurso, navegar, tema]);

  const rotarTema = () => {
    const siguiente: TemaPreferencia =
      tema === "claro" ? "oscuro" : tema === "oscuro" ? "sistema" : "claro";
    setTema(siguiente);
    void guardarPreferencia("tema", siguiente);
  };

  const etiquetaTema =
    tema === "claro"
      ? TEXTOS.navegacion.temaClaro
      : tema === "oscuro"
        ? TEXTOS.navegacion.temaOscuro
        : TEXTOS.navegacion.temaSistema;

  const esItemActivo = (rutaItem: string) =>
    pathname === rutaItem ||
    (rutaItem !== "/" &&
      pathname.startsWith(`${rutaItem}/`) &&
      !(rutaItem === "/sistema" && pathname.startsWith("/sistema/muestrario"))) ||
    (pathname === "/" && rutaItem === "/mes");

  const renderEnlaceNav = (
    item: (typeof GRUPOS_NAVEGACION)[number]["items"][number],
    barraColapsada: boolean,
  ) => {
    const activo = esItemActivo(item.ruta);
    const enlace = (
      <Link
        key={item.id}
        to={item.ruta}
        onClick={() => setMenuMovil(false)}
        aria-current={activo ? "page" : undefined}
        aria-label={barraColapsada ? item.etiqueta : undefined}
        className={cn(
          "flex h-8 items-center rounded-[var(--radio-md)] text-[length:var(--texto-cuerpo-sm)] leading-[20px] no-underline transition-colors duration-[var(--dur-rapida)]",
          barraColapsada ? "mx-auto w-8 justify-center px-0" : "gap-2.5 px-2.5",
          activo
            ? "bg-elevado font-medium text-texto"
            : "text-texto-2 hover:bg-elevado hover:text-texto",
        )}
      >
        <Icono
          nombre={item.icono}
          size={16}
          className={cn("shrink-0", activo ? "text-acento" : "text-texto-3")}
        />
        {!barraColapsada ? <span className="truncate">{item.etiqueta}</span> : null}
      </Link>
    );

    if (barraColapsada) {
      return (
        <Globo key={item.id} contenido={item.etiqueta} lado="right" delayDuration={300}>
          {enlace}
        </Globo>
      );
    }
    return enlace;
  };

  const renderNavegacion = (barraColapsada: boolean) => {
    const pieVisibles = ITEMS_PIE_NAVEGACION.filter((it) => !it.soloDepuracion || esDepuracion);
    const versionApp = saludQuery.data?.version;

    return (
      <>
        <nav
          aria-label={TEXTOS.navegacion.menuPrincipal}
          className="flex flex-1 flex-col gap-1 overflow-y-auto p-2"
        >
          {GRUPOS_NAVEGACION.map((grupo, indice) => {
            const visibles = grupo.items.filter((it) => !it.soloDepuracion || esDepuracion);
            if (visibles.length === 0) return null;
            return (
              <div key={grupo.id} className="flex flex-col gap-1">
                {grupo.titulo && !barraColapsada ? (
                  <span className="px-2.5 pt-4 pb-1 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-3">
                    {grupo.titulo}
                  </span>
                ) : barraColapsada && indice > 0 ? (
                  <span aria-hidden="true" className="mx-auto my-2 h-px w-4 bg-borde" />
                ) : null}
                {visibles.map((item) => renderEnlaceNav(item, barraColapsada))}
              </div>
            );
          })}
        </nav>

        <div className="border-t border-borde p-2">
          <div className="flex flex-col gap-1">
            {pieVisibles.map((item) => renderEnlaceNav(item, barraColapsada))}
          </div>
          <div
            className={cn(
              "mt-2 flex items-center text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3",
              barraColapsada ? "flex-col gap-1" : "justify-between px-2.5",
            )}
          >
            {!barraColapsada && versionApp ? <span>{`v${versionApp}`}</span> : <span />}
            <Globo contenido={etiquetaTema} lado="right" delayDuration={300}>
              <BotonIcono
                icono="SunMoon"
                etiqueta={etiquetaTema}
                className="h-7 w-7"
                onClick={rotarTema}
              />
            </Globo>
          </div>
        </div>
      </>
    );
  };

  const act = actQuery.data;
  const avisosLista = ultimoQuery.data?.avisos ?? [];
  const mostrarEncabezadoFallback = !RUTAS_CON_ENCABEZADO_PROPIO.has(pathname);

  return (
    <div
      className={cn(
        "grid min-h-screen grid-cols-1 bg-plano text-texto transition-[grid-template-columns] duration-[var(--dur-panel)] ease-[var(--curva-salida)]",
        !esBienvenida &&
          (colapsada ? "md:grid-cols-[56px_minmax(0,1fr)]" : "md:grid-cols-[232px_minmax(0,1fr)]"),
      )}
    >
      <a href="#contenido-principal" className="saltar-contenido">
        {TEXTOS.app.saltarContenido}
      </a>

      {!esBienvenida ? (
        <aside className="hidden md:sticky md:top-0 md:flex md:h-screen flex-col border-r border-borde bg-superficie">
          <div
            className={cn(
              "flex h-12 shrink-0 items-center border-b border-borde px-3",
              colapsada ? "justify-center" : "justify-between",
            )}
          >
            {!colapsada ? (
              <Link
                to="/mes"
                className="flex items-center gap-2 text-[length:var(--texto-cuerpo)] leading-[20px] font-semibold text-texto no-underline"
              >
                <img src="/iconos/inversor.svg" alt="" className="h-5 w-5 shrink-0" />
                <span>{TEXTOS.app.nombre}</span>
              </Link>
            ) : null}
            <Globo
              contenido={
                colapsada ? TEXTOS.navegacion.expandirMenu : TEXTOS.navegacion.colapsarMenu
              }
              lado="right"
              delayDuration={300}
            >
              <BotonIcono
                icono={colapsada ? "PanelLeftOpen" : "PanelLeftClose"}
                etiqueta={
                  colapsada ? TEXTOS.navegacion.expandirMenu : TEXTOS.navegacion.colapsarMenu
                }
                className="h-7 w-7"
                onClick={alternarColapso}
              />
            </Globo>
          </div>
          {renderNavegacion(colapsada)}
        </aside>
      ) : null}

      {menuMovil && !esBienvenida ? (
        <div className="fixed inset-0 z-[var(--z-panel)] flex md:hidden">
          <div className="anim-panel-izq flex w-[264px] flex-col border-r border-borde-fuerte bg-elevado shadow-[var(--sombra-flotante)]">
            <div className="flex h-12 items-center justify-between border-b border-borde px-3">
              <span className="flex items-center gap-2 text-[length:var(--texto-cuerpo)] leading-[20px] font-semibold text-texto">
                <img src="/iconos/inversor.svg" alt="" className="h-5 w-5 shrink-0" />
                <span>{TEXTOS.app.nombre}</span>
              </span>
              <BotonIcono
                icono="X"
                etiqueta={TEXTOS.estados.cerrar}
                className="h-7 w-7"
                onClick={() => setMenuMovil(false)}
              />
            </div>
            {renderNavegacion(false)}
          </div>
          <button
            type="button"
            aria-label={TEXTOS.estados.cerrar}
            className="flex-1 border-0 bg-[var(--scrim)]"
            onClick={() => setMenuMovil(false)}
          />
        </div>
      ) : null}

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-[var(--z-cabecera)] flex h-12 shrink-0 items-center justify-between gap-3 border-b border-borde bg-plano px-4 md:px-6 xl:px-8">
          <div className="flex min-w-0 items-center gap-2">
            {!esBienvenida ? (
              <BotonIcono
                icono="Menu"
                etiqueta={TEXTOS.navegacion.abrirMenu}
                className="h-7 w-7 md:hidden"
                onClick={() => setMenuMovil(true)}
              />
            ) : null}
            <nav
              aria-label={TEXTOS.navegacion.rutaLabel}
              className="flex min-w-0 items-center text-[length:var(--texto-cuerpo-sm)] leading-[20px]"
            >
              {meta.grupo && meta.etiqueta !== TEXTOS.navegacion.items.inicioMes ? (
                <>
                  <span className="truncate text-texto-3">{meta.grupo}</span>
                  <span aria-hidden="true" className="mx-1.5 text-texto-3">
                    /
                  </span>
                </>
              ) : null}
              <span className="truncate font-medium text-texto-2">{meta.etiqueta}</span>
            </nav>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            {estadoTrabajo?.enCurso ? (
              <Link
                to="/actividad/$trabajo"
                params={{ trabajo: estadoTrabajo.trabajoId }}
                className="inline-flex h-6 items-center gap-1.5 rounded-[var(--radio-sm)] border border-info-borde bg-info-fondo px-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-info no-underline"
              >
                <span
                  aria-hidden="true"
                  className="anim-pulso-estado h-1.5 w-1.5 rounded-full bg-info"
                />
                <span>{`${estadoTrabajo.titulo} · ${estadoTrabajo.hechos} de ${estadoTrabajo.total}`}</span>
              </Link>
            ) : null}

            {!esBienvenida ? (
              <FrescuraDatos
                fecha={ultimoQuery.data?.fecha}
                avisosCount={avisosLista.length}
                alAbrirAvisos={() => setAvisosAbiertos(true)}
              />
            ) : null}

            <button
              type="button"
              onClick={() => setPaletaAbierta(true)}
              className="hidden lg:inline-flex h-7 min-w-[240px] items-center justify-between gap-2 rounded-[var(--radio-md)] border border-borde-fuerte bg-hundido px-2.5 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-3 transition-colors duration-[var(--dur-rapida)] hover:border-texto-3 hover:text-texto cursor-pointer"
            >
              <span className="flex items-center gap-2">
                <Icono nombre="Search" size={14} className="shrink-0 text-texto-3" />
                <span>{TEXTOS.navegacion.buscarPlaceholder}</span>
              </span>
              <kbd className="rounded-[var(--radio-sm)] border border-borde-fuerte bg-superficie px-1 text-[length:var(--texto-micro)] leading-[16px] font-medium text-texto-3 fuente-mono">
                {TEXTOS.navegacion.buscarAtajo}
              </kbd>
            </button>

            <BotonIcono
              icono="Search"
              etiqueta={TEXTOS.paleta.titulo}
              className="h-7 w-7 lg:hidden"
              onClick={() => setPaletaAbierta(true)}
            />
          </div>
        </header>

        {act?.disponible && act.estado === "lista" ? (
          <AvisoActualizacion
            version={act.disponible}
            listaParaInstalar={true}
            ocupado={Boolean(estadoTrabajo?.enCurso)}
            notas={act.notas}
            alReiniciarYActualizar={() =>
              void api.POST("/api/v1/app/actualizacion/aplicacion", {
                body: { momento: "ahora" },
              })
            }
          />
        ) : null}

        <main
          id="contenido-principal"
          tabIndex={-1}
          className={cn(
            "mx-auto w-full max-w-[1280px] flex-1 px-4 pt-6 md:px-6 xl:px-8 outline-none",
            estadoTrabajo ? "pb-[136px]" : "pb-12",
          )}
        >
          {mostrarEncabezadoFallback ? (
            <EncabezadoPagina titulo={meta.titulo} meta={meta.subtitulo} />
          ) : null}
          <Outlet />
        </main>

        <footer className="border-t border-borde bg-plano px-4 py-4 md:px-6 xl:px-8 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
          <div className="mx-auto max-w-[1280px]">{TEXTOS.app.pieLegal}</div>
        </footer>
      </div>

      <PaletaComandos
        abierta={paletaAbierta}
        alCambiarAbierta={setPaletaAbierta}
        comandos={comandos}
      />

      <PanelLateral
        abierto={avisosAbiertos}
        alCerrar={() => setAvisosAbiertos(false)}
        titulo={TEXTOS.cabecera.panelAvisosTitulo}
        descripcion={TEXTOS.cabecera.panelAvisosDescripcion}
        pie={
          <Link
            to="/sistema/$seccion"
            params={{ seccion: "fuentes" }}
            onClick={() => setAvisosAbiertos(false)}
            className="text-[length:var(--texto-cuerpo-sm)] font-medium text-acento no-underline hover:underline"
          >
            {TEXTOS.cabecera.verFuentes}
          </Link>
        }
      >
        {avisosLista.length === 0 ? (
          <p className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
            {TEXTOS.cabecera.sinAvisos}
          </p>
        ) : (
          <ul className="m-0 flex list-none flex-col gap-3 p-0">
            {avisosLista.map((av, idx) => (
              <li
                key={`${idx}-${av.slice(0, 24)}`}
                className="flex items-start gap-2 rounded-[var(--radio-md)] border border-borde bg-superficie p-3 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto"
              >
                <span
                  aria-hidden="true"
                  className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-cautela"
                />
                <span>{av}</span>
              </li>
            ))}
          </ul>
        )}
      </PanelLateral>

      <TarjetaProgreso estado={estadoTrabajo} alCancelar={(id) => void cancelarTrabajo(id)} />
      {generarAbierto ? (
        <Suspense fallback={null}>
          <PanelGenerarInformeLazy
            abierto={generarAbierto}
            alCerrar={() => setGenerarAbierto(false)}
            corridaActualId={ultimoQuery.data?.corrida ?? null}
          />
        </Suspense>
      ) : null}
      <ContenedorAvisos />
      <AvisoLegalGate />
    </div>
  );
}
