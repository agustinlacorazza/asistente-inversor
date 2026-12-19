import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { servidorMsw } from "../../../pruebas/msw";
import { TabFuentes } from "./TabFuentes";
import type { Fuente } from "./modeloFuentes";

export const AHORA = new Date("2026-12-19T17:32:00Z"); // 14:32 en Buenos Aires

export function fuente(extra: Partial<Fuente> & { id: string; nombre: string }): Fuente {
  return {
    activa: false,
    ambito: "nacional",
    idioma: "es",
    oficial: false,
    propia: false,
    tipo: "rss",
    url: `https://${extra.id}.example.com/feed`,
    salud: null,
    ...extra,
  };
}

export const FUENTES: Fuente[] = [
  fuente({
    id: "zeta",
    nombre: "Zeta Diario",
    activa: true,
    oficial: true,
    salud: { ultimo_ok: "2026-12-19T15:00:00Z", feeds_vacios_consecutivos: 0 },
  }),
  fuente({
    id: "alamo",
    nombre: "Álamo Economía",
    activa: false,
    salud: { ultimo_ok: "2026-12-17T15:00:00Z", feeds_vacios_consecutivos: 0 },
  }),
  fuente({
    id: "banco",
    nombre: "Banco Noticias",
    activa: true,
    salud: {
      ultimo_error: "2026-12-19T17:30:00Z",
      detalle: "Tiempo de espera agotado al leer el sitio.",
      feeds_vacios_consecutivos: 0,
    },
  }),
  fuente({
    id: "ayer",
    nombre: "Diario de Ayer",
    activa: true,
    salud: { ultimo_ok: "2026-12-18T15:00:00Z", feeds_vacios_consecutivos: 0 },
  }),
  fuente({ id: "nuevo", nombre: "Recién Llegada", activa: false }),
  fuente({ id: "sinurl", nombre: "Sin Dirección", activa: false, url: null }),
  fuente({ id: "sinurl-act", nombre: "Heredada Activa", activa: true, url: null }),
  fuente({ id: "reuters", nombre: "Reuters", ambito: "internacional", activa: true }),
  fuente({ id: "ft", nombre: "Financial Times", ambito: "internacional", activa: false }),
  fuente({ id: "blog", nombre: "Mi Blog", ambito: "internacional", propia: true }),
];

export function montar(opciones: { fuentes?: Fuente[]; estatico?: boolean } = {}) {
  let estado = (opciones.fuentes ?? FUENTES).map((f) => ({ ...f }));
  const patches: unknown[] = [];
  const probas: string[] = [];
  const posts: unknown[] = [];
  servidorMsw.use(
    http.get("*/api/v1/observatorio/fuentes", () => HttpResponse.json(estado)),
    http.patch("*/api/v1/observatorio/fuentes/:id", async ({ params, request }) => {
      const cuerpo = (await request.json()) as { activa: boolean };
      patches.push({ id: params.id, ...cuerpo });
      estado = estado.map((f) => (f.id === params.id ? { ...f, activa: cuerpo.activa } : f));
      return HttpResponse.json(estado.find((f) => f.id === params.id));
    }),
    http.post("*/api/v1/observatorio/fuentes/:id/probar", ({ params }) => {
      probas.push(String(params.id));
      const f = estado.find((x) => x.id === params.id) as Fuente;
      const actualizada: Fuente = {
        ...f,
        salud: { ultimo_ok: AHORA.toISOString(), feeds_vacios_consecutivos: 0 },
      };
      estado = estado.map((x) => (x.id === f.id ? actualizada : x));
      return HttpResponse.json({
        fuente: actualizada,
        es_feed: true,
        items: 20,
        titulo: "Feed",
        motivo: null,
        candidatos: [],
      });
    }),
  );
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const vista = render(
    <QueryClientProvider client={qc}>
      <TabFuentes ahora={AHORA} />
    </QueryClientProvider>,
  );
  return { ...vista, patches, probas, posts, usuario: userEvent.setup() };
}

export function problema(codigo: string, status: number, detail: string, extra: object = {}) {
  return HttpResponse.json(
    {
      type: `urn:inversor:problema:${codigo}`,
      title: "Problema",
      status,
      detail,
      codigo,
      ...extra,
    },
    { status, headers: { "Content-Type": "application/problem+json" } },
  );
}
