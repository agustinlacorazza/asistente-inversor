import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { servidorMsw } from "../pruebas/msw";
import { api, extraerDatos } from "./cliente";
import { ErrorApi } from "./errores";
import { asegurarSesion } from "./sesion";

describe("cliente HTTP y sesión", () => {
  it("lee /api/v1/salud tipado con credentials same-origin", async () => {
    const dato = extraerDatos(await api.GET("/api/v1/salud"));
    expect(dato.app).toBe("inversor");
    expect(dato.depurar).toBe(true);
  });

  it("envía X-Inversor: 1 en mutaciones PUT/POST", async () => {
    let headerRecibido: string | null = null;
    servidorMsw.use(
      http.put("*/api/v1/preferencias/:clave", ({ request }) => {
        headerRecibido = request.headers.get("X-Inversor");
        return HttpResponse.json({
          clave: "tema",
          valor: "oscuro",
          actualizado: "2026-12-08T12:00:00-03:00",
        });
      }),
    );

    const res = extraerDatos(
      await api.PUT("/api/v1/preferencias/{preferencia}", {
        params: { path: { preferencia: "tema" } },
        body: { valor: "oscuro" },
      }),
    );
    expect(headerRecibido).toBe("1");
    expect(res.valor).toBe("oscuro");
  });

  it("traduce application/problem+json a ErrorApi conservando codigo y status", async () => {
    servidorMsw.use(
      http.get("*/api/v1/salud", () =>
        HttpResponse.json(
          {
            type: "about:blank",
            title: "Sesión requerida",
            status: 401,
            detail: "Volvé a abrir la aplicación.",
            codigo: "sesion_requerida",
          },
          { status: 401, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );

    expect(() =>
      extraerDatos({
        error: {
          type: "about:blank",
          title: "Sesión requerida",
          status: 401,
          detail: "Volvé a abrir la aplicación.",
          codigo: "sesion_requerida",
        },
        response: new Response(null, { status: 401 }),
      }),
    ).toThrowError(ErrorApi);

    try {
      extraerDatos({
        error: {
          type: "about:blank",
          title: "Sesión requerida",
          status: 401,
          detail: "Volvé a abrir la aplicación.",
          codigo: "sesion_requerida",
        },
        response: new Response(null, { status: 401 }),
      });
    } catch (err) {
      expect(err).toBeInstanceOf(ErrorApi);
      expect((err as ErrorApi).codigo).toBe("sesion_requerida");
      expect((err as ErrorApi).status).toBe(401);
    }
  });

  it("canjea #k= vía POST /api/v1/sesion y lo elimina del hash", async () => {
    let kEnviada = "";
    servidorMsw.use(
      http.post("*/api/v1/sesion", async ({ request }) => {
        const body = (await request.json()) as { k: string };
        kEnviada = body.k;
        return new HttpResponse(null, { status: 204 });
      }),
    );

    window.history.replaceState(null, "", "/mes#k=secreto-de-prueba-123456");
    await asegurarSesion();
    expect(kEnviada).toBe("secreto-de-prueba-123456");
    expect(window.location.hash).toBe("");
  });
});
