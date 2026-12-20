import { useEffect, useRef, useState, type ReactNode } from "react";
import { LineaTiempoIA, PreguntaleIA, type EstadoProgresoTrabajo } from "../../dominio";
import { TEXTOS } from "../../textos";
import { BotonIcono, Icono, PanelLateral, Pestanas, Tarjeta } from "../../ui";
import { cn } from "../../ui/cn";
import { ID_BOTON_VER_IA, ID_PANEL_IA, LineaEstadoIA } from "./LineaEstadoIA";
import { esTrabajoIA, type EstadoLineaIA } from "./useEstadoIA";

const Z = TEXTOS.decidir.zonas.ia;

interface Propiedades {
  /** `acoplado`: columna fija de 320 px. `cajon`: dentro de un panel lateral modal. */
  modo: "acoplado" | "cajon";
  abierto: boolean;
  alCerrar: () => void;
  estado: EstadoLineaIA;
  trabajo: EstadoProgresoTrabajo | null;
  /** Las propuestas ya armadas (la lista) y la cantidad para la pestaña. */
  listaPropuestas: ReactNode;
  cantidadPropuestas: number;
  corridaId: number;
  analisisVersion: number | null;
  /** Pie: «IA: gemini · US$ 0,00». */
  textoPie: string | null;
  alPedirAnalisis: () => void;
  alReintentar: () => void;
}

function duracionTexto(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000));
  if (s < 60) return `${s} s`;
  const min = Math.floor(s / 60);
  const resto = s % 60;
  return resto > 0 ? `${min} min ${resto} s` : `${min} min`;
}

/** «Pasos del análisis»: plegado salvo que corra o haya un paso fallido; adentro, la línea de tiempo compacta. */
function PasosDelAnalisis({ trabajo }: { trabajo: EstadoProgresoTrabajo }) {
  const etapas = trabajo.etapas ?? [];
  const hayFallida = etapas.some((e) => e.estado === "fallida");
  const porDefecto = trabajo.enCurso || hayFallida;
  const [manual, setManual] = useState<boolean | null>(null);
  const abierto = manual ?? porDefecto;
  if (etapas.length === 0) return null;
  const hechas = etapas.filter((e) => e.estado === "hecha").length;
  const ms = etapas.reduce((acc, e) => acc + (e.duracion_real_ms ?? 0), 0);
  return (
    <div className="flex flex-col gap-2">
      <button
        type="button"
        aria-expanded={abierto}
        aria-controls="decidir-pasos-ia"
        onClick={() => setManual(!abierto)}
        className="flex w-full cursor-pointer items-center justify-between gap-2 border-0 bg-transparent p-0 text-left text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2 hover:text-texto"
      >
        <span className="inline-flex items-center gap-1 font-medium">
          <Icono nombre={abierto ? "ChevronUp" : "ChevronDown"} size={14} />
          {Z.pasosTitulo}
        </span>
        <span className="tabular-nums">
          {Z.pasosResumen(hechas, etapas.length, duracionTexto(ms))}
        </span>
      </button>
      {abierto ? (
        <div id="decidir-pasos-ia">
          <LineaTiempoIA
            compacto
            etapas={etapas}
            progresoPonderado={trabajo.progresoPonderado}
            etiquetaEta={trabajo.etiquetaEta}
            enCurso={trabajo.enCurso}
          />
        </div>
      ) : null}
    </div>
  );
}

