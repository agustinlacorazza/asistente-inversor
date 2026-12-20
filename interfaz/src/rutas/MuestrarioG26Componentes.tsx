import type { ReactNode } from "react";
import { Boton, Chip, SinDato, type PropiedadesBoton } from "../ui";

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

const SUPERFICIES: Array<[string, string]> = [
  ["Superficie", "bg-superficie"],
  ["Elevado", "bg-elevado"],
  ["Hundido", "bg-hundido"],
];

const TONOS_ESTADO = ["positivo", "cautela", "negativo"] as const;
const TONOS_LIBRES = ["info", "neutral"] as const;

function FilaChips({ conIcono }: { conIcono: boolean }) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      {TONOS_ESTADO.map((t) => (
        <Chip key={t} tono={t}>{`${t} corto`}</Chip>
      ))}
      {TONOS_LIBRES.map((t) => (
        <Chip key={t} tono={t} conIcono={conIcono}>{`${t} corto`}</Chip>
      ))}
      <Chip tono="positivo" lector="Subió">
        +4
      </Chip>
      <Chip tono="neutral" conIcono={conIcono}>
        12
      </Chip>
      <div className="w-40">
        <Chip tono="cautela">Una etiqueta muy larga que no entra en el ancho disponible</Chip>
      </div>
    </div>
  );
}

function MatrizChips() {
  return (
    <div className="flex flex-col gap-3">
      {SUPERFICIES.map(([nombre, clase]) => (
        <div
          key={nombre}
          className={`${clase} flex flex-col gap-2 rounded-[var(--radio-md)] p-3`}
          style={{ boxShadow: "inset 0 0 0 1px var(--borde)" }}
        >
          <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
            {`Sobre ${nombre.toLowerCase()}, con ícono opcional`}
          </span>
          <FilaChips conIcono />
          <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
            {`Sobre ${nombre.toLowerCase()}, sin ícono opcional`}
          </span>
          <FilaChips conIcono={false} />
        </div>
      ))}
    </div>
  );
}

const VARIANTES: Array<NonNullable<PropiedadesBoton["variante"]>> = [
  "primario",
  "secundario",
  "fantasma",
  "peligro",
  "enlace",
];

const ESTADOS = [
  "reposo",
  "hover",
  "foco",
  "presionado",
  "deshabilitado",
  "cargando",
  "con motivo",
] as const;
type EstadoBoton = (typeof ESTADOS)[number];

function CeldaBoton({
  variante,
  estado,
}: {
  variante: NonNullable<PropiedadesBoton["variante"]>;
  estado: EstadoBoton;
}) {
  const forzado = estado === "hover" ? "hover" : estado === "foco" ? "foco" : undefined;
  return (
    <Boton
      variante={variante}
      tamano="sm"
      data-forzar-estado={forzado}
      disabled={estado === "deshabilitado"}
      cargando={estado === "cargando"}
      motivoDeshabilitado={estado === "con motivo" ? "Falta cargar el aporte" : undefined}
      className={estado === "presionado" ? "translate-y-[0.5px]" : undefined}
    >
      {variante}
    </Boton>
  );
}

function MatrizBotones() {
  return (
    <div className="overflow-x-auto">
      <table className="border-collapse text-[length:var(--texto-etiqueta)] leading-[16px]">
        <thead>
          <tr className="text-left text-texto-2">
            <th className="py-1 pr-4 font-medium">Estado</th>
            {VARIANTES.map((v) => (
              <th key={v} className="px-2 py-1 font-medium">
                {v}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {ESTADOS.map((e) => (
            <tr key={e} className="border-t border-borde" data-estado-boton={e}>
              <th scope="row" className="py-2 pr-4 text-left font-medium text-texto-2">
                {e}
              </th>
              {VARIANTES.map((v) => (
                <td key={v} className="px-2 py-2">
                  <CeldaBoton variante={v} estado={e} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function MuestrarioG26Componentes() {
  return (
    <>
      <Seccion titulo="Chip">
        <MatrizChips />
      </Seccion>

      <Seccion titulo="SinDato">
        <div className="grid gap-4 md:grid-cols-2">
          <div className="flex flex-col gap-3">
            <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
              Sin motivo
            </span>
            <SinDato tamano="etiqueta" />
            <SinDato tamano="cuerpo" />
            <SinDato tamano="cifra" />
          </div>
          <div className="flex flex-col gap-3">
            <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
              Con motivo
            </span>
            <SinDato tamano="etiqueta" motivo="La fuente no informó el precio" />
            <SinDato tamano="cuerpo" motivo="La fuente no informó el precio" />
            <SinDato tamano="cifra" motivo="La fuente no informó el precio" />
          </div>
        </div>
      </Seccion>

      <Seccion titulo="Boton">
        <MatrizBotones />
      </Seccion>
    </>
  );
}
