import type { components } from "../api/esquema";
import { fechaCorta, numero, pesos, dolares, porcentaje } from "../formato";
import { cn, Globo, Icono } from "../ui";

export type Procedencia = components["schemas"]["ProcedenciaAPI"];

export type FormatoCifra = "numero" | "pesos" | "dolares" | "porcentaje" | "texto";

export interface PropiedadesCifra {
  etiqueta?: string;
  valor: number | string | null | undefined;
  formato?: FormatoCifra;
  decimales?: number;
  procedencia?: Procedencia | null;
  unidad?: string;
  className?: string;
}

export function formatearCifra(
  valor: number | string | null | undefined,
  formato: FormatoCifra = "numero",
  decimales = 2,
): string {
  if (valor === null || valor === undefined || valor === "") return "s/d";
  if (formato === "texto") return String(valor);
  const num = typeof valor === "number" ? valor : Number(valor);
  if (!Number.isFinite(num)) return "s/d";
  if (formato === "pesos") return pesos(num);
  if (formato === "dolares") return dolares(num);
  if (formato === "porcentaje") return porcentaje(num, decimales);
  return numero(num, decimales);
}

export function textoProcedencia(proc?: Procedencia | null): string {
  if (!proc) return "Procedencia no informada";
  const partes = [`Fuente: ${proc.fuente}`];
  if (proc.referencia) partes.push(proc.referencia);
  if (proc.fecha_dato) partes.push(`Dato del: ${fechaCorta(proc.fecha_dato)}`);
  partes.push(`Método: ${proc.metodo}`);
  return partes.join(" · ");
}

export function Cifra({
  etiqueta,
  valor,
  formato = "numero",
  decimales = 2,
  procedencia,
  unidad,
  className,
}: PropiedadesCifra) {
  const texto = formatearCifra(valor, formato, decimales);
  const completo = unidad && texto !== "s/d" ? `${texto} ${unidad}` : texto;
  const info = textoProcedencia(procedencia);

  const cuerpo = (
    <span
      data-procedencia={info}
      className={cn(
        "tabular-nums inline-flex items-center gap-1 font-medium text-texto",
        className,
      )}
    >
      <span>{completo}</span>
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

  return cuerpo;
}
