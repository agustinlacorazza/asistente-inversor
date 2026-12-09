import { useMemo, useState } from "react";
import { Campo, cn, Icono, Interruptor, Selector } from "../ui";

export interface LineaActividad {
  id: string;
  hora: string;
  nivel: "info" | "aviso" | "error";
  paso: string;
  mensaje: string;
}

const ALTO_FILA = 36;
const ALTO_CONTENEDOR = 360;
const OVER_SCAN = 8;

export function RegistroActividad({ lineas }: { lineas: LineaActividad[] }) {
  const [busqueda, setBusqueda] = useState("");
  const [pasoFiltro, setPasoFiltro] = useState("todos");
  const [vistaTecnica, setVistaTecnica] = useState(false);
  const [scrollTop, setScrollTop] = useState(0);

  const pasosUnicos = useMemo(
    () => Array.from(new Set(lineas.map((l) => l.paso))).filter(Boolean),
    [lineas],
  );

  const filtradas = useMemo(() => {
    const q = busqueda.trim().toLowerCase();
    return lineas.filter((l) => {
      if (pasoFiltro !== "todos" && l.paso !== pasoFiltro) return false;
      if (q && !l.mensaje.toLowerCase().includes(q) && !l.paso.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [lineas, pasoFiltro, busqueda]);

  const totalAlto = filtradas.length * ALTO_FILA;
  const inicio = Math.max(0, Math.floor(scrollTop / ALTO_FILA) - OVER_SCAN);
  const cantidadVisible = Math.ceil(ALTO_CONTENEDOR / ALTO_FILA) + OVER_SCAN * 2;
  const visibles = filtradas.slice(inicio, inicio + cantidadVisible);

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="grid flex-1 gap-3 sm:grid-cols-2">
          <Campo
            etiqueta="Filtrar mensajes"
            placeholder="Buscar paso o texto..."
            value={busqueda}
            onChange={(e) => {
              setBusqueda(e.target.value);
              setScrollTop(0);
            }}
          />
          <Selector
            etiqueta="Filtrar por paso"
            valor={pasoFiltro}
            alCambiar={(v) => {
              setPasoFiltro(v);
              setScrollTop(0);
            }}
            opciones={[
              { valor: "todos", etiqueta: "Todos los pasos" },
              ...pasosUnicos.map((p) => ({ valor: p, etiqueta: p })),
            ]}
          />
        </div>
        <Interruptor etiqueta="Vista técnica" activo={vistaTecnica} alCambiar={setVistaTecnica} />
      </div>

      <p className="m-0 text-xs text-texto-3">
        {`Mostrando ${filtradas.length} de ${lineas.length} eventos`}
      </p>

      <div
        role="log"
        aria-label="Registro de actividad"
        onScroll={(e) => setScrollTop(e.currentTarget.scrollTop)}
        style={{ height: ALTO_CONTENEDOR }}
        className="relative overflow-y-auto rounded-[var(--radio-md)] border border-borde bg-hundido"
      >
        <div style={{ height: Math.max(ALTO_FILA, totalAlto), position: "relative" }}>
          {visibles.map((l, idx) => {
            const top = (inicio + idx) * ALTO_FILA;
            const iconoNivel =
              l.nivel === "error" ? "OctagonAlert" : l.nivel === "aviso" ? "TriangleAlert" : "Info";
            const colorNivel =
              l.nivel === "error"
                ? "text-negativo"
                : l.nivel === "aviso"
                  ? "text-cautela"
                  : "text-info";

            return (
              <div
                key={l.id}
                style={{ top, height: ALTO_FILA }}
                className={cn(
                  "absolute left-0 right-0 flex items-center gap-2.5 border-b border-borde px-3",
                  vistaTecnica ? "fuente-mono text-xs" : "text-sm",
                )}
              >
                <Icono nombre={iconoNivel} size={14} className={cn("shrink-0", colorNivel)} />
                <span className="tabular-nums shrink-0 text-xs text-texto-3">{l.hora}</span>
                <span className="shrink-0 rounded-[var(--radio-sm)] bg-superficie px-1.5 py-0.5 text-[11px] font-medium text-texto-2">
                  {l.paso}
                </span>
                <span className="min-w-0 truncate text-texto">{l.mensaje}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
