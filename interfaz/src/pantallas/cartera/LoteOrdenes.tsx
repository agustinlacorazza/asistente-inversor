import { useState } from "react";
import type { components } from "../../api/esquema";
import { fechaCorta, numero, pesos } from "../../formato";
import { TEXTOS } from "../../textos";
import {
  avisar,
  Boton,
  Campo,
  Chip,
  Dialogo,
  DialogoConfirmacion,
  TablaFinanciera,
  Tarjeta,
  type ColumnaTabla,
} from "../../ui";

export type LoteOrdenApi = components["schemas"]["LoteOrdenAPI"];
export type OrdenItemApi = components["schemas"]["OrdenItemAPI"];

interface PropiedadesLoteOrdenes {
  lote: LoteOrdenApi;
  topesConfigurados: boolean;
  alEditarPrecio: (ordenId: number, precioLimite: string) => Promise<void>;
  alEjecutarManual: (ordenId: number, cantidad: number, precio: string) => Promise<void>;
  alCancelar: (ordenId: number) => Promise<void>;
  ocupado?: boolean;
}

function tonoEstado(estado: string): "neutral" | "info" | "positivo" | "cautela" | "negativo" {
  switch (estado) {
    case "ejecutada":
    case "ejecutada_manual":
      return "positivo";
    case "cancelada":
    case "rechazada":
    case "vencida":
      return "negativo";
    case "enviada":
    case "aceptada":
    case "confirmada":
      return "info";
    default:
      return "neutral";
  }
}

