import { useState } from "react";
import type { components } from "../api/esquema";
import type { ImpactoPropuesta } from "../motor";
import { numero } from "../formato";
import { TEXTOS } from "../textos";
import { ETIQUETA_CLASE, etiquetaClase } from "../textos/etiquetas";
import { Boton, Chip, Globo, Segmentado, cn, conClaves } from "../ui";

export type PropuestaTarjeta = components["schemas"]["PropuestaTarjetaAPI"];
export type EvidenciaItem = components["schemas"]["EvidenciaItemAPI"];

function etiquetaObjetivo(objetivo: string, tipo: string): string {
  if (tipo === "clase" || Object.prototype.hasOwnProperty.call(ETIQUETA_CLASE, objetivo)) {
    return etiquetaClase(objetivo);
  }
  return objetivo;
}

function fmtPpConSigno(valor: number): string {
  const signo = valor >= 0 ? "+" : "−";
  return `${signo}${numero(Math.abs(valor), 1)} pp`;
}

/** `cvarPp` es la diferencia de una pérdida en positivo: mayor que cero significa que se pierde más. */
function textoImpacto(esperadoPp: number, cvarPp: number, enPesosReales: boolean): string {
  const magnitud = numero(Math.abs(cvarPp), 1);
  const sentido = magnitud === numero(0, 1) ? "igual" : cvarPp > 0 ? "mas" : "menos";
  return TEXTOS.decidir.zonas.ia.impacto(
    fmtPpConSigno(esperadoPp),
    enPesosReales,
    magnitud,
    sentido,
  );
}

function textoLimiteAcotado(propuesta: PropuestaTarjeta): string {
  const primera = propuesta.patas[0];
  const pedido = primera?.pedido_pp ?? 0;
  const aplicable = primera?.aplicable_pp ?? 0;
  return `La IA sugirió ${fmtPpConSigno(pedido)}; tu límite permite ${fmtPpConSigno(aplicable)}`;
}

function globoLimiteAcotado(propuesta: PropuestaTarjeta): string {
  const primera = propuesta.patas[0];
  const lim = propuesta.limite;
  const objNombre = primera ? etiquetaObjetivo(primera.objetivo, primera.tipo_objetivo) : "";
  if (!lim || lim.valor == null) {
    return TEXTOS.propuestas.fueraDeCartera(objNombre);
  }
  if (lim.tipo === "banda_instrumento") {
    return TEXTOS.propuestas.bandaInstrumento(objNombre, lim.valor);
  }
  if (lim.tipo === "banda_clase") {
    return TEXTOS.propuestas.bandaClase(objNombre, lim.valor);
  }
  if (lim.tipo === "max_por_instrumento") {
    return TEXTOS.propuestas.maxPorInstrumento(lim.valor);
  }
  return TEXTOS.propuestas.maxPorTema(objNombre, lim.valor);
}

