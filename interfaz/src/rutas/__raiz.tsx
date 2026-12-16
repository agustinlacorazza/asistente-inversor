import { useQuery } from "@tanstack/react-query";
import { Link, Outlet, useNavigate, useRouterState } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { api, extraerDatos } from "../api/cliente";
import { AvisoActualizacion, AvisoLegalGate, FrescuraDatos, TarjetaProgreso } from "../dominio";
import { useActualizacionEstado, useUltimoInforme } from "../funciones/informe";
import { buscarMetaRuta, GRUPOS_NAVEGACION } from "../funciones/navegacion";
import {
  aplicarPreferenciasIniciales,
  guardarPreferencia,
  type TemaPreferencia,
} from "../funciones/preferencias";
import { useTrabajoEnCurso } from "../funciones/trabajos";
import { TEXTOS } from "../textos";
import {
  Boton,
  BotonIcono,
  Chip,
  cn,
  ContenedorAvisos,
  Icono,
  PaletaComandos,
  type ComandoItem,
} from "../ui";

const prefsIniciales = aplicarPreferenciasIniciales();

export function MarcoAplicacion() {
  const navegar = useNavigate();
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const [colapsada, setColapsada] = useState(false);
  const [menuMovil, setMenuMovil] = useState(false);
  const [paletaAbierta, setPaletaAbierta] = useState(false);
  const [tema, setTema] = useState<TemaPreferencia>(prefsIniciales.tema);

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

  const comandos: ComandoItem[] = useMemo(
    () =>
      GRUPOS_NAVEGACION.flatMap((grupo) =>
        grupo.items
          .filter((item) => !item.soloDepuracion || esDepuracion)
          .map((item) => ({
            id: item.id,
            etiqueta: item.etiqueta,
            grupo: grupo.titulo,
            icono: item.icono,
            deshabilitado: item.deshabilitado,
            alEjecutar: () => {
              void navegar({ to: item.ruta });
            },
          })),
      ),
    [esDepuracion, navegar],
  );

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

  const renderNavegacion = () => (
    <nav
      aria-label="Navegación principal"
      className="flex flex-1 flex-col gap-4 overflow-y-auto p-2"
    >
      {GRUPOS_NAVEGACION.map((grupo) => {
        const visibles = grupo.items.filter((it) => !it.soloDepuracion || esDepuracion);
        if (visibles.length === 0) return null;
        return (
          <div key={grupo.id} className="flex flex-col gap-1">
            {!colapsada ? (
              <span className="px-2.5 text-[11px] font-semibold uppercase tracking-wide text-texto-3">
                {grupo.titulo}
              </span>
            ) : null}
            {visibles.map((item) => {
              const activo =
                pathname === item.ruta ||
                (item.ruta !== "/" && pathname.startsWith(`${item.ruta}/`)) ||
                (pathname === "/" && item.ruta === "/mes");

              if (item.deshabilitado) {
                return (
                  <span
                    key={item.id}
                    aria-disabled="true"
                    title={TEXTOS.estados.fueraDeAlcanceOrdenes}
                    className="flex items-center justify-between gap-2 rounded-[var(--radio-md)] px-2.5 py-2 text-sm text-texto-3 opacity-60 cursor-not-allowed"
                  >
                    <span className="flex items-center gap-2.5 min-w-0">
                      <Icono nombre={item.icono} size={18} />
                      {!colapsada ? <span className="truncate">{item.etiqueta}</span> : null}
                    </span>
                    {!colapsada && item.etiquetaEstado ? (
                      <Chip tono="neutral">{item.etiquetaEstado}</Chip>
                    ) : null}
                  </span>
                );
              }

              return (
                <Link
                  key={item.id}
                  to={item.ruta}
                  onClick={() => setMenuMovil(false)}
                  aria-current={activo ? "page" : undefined}
                  title={colapsada ? item.etiqueta : undefined}
                  className={cn(
                    "flex items-center gap-2.5 rounded-[var(--radio-md)] px-2.5 py-2 text-sm no-underline transition-colors min-h-9",
                    activo
                      ? "bg-elevado font-semibold text-texto ring-1 ring-borde-fuerte/70"
                      : "text-texto-2 hover:bg-elevado/60 hover:text-texto",
                  )}
                >
                  <Icono
                    nombre={item.icono}
                    size={18}
                    className={cn("shrink-0", activo ? "text-acento" : undefined)}
                  />
                  {!colapsada ? <span className="truncate">{item.etiqueta}</span> : null}
                </Link>
              );
            })}
          </div>
        );
      })}
    </nav>
  );

  const act = actQuery.data;

  return (
    <div className="flex min-h-screen bg-plano text-texto">
      <a href="#contenido-principal" className="saltar-contenido">
        {TEXTOS.app.saltarContenido}
      </a>

      {!esBienvenida ? (
        <aside
          className={cn(
            "hidden md:flex shrink-0 flex-col border-r border-borde bg-superficie transition-[width] duration-150",
            colapsada ? "w-16" : "w-60",
          )}
        >
          <div className="flex h-14 items-center justify-between border-b border-borde px-3">
            {!colapsada ? (
              <Link to="/mes" className="text-base font-bold text-texto no-underline">
                {TEXTOS.app.nombre}
              </Link>
            ) : null}
            <BotonIcono
              icono={colapsada ? "PanelLeftOpen" : "PanelLeftClose"}
              etiqueta={colapsada ? TEXTOS.navegacion.expandirMenu : TEXTOS.navegacion.colapsarMenu}
              onClick={() => setColapsada((c) => !c)}
            />
          </div>
          {renderNavegacion()}
        </aside>
      ) : null}

      {menuMovil && !esBienvenida ? (
        <div className="fixed inset-0 z-[var(--z-panel)] flex md:hidden">
          <div className="flex w-64 flex-col border-r border-borde bg-superficie shadow-[var(--sombra-2)]">
            <div className="flex h-14 items-center justify-between border-b border-borde px-3">
              <span className="text-base font-bold text-texto">{TEXTOS.app.nombre}</span>
              <BotonIcono
                icono="X"
                etiqueta={TEXTOS.estados.cerrar}
                onClick={() => setMenuMovil(false)}
              />
            </div>
            {renderNavegacion()}
          </div>
          <button
            type="button"
            aria-label={TEXTOS.estados.cerrar}
            className="flex-1 border-0 bg-[var(--scrim)]"
            onClick={() => setMenuMovil(false)}
          />
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-[var(--z-cabecera)] flex flex-wrap items-center justify-between gap-3 border-b border-borde bg-superficie/80 px-4 py-3 backdrop-blur-md">
          <div className="flex items-center gap-2.5 min-w-0">
            {!esBienvenida ? (
              <BotonIcono
                icono="Menu"
                etiqueta={TEXTOS.navegacion.abrirMenu}
                className="md:hidden"
                onClick={() => setMenuMovil(true)}
              />
            ) : null}
            <div className="min-w-0">
              <h1 className="m-0 truncate text-lg font-semibold text-texto">{meta.titulo}</h1>
              <p className="m-0 truncate text-xs text-texto-2">{meta.subtitulo}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {estadoTrabajo?.enCurso ? (
              <Chip tono="info">{`Generando… ${estadoTrabajo.hechos} de ${estadoTrabajo.total}`}</Chip>
            ) : null}
            {!esBienvenida ? (
              <FrescuraDatos
                fecha={ultimoQuery.data?.fecha}
                avisosCount={ultimoQuery.data?.avisos.length ?? 0}
              />
            ) : null}
            {saludQuery.data ? <Chip tono="neutral">{`v${saludQuery.data.version}`}</Chip> : null}
            <Boton
              variante="secundario"
              tamano="sm"
              icono="Search"
              onClick={() => setPaletaAbierta(true)}
            >
              {TEXTOS.navegacion.buscarAtajo}
            </Boton>
            <BotonIcono icono="SunMoon" etiqueta={etiquetaTema} onClick={rotarTema} />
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
          className="mx-auto w-full max-w-[1280px] flex-1 p-4 md:p-6 outline-none"
        >
          <Outlet />
        </main>

        <footer className="border-t border-borde bg-superficie px-4 py-3 text-xs text-texto-3">
          <div className="mx-auto max-w-[1280px]">{TEXTOS.app.pieLegal}</div>
        </footer>
      </div>

      <PaletaComandos
        abierta={paletaAbierta}
        alCambiarAbierta={setPaletaAbierta}
        comandos={comandos}
      />
      <TarjetaProgreso estado={estadoTrabajo} alCancelar={(id) => void cancelarTrabajo(id)} />
      <ContenedorAvisos />
      <AvisoLegalGate />
    </div>
  );
}
