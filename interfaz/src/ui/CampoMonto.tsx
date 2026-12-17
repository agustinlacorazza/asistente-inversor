import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { parsearMontoArs, pesos } from "../formato";
import { cn } from "./cn";
import { Icono } from "./Icono";

export interface PropiedadesCampoMonto {
  etiqueta: string;
  valor: number | null;
  alCambiar: (valor: number | null) => void;
  paso?: number;
  minimo?: number;
  error?: string;
  ayuda?: string;
  disabled?: boolean;
  ocultarEtiqueta?: boolean;
  onEscape?: () => void;
  enfocarAlMontar?: boolean;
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
  ocultarEtiqueta = false,
  onEscape,
  enfocarAlMontar = false,
  className,
}: PropiedadesCampoMonto) {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [enfocado, setEnfocado] = useState(false);
  const [borrador, setBorrador] = useState(() => (valor === null ? "" : pesos(valor)));

  useEffect(() => {
    if (enfocarAlMontar) {
      inputRef.current?.focus();
    }
  }, [enfocarAlMontar]);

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
    } else if (e.key === "Escape" && onEscape) {
      e.preventDefault();
      onEscape();
    }
  };

  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <label
        htmlFor={inputId}
        className={cn(
          ocultarEtiqueta
            ? "sr-only"
            : "text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2",
        )}
      >
        {etiqueta}
      </label>
      <div className="relative flex items-center">
        {enfocado ? (
          <span
            aria-hidden="true"
            className="pointer-events-none absolute left-2.5 text-[length:var(--texto-cuerpo)] text-texto-3"
          >
            $
          </span>
        ) : null}
        <input
          ref={inputRef}
          id={inputId}
          type="text"
          inputMode="decimal"
          disabled={disabled}
          value={borrador}
          aria-invalid={error ? true : undefined}
          onFocus={(e) => {
            setEnfocado(true);
            setBorrador(valor === null ? "" : String(valor));
            e.currentTarget.select();
          }}
          onChange={(e) => setBorrador(e.target.value)}
          onBlur={() => {
            setEnfocado(false);
            confirmar(borrador);
          }}
          onKeyDown={manejarTecla}
          className={cn(
            "tabular-nums h-8 w-full rounded-[var(--radio-md)] border bg-hundido pr-2.5 text-right text-[length:var(--texto-cuerpo)] leading-[20px] font-medium text-texto transition-colors duration-[var(--dur-rapida)]",
            enfocado ? "pl-6" : "pl-2.5",
            error
              ? "border-negativo"
              : "border-borde-fuerte hover:border-texto-3 focus:border-acento",
          )}
        />
      </div>
      {ayuda && !error ? (
        <p className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
          {ayuda}
        </p>
      ) : null}
      {error ? (
        <p
          role="alert"
          className="m-0 inline-flex items-center gap-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-negativo"
        >
          <Icono nombre="CircleAlert" size={12} className="shrink-0" />
          <span>{error}</span>
        </p>
      ) : null}
    </div>
  );
}
