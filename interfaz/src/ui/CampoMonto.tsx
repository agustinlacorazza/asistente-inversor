import { useEffect, useId, useState, type KeyboardEvent } from "react";
import { parsearMontoArs, pesos } from "../formato";
import { cn } from "./cn";

export interface PropiedadesCampoMonto {
  etiqueta: string;
  valor: number | null;
  alCambiar: (valor: number | null) => void;
  paso?: number;
  minimo?: number;
  error?: string;
  ayuda?: string;
  disabled?: boolean;
  className?: string;
}

export function CampoMonto({
  etiqueta,
  valor,
  alCambiar,
  paso = 10_000,
  minimo = 0,
  error,
  ayuda,
  disabled = false,
  className,
}: PropiedadesCampoMonto) {
  const inputId = useId();
  const [enfocado, setEnfocado] = useState(false);
  const [borrador, setBorrador] = useState(() => (valor === null ? "" : pesos(valor)));

  useEffect(() => {
    if (!enfocado) {
      setBorrador(valor === null ? "" : pesos(valor));
    }
  }, [valor, enfocado]);

  const confirmar = (texto: string) => {
    const num = parsearMontoArs(texto);
    if (num === null) {
      alCambiar(null);
      setBorrador("");
      return;
    }
    const acotado = Math.max(minimo, Math.round(num));
    alCambiar(acotado);
    setBorrador(pesos(acotado));
  };

  const manejarTecla = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "ArrowUp" || e.key === "ArrowDown") {
      e.preventDefault();
      const base = valor ?? 0;
      const delta = e.key === "ArrowUp" ? paso : -paso;
      const siguiente = Math.max(minimo, base + delta);
      alCambiar(siguiente);
      setBorrador(String(siguiente));
    } else if (e.key === "Enter") {
      confirmar(borrador);
    }
  };

  return (
    <div className={cn("flex flex-col gap-1", className)}>
      <label htmlFor={inputId} className="text-xs font-medium text-texto-2">
        {etiqueta}
      </label>
      <input
        id={inputId}
        type="text"
        inputMode="decimal"
        disabled={disabled}
        value={borrador}
        aria-invalid={error ? true : undefined}
        onFocus={() => {
          setEnfocado(true);
          setBorrador(valor === null ? "" : String(valor));
        }}
        onChange={(e) => setBorrador(e.target.value)}
        onBlur={() => {
          setEnfocado(false);
          confirmar(borrador);
        }}
        onKeyDown={manejarTecla}
        className={cn(
          "tabular-nums h-10 w-full rounded-[var(--radio-md)] border bg-hundido px-3.5 text-right text-base font-semibold text-texto transition-colors",
          error ? "border-negativo" : "border-borde focus:border-acento",
        )}
      />
      {ayuda && !error ? <p className="m-0 text-xs text-texto-3">{ayuda}</p> : null}
      {error ? (
        <p role="alert" className="m-0 text-xs text-negativo">
          {error}
        </p>
      ) : null}
    </div>
  );
}