export function TarjetaPropuesta({
  propuesta,
  aplicada,
  impacto,
  enPesosReales,
  alCambiar,
  alAbrirEvidencia,
}: {
  propuesta: PropuestaTarjeta;
  aplicada: boolean;
  impacto: ImpactoPropuesta | null;
  /** Los escenarios del plan en pesos reales; si no, están en dólares y el texto no puede decir «real». */
  enPesosReales: boolean;
  alCambiar: (id: number, aplicar: boolean) => void;
  alAbrirEvidencia: (ev: EvidenciaItem) => void;
}) {
  const [expandido, setExpandido] = useState(false);

  const esNoAplicable =
    propuesta.estado === "sin_respaldo" || propuesta.estado === "fuera_de_cartera";
  const primeraPata = propuesta.patas[0];
  const motivoLargo = propuesta.motivo.length > 120;
  const pedidoAbs = Math.abs(primeraPata?.pedido_pp ?? 0);
  const aplicableAbs = Math.abs(primeraPata?.aplicable_pp ?? 0);
  const pctAplicableBarra =
    pedidoAbs > 0 ? Math.max(0, Math.min(100, Math.round((aplicableAbs / pedidoAbs) * 100))) : 0;

  return (
    <li
      data-propuesta={propuesta.id}
      className="m-0 list-none border-t border-borde py-4 first:border-t-0 first:pt-0"
    >
      {aplicada && !esNoAplicable ? (
        <div className="mb-2">
          <Chip tono="positivo">{TEXTOS.decidir.zonas.ia.aplicada}</Chip>
        </div>
      ) : null}
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          {conClaves(propuesta.patas, (pata) => `${pata.tipo_objetivo}|${pata.objetivo}`).map(
            ({ clave, item: pata }) => (
              <div key={clave} className="flex flex-wrap items-baseline gap-2">
                <span
                  className={cn(
                    "text-[length:var(--texto-cuerpo)] leading-5 font-semibold text-texto",
                    pata.tipo_objetivo === "instrumento" ? "cifra-tecnica" : "",
                  )}
                >
                  {etiquetaObjetivo(pata.objetivo, pata.tipo_objetivo)}
                </span>
                <span className="text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2 tabular-nums">
                  {fmtPpConSigno(pata.aplicable_pp !== 0 ? pata.aplicable_pp : pata.pedido_pp)}
                </span>
              </div>
            ),
          )}
        </div>

        {!esNoAplicable ? (
          <Segmentado
            tamano="sm"
            etiqueta={`Propuesta ${propuesta.id}`}
            valor={aplicada ? "aplicar" : "ignorar"}
            alCambiar={(val) => alCambiar(propuesta.id, val === "aplicar")}
            opciones={[
              { valor: "ignorar", etiqueta: TEXTOS.propuestas.ignorar },
              { valor: "aplicar", etiqueta: TEXTOS.propuestas.aplicar },
            ]}
          />
        ) : null}
      </div>

      {propuesta.estado === "contradice_tesis" ? (
        <div className="mt-2">
          <Globo contenido={propuesta.motivo || TEXTOS.propuestas.contradiceTesis}>
            <span>
              <Chip tono="cautela">{TEXTOS.propuestas.contradiceTesis}</Chip>
            </span>
          </Globo>
        </div>
      ) : null}

      {propuesta.estado === "sin_respaldo" ? (
        <p className="m-0 mt-2 text-[length:var(--texto-cuerpo-sm)] text-texto-2">
          {TEXTOS.propuestas.sinRespaldo}
        </p>
      ) : null}

      {propuesta.estado === "fuera_de_cartera" && primeraPata ? (
        <p className="m-0 mt-2 text-[length:var(--texto-cuerpo-sm)] text-texto-2">
          {TEXTOS.propuestas.fueraDeCartera(
            etiquetaObjetivo(primeraPata.objetivo, primeraPata.tipo_objetivo),
          )}
        </p>
      ) : null}

      {!esNoAplicable && propuesta.motivo ? (
        <p
          className={cn(
            "m-0 mt-2 text-[length:var(--texto-cuerpo-sm)] leading-5 text-texto-2",
            !expandido && motivoLargo ? "line-clamp-2" : "",
          )}
        >
          {propuesta.motivo}
        </p>
      ) : null}

      {!esNoAplicable && motivoLargo ? (
        <Boton
          variante="fantasma"
          tamano="sm"
          className="mt-1 h-6 px-1 text-etiqueta"
          onClick={() => setExpandido((v) => !v)}
        >
          {expandido ? TEXTOS.propuestas.verMenos : TEXTOS.propuestas.verMas}
        </Boton>
      ) : null}

      {propuesta.evidencia.length > 0 ? (
        <div className="mt-3 flex flex-wrap gap-2">
          {propuesta.evidencia.map((ev) => (
            <Boton
              key={ev.id}
              variante="secundario"
              tamano="sm"
              onClick={() => alAbrirEvidencia(ev)}
              title={ev.titulo}
              className="cifra-tecnica"
            >
              {ev.id}
            </Boton>
          ))}
        </div>
      ) : null}

      {propuesta.estado === "acotada" ? (
        <Globo contenido={globoLimiteAcotado(propuesta)}>
          <div className="mt-3 flex flex-col gap-1">
            <div className="relative h-1.5 w-full overflow-hidden rounded-[var(--radio-pill)] bg-hundido">
              <div
                className="h-full rounded-[var(--radio-pill)] bg-acento"
                style={{ width: `${pctAplicableBarra}%` }}
              />
              <span aria-hidden="true" className="absolute top-0 right-0 h-full w-0.5 bg-texto-3" />
            </div>
            <span className="text-etiqueta leading-4 text-texto-3">
              {textoLimiteAcotado(propuesta)}
            </span>
          </div>
        </Globo>
      ) : null}

      {!esNoAplicable ? (
        <p className="m-0 mt-3 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2 tabular-nums">
          {impacto && impacto.esperadoPp !== null && impacto.cvarPp !== null
            ? textoImpacto(impacto.esperadoPp, impacto.cvarPp, enPesosReales)
            : TEXTOS.decidir.zonas.ia.impactoSinDato}
        </p>
      ) : null}
    </li>
  );
}
