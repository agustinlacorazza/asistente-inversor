import { GLOSARIO } from "../textos";
import { cn } from "./cn";
import { Globo } from "./Globo";

export interface PropiedadesTerminoGlosario {
  clave: keyof typeof GLOSARIO | string;
  etiqueta?: string;
  className?: string;
}

export function TerminoGlosario({ clave, etiqueta, className }: PropiedadesTerminoGlosario) {
  const entrada = GLOSARIO[clave];
  const textoVisible = etiqueta ?? entrada?.termino ?? String(clave);
  if (!entrada) {
    return <span className={className}>{textoVisible}</span>;
  }
  return (
    <Globo contenido={`${entrada.termino}: ${entrada.definicion}`}>
      <button
        type="button"
        className={cn(
          "inline-flex min-h-6 items-center border-0 border-b border-dotted border-borde-fuerte bg-transparent p-0 font-inherit text-inherit cursor-help",
          className,
        )}
      >
        {textoVisible}
      </button>
    </Globo>
  );
}
