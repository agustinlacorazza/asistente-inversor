import { useLayoutEffect, useRef, useState, type RefObject } from "react";
import type { components } from "../api/esquema";
import {
  dolares,
  fechaCorta,
  numero,
  pesos,
  pesosCompacto,
  pesosConSigno,
  pesosEnPalabras,
  porcentaje,
  SIN_DATO_INTERNO,
} from "../formato";
import { cn, Esqueleto, Globo, Icono, SinDato } from "../ui";

export type Procedencia = components["schemas"]["ProcedenciaAPI"];

/**
 * Ancho que ocupa el botón de procedencia (ⓘ, 24 px) más su separación (4 px). La medición del modo compacto lo
 * descuenta del ancho útil: si cambia el botón de abajo, cambia esta constante.
 */
export const ANCHO_AVISO_PROCEDENCIA = 28;

/** Tamaños de la escala tipográfica: métrica 28/36, kpi 24/32 y cuerpo 14/20 (G26 §4.3). */
export type TamanoCifra = "metrica" | "kpi" | "cuerpo";

const CLASE_TAMANO: Record<TamanoCifra, string> = {
  metrica: "text-metrica font-semibold",
  kpi: "text-kpi font-semibold",
  cuerpo: "text-cuerpo font-medium",
};

/** Alto del esqueleto de cada tamaño: el del interlineado, para que la fila no salte al cargar. */
const CLASE_ESQUELETO: Record<TamanoCifra, string> = {
  metrica: "h-9",
  kpi: "h-8",
  cuerpo: "h-5",
};

export type FormatoCifra = "numero" | "pesos" | "dolares" | "porcentaje" | "texto";

export interface PropiedadesCifra {
  etiqueta?: string;
  valor: number | string | null | undefined;
  formato?: FormatoCifra;
  decimales?: number;
  procedencia?: Procedencia | null;
  unidad?: string;
  motivoSinDato?: string;
  className?: string;
  /**
   * Tamaño de la escala: `metrica` (28/36), `kpi` (24/32) o `cuerpo` (14/20). Sin la prop, la cifra hereda el
   * tamaño de su contenedor. La cifra va siempre en `--texto`: el signo lo da «+/−», nunca el color.
   */
  tamano?: TamanoCifra;
  /** Mientras se calcula: un esqueleto de la altura del `tamano`, sin caja. */
  cargando?: boolean;
  /**
   * Solo en pesos (G24 §1.3). `"auto"` (por defecto) muestra la cifra completa si entra en el ancho de su
   * contenedor y compacta («$ 1,12 M») si no; `"no"` nunca compacta; `"si"` siempre compacta.
   */
  compacta?: "auto" | "no" | "si";
  /** Solo en pesos: el positivo lleva «+» y el monto se redondea al peso («+$ 25.000»). */
  signo?: boolean;
}

export function formatearCifra(
  valor: number | string | null | undefined,
  formato: FormatoCifra = "numero",
  decimales = 2,
): string {
  if (valor === null || valor === undefined || valor === "") return SIN_DATO_INTERNO;
  if (formato === "texto") return String(valor);
  const num = typeof valor === "number" ? valor : Number(valor);
  if (!Number.isFinite(num)) return SIN_DATO_INTERNO;
  if (formato === "pesos") return pesos(num);
  if (formato === "dolares") return dolares(num);
  if (formato === "porcentaje") return porcentaje(num, decimales);
  return numero(num, decimales);
}

export function textoProcedencia(proc?: Procedencia | null): string {
  if (!proc) return "La fuente no informó este dato";
  const partes = [`Fuente: ${proc.fuente}`];
  if (proc.referencia) partes.push(proc.referencia);
  if (proc.fecha_dato) partes.push(`Dato del: ${fechaCorta(proc.fecha_dato)}`);
  partes.push(`Método: ${proc.metodo}`);
  return partes.join(" · ");
}

/** Texto completo de la cifra: con `signo` es siempre en pesos enteros y con signo explícito. */
function textoCompleto(
  valor: number | string | null | undefined,
  formato: FormatoCifra,
  decimales: number,
  signo: boolean,
): string {
  if (signo && formato === "pesos" && valor !== null && valor !== undefined && valor !== "") {
    const num = typeof valor === "number" ? valor : Number(valor);
    if (Number.isFinite(num)) return pesosConSigno(num);
  }
  return formatearCifra(valor, formato, decimales);
}

/**
 * Decide por medición si la cifra entra: compara el ancho del texto completo (un medidor oculto que repite el
 * texto con CSS, sin duplicarlo en el DOM) con el ancho útil del contenedor (el elemento padre). Si el entorno no
 * puede medir (jsdom, ancho 0) deja la cifra completa.
 */
