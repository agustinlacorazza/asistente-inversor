import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";

export const manejadoresDefecto = [
  http.get("*/api/v1/salud", () =>
    HttpResponse.json({
      app: "inversor",
      version: "2.8.1",
      huella: "sintetica",
      modo: "prueba",
      depurar: true,
    }),
  ),
  http.put("*/api/v1/preferencias/:clave", async ({ params, request }) => {
    const cuerpo = (await request.json()) as { valor: unknown };
    return HttpResponse.json({
      clave: String(params.clave),
      valor: cuerpo.valor,
      actualizado: "2026-12-08T12:00:00-03:00",
    });
  }),
];

export const servidorMsw = setupServer(...manejadoresDefecto);
