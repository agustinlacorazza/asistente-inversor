import { useState } from "react";
import { BloqueIA, type SeccionApi } from "../../dominio";
import { TEXTOS } from "../../textos";
import { Boton, Tarjeta } from "../../ui";

const Z = TEXTOS.decidir.zonas.resultado;

/**
 * La lectura larga de la IA (las secciones del análisis): es texto para leer, no para decidir, así que va plegada
 * dentro de su propia superficie y no ocupa lugar en el panel (G27 §1.3, bloque 12).
 */
export function LecturaIA({
  secciones,
  proveedor,
  costoUsd,
  alReintentar,
}: {
  secciones: SeccionApi[];
  proveedor?: string | null;
  costoUsd?: string | null;
  alReintentar?: (sec: SeccionApi["seccion"]) => void;
}) {
  const [abierta, setAbierta] = useState(false);
  if (secciones.length === 0) return null;
  return (
    <Tarjeta titulo={Z.lecturaTitulo} nivelTitulo={3}>
      <div className="flex flex-col gap-4">
        <div>
          <Boton
            variante="secundario"
            tamano="sm"
            aria-expanded={abierta}
            aria-controls="decidir-lectura-ia"
            icono={abierta ? "ChevronUp" : "ChevronDown"}
            onClick={() => setAbierta((v) => !v)}
          >
            {abierta ? Z.lecturaOcultar : Z.lecturaMostrar(secciones.length)}
          </Boton>
        </div>
        {abierta ? (
          <div id="decidir-lectura-ia">
            <BloqueIA
              incrustada
              secciones={secciones}
              proveedor={proveedor}
              costoUsd={costoUsd}
              alReintentar={alReintentar}
            />
          </div>
        ) : null}
      </div>
    </Tarjeta>
  );
}
