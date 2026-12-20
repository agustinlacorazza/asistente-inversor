import { http, HttpResponse } from "msw";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../pruebas/msw";
import {
  aplicarPreferenciasIniciales,
  aplicarTemaDom,
  sincronizarPreferenciasDelServidor,
} from "./preferencias";

function simularSistema(oscuro: boolean) {
  vi.stubGlobal("matchMedia", (consulta: string) => ({
    matches: consulta.includes("dark") ? oscuro : !oscuro,
    media: consulta,
    onchange: null,
    addListener: () => undefined,
    removeListener: () => undefined,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
    dispatchEvent: () => false,
  }));
}

function servidorConPreferencias(preferencias: Record<string, unknown>) {
  servidorMsw.use(http.get("*/api/v1/preferencias", () => HttpResponse.json({ preferencias })));
}

const tema = () => document.documentElement.getAttribute("data-tema");
const densidad = () => document.documentElement.getAttribute("data-densidad");

beforeEach(() => {
  window.localStorage.clear();
  document.documentElement.removeAttribute("data-tema");
  document.documentElement.removeAttribute("data-densidad");
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("aplicarTemaDom (D5)", () => {
  it("«Sistema» con el sistema en claro da data-tema=claro", () => {
    simularSistema(false);
    aplicarTemaDom("sistema");
    expect(tema()).toBe("claro");
  });

  it("«Sistema» con el sistema en oscuro da data-tema=oscuro", () => {
    simularSistema(true);
    aplicarTemaDom("sistema");
    expect(tema()).toBe("oscuro");
  });

  it("claro y oscuro explícitos no miran al sistema", () => {
    simularSistema(true);
    aplicarTemaDom("claro");
    expect(tema()).toBe("claro");
    simularSistema(false);
    aplicarTemaDom("oscuro");
    expect(tema()).toBe("oscuro");
  });

  it("sin matchMedia usa oscuro", () => {
    vi.stubGlobal("matchMedia", undefined);
    aplicarTemaDom("sistema");
    expect(tema()).toBe("oscuro");
  });
});

describe("aplicarPreferenciasIniciales", () => {
  it("sin nada guardado: oscuro, cómoda y sin tramas", () => {
    const inicial = aplicarPreferenciasIniciales();
    expect(inicial).toMatchObject({ tema: "oscuro", densidad: "comoda", sinSoloColor: false });
    expect(tema()).toBe("oscuro");
    expect(densidad()).toBe("comoda");
  });

  it("«sistema» guardado en el navegador sigue al sistema", () => {
    simularSistema(false);
    window.localStorage.setItem("inversor:tema", "sistema");
    expect(aplicarPreferenciasIniciales().tema).toBe("sistema");
    expect(tema()).toBe("claro");
  });
});

describe("sincronizarPreferenciasDelServidor (D4)", () => {
  it("con el navegador vacío aplica y guarda tema, densidad y tramas del servidor", async () => {
    servidorConPreferencias({ tema: "claro", densidad: "compacta", sin_solo_color: true });
    const aplicadas = await sincronizarPreferenciasDelServidor();
    expect(aplicadas).toBe(true);
    expect(tema()).toBe("claro");
    expect(densidad()).toBe("compacta");
    expect(window.localStorage.getItem("inversor:tema")).toBe("claro");
    expect(window.localStorage.getItem("inversor:densidad")).toBe("compacta");
    expect(window.localStorage.getItem("inversor:sin_solo_color")).toBe("1");
    expect(aplicarPreferenciasIniciales()).toMatchObject({
      tema: "claro",
      densidad: "compacta",
      sinSoloColor: true,
    });
  });

  it("lo que ya está en el navegador manda y no se pisa", async () => {
    window.localStorage.setItem("inversor:tema", "oscuro");
    window.localStorage.setItem("inversor:densidad", "comoda");
    servidorConPreferencias({ tema: "claro", densidad: "compacta" });
    const aplicadas = await sincronizarPreferenciasDelServidor();
    expect(aplicadas).toBe(false);
    expect(window.localStorage.getItem("inversor:tema")).toBe("oscuro");
    expect(window.localStorage.getItem("inversor:densidad")).toBe("comoda");
  });

  it("completa solo lo que falta", async () => {
    window.localStorage.setItem("inversor:tema", "oscuro");
    servidorConPreferencias({ tema: "claro", densidad: "compacta" });
    await sincronizarPreferenciasDelServidor();
    expect(window.localStorage.getItem("inversor:tema")).toBe("oscuro");
    expect(densidad()).toBe("compacta");
  });

  it("ignora valores que no son válidos", async () => {
    servidorConPreferencias({ tema: "fucsia", densidad: 3, sin_solo_color: "si" });
    expect(await sincronizarPreferenciasDelServidor()).toBe(false);
    expect(window.localStorage.getItem("inversor:tema")).toBeNull();
    expect(window.localStorage.getItem("inversor:densidad")).toBeNull();
    expect(window.localStorage.getItem("inversor:sin_solo_color")).toBeNull();
  });

  it("si el servidor falla no rompe y devuelve false", async () => {
    servidorMsw.use(
      http.get("*/api/v1/preferencias", () => HttpResponse.json({}, { status: 401 })),
    );
    await expect(sincronizarPreferenciasDelServidor()).resolves.toBe(false);
    expect(tema()).toBeNull();
  });

  it("si el navegador ya tiene todo, no le pregunta nada al servidor", async () => {
    window.localStorage.setItem("inversor:tema", "claro");
    window.localStorage.setItem("inversor:densidad", "comoda");
    window.localStorage.setItem("inversor:sin_solo_color", "0");
    const pedido = vi.fn();
    servidorMsw.use(
      http.get("*/api/v1/preferencias", () => {
        pedido();
        return HttpResponse.json({ preferencias: {} });
      }),
    );
    expect(await sincronizarPreferenciasDelServidor()).toBe(false);
    expect(pedido).not.toHaveBeenCalled();
  });
});
