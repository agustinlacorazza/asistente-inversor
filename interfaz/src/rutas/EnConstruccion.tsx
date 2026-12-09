import { TEXTOS } from "../textos";
import { EstadoVacio, Tarjeta } from "../ui";

export function EnConstruccion({ nombre }: { nombre: string }) {
  return (
    <Tarjeta titulo={nombre} subtitulo="Etapa siguiente">
      <EstadoVacio
        icono="CircleDashed"
        titulo={TEXTOS.estados.enConstruccionTitulo}
        descripcion={TEXTOS.estados.enConstruccionDetalle}
      />
    </Tarjeta>
  );
}
