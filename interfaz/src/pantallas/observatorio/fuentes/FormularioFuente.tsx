import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, extraerDatos } from "../../../api/cliente";
import { aErrorApi, type CandidatoFeed } from "../../../api/errores";
import { TEXTOS } from "../../../textos";
import { Alerta, Boton, Campo, Icono, Selector, Tarjeta } from "../../../ui";
import { CandidatosFeed, MAXIMO_CANDIDATOS } from "./CandidatosFeed";
import type { Fuente } from "./modeloFuentes";

const T = TEXTOS.fuentes.alta;
const TC = TEXTOS.fuentes.candidatos;

type Ambito = "nacional" | "internacional";

type Resultado =
  | { tipo: "exito"; nombre: string }
  | { tipo: "lectura"; motivo: string | null }
  | { tipo: "generico" }
  | { tipo: "red" };

interface ErroresCampos {
  nombre?: string;
  url?: string;
}

export interface PropiedadesFormularioFuente {
  /** Se llama con la fuente ya guardada (para actualizar la lista). */
  alAgregar?: (fuente: Fuente) => void;
}

/** Alta de una fuente propia: la dirección se sondea en el servidor y solo se guarda si es un feed. */
export function FormularioFuente({ alAgregar }: PropiedadesFormularioFuente) {
  const qc = useQueryClient();
  const [nombre, setNombre] = useState("");
  const [url, setUrl] = useState("");
  const [ambito, setAmbito] = useState<Ambito>("nacional");
  const [errores, setErrores] = useState<ErroresCampos>({});
  const [candidatos, setCandidatos] = useState<CandidatoFeed[] | null>(null);
  const [resultado, setResultado] = useState<Resultado | null>(null);
  const [anuncio, setAnuncio] = useState<string | null>(null);
  const [intentos, setIntentos] = useState(0);
  const formRef = useRef<HTMLFormElement>(null);
  const botonAgregarRef = useRef<HTMLButtonElement>(null);

  const agregar = useMutation({
    mutationFn: async (cuerpo: { nombre: string; url: string; ambito: Ambito }) =>
      extraerDatos(
        await api.POST("/api/v1/observatorio/fuentes", {
          body: { ...cuerpo, idioma: "es" },
        }),
      ),
  });
  const cargando = agregar.isPending;

  // El foco va al primer campo con error (T8).
  useEffect(() => {
    if (intentos === 0) return;
    formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
  }, [intentos]);

  function validar(): ErroresCampos {
    const e: ErroresCampos = {};
    if (!nombre.trim()) e.nombre = T.errorNombre;
    const direccion = url.trim();
    if (!direccion) e.url = T.errorDireccionVacia;
    else if (!direccion.toLowerCase().startsWith("https://")) e.url = T.errorDireccionHttps;
    return e;
  }

  async function enviar() {
    const e = validar();
    setErrores(e);
    setCandidatos(null);
    setResultado(null);
    setAnuncio(null);
    if (e.nombre || e.url) {
      setIntentos((n) => n + 1);
      return;
    }
    const cuerpo = { nombre: nombre.trim(), url: url.trim(), ambito };
    try {
      const fuente = await agregar.mutateAsync(cuerpo);
      setNombre("");
      setUrl("");
      setResultado({ tipo: "exito", nombre: fuente.nombre });
      alAgregar?.(fuente);
      void qc.invalidateQueries({ queryKey: ["observatorio"] });
    } catch (err) {
      const error = aErrorApi(err);
      if (error.codigo === "observatorio_fuente_no_es_feed") {
        setErrores({ url: T.errorNoEsFeed });
        setCandidatos((error.candidatos ?? []).slice(0, MAXIMO_CANDIDATOS));
      } else if (error.codigo === "red") {
        setResultado({ tipo: "red" });
      } else if (
        error.codigo === "observatorio_fuente_no_legible" ||
        error.codigo === "observatorio_fuente_invalida"
      ) {
        setResultado({ tipo: "lectura", motivo: error.message.trim() || null });
      } else {
        setResultado({ tipo: "generico" });
      }
    }
  }

  function alEnviar(evento: FormEvent) {
    evento.preventDefault();
    void enviar();
  }

  function alEditar(campo: "nombre" | "url") {
    setResultado((r) => (r?.tipo === "exito" ? null : r));
    setAnuncio(null);
    setErrores((e) => ({ ...e, [campo]: undefined }));
    if (campo === "url") setCandidatos(null);
  }

  function usarCandidato(c: CandidatoFeed) {
    setUrl(c.url);
    setErrores((e) => ({ ...e, url: undefined }));
    setCandidatos(null);
    setResultado(null);
    setAnuncio(TC.cargada);
    botonAgregarRef.current?.focus();
  }

  const textoEstado = cargando
    ? { icono: null, texto: T.revisandoEstado }
    : resultado?.tipo === "exito"
      ? { icono: "ok" as const, texto: T.exito(resultado.nombre) }
      : anuncio
        ? { icono: null, texto: anuncio }
        : null;

  return (
    <Tarjeta titulo={T.titulo}>
      <form ref={formRef} noValidate aria-busy={cargando} onSubmit={alEnviar}>
        <div className="flex flex-wrap items-start gap-3">
          <div className="w-48">
            <Campo
              etiqueta={T.nombre}
              value={nombre}
              maxLength={80}
              readOnly={cargando}
              autoComplete="off"
              error={errores.nombre}
              onChange={(e) => {
                setNombre(e.target.value);
                alEditar("nombre");
              }}
            />
          </div>
          <div className="min-w-[22rem] flex-1">
            <Campo
              etiqueta={T.direccion}
              ayuda={T.direccionAyuda}
              value={url}
              readOnly={cargando}
              placeholder={T.direccionPlaceholder}
              inputMode="url"
              autoComplete="off"
              spellCheck={false}
              error={errores.url}
              onChange={(e) => {
                setUrl(e.target.value);
                alEditar("url");
              }}
            />
          </div>
          <Selector
            className="w-40"
            etiqueta={T.ambito}
            valor={ambito}
            disabled={cargando}
            alCambiar={(v) => setAmbito(v as Ambito)}
            opciones={[
              { valor: "nacional", etiqueta: T.ambitoNacional },
              { valor: "internacional", etiqueta: T.ambitoInternacional },
            ]}
          />
          <div className="mt-6 flex items-center gap-3">
            <Boton ref={botonAgregarRef} type="submit" variante="primario" cargando={cargando}>
              {cargando ? T.revisando : T.agregar}
            </Boton>
          </div>
        </div>
        <div
          role="status"
          className="mt-2 flex min-h-4 items-center gap-1 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2"
        >
          {textoEstado ? (
            <>
              {textoEstado.icono === "ok" ? (
                <Icono nombre="CircleCheck" size={12} className="shrink-0 text-positivo" />
              ) : null}
              <span>{textoEstado.texto}</span>
            </>
          ) : null}
        </div>

        {resultado?.tipo === "lectura" ? (
          <Alerta variante="peligro" titulo={T.errorLecturaTitulo} className="mt-3">
            {resultado.motivo ? T.errorLecturaCuerpo(resultado.motivo) : T.errorLecturaSinMotivo}
          </Alerta>
        ) : null}
        {resultado?.tipo === "generico" ? (
          <Alerta variante="peligro" titulo={T.errorLecturaTitulo} className="mt-3">
            {T.errorLecturaGenerico}
          </Alerta>
        ) : null}
        {resultado?.tipo === "red" ? (
          <Alerta
            variante="peligro"
            titulo={T.errorRedTitulo}
            className="mt-3"
            accion={
              <Boton variante="secundario" tamano="sm" onClick={() => void enviar()}>
                {T.reintentar}
              </Boton>
            }
          >
            {T.errorRedCuerpo}
          </Alerta>
        ) : null}

        {candidatos ? <CandidatosFeed candidatos={candidatos} alUsar={usarCandidato} /> : null}
      </form>
    </Tarjeta>
  );
}
