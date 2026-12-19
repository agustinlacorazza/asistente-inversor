import { IndicadorTareaOculta, TarjetaProgreso, type EstadoProgresoTrabajo } from "../dominio";
import { Tarjeta } from "../ui";

const BASE: EstadoProgresoTrabajo = {
  trabajoId: "muestrario",
  titulo: "Análisis con IA",
  pasoActual: "ia",
  hechos: 3,
  total: 8,
  ultimaLinea: "Redactando la sección de riesgos",
  ultimoLatidoMs: Date.now(),
  progresoPonderado: 0.4,
  etiquetaEta: "~3 min restantes",
  seccionesListas: 3,
  enCurso: true,
};

const ESTADOS: { nombre: string; estado: EstadoProgresoTrabajo }[] = [
  { nombre: "En curso", estado: BASE },
  {
    nombre: "Listo",
    estado: { ...BASE, enCurso: false, resultado: "ok", ultimaLinea: "Listo" },
  },
  {
    nombre: "No se pudo completar (con motivo)",
    estado: {
      ...BASE,
      enCurso: false,
      resultado: "error",
      motivo: "El proveedor de IA no respondió a tiempo. Probá de nuevo en unos minutos.",
    },
  },
  {
    nombre: "No se pudo completar (sin motivo)",
    estado: { ...BASE, enCurso: false, resultado: "error" },
  },
  {
    nombre: "Cancelado",
    estado: { ...BASE, enCurso: false, resultado: "cancelado" },
  },
];

const sinAccion = () => undefined;

/** Muestrario de la tarjeta de progreso (G24 §3.8): cada estado expandido y minimizado, y el indicador. */
export function MuestrarioProgreso() {
  return (
    <Tarjeta
      titulo="Tarjeta de progreso"
      subtitulo="Los cuatro estados, expandida y minimizada, y el indicador de la barra superior"
    >
      <div className="flex flex-col gap-6">
        {ESTADOS.map(({ nombre, estado }) => (
          <section
            key={nombre}
            aria-label={`Tarjeta de progreso: ${nombre}`}
            className="flex flex-col gap-2"
          >
            <h3 className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
              {nombre}
            </h3>
            <div className="flex flex-wrap items-start gap-4">
              <MiniTarjeta estado={estado} />
              <MiniTarjetaMinimizada estado={estado} />
            </div>
          </section>
        ))}
        <section aria-label="Indicador de la barra superior" className="flex flex-col gap-2">
          <h3 className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
            Indicador de la barra superior
          </h3>
          <div className="flex flex-wrap items-center gap-4">
            <IndicadorTareaOculta estado={BASE} alMostrar={sinAccion} />
            <IndicadorTareaOculta
              estado={{ ...BASE, enCurso: false, resultado: "error" }}
              alMostrar={sinAccion}
            />
          </div>
        </section>
      </div>
    </Tarjeta>
  );
}

function MiniTarjeta({ estado }: { estado: EstadoProgresoTrabajo }) {
  return (
    <TarjetaProgreso
      estado={estado}
      enLinea
      alCancelar={sinAccion}
      alOcultar={sinAccion}
      alDescartar={sinAccion}
    />
  );
}

/** La píldora arranca expandida; para mostrarla ya minimizada se usa un componente con estado propio. */
function MiniTarjetaMinimizada({ estado }: { estado: EstadoProgresoTrabajo }) {
  return (
    <TarjetaProgreso
      estado={estado}
      enLinea
      minimizadaInicial
      alOcultar={sinAccion}
      alDescartar={sinAccion}
    />
  );
}
