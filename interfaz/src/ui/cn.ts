import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

// Los tamaños de letra de la escala (`@theme inline` en tokens.css) son tamaños, no colores: sin esto
// `cn("text-texto", "text-kpi")` descartaría el color.
const combinar = extendTailwindMerge({
  extend: {
    classGroups: {
      "font-size": [
        {
          text: [
            "display",
            "metrica",
            "kpi",
            "titulo",
            "seccion",
            "cuerpo",
            "cuerpo-sm",
            "etiqueta",
          ],
        },
      ],
    },
  },
});

export function cn(...entradas: ClassValue[]): string {
  return combinar(clsx(entradas));
}
