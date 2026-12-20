/** Las dos piezas visibles del cursor de un gráfico (DS10): la línea (`[data-cursor]`) y la lectura en texto. */

/** La línea del cursor: vertical (`eje="x"`) u horizontal (`eje="y"`); siempre una forma, nunca solo un color. */
export function LineaCursor({
  eje = "x",
  pos,
  desde,
  hasta,
}: {
  eje?: "x" | "y";
  pos: number;
  desde: number;
  hasta: number;
}) {
  return eje === "x" ? (
    <line
      data-cursor=""
      x1={pos}
      x2={pos}
      y1={desde}
      y2={hasta}
      stroke="var(--texto)"
      strokeWidth={1}
      strokeDasharray="3 3"
      pointerEvents="none"
    />
  ) : (
    <line
      data-cursor=""
      y1={pos}
      y2={pos}
      x1={desde}
      x2={hasta}
      stroke="var(--texto)"
      strokeWidth={1}
      strokeDasharray="3 3"
      pointerEvents="none"
    />
  );
}

/**
 * La lectura del punto activo. Siempre está en el DOM (un `status` que cambia de texto), con el alto de un renglón
 * reservado para que el gráfico no salte al mover el cursor.
 */
export function LecturaCursor({
  texto,
  invisible = false,
}: {
  texto: string;
  invisible?: boolean;
}) {
  return (
    <p
      role="status"
      data-lectura-cursor=""
      className={
        invisible
          ? "sr-only"
          : "m-0 mt-2 min-h-4 text-[length:var(--texto-etiqueta)] leading-[16px] text-texto-2 tabular-nums"
      }
    >
      {texto}
    </p>
  );
}