export function LoteOrdenes({
  lote,
  topesConfigurados,
  alEditarPrecio,
  alEjecutarManual,
  alCancelar,
  ocupado = false,
}: PropiedadesLoteOrdenes) {
  const [editandoId, setEditandoId] = useState<number | null>(null);
  const [precioEdit, setPrecioEdit] = useState("");
  const [guardandoPrecio, setGuardandoPrecio] = useState(false);

  const [ordenEjecutar, setOrdenEjecutar] = useState<OrdenItemApi | null>(null);
  const [cantEjec, setCantEjec] = useState("");
  const [precioEjec, setPrecioEjec] = useState("");
  const [guardandoEjec, setGuardandoEjec] = useState(false);

  const [ordenCancelar, setOrdenCancelar] = useState<OrdenItemApi | null>(null);
  const [guardandoCancel, setGuardandoCancel] = useState(false);

  const copiarOrden = async (orden: OrdenItemApi) => {
    const linea = `${orden.ticker};${orden.cantidad};${orden.precio_limite}`;
    try {
      await navigator.clipboard.writeText(linea);
      avisar.exito(TEXTOS.ordenes.copiada(linea));
    } catch {
      avisar.error("No pudimos acceder al portapapeles.");
    }
  };

  const abrirDialogoEjecucion = (orden: OrdenItemApi) => {
    setOrdenEjecutar(orden);
    setCantEjec(String(orden.cantidad));
    setPrecioEjec(orden.precio_limite);
  };

  const confirmarPrecio = async (ordenId: number) => {
    if (!precioEdit.trim()) return;
    setGuardandoPrecio(true);
    try {
      await alEditarPrecio(ordenId, precioEdit.trim());
      setEditandoId(null);
    } finally {
      setGuardandoPrecio(false);
    }
  };

  const confirmarEjecucion = async () => {
    if (!ordenEjecutar) return;
    const cantidadNum = Number.parseInt(cantEjec, 10);
    if (!Number.isFinite(cantidadNum) || cantidadNum <= 0 || !precioEjec.trim()) {
      avisar.error("Ingresá cantidad entera positiva y precio válido.");
      return;
    }
    setGuardandoEjec(true);
    try {
      await alEjecutarManual(ordenEjecutar.id, cantidadNum, precioEjec.trim());
      setOrdenEjecutar(null);
    } finally {
      setGuardandoEjec(false);
    }
  };

  const confirmarCancelacion = async () => {
    if (!ordenCancelar) return;
    setGuardandoCancel(true);
    try {
      await alCancelar(ordenCancelar.id);
      setOrdenCancelar(null);
    } finally {
      setGuardandoCancel(false);
    }
  };

  const columnas: ColumnaTabla<OrdenItemApi>[] = [
    {
      clave: "ticker",
      titulo: TEXTOS.ordenes.colTicker,
      renderizar: (o) => <span className="font-medium text-texto">{o.ticker}</span>,
      textoCsv: (o) => o.ticker,
    },
    {
      clave: "lado",
      titulo: TEXTOS.ordenes.colLado,
      renderizar: (o) => (
        <Chip tono={o.lado === "compra" ? "info" : "cautela"}>
          {o.lado === "compra" ? TEXTOS.ordenes.ladoCompra : TEXTOS.ordenes.ladoVenta}
        </Chip>
      ),
      textoCsv: (o) => o.lado,
    },
    {
      clave: "cantidad",
      titulo: TEXTOS.ordenes.colCantidad,
      alineacion: "derecha",
      mono: true,
      renderizar: (o) => numero(o.cantidad, 0),
      textoCsv: (o) => String(o.cantidad),
    },
    {
      clave: "precio_limite",
      titulo: TEXTOS.ordenes.colPrecioLimite,
      alineacion: "derecha",
      mono: true,
      renderizar: (o) => {
        if (editandoId === o.id) {
          return (
            <div className="flex items-center justify-end gap-1.5">
              <div className="w-28">
                <input
                  aria-label={TEXTOS.ordenes.colPrecioLimite}
                  className="tabular-nums h-8 w-full rounded-[var(--radio-sm)] border border-borde bg-superficie-2 px-2 text-right font-mono text-xs text-texto"
                  value={precioEdit}
                  onChange={(e) => setPrecioEdit(e.target.value)}
                />
              </div>
              <Boton
                variante="primario"
                tamano="sm"
                cargando={guardandoPrecio}
                onClick={() => void confirmarPrecio(o.id)}
              >
                {TEXTOS.ordenes.guardarPrecio}
              </Boton>
              <Boton variante="fantasma" tamano="sm" onClick={() => setEditandoId(null)}>
                {TEXTOS.estados.cancelar}
              </Boton>
            </div>
          );
        }
        return (
          <div className="flex items-center justify-end gap-2">
            <span>{pesos(Number(o.precio_limite))}</span>
            {o.estado === "borrador" ? (
              <Boton
                variante="fantasma"
                tamano="sm"
                onClick={() => {
                  setEditandoId(o.id);
                  setPrecioEdit(o.precio_limite);
                }}
              >
                {TEXTOS.ordenes.editarPrecio}
              </Boton>
            ) : null}
          </div>
        );
      },
      textoCsv: (o) => o.precio_limite,
    },
    {
      clave: "monto",
      titulo: TEXTOS.ordenes.colMonto,
      alineacion: "derecha",
      mono: true,
      renderizar: (o) => pesos(Number(o.monto_estimado)),
      textoCsv: (o) => o.monto_estimado,
    },
    {
      clave: "costo",
      titulo: TEXTOS.ordenes.colCosto,
      alineacion: "derecha",
      mono: true,
      renderizar: (o) =>
        o.costo_estimado != null ? (
          pesos(Number(o.costo_estimado))
        ) : (
          <Chip tono="neutral">{TEXTOS.ordenes.sinDato}</Chip>
        ),
      textoCsv: (o) => o.costo_estimado ?? TEXTOS.ordenes.sinDato,
    },
    {
      clave: "estado",
      titulo: TEXTOS.ordenes.colEstado,
      renderizar: (o) => (
        <Chip tono={tonoEstado(o.estado)}>{TEXTOS.ordenes.estados[o.estado] ?? o.estado}</Chip>
      ),
      textoCsv: (o) => TEXTOS.ordenes.estados[o.estado] ?? o.estado,
    },
    {
      clave: "acciones",
      titulo: TEXTOS.ordenes.colAcciones,
      renderizar: (o) => (
        <div className="flex flex-wrap items-center gap-1.5">
          <Boton variante="fantasma" tamano="sm" onClick={() => void copiarOrden(o)}>
            {TEXTOS.ordenes.copiar}
          </Boton>
          {o.estado === "borrador" ? (
            <Boton
              variante="secundario"
              tamano="sm"
              disabled={!topesConfigurados || ocupado}
              title={!topesConfigurados ? TEXTOS.ordenes.sinTopesDesc : undefined}
              onClick={() => abrirDialogoEjecucion(o)}
            >
              {TEXTOS.ordenes.cargueEnBroker}
            </Boton>
          ) : null}
          {o.estado === "borrador" || o.estado === "ejecutada_manual" ? (
            <Boton
              variante="fantasma"
              tamano="sm"
              disabled={ocupado}
              onClick={() => setOrdenCancelar(o)}
            >
              {TEXTOS.ordenes.deshacer}
            </Boton>
          ) : null}
        </div>
      ),
      textoCsv: () => "",
    },
  ];

  return (
    <Tarjeta
      titulo={TEXTOS.ordenes.loteTitulo(lote.id)}
      subtitulo={`${fechaCorta(lote.creado)} · ${lote.broker.toUpperCase()} · Corrida #${lote.corrida_id}`}
      accion={<Chip tono="neutral">{TEXTOS.ordenes.entornoManual}</Chip>}
    >
      <TablaFinanciera
        filas={lote.ordenes ?? []}
        claveFila={(o) => String(o.id)}
        columnas={columnas}
        etiquetaTabla={TEXTOS.ordenes.loteTitulo(lote.id)}
        compacta
      />

      <Dialogo
        abierto={Boolean(ordenEjecutar)}
        alCerrar={() => setOrdenEjecutar(null)}
        titulo={ordenEjecutar ? TEXTOS.ordenes.dialogoTitulo(ordenEjecutar.ticker) : ""}
        descripcion={TEXTOS.ordenes.dialogoDesc}
        anchoMax="sm"
        pie={
          <>
            <Boton variante="fantasma" onClick={() => setOrdenEjecutar(null)}>
              {TEXTOS.estados.cancelar}
            </Boton>
            <Boton
              variante="primario"
              cargando={guardandoEjec}
              onClick={() => void confirmarEjecucion()}
            >
              {TEXTOS.ordenes.confirmarEjecucion}
            </Boton>
          </>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <Campo
            etiqueta={TEXTOS.ordenes.cantidadEjecutada}
            type="number"
            min={1}
            value={cantEjec}
            onChange={(e) => setCantEjec(e.target.value)}
          />
          <Campo
            etiqueta={TEXTOS.ordenes.precioEjecutado}
            value={precioEjec}
            onChange={(e) => setPrecioEjec(e.target.value)}
          />
        </div>
      </Dialogo>

      <DialogoConfirmacion
        abierto={Boolean(ordenCancelar)}
        alCerrar={() => setOrdenCancelar(null)}
        alConfirmar={() => void confirmarCancelacion()}
        titulo={ordenCancelar ? `¿Deshacer la orden ${ordenCancelar.ticker}?` : ""}
        textoConfirmar={TEXTOS.ordenes.cancelarConfirmar}
        peligro
        cargando={guardandoCancel}
      >
        No se borra el registro ni las corridas previas: se suma un evento de cancelación al
        historial de la orden.
      </DialogoConfirmacion>
    </Tarjeta>
  );
}
