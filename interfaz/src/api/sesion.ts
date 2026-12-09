import { aErrorApi } from "./errores";

let promesaCanje: Promise<void> | null = null;

function extraerClaveDelHash(): string | null {
  const hash = window.location.hash;
  if (!hash || hash.length < 2) return null;
  const params = new URLSearchParams(hash.slice(1));
  const k = params.get("k");
  return k && k.length >= 16 ? k : null;
}

function limpiarClaveDelHash(): void {
  const url = new URL(window.location.href);
  const params = new URLSearchParams(url.hash.startsWith("#") ? url.hash.slice(1) : "");
  if (!params.has("k")) return;
  params.delete("k");
  const nuevoHash = params.toString();
  url.hash = nuevoHash ? `#${nuevoHash}` : "";
  window.history.replaceState(null, "", url.pathname + url.search + url.hash);
}

export async function asegurarSesion(): Promise<void> {
  if (promesaCanje) return promesaCanje;
  const k = extraerClaveDelHash();
  if (!k) return;

  promesaCanje = (async () => {
    try {
      const resp = await fetch("/api/v1/sesion", {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-Inversor": "1",
        },
        body: JSON.stringify({ k }),
      });
      if (!resp.ok) {
        const cuerpo: unknown = await resp.json().catch(() => null);
        throw aErrorApi(cuerpo, resp.status);
      }
      limpiarClaveDelHash();
    } finally {
      promesaCanje = null;
    }
  })();

  return promesaCanje;
}
