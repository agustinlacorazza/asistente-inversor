import { Link } from "@tanstack/react-router";
import { TEXTOS } from "../../textos";
import { Icono } from "../../ui";
import type { ResumenBrokers } from "./brokersTexto";

/**
 * «Conviene operar en IOL: $ 4.200 (0,42% del aporte).» arriba de «Qué comprar ahora» (G24 §2.8). El broker va en
 * negrita; la frase nunca usa verde ni rojo. Sin tarifas, en su lugar va el aviso con el enlace para cargarlas.
 */
export function ConvieneBroker({ resumen }: { resumen: ResumenBrokers }) {
  const decision = resumen.tipo === "decision";
  return (
    <div className="flex flex-col gap-1" data-testid="conviene-broker">
      <p className="m-0 flex flex-wrap items-center gap-x-2 gap-y-1 text-[length:var(--texto-cuerpo)] leading-[20px] font-medium text-texto">
        <Icono
          nombre={decision ? "Landmark" : "Info"}
          size={16}
          className="shrink-0 text-texto-2"
        />
        <span>
          {resumen.partes ? (
            <>
              {resumen.partes.inicio}
              <strong className="font-semibold">{resumen.partes.broker}</strong>
              {resumen.partes.fin}
            </>
          ) : (
            resumen.texto
          )}
        </span>
        {resumen.ofrecerCargar ? (
          <Link
            to="/observatorio"
            search={{ pestana: "configuracion", seccion: "perfil" }}
            className="text-[length:var(--texto-cuerpo-sm)] font-medium text-acento no-underline hover:underline"
          >
            {TEXTOS.decidir.brokers.cargarComisiones}
          </Link>
        ) : null}
      </p>
      {resumen.secundarias.map((linea) => (
        <p
          key={linea}
          className="m-0 pl-6 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
        >
          {linea}
        </p>
      ))}
    </div>
  );
}
