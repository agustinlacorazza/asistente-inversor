import { useEffect, useState } from "react";
import { TEXTOS } from "../textos";
import { Chip } from "../ui";
import { contrastesVivos, type FilaContraste } from "./contrasteVivo";

/** Las escalas de 12 pasos que define `tokens.css` (la 14ª de la spec es el par neutral, que usa `--gris`). */
const ESCALAS = [
  "gris",
  "azul",
  "verde",
  "ambar",
  "rojo",
  "serie-1",
  "serie-2",
  "serie-3",
  "serie-4",
  "serie-5",
  "serie-6",
  "serie-7",
  "serie-8",
] as const;

const PASOS = Array.from({ length: 12 }, (_, i) => i + 1);

function Barra({ escala, tema }: { escala: string; tema: "claro" | "oscuro" }) {
  return (
    <div className="flex flex-col gap-1">
      <span className="text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
        {escala}
      </span>
      <div data-tema={tema} className="grid grid-cols-12 gap-px">
        {PASOS.map((paso) => (
          <div key={paso} style={{ backgroundColor: `var(--${escala}-${paso})` }} className="h-8" />
        ))}
      </div>
      <div aria-hidden="true" className="grid grid-cols-12 gap-px">
        {PASOS.map((paso) => (
          <span
            key={paso}
            className="tabular-nums text-center text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
          >
            {paso}
          </span>
        ))}
      </div>
    </div>
  );
}

/** Una columna de escalas con las primitivas de un tema forzado (`data-tema` solo en los casilleros). */
function Tema({ tema }: { tema: "claro" | "oscuro" }) {
  return (
    <div className="flex flex-col gap-2">
      <h4 className="m-0 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
        {tema === "claro" ? "Claro" : "Oscuro"}
      </h4>
      {ESCALAS.map((e) => (
        <Barra key={e} escala={e} tema={tema} />
      ))}
    </div>
  );
}

/** Los contrastes se recalculan cuando cambia el tema de la página (atributo `data-tema` de `<html>`). */
function useContrastes(): FilaContraste[] {
  const [filas, setFilas] = useState<FilaContraste[]>([]);
  useEffect(() => {
    const calcular = () => setFilas(contrastesVivos());
    calcular();
    const obs = new MutationObserver(calcular);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-tema"] });
    return () => obs.disconnect();
  }, []);
  return filas;
}

export function MuestrarioG26Escalas() {
  const filas = useContrastes();
  return (
    <section
      aria-label="Escalas y contrastes"
      className="rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie p-[var(--esp-tarjeta)]"
    >
      <h2 className="m-0 mb-1 text-[length:var(--texto-titulo-seccion)] leading-6 font-semibold text-texto">
        Escalas de color
      </h2>
      <p className="m-0 mb-4 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2">
        Doce pasos por escala, claro y oscuro lado a lado. Los contrastes de abajo se leen del CSS
        en vivo: si el CSS y la spec se separan, una fila se marca ✗.
      </p>
      <div className="grid gap-4 md:grid-cols-2">
        <Tema tema="claro" />
        <Tema tema="oscuro" />
      </div>
      <h3 className="m-0 mt-6 mb-2 text-[length:var(--texto-cuerpo-sm)] leading-[20px] font-semibold text-texto">
        Contrastes del tema actual
      </h3>
      <table className="w-full border-collapse text-[length:var(--texto-etiqueta)] leading-[16px]">
        <thead>
          <tr className="text-left text-texto-2">
            <th className="py-1 pr-3 font-medium">Id</th>
            <th className="py-1 pr-3 font-medium">Par</th>
            <th className="tabular-nums py-1 pr-3 text-right font-medium">Mínimo</th>
            <th className="tabular-nums py-1 pr-3 text-right font-medium">Medido</th>
            <th className="py-1 font-medium">Resultado</th>
          </tr>
        </thead>
        <tbody>
          {filas.map((f) => (
            <tr key={f.id} className="border-t border-borde" data-contraste={f.id}>
              <td className="py-1 pr-3 text-texto">{f.id}</td>
              <td className="py-1 pr-3 text-texto-2">{f.par}</td>
              <td className="tabular-nums py-1 pr-3 text-right text-texto-2">
                {f.minimo.toLocaleString("es-AR")}
              </td>
              <td className="tabular-nums py-1 pr-3 text-right text-texto">
                {f.medido === null
                  ? TEXTOS.estados.sinDato
                  : f.medido.toLocaleString("es-AR", { maximumFractionDigits: 2 })}
              </td>
              <td className="py-1">
                <Chip tono={f.cumple ? "positivo" : "negativo"}>
                  {f.cumple ? "✓ cumple" : "✗ no cumple"}
                </Chip>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
