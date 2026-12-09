import { useState } from "react";
import {
  aplicarPreferenciasIniciales,
  guardarPreferencia,
  type DensidadPreferencia,
  type TemaPreferencia,
} from "../../funciones/preferencias";
import { Interruptor, Segmentado, Tarjeta } from "../../ui";

export function AparienciaTab() {
  const init = aplicarPreferenciasIniciales();
  const [tema, setTema] = useState<TemaPreferencia>(init.tema);
  const [densidad, setDensidad] = useState<DensidadPreferencia>(init.densidad);
  const [sinSoloColor, setSinSoloColor] = useState(init.sinSoloColor);

  return (
    <Tarjeta
      titulo="Apariencia y lectura"
      subtitulo="Se guarda en esta computadora y se aplica sin parpadeo"
    >
      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-sm font-medium text-texto">Tema visual</span>
          <Segmentado
            etiqueta="Tema visual"
            valor={tema}
            alCambiar={(v) => {
              setTema(v);
              void guardarPreferencia("tema", v);
            }}
            opciones={[
              { valor: "sistema", etiqueta: "Sistema" },
              { valor: "claro", etiqueta: "Claro" },
              { valor: "oscuro", etiqueta: "Oscuro" },
            ]}
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-sm font-medium text-texto">Densidad de tablas</span>
          <Segmentado
            etiqueta="Densidad"
            valor={densidad}
            alCambiar={(v) => {
              setDensidad(v);
              void guardarPreferencia("densidad", v);
            }}
            opciones={[
              { valor: "comoda", etiqueta: "Cómoda" },
              { valor: "compacta", etiqueta: "Compacta" },
            ]}
          />
        </div>

        <Interruptor
          etiqueta="No usar solo el color"
          descripcion="Agrega tramas visuales además del color en celdas de variación."
          activo={sinSoloColor}
          alCambiar={(v) => {
            setSinSoloColor(v);
            void guardarPreferencia("sin_solo_color", v);
          }}
        />
      </div>
    </Tarjeta>
  );
}
