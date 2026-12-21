import { useEffect, useRef, useState } from "react";
import { TEXTOS } from "../../textos";
import { Boton, Icono, Tarjeta, type NombreIcono } from "../../ui";
import { cn } from "../../ui/cn";
import { textoEstadoIA, type EstadoLineaIA } from "./useEstadoIA";

const Z = TEXTOS.decidir.zonas.ia;

export const ID_BOTON_VER_IA = "decidir-ver-ia";
export const ID_PANEL_IA = "decidir-panel-ia";

const ICONO: Record<EstadoLineaIA["tipo"], { nombre: NombreIcono; clase: string }> = {
  cargando: { nombre: "LoaderCircle", clase: "animate-spin text-texto-3" },
  sin_analisis: { nombre: "Sparkles", clase: "text-texto-3" },
  en_curso: { nombre: "LoaderCircle", clase: "animate-spin text-acento" },
  listo: { nombre: "CircleCheck", clase: "text-positivo" },
  listo_con_avisos: { nombre: "TriangleAlert", clase: "text-cautela" },
  error_trabajo: { nombre: "CircleAlert", clase: "text-negativo" },
  error_carga: { nombre: "CircleAlert", clase: "text-negativo" },
  cancelado: { nombre: "CircleMinus", clase: "text-texto-2" },
};

interface Propiedades {
  estado: EstadoLineaIA;
  /** `linea`: dentro de la barra de decisión, con «Ver». `cabecera`: encabezado del panel, sin acciones de abrir. */
  variante: "linea" | "cabecera";
  alVer?: () => void;
  alPedir: () => void;
  alReintentar: () => void;
  panelAbierto?: boolean;
  /** Un solo lugar de la pantalla anuncia los cambios al lector de pantalla. */
  anunciar?: boolean;
}

/**
 * La línea de estado del análisis de IA (G27 §1.5): ícono (con texto, nunca solo color) + qué pasa + la acción que
 * corresponde. Anuncia al lector de pantalla solo el comienzo y el final, no cada porcentaje.
 */
export function LineaEstadoIA({
  estado,
  variante,
  alVer,
  alPedir,
  alReintentar,
  panelAbierto = false,
  anunciar = true,
}: Propiedades) {
  const anterior = useRef<EstadoLineaIA["tipo"] | null>(null);
  const [anuncio, setAnuncio] = useState("");

  useEffect(() => {
    if (!anunciar) return;
    const previo = anterior.current;
    anterior.current = estado.tipo;
    if (estado.tipo === "en_curso" && previo !== "en_curso") setAnuncio(Z.anuncioEnCurso);
    else if (
      previo === "en_curso" &&
      (estado.tipo === "listo" || estado.tipo === "listo_con_avisos")
    )
      setAnuncio(Z.anuncioListo(estado.propuestas));
    else if (previo !== "error_trabajo" && estado.tipo === "error_trabajo")
      setAnuncio(Z.anuncioError);
  }, [anunciar, estado]);

  const icono = ICONO[estado.tipo];
  const enCurso = estado.tipo === "en_curso";
  const puedeVer =
    variante === "linea" && alVer && estado.tipo !== "error_carga" && estado.tipo !== "cargando";
  const reintenta =
    estado.tipo === "error_carga" || estado.tipo === "error_trabajo" ? Z.reintentar : null;
  const pide =
    estado.tipo === "sin_analisis" ? Z.pedir : estado.tipo === "cancelado" ? Z.pedirDeNuevo : null;

  const contenido = (
    <>
      {anunciar ? (
        <span role="status" className="sr-only">
          {anuncio}
        </span>
      ) : null}
      <div className="flex min-w-[12rem] flex-1 flex-col gap-1">
        <p className="m-0 flex min-w-0 items-center gap-2 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
          <Icono nombre={icono.nombre} size={14} className={cn("shrink-0", icono.clase)} />
          <span className="min-w-0">
            {variante === "linea" ? (
              <>
                <span className="font-medium text-texto">{`${Z.prefijo}:`}</span>
                {` ${textoEstadoIA(estado)}`}
              </>
            ) : (
              textoEstadoIA(estado)
            )}
          </span>
        </p>
        {enCurso ? (
          <div
            role="progressbar"
            aria-label={Z.avanceNombre}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={estado.porcentaje}
            className="h-1 w-full overflow-hidden rounded-[var(--radio-sm)] bg-hundido"
          >
            <div className="h-full bg-acento" style={{ width: `${estado.porcentaje}%` }} />
          </div>
        ) : null}
      </div>
      {reintenta ? (
        <Boton variante="secundario" tamano="sm" onClick={alReintentar}>
          {reintenta}
        </Boton>
      ) : null}
      {pide ? (
        <Boton variante="secundario" tamano="sm" onClick={alPedir}>
          {pide}
        </Boton>
      ) : null}
      {puedeVer ? (
        <Boton
          id={ID_BOTON_VER_IA}
          variante="enlace"
          tamano="sm"
          aria-label={Z.verNombre}
          aria-expanded={panelAbierto}
          aria-controls={ID_PANEL_IA}
          onClick={alVer}
        >
          {Z.ver}
        </Boton>
      ) : null}
    </>
  );

  if (variante === "linea") {
    return (
      <Tarjeta
        como="div"
        superficie="linea"
        datos={{ "data-estado-ia": estado.tipo }}
        className="min-h-10 px-4 py-2"
        classNameContenido="flex min-w-0 flex-wrap items-center gap-3"
      >
        {contenido}
      </Tarjeta>
    );
  }
  return (
    <div data-estado-ia={estado.tipo} className="flex w-full min-w-0 flex-wrap items-center gap-3">
      {contenido}
    </div>
  );
}
