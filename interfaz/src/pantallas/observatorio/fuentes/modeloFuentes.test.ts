import { describe, expect, it } from "vitest";
import { diasDeDiferencia, fechaCortaBA, fechaHoraBA } from "./fechasFuentes";
import { motivoCorto } from "./motivosFuentes";
import {
  agruparFuentes,
  estadoDeLectura,
  hostDe,
  nombreDeRuta,
  ordenarFuentes,
  resultadoDePrueba,
  type Fuente,
} from "./modeloFuentes";

const AHORA = new Date("2026-12-19T17:32:00Z"); // 14:32 en Buenos Aires

function fuente(extra: Partial<Fuente> & { id: string; nombre: string }): Fuente {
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

describe("fechas en hora de Buenos Aires", () => {
  it("«hoy» y «ayer» se calculan en Buenos Aires y no en UTC", () => {
    // 01:30 UTC del 20/12 es todavía el 19/12 a las 22:30 en Buenos Aires.
    const casiMedianocheUtc = new Date("2026-12-20T01:30:00Z");
    expect(diasDeDiferencia("2026-12-19T23:00:00-03:00", casiMedianocheUtc)).toBe(0);
    expect(diasDeDiferencia("2026-12-18T12:00:00-03:00", AHORA)).toBe(1);
    expect(diasDeDiferencia("2026-12-10T12:00:00-03:00", AHORA)).toBe(9);
    expect(diasDeDiferencia("basura", AHORA)).toBeNull();
  });

  it("formatea fecha corta y fecha con hora", () => {
    expect(fechaCortaBA("2026-12-17T15:00:00Z", AHORA)).toBe("17 dic");
    expect(fechaCortaBA("2025-12-17T15:00:00Z", AHORA)).toBe("17 dic 2025");
    expect(fechaHoraBA("2026-12-19T17:32:00Z", AHORA)).toBe("19 dic, 14:32");
    expect(fechaHoraBA("2026-12-19T02:05:00Z", AHORA)).toBe("18 dic, 23:05");
  });
});

describe("motivo corto derivado del detalle", () => {
  it("reconoce las causas de la tabla y no inventa las que no conoce", () => {
    expect(motivoCorto("El sitio no respondió a tiempo (timeout).")).toBe("no respondió");
    expect(motivoCorto("No se pudo leer la dirección: HTTP 404")).toBe("la dirección no existe");
    expect(motivoCorto("No se pudo leer la dirección: HTTP 403")).toBe("el sitio lo rechazó");
    expect(motivoCorto("No se pudo leer la dirección: HTTP 503")).toBe("falla del sitio");
    expect(motivoCorto("robots.txt no permite leer esa ruta.")).toBe("el sitio no lo permite");
    expect(motivoCorto("La dirección no es un feed válido: mal formado")).toBe(
      "no es un feed válido",
    );
    expect(motivoCorto("Algo rarísimo")).toBeNull();
    expect(motivoCorto(null)).toBeNull();
  });
});

describe("agrupación y orden", () => {
  const lista = [
    fuente({ id: "z", nombre: "Zeta", activa: true }),
    fuente({ id: "a", nombre: "Álamo", activa: false }),
    fuente({ id: "b", nombre: "Banco", activa: true }),
    fuente({ id: "i1", nombre: "Reuters", ambito: "internacional", activa: false }),
    fuente({ id: "p1", nombre: "Mi blog", ambito: "internacional", propia: true }),
  ];

  it("arma Nacional, Internacional y Propias en ese orden y omite los vacíos", () => {
    expect(agruparFuentes(lista).map((g) => g.clave)).toEqual([
      "nacional",
      "internacional",
      "propias",
    ]);
    expect(agruparFuentes(lista.filter((f) => !f.propia)).map((g) => g.clave)).toEqual([
      "nacional",
      "internacional",
    ]);
  });

  it("dentro de cada grupo van primero las activas y después las inactivas, alfabéticas", () => {
    const nacional = agruparFuentes(lista)[0];
    expect(nacional?.fuentes.map((f) => f.nombre)).toEqual(["Banco", "Zeta", "Álamo"]);
    expect(nacional?.activas).toBe(2);
  });

  it("«Propias» junta las propias de cualquier ámbito y es estable", () => {
    const grupos = agruparFuentes(lista);
    expect(grupos[2]?.fuentes.map((f) => f.id)).toEqual(["p1"]);
    expect(ordenarFuentes(lista).map((f) => f.id)).toEqual(
      ordenarFuentes([...lista].reverse()).map((f) => f.id),
    );
  });
});

describe("estado de lectura", () => {
  it("distingue hoy, ayer, antes, error y sin leer", () => {
    expect(estadoDeLectura(null, AHORA)).toEqual({ tipo: "sin_leer" });
    expect(
      estadoDeLectura({ ultimo_ok: "2026-12-19T12:00:00Z", feeds_vacios_consecutivos: 0 }, AHORA),
    ).toMatchObject({ tipo: "leida", cuando: "hoy" });
    expect(
      estadoDeLectura({ ultimo_ok: "2026-12-18T12:00:00Z", feeds_vacios_consecutivos: 0 }, AHORA),
    ).toMatchObject({ tipo: "leida", cuando: "ayer" });
    expect(
      estadoDeLectura({ ultimo_ok: "2026-12-17T12:00:00Z", feeds_vacios_consecutivos: 0 }, AHORA),
    ).toMatchObject({ tipo: "leida", cuando: "antes", fecha: "17 dic" });
    const error = estadoDeLectura(
      {
        ultimo_ok: "2026-12-17T12:00:00Z",
        ultimo_error: "2026-12-19T17:32:00Z",
        detalle: "Tiempo de espera agotado.",
        feeds_vacios_consecutivos: 0,
      },
      AHORA,
    );
    expect(error).toMatchObject({
      tipo: "error",
      motivo: "no respondió",
      ultimoIntento: "19 dic, 14:32",
      ultimaBuena: "17 dic",
    });
  });

  it("si la lectura buena es más reciente que el error, manda la lectura buena", () => {
    const estado = estadoDeLectura(
      {
        ultimo_ok: "2026-12-19T12:00:00Z",
        ultimo_error: "2026-12-18T12:00:00Z",
        feeds_vacios_consecutivos: 0,
      },
      AHORA,
    );
    expect(estado.tipo).toBe("leida");
  });
});

describe("utilidades", () => {
  it("host, ruta y resultado de la prueba", () => {
    expect(hostDe("https://www.ambito.com/rss/x")).toBe("www.ambito.com");
    expect(hostDe(null)).toBeNull();
    expect(nombreDeRuta("https://sitio.com/feeds/economia.xml")).toBe("economia.xml");
    const base = { fuente: fuente({ id: "x", nombre: "X" }), candidatos: [], titulo: null };
    expect(resultadoDePrueba({ ...base, es_feed: true, items: 20, motivo: null })).toEqual({
      tipo: "ok",
      items: 20,
    });
    expect(resultadoDePrueba({ ...base, es_feed: true, items: 0, motivo: null })).toEqual({
      tipo: "vacio",
    });
    expect(
      resultadoDePrueba({ ...base, es_feed: false, items: 0, motivo: "Tiempo de espera agotado" }),
    ).toEqual({ tipo: "fallo", motivo: "no respondió" });
  });
});
