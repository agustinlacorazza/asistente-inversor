import createClient, { type Middleware } from "openapi-fetch";
import type { paths } from "./esquema";
import { aErrorApi } from "./errores";

const middlewareSeguridad: Middleware = {
  async onRequest({ request }) {
    const encabezados = new Headers(request.headers);
    if (request.method !== "GET" && request.method !== "HEAD") {
      encabezados.set("X-Inversor", "1");
    }
    return new Request(request, {
      credentials: "same-origin",
      headers: encabezados,
    });
  },
};

export const api = createClient<paths>({
  baseUrl:
    typeof window !== "undefined" && window.location.origin !== "null"
      ? window.location.origin
      : "http://127.0.0.1",
  fetch: (input: RequestInfo | URL, init?: RequestInit) => globalThis.fetch(input, init),
});

api.use(middlewareSeguridad);

export function extraerDatos<T>(resultado: { data?: T; error?: unknown; response: Response }): T {
  if (resultado.error !== undefined) {
    throw aErrorApi(resultado.error, resultado.response.status);
  }
  if (!resultado.response.ok) {
    throw aErrorApi(null, resultado.response.status);
  }
  return resultado.data as T;
}