function useCompactaPorAncho(
  activo: boolean,
  texto: string,
  reservado: number,
): {
  raiz: RefObject<HTMLSpanElement | null>;
  medidor: RefObject<HTMLSpanElement | null>;
  compacta: boolean;
} {
  const raiz = useRef<HTMLSpanElement | null>(null);
  const medidor = useRef<HTMLSpanElement | null>(null);
  const [compacta, setCompacta] = useState(false);

  useLayoutEffect(() => {
    const padre = raiz.current?.parentElement;
    const nodoMedidor = medidor.current;
    if (!activo || !padre || !nodoMedidor) {
      setCompacta(false);
      return;
    }
    const medir = () => {
      const estilo = window.getComputedStyle(padre);
      const util =
        padre.clientWidth -
        (parseFloat(estilo.paddingLeft) || 0) -
        (parseFloat(estilo.paddingRight) || 0) -
        reservado;
      const completo = nodoMedidor.getBoundingClientRect().width;
      setCompacta(util > 0 && completo > 0 && completo > util);
    };
    medir();
    if (typeof ResizeObserver !== "function") return;
    const observador = new ResizeObserver(medir);
    observador.observe(padre);
    return () => observador.disconnect();
  }, [activo, texto, reservado]);

  return { raiz, medidor, compacta };
}

function CifraNumerica({
  texto,
  valor,
  formato,
  etiqueta,
  procedencia,
  info,
  unidad,
  compacta: modo,
  signo,
  tamano,
  className,
}: {
  texto: string;
  valor: number | string | null | undefined;
  formato: FormatoCifra;
  etiqueta?: string;
  procedencia?: Procedencia | null;
  info: string;
  unidad?: string;
  compacta: "auto" | "no" | "si";
  signo: boolean;
  tamano?: TamanoCifra;
  className?: string;
}) {
  const admiteCompacta = formato === "pesos" && typeof valorNumerico(valor) === "number";
  const completo = unidad ? `${texto} ${unidad}` : texto;
  const {
    raiz,
    medidor,
    compacta: porAncho,
  } = useCompactaPorAncho(
    admiteCompacta && modo === "auto",
    completo,
    procedencia ? ANCHO_AVISO_PROCEDENCIA : 0,
  );
  const compactar = admiteCompacta && (modo === "si" || (modo === "auto" && porAncho));
  const num = valorNumerico(valor);

  const cuerpo =
    compactar && num !== null ? (
      <>
        <Globo contenido={completo}>
          <span aria-hidden="true" data-compacta="si" className="whitespace-nowrap">
            {pesosCompacto(num, { signo })}
          </span>
        </Globo>
        <span className="sr-only">
          {etiqueta ? `${etiqueta}: ` : ""}
          {pesosEnPalabras(num, { signo })}
        </span>
      </>
    ) : (
      <span className="whitespace-nowrap">{completo}</span>
    );

  return (
    <span
      ref={raiz}
      data-procedencia={info}
      className={cn(
        "tabular-nums inline-flex max-w-full items-center gap-1 font-medium text-texto",
        tamano ? CLASE_TAMANO[tamano] : "",
        className,
      )}
    >
      {admiteCompacta && modo === "auto" ? (
        <span
          ref={medidor}
          aria-hidden="true"
          data-medidor="si"
          data-texto={completo}
          className="pointer-events-none invisible fixed left-0 top-0 whitespace-nowrap after:content-[attr(data-texto)]"
        />
      ) : null}
      {cuerpo}
      {procedencia ? (
        <Globo contenido={info}>
          <button
            type="button"
            aria-label={etiqueta ? `Procedencia de ${etiqueta}: ${info}` : `Procedencia: ${info}`}
            className="inline-flex h-6 w-6 min-h-6 min-w-6 items-center justify-center rounded-full border-0 bg-transparent p-0 text-texto-3 hover:text-texto cursor-help"
          >
            <Icono nombre="Info" size={13} />
          </button>
        </Globo>
      ) : null}
    </span>
  );
}

function valorNumerico(valor: number | string | null | undefined): number | null {
  if (valor === null || valor === undefined || valor === "") return null;
  const num = typeof valor === "number" ? valor : Number(valor);
  return Number.isFinite(num) ? num : null;
}

export function Cifra({
  etiqueta,
  valor,
  formato = "numero",
  decimales = 2,
  procedencia,
  unidad,
  motivoSinDato,
  className,
  tamano,
  cargando = false,
  compacta = "auto",
  signo = false,
}: PropiedadesCifra) {
  if (cargando) {
    return (
      <Esqueleto
        retardoMs={0}
        className={cn("w-28", CLASE_ESQUELETO[tamano ?? "cuerpo"], className)}
      />
    );
  }
  const texto = textoCompleto(valor, formato, decimales, signo);
  const info = textoProcedencia(procedencia);

  if (texto === SIN_DATO_INTERNO) {
    const motivo = motivoSinDato ?? (procedencia ? info : "La fuente no informó este dato");
    return (
      <span data-procedencia={motivo} className={cn("inline-flex items-center gap-1", className)}>
        <SinDato
          tamano={tamano === "cuerpo" ? "cuerpo" : tamano ? "cifra" : "etiqueta"}
          motivo={motivo}
          className={tamano === "metrica" ? "text-metrica" : undefined}
        />
      </span>
    );
  }

  return (
    <CifraNumerica
      texto={texto}
      valor={valor}
      formato={formato}
      etiqueta={etiqueta}
      procedencia={procedencia}
      info={info}
      unidad={unidad}
      compacta={compacta}
      signo={signo}
      tamano={tamano}
      className={className}
    />
  );
}
