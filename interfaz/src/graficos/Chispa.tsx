import { extent } from "d3-array";
import { scaleLinear } from "d3-scale";
import { line } from "d3-shape";
import { SinDato } from "../ui";

export interface PropiedadesChispa {
  valores: number[];
  etiqueta: string;
  ancho?: number;
  alto?: number;
  positivo?: boolean;
  /** Dentro de una tarjeta que ya dice lo mismo en texto: sin rol de imagen (no es un gráfico para explorar). */
  decorativa?: boolean;
}

export function Chispa({
  valores,
  etiqueta,
  ancho = 96,
  alto = 28,
  positivo = true,
  decorativa = false,
}: PropiedadesChispa) {
  if (valores.length < 2) {
    return <SinDato />;
  }

  const [minV = 0, maxV = 1] = extent(valores);
  const domMin = minV === maxV ? minV - 1 : minV;
  const domMax = minV === maxV ? maxV + 1 : maxV;

  const x = scaleLinear()
    .domain([0, valores.length - 1])
    .range([2, ancho - 2]);
  const y = scaleLinear()
    .domain([domMin, domMax])
    .range([alto - 3, 3]);

  const path =
    line<number>()
      .x((_, i) => x(i))
      .y((v) => y(v))(valores) ?? "";

  const ultimo = valores[valores.length - 1] ?? 0;

  return (
    <svg
      data-chispa=""
      role={decorativa ? undefined : "img"}
      aria-label={decorativa ? undefined : etiqueta}
      aria-hidden={decorativa ? true : undefined}
      width={ancho}
      height={alto}
      viewBox={`0 0 ${ancho} ${alto}`}
      className="overflow-visible shrink-0"
    >
      <path
        d={path}
        fill="none"
        stroke={positivo ? "var(--s2)" : "var(--s5)"}
        strokeWidth={1.75}
        strokeLinecap="round"
      />
      <circle
        cx={x(valores.length - 1)}
        cy={y(ultimo)}
        r={2.5}
        fill={positivo ? "var(--s2)" : "var(--s5)"}
      />
    </svg>
  );
}
