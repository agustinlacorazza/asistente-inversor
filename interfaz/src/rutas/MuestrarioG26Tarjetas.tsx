import { useState, type ReactNode } from "react";
import { Cifra } from "../dominio";
import { FilaMetricas } from "../pantallas/decidir/FilaMetricas";
import { tarjetasMuestrario } from "./MuestrarioDecidir";
import {
  Boton,
  EsqueletoKpi,
  EstadoError,
  EstadoVacio,
  Interruptor,
  Segmentado,
  SinDato,
  Tabla,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";

function Seccion({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <section
      aria-label={titulo}
      className="rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie p-[var(--esp-tarjeta)]"
    >
      <h2 className="m-0 mb-4 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto">
        {titulo}
      </h2>
      {children}
    </section>
  );
}

function Rotulo({ children }: { children: string }) {
  return (
    <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
      {children}
    </span>
  );
}

export function MuestrarioG26Cifras() {
  return (
    <Seccion titulo="Cifra">
      <div className="grid gap-4 md:grid-cols-3">
        {(["metrica", "kpi", "cuerpo"] as const).map((t) => (
          <div key={t} className="flex min-w-0 flex-col gap-1">
            <Rotulo>{`tamano="${t}"`}</Rotulo>
            <Cifra valor={1_124_444} formato="pesos" tamano={t} compacta="no" />
            <Cifra valor={1_124_444} formato="pesos" tamano={t} compacta="si" />
            <Cifra valor={null} formato="pesos" tamano={t} />
          </div>
        ))}
      </div>
      <div className="mt-4 flex flex-col gap-1">
        <Rotulo>En un contenedor de 168 px (automática)</Rotulo>
        <div style={{ width: 168 }} className="min-w-0">
          <Cifra valor={-1_124_444} formato="pesos" tamano="kpi" etiqueta="Escenario muy malo" />
        </div>
      </div>
    </Seccion>
  );
}

export function MuestrarioG26Tarjetas() {
  return (
    <Seccion titulo="Tarjeta">
      <div className="grid gap-4 md:grid-cols-3">
        <Tarjeta
          titulo="Normal"
          subtitulo="Con título, subtítulo y pie"
          nivelTitulo={3}
          pie="Pie de la tarjeta"
        >
          <p className="m-0 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto">
            Contenido.
          </p>
        </Tarjeta>
        <Tarjeta titulo="Compacta" nivelTitulo={3} compacta>
          <p className="m-0 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto">
            Contenido.
          </p>
        </Tarjeta>
        <Tarjeta titulo="Cargando" nivelTitulo={3} cargando>
          <EsqueletoKpi incrustada />
        </Tarjeta>
        <Tarjeta titulo="Vacía" nivelTitulo={3}>
          <EstadoVacio incrustada titulo="Sin novedades" descripcion="No hay avisos pendientes." />
        </Tarjeta>
        <Tarjeta titulo="Con error" nivelTitulo={3}>
          <EstadoError
            incrustada
            error={new Error("Ejemplo controlado")}
            alReintentar={() => undefined}
          />
        </Tarjeta>
        <Tarjeta
          titulo="Con acción"
          nivelTitulo={3}
          accion={
            <Boton variante="fantasma" tamano="sm">
              Ver más
            </Boton>
          }
        >
          <SinDato tamano="cuerpo" motivo="Todavía no hay datos" />
        </Tarjeta>
      </div>
    </Seccion>
  );
}

interface FilaD {
  especie: string;
  precio: string;
  cantidad: number;
}

const FILAS: FilaD[] = [
  { especie: "AL30", precio: "$ 68.400", cantidad: 120 },
  { especie: "GD35", precio: "$ 64.100", cantidad: 80 },
  { especie: "AAPL", precio: "$ 224.500", cantidad: 15 },
  { especie: "GGAL", precio: "$ 5.320", cantidad: 300 },
  { especie: "YPFD", precio: "$ 41.250", cantidad: 45 },
];

const COLUMNAS: ColumnaTabla<FilaD>[] = [
  { clave: "especie", titulo: "Especie", renderizar: (f) => f.especie },
  { clave: "precio", titulo: "Precio", alineacion: "derecha", renderizar: (f) => f.precio },
  {
    clave: "cantidad",
    titulo: "Cantidad",
    alineacion: "derecha",
    renderizar: (f) => String(f.cantidad),
  },
];

/**
 * Densidad «Cómoda / Compacta»: el interruptor alterna `data-densidad` SOLO en este bloque (la preferencia de la
 * persona, en Configuración, no se toca). Los componentes leen los tokens, así que la tabla, la lista y la fila de
 * métricas cambian juntas.
 */
export function MuestrarioG26Densidad() {
  const [densidad, setDensidad] = useState<"comoda" | "compacta">("comoda");
  return (
    <Seccion titulo="Densidad">
      <Segmentado
        etiqueta="Densidad"
        valor={densidad}
        alCambiar={setDensidad}
        opciones={[
          { valor: "comoda", etiqueta: "Cómoda" },
          { valor: "compacta", etiqueta: "Compacta" },
        ]}
      />
      <div
        data-testid="densidad-muestra"
        data-densidad={densidad === "compacta" ? "compacta" : undefined}
        className="mt-4 flex flex-col gap-4"
      >
        <Tabla
          filas={FILAS}
          columnas={COLUMNAS}
          claveFila={(f) => f.especie}
          etiquetaTabla="Tabla de densidad"
        />
        <ul className="m-0 flex list-none flex-col divide-y divide-borde p-0">
          {["Fuente uno", "Fuente dos", "Fuente tres"].map((nombre) => (
            <li
              key={nombre}
              data-fila-lista
              className="flex min-h-[var(--alto-fila-lista)] items-center justify-between gap-3 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto"
            >
              <span>{nombre}</span>
              <Interruptor etiqueta={`Activar ${nombre}`} activo alCambiar={() => undefined} />
            </li>
          ))}
        </ul>
        <FilaMetricas
          tarjetas={tarjetasMuestrario("moderado_3")}
          cargando={false}
          recalculadoSeq={0}
        />
      </div>
    </Seccion>
  );
}