/** El contenido del panel (cabecera, pasos, pestañas y pie): igual acoplado que en el cajón. */
function ContenidoPanel(
  p: Propiedades & { refTitulo: React.RefObject<HTMLHeadingElement | null> },
) {
  const trabajoIA = esTrabajoIA(p.trabajo) ? p.trabajo : null;
  const acoplado = p.modo === "acoplado";
  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3">
      <div className="flex flex-col gap-1">
        <div className="flex items-center justify-between gap-2">
          {acoplado ? (
            <h2
              ref={p.refTitulo}
              tabIndex={-1}
              className="m-0 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto outline-none"
            >
              {Z.region}
            </h2>
          ) : (
            <span />
          )}
          {acoplado ? (
            <BotonIcono
              icono="PanelRightClose"
              etiqueta={Z.cerrarPanel}
              aria-expanded
              aria-controls={ID_PANEL_IA}
              onClick={p.alCerrar}
            />
          ) : null}
        </div>
        <LineaEstadoIA
          estado={p.estado}
          variante="cabecera"
          alPedir={p.alPedirAnalisis}
          alReintentar={p.alReintentar}
          anunciar={acoplado}
        />
      </div>

      {trabajoIA ? <PasosDelAnalisis trabajo={trabajoIA} /> : null}

      <Pestanas
        montarSiempre
        nombre={Z.region}
        className="min-h-0 flex-1 gap-3"
        classNameContenido="min-h-0 flex-1 overflow-y-auto"
        pestanas={[
          {
            valor: "propuestas",
            etiqueta: Z.tabPropuestas(p.cantidadPropuestas),
            contenido: p.listaPropuestas,
          },
          {
            valor: "preguntale",
            etiqueta: Z.tabPreguntale,
            contenido: (
              <PreguntaleIA
                incrustada
                corridaId={p.corridaId}
                analisisVersion={p.analisisVersion}
              />
            ),
          },
        ]}
      />

      {p.textoPie ? (
        <p
          className={cn(
            "m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3",
            trabajoIA?.enCurso && "pb-12",
          )}
        >
          {p.textoPie}
        </p>
      ) : null}
    </div>
  );
}

/**
 * Zona 3: el panel de IA (G27 §1.4). Acoplado a la derecha desde 960 px de contenido; como cajón por debajo. Acoplado
 * queda montado aunque esté plegado (oculto): una consulta en curso a «Preguntale» no se pierde.
 */
export function PanelIA(p: Propiedades) {
  const refTitulo = useRef<HTMLHeadingElement | null>(null);
  const eraAbierto = useRef(p.abierto);

  // El foco acompaña a la apertura y al pliegue (G27 §1.4): al abrir va al título; al plegar con el foco adentro, a «Ver».
  useEffect(() => {
    if (p.modo === "cajon") {
      // El cajón (Radix) ya devuelve el foco, pero «Ver» puede haberse vuelto a dibujar: se lo damos de nuevo.
      if (!p.abierto && eraAbierto.current) {
        window.setTimeout(() => document.getElementById(ID_BOTON_VER_IA)?.focus(), 0);
      }
      eraAbierto.current = p.abierto;
      return;
    }
    if (p.abierto && !eraAbierto.current) refTitulo.current?.focus();
    if (!p.abierto && eraAbierto.current) {
      const dentro = document.activeElement === document.body || !document.activeElement;
      if (dentro) document.getElementById(ID_BOTON_VER_IA)?.focus();
    }
    eraAbierto.current = p.abierto;
  }, [p.abierto, p.modo]);

  if (p.modo === "cajon") {
    return (
      <PanelLateral
        abierto={p.abierto}
        alCerrar={p.alCerrar}
        titulo={Z.region}
        descripcion={Z.cajonDescripcion}
      >
        <div id={ID_PANEL_IA} className="flex min-h-0 flex-1 flex-col">
          {p.abierto ? <ContenidoPanel {...p} refTitulo={refTitulo} /> : null}
        </div>
      </PanelLateral>
    );
  }

  return (
    <Tarjeta
      como="aside"
      id={ID_PANEL_IA}
      etiqueta={Z.region}
      hidden={!p.abierto}
      superficie="panel"
      datos={{ "data-testid": "panel-ia" }}
      className={cn(
        "sticky top-32 flex max-h-[calc(100dvh-144px)] min-w-0 flex-col self-start",
        !p.abierto && "hidden",
      )}
      classNameContenido="flex min-h-0 flex-1 flex-col"
    >
      <ContenidoPanel {...p} refTitulo={refTitulo} />
    </Tarjeta>
  );
}
