import type { ReactNode } from "react";
import { Hundido, Tarjeta } from "../ui";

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

const NIVELES: Array<[string, string]> = [
  ["Fondo (--plano)", "bg-plano"],
  ["Superficie", "bg-superficie"],
  ["Elevado", "bg-elevado"],
  ["Hundido", "bg-hundido"],
];

const FILAS_TIPO: Array<[string, string, string, string]> = [
  ["display", "text-display font-semibold", "32 / 40", "Un solo número por pantalla"],
  ["metrica", "text-metrica font-semibold", "28 / 36", "$ 1.124.444"],
  ["kpi", "text-kpi font-semibold", "24 / 32", "$ 1.124.444"],
  ["titulo", "text-titulo font-semibold", "22 / 28", "Título de la pantalla"],
  ["seccion", "text-seccion font-semibold", "16 / 24", "Título de una sección"],
  ["cuerpo", "text-cuerpo", "14 / 20", "Texto de lectura y celdas de tabla"],
  ["cuerpo-sm", "text-cuerpo-sm", "13 / 20", "Texto secundario denso"],
  ["etiqueta", "text-etiqueta font-medium", "12 / 16", "Etiquetas, ayudas y pies"],
];

/** Superficies (con el contraejemplo prohibido) y escala tipográfica del sistema (G26 §3 y §4.3). */
export function MuestrarioG26Superficies() {
  return (
    <>
      <Seccion titulo="Superficies">
        <div className="grid gap-3 md:grid-cols-4">
          {NIVELES.map(([nombre, clase]) => (
            <div
              key={nombre}
              className={`${clase} flex h-20 items-end rounded-[var(--radio-md)] p-3 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto`}
              style={{ boxShadow: "inset 0 0 0 1px var(--borde)" }}
            >
              {nombre}
            </div>
          ))}
        </div>

        <div className="mt-4 grid gap-4 md:grid-cols-3">
          <Tarjeta titulo="Tarjeta con divisor" nivelTitulo={3} pie="Pie separado por un divisor">
            <ul className="m-0 flex list-none flex-col divide-y divide-borde p-0 text-[length:var(--texto-cuerpo)] leading-[20px] text-texto">
              <li className="py-2 first:pt-0">Primera fila</li>
              <li className="py-2">Segunda fila</li>
              <li className="py-2 last:pb-0">Tercera fila</li>
            </ul>
          </Tarjeta>
          <Tarjeta titulo="Con un Hundido" nivelTitulo={3}>
            <Hundido className="text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
              Registro, código o cita: otra naturaleza, sin borde.
            </Hundido>
          </Tarjeta>
          <div
            role="group"
            aria-label="Contraejemplo prohibido: caja dentro de caja"
            className="rounded-[var(--radio-lg)] border border-negativo-borde bg-superficie p-4"
          >
            <p className="m-0 mb-2 text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-negativo">
              Prohibido: caja dentro de caja
            </p>
            <div className="rounded-[var(--radio-md)] border border-borde bg-hundido p-3 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
              Dos bordes y dos fondos para separar lo que un divisor separa solo.
            </div>
          </div>
        </div>
      </Seccion>

      <Seccion titulo="Tipografía">
        <div className="flex flex-col divide-y divide-borde">
          {FILAS_TIPO.map(([nombre, clase, medidas, ejemplo]) => (
            <div
              key={nombre}
              className="grid grid-cols-[96px_72px_1fr] items-baseline gap-3 py-2 first:pt-0"
            >
              <span className="text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2">
                {nombre}
              </span>
              <span className="tabular-nums text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
                {medidas}
              </span>
              <span className={`${clase} text-texto`}>{ejemplo}</span>
            </div>
          ))}
        </div>
        <div className="tabular-nums mt-4 flex flex-col text-[length:var(--texto-cuerpo)] leading-[20px] text-texto">
          <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
            Dígitos tabulares alineados
          </span>
          <span className="text-right">$ 1.111.111</span>
          <span className="text-right">$ 8.888.888</span>
          <span className="text-right">$ 1.000</span>
        </div>
      </Seccion>
    </>
  );
}
