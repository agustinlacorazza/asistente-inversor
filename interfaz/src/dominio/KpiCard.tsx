import { extent } from "d3-array";
import { scaleLinear } from "d3-scale";
import { line } from "d3-shape";
import { useState, type ReactNode } from "react";
import { CampoMonto, cn, Icono } from "../ui";
import { lineaDeProcedencia } from "../formato/procedencia";
import { Cifra, type FormatoCifra, type Procedencia } from "./Cifra";
import { LineaProcedencia } from "./LineaProcedencia";
import { Variacion } from "./Variacion";

export interface PropiedadesKpiCard {
  etiqueta: string;
  valor: number | string | null | undefined;
  formato?: FormatoCifra;
  decimales?: number;
  /** Obligatoria: sin ella no compila. `null` dice «sin dato» a la vista. */
  procedencia: Procedencia | null;
  unidad?: string;
  contexto?: ReactNode;
  variacion?: { valor: number; periodo?: string };
  serie?: number[];
  editable?: { alConfirmar: (valor: number) => void; minimo?: number; paso?: number };
  className?: string;
}

function MiniSparkline({ serie, positivo }: { serie: number[]; positivo?: boolean | null }) {
  const validos = serie.filter(Number.isFinite);
  if (validos.length < 2) return null;
  const ancho = 72;
  const alto = 24;
  const [minV = 0, maxV = 1] = extent(validos);
  const sx = scaleLinear()
    .domain([0, validos.length - 1])
    .range([3, ancho - 4]);
  const sy = scaleLinear()
    .domain([minV, maxV === minV ? minV + 1 : maxV])
    .range([alto - 4, 4]);
  const d =
    line<number>()
      .x((_v, i) => sx(i))
      .y((v) => sy(v))(validos) ?? "";
  const ultimoX = sx(validos.length - 1);
  const ultimoY = sy(validos[validos.length - 1] ?? minV);
  const trazo =
    positivo === true
      ? "var(--positivo)"
      : positivo === false
        ? "var(--negativo)"
        : "var(--texto-3)";

  return (
    <svg
      aria-hidden="true"
      width={ancho}
      height={alto}
      viewBox={`0 0 ${ancho} ${alto}`}
      className="shrink-0 overflow-visible"
    >
      <path d={d} fill="none" stroke={trazo} strokeWidth={1.5} strokeLinecap="round" />
      <circle cx={ultimoX} cy={ultimoY} r={1.5} fill={trazo} />
    </svg>
  );
}

export function KpiCard({
  etiqueta,
  valor,
  formato = "numero",
  decimales = 2,
  procedencia,
  unidad,
  contexto,
  variacion,
  serie,
  editable,
  className,
}: PropiedadesKpiCard) {
  const [editando, setEditando] = useState(false);
  const [borrador, setBorrador] = useState<number | null>(() =>
    typeof valor === "number" ? valor : Number(valor ?? 0),
  );
  const [errorEdit, setErrorEdit] = useState<string | undefined>(undefined);

  const tendenciaSpark =
    variacion !== undefined
      ? variacion.valor > 0.0005
        ? true
        : variacion.valor < -0.0005
          ? false
          : null
      : null;

  const confirmarEdicion = (val: number | null) => {
    if (!editable) return;
    const min = editable.minimo ?? 1;
    if (val === null || !Number.isFinite(val) || val < min) {
      setErrorEdit(`Ingresá un monto válido (mínimo ${min}).`);
      return;
    }
    setErrorEdit(undefined);
    setEditando(false);
    editable.alConfirmar(val);
  };

  return (
    <article
      data-superficie="metrica"
      data-metrica-card=""
      className={cn(
        "flex min-h-[112px] flex-col justify-between rounded-[var(--radio-lg)] border border-borde-tarjeta bg-superficie p-5",
        className,
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <span className="text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2">
          {etiqueta}
        </span>
        {editable && !editando ? (
          <button
            type="button"
            aria-label={`Editar ${etiqueta}`}
            onClick={() => {
              setBorrador(typeof valor === "number" ? valor : Number(valor ?? 0));
              setErrorEdit(undefined);
              setEditando(true);
            }}
            className="inline-flex h-6 w-6 items-center justify-center rounded-[var(--radio-sm)] border-0 bg-transparent text-texto-3 transition-colors duration-[var(--dur-rapida)] hover:bg-hover hover:text-texto cursor-pointer"
          >
            <Icono nombre="Pencil" size={14} />
          </button>
        ) : null}
      </div>

      {editando && editable ? (
        <div className="my-1">
          <CampoMonto
            etiqueta={etiqueta}
            ocultarEtiqueta
            enfocarAlMontar
            valor={borrador}
            minimo={editable.minimo ?? 1}
            paso={editable.paso ?? 10_000}
            error={errorEdit}
            alCambiar={(v) => {
              setBorrador(v);
              confirmarEdicion(v);
            }}
            onEscape={() => {
              setErrorEdit(undefined);
              setEditando(false);
            }}
          />
        </div>
      ) : (
        <div className="mt-2 flex items-baseline justify-between gap-2">
          <div className="flex flex-wrap items-baseline gap-2 min-w-0">
            <Cifra
              etiqueta={etiqueta}
              valor={valor}
              formato={formato}
              decimales={decimales}
              procedencia={procedencia}
              unidad={unidad}
              tamano="kpi"
              className="tracking-[-0.015em]"
            />
            {variacion ? <Variacion valor={variacion.valor} /> : null}
          </div>
          {serie ? <MiniSparkline serie={serie} positivo={tendenciaSpark} /> : null}
        </div>
      )}

      {contexto || variacion?.periodo ? (
        <p className="m-0 mt-1 truncate text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
          {contexto ?? variacion?.periodo}
        </p>
      ) : null}
      <LineaProcedencia texto={lineaDeProcedencia(procedencia)} className="mt-2" />
    </article>
  );
}
