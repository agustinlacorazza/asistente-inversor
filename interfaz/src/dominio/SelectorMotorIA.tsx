import { useEstadoIA, useEstadoIALocal } from "../funciones/informe";
import type { MotorIA } from "../funciones/motorIA";
import { Chip, Interruptor, TarjetaOpcion } from "../ui";
import { nombreProveedor } from "./EstadoProveedorIA";

export type RespaldoMotor = boolean;

const NIVEL: Record<string, string> = {
  local: "sin costo, se queda en tu computadora",
  free_tier: "nivel gratuito",
  paid_tier: "de pago",
};

export interface PropiedadesSelectorMotorIA {
  /** `null` es «automático»: se usan las rutas de `ia.json`. */
  valor: string | null;
  alCambiar: (motor: MotorIA | null) => void;
  respaldoExterno: boolean;
  alCambiarRespaldo: (permitir: boolean) => void;
}

/** Elige con qué motor se hace una acción de IA; recuerda la elección quien lo usa. */
export function SelectorMotorIA({
  valor,
  alCambiar,
  respaldoExterno,
  alCambiarRespaldo,
}: PropiedadesSelectorMotorIA) {
  const ia = useEstadoIA();
  const local = useEstadoIALocal();
  const proveedores = (ia.data?.proveedores ?? []).filter(
    (p) => p.proveedor === "local" || Boolean(p.origen_clave),
  );
  const localListo = Boolean(local.data?.modelo_listo);

  return (
    <div className="flex flex-col gap-2" role="group" aria-label="Motor de IA">
      <TarjetaOpcion
        titulo="Automático"
        descripcion="Usa el orden que tenés configurado en Sistema → IA."
        seleccionada={valor === null}
        alElegir={() => alCambiar(null)}
      />
      {proveedores.map((p) => {
        const esLocal = p.proveedor === "local";
        const disponible = esLocal ? localListo : p.estado === "listo";
        const modelo = esLocal
          ? (local.data?.modelo_configurado ?? p.modelo_principal ?? "modelo local")
          : (p.modelo_principal ?? "predeterminado");
        const titulo = `${nombreProveedor(p.proveedor)} · ${modelo}`;
        const estado = esLocal
          ? localListo
            ? "Listo"
            : "No instalado"
          : p.estado === "listo"
            ? "Listo"
            : p.texto || p.estado;
        return (
          <TarjetaOpcion
            key={p.proveedor}
            titulo={titulo}
            descripcion={NIVEL[p.nivel] ?? p.nivel}
            seleccionada={valor === p.proveedor}
            alElegir={() => {
              if (disponible) alCambiar(p.proveedor as MotorIA);
            }}
            extra={<Chip tono={disponible ? "positivo" : "cautela"}>{estado}</Chip>}
          />
        );
      })}
      {valor === "local" ? (
        <Interruptor
          etiqueta="Si el modelo local falla, usar otro proveedor"
          descripcion="Apagado: nunca se llama a un servicio externo. Encendido: puede tener costo."
          activo={respaldoExterno}
          alCambiar={alCambiarRespaldo}
        />
      ) : null}
    </div>
  );
}
