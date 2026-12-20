import type { components } from "../api/esquema";
import { numero, porcentaje } from "../formato";
import { GraficoBarras, type ItemBarra } from "./GraficoBarras";

type DesvioClaseAPI = components["schemas"]["DesvioClaseAPI"];

/**
 * El desvío de la cartera contra su reparto objetivo: una `GraficoBarras` divergente (DS10), con el cursor, «Ver como
 * tabla» y el signo en el texto de cada barra («+3,2 pp»).
 */
export function GraficoDesvioDivergente({ desvios }: { desvios: DesvioClaseAPI[] }) {
  const items: ItemBarra[] = desvios.map((d) => ({
    etiqueta: d.nombre,
    valor: d.desvio_pp,
    textoValor: `${d.desvio_pp >= 0 ? "+" : "−"}${numero(Math.abs(d.desvio_pp), 1)} pp`,
    extra: {
      actual: porcentaje(d.peso_actual_pct / 100, 1),
      objetivo: porcentaje(d.peso_objetivo_pct / 100, 1),
    },
  }));

  return (
    <GraficoBarras
      titulo="Desvío contra el reparto objetivo (en puntos porcentuales)"
      subtitulo="Barras azules indican exceso; rojas indican déficit para priorizar el aporte"
      nombreAccesible="Gráfico divergente de desvío por clase de activo"
      items={items}
      divergente
      escalaMinima={10}
      nombreArchivoCsv="desvio-cartera.csv"
      tituloConcepto="Clase"
      tituloValor="Desvío"
      columnasExtra={[
        { clave: "actual", titulo: "Actual" },
        { clave: "objetivo", titulo: "Objetivo" },
      ]}
      leyenda={[
        { etiqueta: "Sobre objetivo (+ pp)", color: "var(--s1)" },
        { etiqueta: "Por debajo (− pp)", color: "var(--s8)" },
      ]}
    />
  );
}
