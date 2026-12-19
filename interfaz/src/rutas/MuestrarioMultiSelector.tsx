import { useState } from "react";
import {
  AYUDA_BROKERS_DECIDIR,
  MultiSelector,
  PanelMultiSelector,
  Tarjeta,
  TEXTOS_MULTISELECTOR_BROKERS,
  type OpcionMultiSelector,
  type ValorMultiSelector,
} from "../ui";

const OPCIONES: OpcionMultiSelector[] = [
  {
    id: "iol",
    etiqueta: "InvertirOnline",
    etiquetaCorta: "IOL",
    descripcion: "Tarifa del 19 dic 2026",
    insignia: "Principal",
  },
  {
    id: "ppi",
    etiqueta: "Portfolio Personal Inversiones",
    etiquetaCorta: "PPI",
    descripcion: "Comisiones cargadas por vos",
  },
  { id: "balanz", etiqueta: "Balanz", descripcion: "Sin tarifa cargada" },
  {
    id: "bull",
    etiqueta: "Bull Market Brokers",
    etiquetaCorta: "Bull",
    descripcion: "Sin tarifa cargada",
  },
  {
    id: "cocos",
    etiqueta: "Cocos Capital",
    etiquetaCorta: "Cocos",
    descripcion: "Sin tarifa cargada",
  },
  {
    id: "ieb",
    etiqueta: "Invertir en Bolsa",
    etiquetaCorta: "IEB",
    descripcion: "Sin tarifa cargada",
  },
];

const sinAccion = () => undefined;

function Titulo({ children }: { children: string }) {
  return (
    <h3 className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
      {children}
    </h3>
  );
}

function Interactivo({
  inicial,
  titulo,
  extra,
}: {
  inicial: ValorMultiSelector;
  titulo: string;
  extra?: Partial<React.ComponentProps<typeof MultiSelector>>;
}) {
  const [valor, setValor] = useState<ValorMultiSelector>(inicial);
  return (
    <div className="flex flex-col gap-2">
      <Titulo>{titulo}</Titulo>
      <MultiSelector
        etiqueta="Brokers"
        opciones={OPCIONES}
        valor={valor}
        alCambiar={setValor}
        ayuda={AYUDA_BROKERS_DECIDIR}
        {...extra}
      />
    </div>
  );
}

/** El panel del popover dibujado en línea (abierto, con búsqueda, sin resultados) para verlo sin interactuar. */
function PanelFijo({
  titulo,
  valor,
  busquedaInicial = "",
}: {
  titulo: string;
  valor: ValorMultiSelector;
  busquedaInicial?: string;
}) {
  const [v, setV] = useState<ValorMultiSelector>(valor);
  const [busqueda, setBusqueda] = useState(busquedaInicial);
  return (
    <div className="flex flex-col gap-2">
      <Titulo>{titulo}</Titulo>
      <div
        role="group"
        aria-label={titulo}
        className="flex max-h-[360px] w-80 max-w-full flex-col rounded-[var(--radio-md)] border border-borde-fuerte bg-elevado text-texto shadow-[var(--sombra-flotante)]"
      >
        <PanelMultiSelector
          opciones={OPCIONES}
          valor={v}
          alCambiar={setV}
          textos={TEXTOS_MULTISELECTOR_BROKERS}
          busqueda={busqueda}
          alCambiarBusqueda={setBusqueda}
          alListo={sinAccion}
          alSalirConTab={sinAccion}
        />
      </div>
    </div>
  );
}

/** Muestrario del `MultiSelector` (G24 §2.7 y §5.8): cerrado en cada selección y todos sus estados. */
export function MuestrarioMultiSelector() {
  return (
    <Tarjeta
      titulo="MultiSelector"
      subtitulo="Cerrado en cada selección, abierto, con búsqueda, sin resultados, deshabilitado, cargando y con error"
    >
      <div className="flex flex-col gap-6">
        <section aria-label="MultiSelector cerrado" className="grid gap-4 md:grid-cols-3">
          <Interactivo titulo="Todos" inicial="todos" />
          <Interactivo titulo="Uno" inicial={["iol"]} />
          <Interactivo titulo="Dos" inicial={["iol", "ppi"]} />
          <Interactivo titulo="Tres (sin «+1»)" inicial={["iol", "ppi", "balanz"]} />
          <Interactivo titulo="Cuatro o más" inicial={["iol", "ppi", "balanz", "bull"]} />
          <Interactivo
            titulo="Seis menos uno"
            inicial={["iol", "ppi", "balanz", "bull", "cocos"]}
          />
        </section>

        <section aria-label="MultiSelector abierto" className="flex flex-wrap items-start gap-6">
          <PanelFijo titulo="Abierto (todos elegidos)" valor="todos" />
          <PanelFijo titulo="Abierto (algunos elegidos)" valor={["iol", "ppi"]} />
          <PanelFijo titulo="Con búsqueda" valor={["iol", "ppi"]} busquedaInicial="inver" />
          <PanelFijo titulo="Sin resultados" valor="todos" busquedaInicial="zzz" />
        </section>

        <section aria-label="Otros estados del MultiSelector" className="grid gap-4 md:grid-cols-4">
          <div className="flex flex-col gap-2">
            <Titulo>Deshabilitado</Titulo>
            <MultiSelector
              etiqueta="Brokers"
              opciones={OPCIONES}
              valor={["iol"]}
              alCambiar={sinAccion}
              deshabilitado
              motivoDeshabilitado="Esta compra se calcula solo con IOL."
            />
          </div>
          <div className="flex flex-col gap-2">
            <Titulo>Sin brokers en el catálogo</Titulo>
            <MultiSelector etiqueta="Brokers" opciones={[]} valor="todos" alCambiar={sinAccion} />
          </div>
          <div className="flex flex-col gap-2">
            <Titulo>Cargando el catálogo</Titulo>
            <MultiSelector
              etiqueta="Brokers"
              opciones={[]}
              valor="todos"
              estado="cargando"
              alCambiar={sinAccion}
            />
          </div>
          <div className="flex flex-col gap-2">
            <Titulo>Error al cargar el catálogo</Titulo>
            <MultiSelector
              etiqueta="Brokers"
              opciones={[]}
              valor="todos"
              estado="error"
              alReintentar={sinAccion}
              alCambiar={sinAccion}
            />
          </div>
        </section>
      </div>
    </Tarjeta>
  );
}
