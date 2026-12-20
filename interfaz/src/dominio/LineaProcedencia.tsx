import { PREFIJO_LECTOR_FUENTE } from "../formato/procedencia";
import { cn } from "../ui";

/**
 * La línea de procedencia de una tarjeta de métrica (G27 §2.1): una sola línea de 12/16 en `--texto-3`, pegada al
 * borde de abajo. El texto lo arma `lineaProcedencia`; acá solo se dibuja. El lector de pantalla oye «Fuente: …».
 */
export function LineaProcedencia({ texto, className }: { texto: string; className?: string }) {
  return (
    <p
      data-procedencia-linea
      className={cn(
        "m-0 mt-auto overflow-hidden text-ellipsis whitespace-nowrap text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3",
        className,
      )}
    >
      <span className="sr-only">{PREFIJO_LECTOR_FUENTE}</span>
      {texto}
    </p>
  );
}
