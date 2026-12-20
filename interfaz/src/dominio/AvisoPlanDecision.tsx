import { MOTIVO_SIN_PLAN, type HorizontePlan, type PlanContexto } from "../motor";
import { TEXTOS } from "../textos";
import { Alerta, Chip } from "../ui";

/**
 * Qué plan está detrás de la lista de compras de «Decidir hoy» (G23): si el plan no está justificado se dice acá,
 * con el motivo que arma el servidor, y nunca se muestra como «recomendado».
 */
export function AvisoPlanDecision({
  clave,
  plan,
  hayContexto,
}: {
  clave: HorizontePlan;
  plan: PlanContexto | undefined;
  hayContexto: boolean;
}) {
  if (!hayContexto) return null;
  const T = TEXTOS.decidir;

  if (clave === "largo") {
    const noJustificado = plan?.justificado === false;
    const dif = plan?.diferencia_pp;
    // Si no hay nada que avisar, no se dibuja nada: «Sigue tu asignación estratégica» va en la línea de contexto.
    if (!noJustificado && !(plan?.alineado_con_planes === false && typeof dif === "number")) {
      return null;
    }
    return (
      <div className="flex flex-col gap-2" data-testid="aviso-plan-decision">
        {noJustificado ? (
          <Alerta variante="cautela" titulo={T.largoNoJustificadoTitulo}>
            {plan?.motivo ? `${plan.motivo} ` : ""}
            {T.largoNoJustificadoAyuda}
          </Alerta>
        ) : null}
        {plan?.alineado_con_planes === false && typeof dif === "number" ? (
          <Alerta variante="info">{T.largoNoAlineado(dif.toFixed(1).replace(".", ","))}</Alerta>
        ) : null}
      </div>
    );
  }

  if (!plan) {
    return (
      <div data-testid="aviso-plan-decision">
        <Alerta variante="cautela" titulo={T.planSinDatosTitulo}>
          {MOTIVO_SIN_PLAN} {T.planSinDatosAyuda}
        </Alerta>
      </div>
    );
  }

  if (plan.justificado === false) {
    const sinDatos = plan.origen === "sin_datos";
    return (
      <div className="flex flex-col gap-2" data-testid="aviso-plan-decision">
        <Alerta
          variante="cautela"
          titulo={sinDatos ? T.planSinDatosTitulo : T.planNoJustificadoTitulo}
        >
          <span>{plan.motivo ? `${plan.motivo} ` : ""}</span>
          <span>{sinDatos ? T.planSinDatosAyuda : T.planNoJustificadoRefugio}</span>
        </Alerta>
        {sinDatos ? null : <Chip tono="cautela">{T.planNoJustificadoRotulo}</Chip>}
      </div>
    );
  }

  return (
    <p
      className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
      data-testid="aviso-plan-decision"
    >
      {T.plazoRiesgoEstandar}
    </p>
  );
}
