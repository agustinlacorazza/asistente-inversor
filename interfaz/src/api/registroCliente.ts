const ULTIMOS_REPORTES = new Map<string, number>();
const VENTANA_DEDUP_MS = 5000;

export function reportarErrorCliente(
  origen: string,
  mensaje: string,
  detalle?: string,
  nivel: "ERROR" | "WARNING" | "INFO" = "ERROR",
): void {
  if (typeof window === "undefined") return;
  const proto = window.location?.protocol ?? "";
  if (proto !== "http:" && proto !== "https:") return;
  if (typeof navigator !== "undefined" && /jsdom|happy-dom/i.test(navigator.userAgent)) return;
  if (typeof globalThis.fetch !== "function") return;

  const texto = String(mensaje || "").trim();
  if (!texto) return;

  const ahora = Date.now();
  const clave = `${origen}:${texto}`;
  const previo = ULTIMOS_REPORTES.get(clave);
  if (previo !== undefined && ahora - previo < VENTANA_DEDUP_MS) return;
  ULTIMOS_REPORTES.set(clave, ahora);

  try {
    void globalThis
      .fetch("/api/v1/sistema/registros/cliente", {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-Inversor": "1",
        },
        body: JSON.stringify({
          nivel,
          origen: String(origen || "interfaz").slice(0, 64),
          mensaje: texto.slice(0, 600),
          detalle: detalle ? String(detalle).slice(0, 1500) : null,
          ruta: window.location?.pathname ? window.location.pathname.slice(0, 200) : null,
        }),
      })
      .catch(() => {
        // Silencioso para evitar bucles de error
      });
  } catch {
    // Silencioso para evitar bucles de error
  }
}
