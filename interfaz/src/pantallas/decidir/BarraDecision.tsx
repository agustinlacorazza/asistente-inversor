import { useEffect, useState } from "react";
import { TEXTOS } from "../../textos";
import { Boton, Icono, PanelLateral } from "../../ui";
import { cn } from "../../ui/cn";
import { ControlesDecision, type PropiedadesControles } from "./ControlesDecision";
import type { ModoZonas } from "./useAnchoContenedor";
import { useBarraPegada } from "./useBarraPegada";

const Z = TEXTOS.decidir.zonas.barra;

interface Propiedades {
  modo: ModoZonas;
  controles: Omit<PropiedadesControles, "variante">;
  /** El texto de resumen del modo resumen: «IOL, PPI · $ 500.000 · 6 meses · Prudente». */
  resumen: string;
}

/**
 * Zona 1: la barra de decisión (G27 §1.2). Queda fija bajo la cabecera mientras se baja por el resultado. Con menos de
 * ~900 px de contenido los controles no entran sin achicar objetivos táctiles: pasa a una línea de resumen y un cajón.
 */
export function BarraDecision({ modo, controles, resumen }: Propiedades) {
  const [centinela, pegada] = useBarraPegada();
  const [cajonAbierto, setCajonAbierto] = useState(false);

  // Mientras la barra está en pantalla, lo que se enfoca no queda tapado por ella (WCAG 2.4.11).
  useEffect(() => {
    document.documentElement.setAttribute("data-barra-decision", "");
    return () => document.documentElement.removeAttribute("data-barra-decision");
  }, []);

  const resumido = modo === "resumen";

  return (
    <>
      <div ref={centinela} aria-hidden="true" className="pointer-events-none absolute h-px w-px" />
      <section
        aria-label={Z.region}
        data-testid="barra-decision"
        data-modo={resumido ? "resumen" : "linea"}
        data-pegada={pegada ? "true" : "false"}
        data-superficie="barra"
        className={cn(
          "sticky top-12 z-[var(--z-barra)] border bg-superficie px-3 transition-[border-color] duration-[100ms]",
          pegada
            ? "rounded-b-none rounded-t-[var(--radio-lg)] border-borde-fuerte"
            : "rounded-[var(--radio-lg)] border-borde",
          resumido
            ? "flex h-[var(--alto-barra-resumen)] items-center gap-3"
            : "h-[var(--alto-barra)] pt-[var(--esp-barra-y)] pb-1",
        )}
      >
        <h2 className="sr-only">{Z.region}</h2>
        {resumido ? (
          <>
            <Icono nombre="SlidersHorizontal" size={16} className="shrink-0 text-texto-2" />
            <p
              id="decidir-resumen-barra"
              className="m-0 min-w-0 flex-1 truncate text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto"
            >
              {resumen}
            </p>
            <Boton
              variante="secundario"
              tamano="sm"
              aria-describedby="decidir-resumen-barra"
              onClick={() => setCajonAbierto(true)}
            >
              {Z.cambiar}
            </Boton>
          </>
        ) : (
          <ControlesDecision variante="barra" {...controles} />
        )}
      </section>

      {resumido ? (
        <PanelLateral
          abierto={cajonAbierto}
          alCerrar={() => setCajonAbierto(false)}
          titulo={Z.cajonTitulo}
          descripcion={Z.cajonDescripcion}
          pie={
            <Boton variante="primario" onClick={() => setCajonAbierto(false)}>
              {Z.cajonListo}
            </Boton>
          }
        >
          <ControlesDecision variante="cajon" {...controles} />
        </PanelLateral>
      ) : null}
    </>
  );
}
