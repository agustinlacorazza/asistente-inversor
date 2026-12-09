import { cn } from "./cn";
import { Icono, type NombreIcono } from "./Icono";

export type EstadoPaso = "pendiente" | "actual" | "en_curso" | "completo" | "saltado" | "error";

export interface PasoItem {
  id: string;
  titulo: string;
  estado: EstadoPaso;
  detalle?: string;
}

const VISUAL_PASO: Record<EstadoPaso, { icono: NombreIcono; color: string; etiqueta: string }> = {
  pendiente: { icono: "CircleDashed", color: "text-texto-3", etiqueta: "Pendiente" },
  actual: { icono: "CircleDot", color: "text-acento", etiqueta: "Paso actual" },
  en_curso: { icono: "LoaderCircle", color: "text-acento animate-spin", etiqueta: "En curso" },
  completo: { icono: "CircleCheck", color: "text-positivo", etiqueta: "Completo" },
  saltado: { icono: "CircleMinus", color: "text-texto-3", etiqueta: "Saltado" },
  error: { icono: "OctagonAlert", color: "text-negativo", etiqueta: "Error" },
};

export function Pasos({ items, className }: { items: PasoItem[]; className?: string }) {
  return (
    <ol className={cn("m-0 flex list-none flex-col gap-2 p-0", className)}>
      {items.map((p) => {
        const vis = VISUAL_PASO[p.estado];
        return (
          <li
            key={p.id}
            className="flex items-start gap-2.5 rounded-[var(--radio-md)] border border-borde bg-superficie px-3 py-2"
          >
            <Icono nombre={vis.icono} size={16} className={cn("mt-0.5 shrink-0", vis.color)} />
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-medium text-texto">{p.titulo}</span>
                <span className="text-xs text-texto-3">{vis.etiqueta}</span>
              </div>
              {p.detalle ? <p className="m-0 mt-0.5 text-xs text-texto-2">{p.detalle}</p> : null}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
