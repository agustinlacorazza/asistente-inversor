import { useQuery } from "@tanstack/react-query";
import { api, extraerDatos } from "../api/cliente";
import type { components } from "../api/esquema";
import { dolares, numero, porcentaje } from "../formato";
import { FUENTE_CALCULO_PROPIO, lineaProcedencia } from "../formato/procedencia";
import { TEXTOS } from "../textos";
import {
  SinDato,
  Chip,
  Esqueleto,
  EstadoVacio,
  TablaFinanciera,
  Tarjeta,
  type ColumnaTabla,
} from "../ui";
import { Cifra } from "./Cifra";
import { LineaProcedencia } from "./LineaProcedencia";

type FilaProvRol = components["schemas"]["FilaCalidadProveedorRolAPI"];
type FilaAnalisisCal = components["schemas"]["FilaCalidadAnalisisAPI"];

export function PresupuestoIA({ meses = 3 }: { meses?: number }) {
  const calidadQuery = useQuery({
    queryKey: ["ia", "calidad", meses],
    queryFn: async () =>
      extraerDatos(
        await api.GET("/api/v1/ia/calidad", {
          params: { query: { meses } },
        }),
      ),
  });

  if (calidadQuery.isLoading) {
    return <Esqueleto className="h-44 w-full" />;
  }
  if (calidadQuery.isError || !calidadQuery.data) {
    return null;
  }

  const cal = calidadQuery.data;
  const gastado = Number(cal.gastado_mes_usd || 0);
  const tope = Math.max(0.01, Number(cal.tope_mensual_usd || 10));
  const proy = Number(cal.proyeccion_fin_mes_usd || 0);
  const pctBarra = Math.min(100, Math.max(0, (gastado / tope) * 100));

  const colsProvRol: ColumnaTabla<FilaProvRol>[] = [
    {
      clave: "prov",
      titulo: "Proveedor",
      ordenarPor: (r) => r.proveedor,
      renderizar: (r) => <span className="font-medium text-texto">{r.proveedor}</span>,
    },
    {
      clave: "modelo",
      titulo: "Modelo",
      ordenarPor: (r) => r.modelo,
      renderizar: (r) => (
        <span className="font-mono text-xs text-texto-2">{r.modelo || <SinDato />}</span>
      ),
    },
    {
      clave: "rol",
      titulo: "Rol",
      ordenarPor: (r) => r.rol,
      renderizar: (r) => r.rol.replace(/_/g, " "),
    },
    {
      clave: "llamadas",
      titulo: "Llamadas",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (r) => r.llamadas,
      renderizar: (r) => numero(r.llamadas, 0),
    },
    {
      clave: "tokens",
      titulo: "Tokens (ent / sal)",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (r) => r.tokens_entrada + r.tokens_salida,
      renderizar: (r) => `${numero(r.tokens_entrada, 0)} / ${numero(r.tokens_salida, 0)}`,
    },
    {
      clave: "costo",
      titulo: "Costo",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (r) => (r.costo_usd != null ? Number(r.costo_usd) : -1),
      renderizar: (r) =>
        r.costo_usd != null ? (
          `US$ ${numero(Number(r.costo_usd), 4)}`
        ) : (
          <SinDato motivo={TEXTOS.presupuestoIA.sinDatoPrecio} />
        ),
    },
    {
      clave: "respaldo",
      titulo: "Respaldo",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (r) => r.tasa_respaldo_pct,
      renderizar: (r) => porcentaje(r.tasa_respaldo_pct / 100, 1),
    },
    {
      clave: "esquema",
      titulo: "Esquema inv.",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (r) => r.tasa_esquema_invalido_pct,
      renderizar: (r) => porcentaje(r.tasa_esquema_invalido_pct / 100, 1),
    },
  ];

  const colsAnalisis: ColumnaTabla<FilaAnalisisCal>[] = [
    {
      clave: "corrida",
      titulo: "Corrida / ver.",
      ordenarPor: (r) => r.analisis_id,
      renderizar: (r) => (
        <span className="font-mono text-xs">{`#${r.corrida_id} · v${r.version}`}</span>
      ),
    },
    {
      clave: "modelo",
      titulo: "Proveedor / modelo",
      ordenarPor: (r) => `${r.proveedor ?? ""}-${r.modelo ?? ""}`,
      renderizar: (r) =>
        `${r.proveedor ?? TEXTOS.estados.sinDato} (${r.modelo ?? TEXTOS.estados.sinDato})`,
    },
    {
      clave: "citas",
      titulo: "Citas válidas",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (r) => r.pct_citas_validas,
      renderizar: (r) => porcentaje(r.pct_citas_validas / 100, 1),
    },
    {
      clave: "quitadas",
      titulo: "Marcas reempl.",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (r) => r.marcas_invalidas_reemplazadas,
      renderizar: (r) => numero(r.marcas_invalidas_reemplazadas, 0),
    },
    {
      clave: "sin_respaldo",
      titulo: "Sin respaldo",
      alineacion: "derecha",
      mono: true,
      ordenarPor: (r) => (r.total_propuestas > 0 ? r.sin_respaldo / r.total_propuestas : 0),
      renderizar: (r) => `${r.sin_respaldo} / ${r.total_propuestas}`,
    },
  ];

  return (
    <div className="flex flex-col gap-4">
      <Tarjeta
        titulo={TEXTOS.presupuestoIA.titulo}
        subtitulo={TEXTOS.presupuestoIA.subtitulo}
        accion={
          cal.alerta_sin_respaldo ? (
            <Chip tono="cautela">{TEXTOS.presupuestoIA.alertaSinRespaldo}</Chip>
          ) : null
        }
      >
        <div className="grid gap-4 md:grid-cols-12">
          <div data-metrica-card className="flex flex-col gap-1 md:col-span-5">
            <span className="text-[length:var(--texto-etiqueta)] leading-[16px] font-medium text-texto-2">
              {TEXTOS.presupuestoIA.gastado}
            </span>
            <Cifra
              etiqueta={TEXTOS.presupuestoIA.gastado}
              valor={`US$ ${numero(gastado, 4)}`}
              formato="texto"
              tamano="kpi"
              className="tracking-[-0.015em]"
            />
            <p className="m-0 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-3">
              {`Tope mensual: ${dolares(tope)}`}
            </p>
            <LineaProcedencia texto={lineaProcedencia({ fuente: FUENTE_CALCULO_PROPIO })} />
          </div>
          <div className="flex flex-col justify-between gap-2 md:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-[length:var(--texto-cuerpo-sm)] text-texto-2">
                Uso contra tope mensual
              </span>
              <span className="tabular-nums text-[length:var(--texto-cuerpo-sm)] font-semibold text-texto">
                {`US$ ${numero(gastado, 4)} / ${dolares(tope)}`}
              </span>
            </div>
            <div
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(pctBarra)}
              aria-label="Uso de presupuesto mensual IA"
              className="box-content h-[8px] w-full overflow-hidden rounded-[var(--radio-pill)] border border-borde-campo bg-hover"
            >
              <div
                className="h-full transition-all"
                style={{
                  width: `${pctBarra}%`,
                  backgroundColor: cal.tope_agotado ? "var(--cautela)" : "var(--acento)",
                }}
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="text-texto-2">{TEXTOS.presupuestoIA.proyeccion}</span>
              <span className="tabular-nums font-medium text-texto">{`US$ ${numero(proy, 4)}`}</span>
            </div>
          </div>
        </div>
      </Tarjeta>

      <Tarjeta titulo={TEXTOS.presupuestoIA.tablaProveedorTitulo}>
        {cal.por_proveedor_rol.length === 0 ? (
          <EstadoVacio
            incrustada
            titulo="Sin llamadas de IA registradas todavía"
            descripcion="Cuando ejecutes análisis o consultas, verás el detalle de uso y costos por rol."
          />
        ) : (
          <TablaFinanciera
            incrustada
            filas={cal.por_proveedor_rol}
            claveFila={(r) => `${r.proveedor}-${r.modelo}-${r.rol}`}
            columnas={colsProvRol}
            etiquetaTabla={TEXTOS.presupuestoIA.tablaProveedorTitulo}
          />
        )}
      </Tarjeta>

      {cal.por_analisis.length > 0 ? (
        <Tarjeta titulo={TEXTOS.presupuestoIA.tablaAnalisisTitulo}>
          <TablaFinanciera
            incrustada
            filas={cal.por_analisis}
            claveFila={(r) => String(r.analisis_id)}
            columnas={colsAnalisis}
            etiquetaTabla={TEXTOS.presupuestoIA.tablaAnalisisTitulo}
          />
        </Tarjeta>
      ) : null}
    </div>
  );
}
