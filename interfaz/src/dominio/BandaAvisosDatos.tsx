import { useState } from "react";
import { Boton, Chip, cn } from "../ui";

interface AvisoEstructurado {
  titulo: string;
  resumen: string;
  detalleTecnico: string | null;
  categoria: string;
}

function resumirAviso(crudo: string): AvisoEstructurado {
  const texto = crudo.trim();
  const matchFuente = /^Fuente con problemas:\s*([^.]+)\.\s*(.+)$/i.exec(texto);
  if (matchFuente?.[1] && matchFuente[2]) {
    const nombreFuente = matchFuente[1].trim();
    const resto = matchFuente[2].trim();
    let resumen = "La fuente no respondió a tiempo; se usó el último dato guardado.";
    if (/HTTP\s+(\d{3})/i.test(resto)) {
      const code = /HTTP\s+(\d{3})/i.exec(resto)?.[1] ?? "";
      resumen = `La fuente devolvió HTTP ${code}; se conservó el último cierre guardado.`;
    } else if (/validation error/i.test(resto)) {
      resumen = "La fuente cambió el formato de respuesta; se usó el último dato guardado.";
    } else if (/timeout|timed out/i.test(resto)) {
      resumen = "Tiempo de espera agotado al consultar la fuente; se usó el último dato guardado.";
    }
    return {
      titulo: nombreFuente.replace(/_/g, " "),
      resumen,
      detalleTecnico: resto,
      categoria: "Fuente",
    };
  }

  if (/salto de [+\-−]?\d+/i.test(texto)) {
    const ticker = texto.split(":")[0]?.trim() || "Cotización";
    return {
      titulo: `${ticker} · variación inusual`,
      resumen: texto.includes(":") ? texto.slice(texto.indexOf(":") + 1).trim() : texto,
      detalleTecnico: null,
      categoria: "Precio",
    };
  }

  return {
    titulo: "Validación de datos",
    resumen: texto,
    detalleTecnico: null,
    categoria: "Dato",
  };
}

export function BandaAvisosDatos({
  avisos,
  className,
}: {
  avisos: readonly string[];
  className?: string;
}) {
  const [expandido, setExpandido] = useState(false);

  if (avisos.length === 0) return null;

  const items = avisos.map(resumirAviso);
  const primero = items[0];
  const resumenCabecera =
    items.length === 1 && primero
      ? `${primero.titulo}: ${primero.resumen}`
      : `${items.length} observaciones en fuentes y precios · se priorizaron datos guardados verificados`;

  return (
    <section
      aria-label="Avisos sobre los datos"
      className={cn(
        "rounded-[var(--radio-lg)] border border-borde bg-superficie/90 shadow-[var(--sombra-1)]",
        className,
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5">
        <div className="flex min-w-0 flex-1 items-center gap-2.5">
          <span aria-hidden="true" className="h-2 w-2 shrink-0 rounded-full bg-cautela" />
          <span className="shrink-0 text-xs font-semibold text-texto">Avisos sobre los datos</span>
          <Chip tono="cautela">{String(avisos.length)}</Chip>
          <span className="truncate text-xs text-texto-2">{resumenCabecera}</span>
        </div>
        <Boton
          variante="fantasma"
          tamano="sm"
          icono={expandido ? "X" : "Info"}
          aria-expanded={expandido}
          onClick={() => setExpandido((v) => !v)}
        >
          {expandido ? "Ocultar detalle" : "Ver detalle"}
        </Boton>
      </div>

      {expandido ? (
        <ul className="m-0 flex list-none flex-col gap-2 border-t border-borde bg-hundido/60 px-3.5 py-3">
          {items.map((it, idx) => (
            <li
              key={idx}
              className="rounded-[var(--radio-md)] border border-borde bg-superficie px-3 py-2 text-xs"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-texto">{it.titulo}</span>
                <Chip tono="neutral">{it.categoria}</Chip>
              </div>
              <p className="m-0 mt-1 text-texto-2">{it.resumen}</p>
              {it.detalleTecnico ? (
                <details className="mt-1.5">
                  <summary className="cursor-pointer text-[11px] font-medium text-texto-3 hover:text-texto-2">
                    Ver detalle técnico
                  </summary>
                  <p className="fuente-mono m-0 mt-1 break-all rounded-[var(--radio-sm)] bg-hundido p-2 text-[11px] text-texto-3">
                    {it.detalleTecnico}
                  </p>
                </details>
              ) : null}
            </li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
