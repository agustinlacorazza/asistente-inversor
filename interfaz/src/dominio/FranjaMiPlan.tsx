import { Link } from "@tanstack/react-router";
import type { TarjetaMiPlanApi } from "../funciones/miPlan";
import { fechaDiaMes, variacion } from "../formato";
import { TEXTOS } from "../textos";
import { etiquetaPlan } from "../textos/etiquetas";
import { Chip, Esqueleto, Tarjeta } from "../ui";

const T = TEXTOS.miPlan;
const Z = TEXTOS.decidir.zonas.miPlan;

const TONO_ESTADO = {
  en_curso: "info",
  para_revisar: "cautela",
  terminado_gano: "positivo",
  terminado_no_gano: "negativo",
} as const;

const MAXIMO_FILAS = 2;

export function EsqueletoFranjaMiPlan() {
  return <Esqueleto className="h-10 w-full" />;
}

/**
 * «Mi plan» como una franja de una fila por plan (G27 §1.5): el estado, cuánto le ganó a la inflación y el enlace al
 * seguimiento. Sin tabla de meses ni «Para revisar»: ese detalle vive en Seguimiento.
 */
export function FranjaMiPlan({ tarjetas }: { tarjetas: readonly TarjetaMiPlanApi[] }) {
  // Lo que pide atención va primero: no puede quedar escondido en el «y 1 más».
  const ordenadas = [...tarjetas].sort(
    (a, b) => Number(b.estado === "para_revisar") - Number(a.estado === "para_revisar"),
  );
  const visibles = ordenadas.slice(0, MAXIMO_FILAS);
  const resto = tarjetas.length - visibles.length;
  return (
    <Tarjeta
      etiqueta={Z.region}
      superficie="linea"
      datos={{ "data-testid": "franja-mi-plan" }}
      className="px-4 py-3"
      classNameContenido="flex flex-col gap-2"
    >
      <h3 className="sr-only">{Z.region}</h3>
      {visibles.map((t) => (
        <div key={t.plan_id} className="flex min-h-10 flex-wrap items-center gap-x-3 gap-y-1">
          {t.estado === "en_curso" ? (
            <Chip tono="info" conIcono>
              {T.estados[t.estado]}
            </Chip>
          ) : (
            <Chip tono={TONO_ESTADO[t.estado]}>{T.estados[t.estado]}</Chip>
          )}
          <p className="m-0 min-w-0 flex-1 text-[length:var(--texto-cuerpo-sm)] leading-[20px] text-texto-2">
            {`${Z.fila(etiquetaPlan(t.perfil), t.horizonte, fechaDiaMes(t.desde))}: ${Z.acumulado(
              variacion(t.acumulado_real),
            )} ${Z.ganados(t.meses_ganados, t.meses_total)}`}
          </p>
          <Link
            to="/estrategia"
            search={{ pestana: "seguimiento" }}
            aria-label={Z.verSeguimientoNombre}
            className="text-[length:var(--texto-cuerpo-sm)] text-acento underline-offset-[3px] hover:underline"
          >
            {Z.verSeguimiento}
          </Link>
        </div>
      ))}
      {resto > 0 ? (
        <p className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
          {Z.masPlanes(resto)}
        </p>
      ) : null}
    </Tarjeta>
  );
}
