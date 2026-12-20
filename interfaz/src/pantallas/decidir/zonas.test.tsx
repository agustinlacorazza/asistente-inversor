import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { EstadoProgresoTrabajo } from "../../dominio";
import { LineaEstadoIA } from "./LineaEstadoIA";
import { calcularEstadoIA, textoEstadoIA, type EntradaEstadoIA } from "./useEstadoIA";
import { objetivoCorto, textoContexto, textoPie, textoResumenBarra } from "./textosDecision";

afterEach(cleanup);

const BASE: EntradaEstadoIA = {
  cargandoPropuestas: false,
  errorPropuestas: false,
  propuestas: 0,
  aplicadas: 0,
  hayAnalisis: false,
  seccionesFallidas: 0,
  revisorObserva: false,
  trabajo: null,
};

const TRABAJO: EstadoProgresoTrabajo = {
  trabajoId: "t-1",
  titulo: "Análisis con IA",
  pasoActual: "ia",
  hechos: 2,
  total: 8,
  ultimaLinea: "Redactando",
  ultimoLatidoMs: 0,
  enCurso: true,
};

describe("línea de estado de IA (G27 §1.5): las ocho variantes más «cargando»", () => {
  const casos: [string, EntradaEstadoIA, string, RegExp][] = [
    ["cargando", { ...BASE, cargandoPropuestas: true }, "cargando", /cargando/],
    ["sin_analisis", BASE, "sin_analisis", /sin análisis/],
    ["en_curso", { ...BASE, trabajo: TRABAJO }, "en_curso", /en curso · paso 3 de 8/],
    [
      "listo",
      { ...BASE, hayAnalisis: true, propuestas: 3, aplicadas: 1 },
      "listo",
      /listo · 3 propuestas, 1 aplicada/,
    ],
    [
      "listo_con_avisos",
      { ...BASE, hayAnalisis: true, propuestas: 2, revisorObserva: true, seccionesFallidas: 1 },
      "listo_con_avisos",
      /listo con avisos · 1 sección sin redactar · el revisor tiene observaciones/,
    ],
    [
      "error_trabajo",
      { ...BASE, trabajo: { ...TRABAJO, enCurso: false, resultado: "error" } },
      "error_trabajo",
      /no se pudo completar/,
    ],
    ["error_carga", { ...BASE, errorPropuestas: true }, "error_carga", /no pudimos cargar/],
    [
      "cancelado",
      { ...BASE, trabajo: { ...TRABAJO, enCurso: false, resultado: "cancelado" } },
      "cancelado",
      /cancelado/,
    ],
  ];

  for (const [nombre, entrada, tipo, texto] of casos) {
    it(`«${nombre}» calcula el estado y lo escribe con texto, no solo con color`, () => {
      const estado = calcularEstadoIA(entrada);
      expect(estado.tipo).toBe(tipo);
      expect(textoEstadoIA(estado)).toMatch(texto);
    });
  }

  it("un trabajo en curso manda sobre las propuestas ya cargadas", () => {
    const estado = calcularEstadoIA({
      ...BASE,
      hayAnalisis: true,
      propuestas: 4,
      trabajo: TRABAJO,
    });
    expect(estado.tipo).toBe("en_curso");
  });

  it("se dibuja con el prefijo, una sola región de anuncio y «Ver» con su nombre accesible", async () => {
    const user = userEvent.setup();
    const alVer = vi.fn();
    render(
      <LineaEstadoIA
        estado={calcularEstadoIA({ ...BASE, hayAnalisis: true, propuestas: 2 })}
        variante="linea"
        alVer={alVer}
        alPedir={vi.fn()}
        alReintentar={vi.fn()}
      />,
    );
    expect(screen.getByText("Análisis de IA:")).toBeTruthy();
    expect(screen.getAllByRole("status")).toHaveLength(1);
    const ver = screen.getByRole("button", { name: "Ver el análisis de IA" });
    expect(ver.getAttribute("aria-expanded")).toBe("false");
    await user.click(ver);
    expect(alVer).toHaveBeenCalledOnce();
  });

  it("en curso muestra una barra de avance de 4 px con su valor", () => {
    render(
      <LineaEstadoIA
        estado={calcularEstadoIA({ ...BASE, trabajo: TRABAJO })}
        variante="cabecera"
        alPedir={vi.fn()}
        alReintentar={vi.fn()}
      />,
    );
    const barra = screen.getByRole("progressbar");
    expect(barra.getAttribute("aria-valuenow")).not.toBeNull();
  });

  it("«sin análisis» ofrece pedirlo y un error ofrece reintentar", async () => {
    const user = userEvent.setup();
    const alPedir = vi.fn();
    const alReintentar = vi.fn();
    const { rerender } = render(
      <LineaEstadoIA
        estado={{ tipo: "sin_analisis" }}
        variante="linea"
        alPedir={alPedir}
        alReintentar={alReintentar}
      />,
    );
    await user.click(screen.getByRole("button", { name: "Pedir análisis" }));
    expect(alPedir).toHaveBeenCalledOnce();
    rerender(
      <LineaEstadoIA
        estado={{ tipo: "error_carga" }}
        variante="linea"
        alPedir={alPedir}
        alReintentar={alReintentar}
      />,
    );
    await user.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(alReintentar).toHaveBeenCalledOnce();
  });
});

describe("textos de la decisión (G27 §1)", () => {
  it("el resumen de la barra junta brokers, aporte, objetivo y, a 3 o 6 meses, el riesgo", () => {
    const base = {
      brokers: "todos" as const,
      nombresCortos: {},
      aporte: 500000,
      riesgo: "prudente" as const,
    };
    expect(textoResumenBarra({ ...base, objetivo: "largo" })).toBe(
      "Todos los brokers · $ 500.000 · Largo plazo",
    );
    expect(textoResumenBarra({ ...base, objetivo: "6m" })).toBe(
      "Todos los brokers · $ 500.000 · 6 meses · Prudente",
    );
  });

  it("con muchos brokers nombra dos y cuenta el resto", () => {
    expect(
      textoResumenBarra({
        brokers: ["a", "b", "c", "d"],
        nombresCortos: { a: "IOL", b: "PPI", c: "Bull", d: "Cocos" },
        aporte: 1000,
        objetivo: "largo",
        riesgo: "alto",
      }),
    ).toContain("IOL, PPI y 2 más");
  });

  it("la línea de contexto no se dibuja sin aporte ni sin contexto", () => {
    const p = { aporte: 0, objetivo: "largo" as const, riesgo: "alto" as const, plan: undefined };
    expect(textoContexto({ ...p, hayContexto: true })).toBeNull();
    expect(textoContexto({ ...p, aporte: 1000, hayContexto: false })).toBeNull();
    expect(textoContexto({ ...p, aporte: 1000, hayContexto: true })).toContain(
      "Sigue tu asignación estratégica",
    );
  });

  it("el pie cuenta propuestas aplicadas y repite el objetivo", () => {
    expect(textoPie({ aplicadas: 2, elegibles: 8, objetivo: "3m", riesgo: "alto" })).toBe(
      "2 de 8 propuestas aplicadas · 3 meses · Más riesgo",
    );
    expect(objetivoCorto("largo")).toBe("Largo plazo");
  });
});
