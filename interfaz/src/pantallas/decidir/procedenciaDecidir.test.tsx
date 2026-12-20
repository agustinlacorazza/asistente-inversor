import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import caso1 from "../../motor/__vectores__/decision_plazo_caso1.json";
import caso from "../../motor/__vectores__/g24_caso_economista.json";
import {
  recalcular,
  type CatalogoCostos,
  type ContextoDecision,
  type FilaTarifa,
  type ResultadoDecision,
  type ResumenTarifarioBroker,
} from "../../motor";
import { CompararBrokers } from "./CompararBrokers";
import { ConvieneBroker } from "./ConvieneBroker";
import { resumirBrokers } from "./brokersTexto";
import { FilaMetricas } from "./FilaMetricas";
import { armarMetricas } from "./metricas";

afterEach(cleanup);

const HOY = "2026-12-19";
const NOMBRES = { BRK_A: "Alfa", BRK_B: "Beta", BRK_C: "Gama", BRK_S: "Sigma" };

const CATALOGO = caso.catalogoCostos as unknown as CatalogoCostos;

function comisiones(
  extra: {
    tarifario?: FilaTarifa[];
    estado?: Record<string, Partial<ResumenTarifarioBroker>>;
    catalogo?: CatalogoCostos;
  } = {},
): ContextoDecision["comisiones"] {
  const estado = Object.fromEntries(
    Object.entries(extra.estado ?? {}).map(([id, e]) => [
      id,
      {
        estado: "usada",
        fecha_lectura: "2026-12-19",
        antiguedad_dias: 0,
        vigente_desde: null,
        orientativo: false,
        procedencia: null,
        retenida: false,
        avisos: [],
        ...e,
      } as ResumenTarifarioBroker,
    ]),
  );
  return {
    catalogo: extra.catalogo ?? CATALOGO,
    propias: [],
    principal: caso.principal,
    planes: {},
    tarifario: extra.tarifario ?? [],
    tarifario_estado: estado,
  };
}

function ctxCon(c: ContextoDecision["comisiones"]): ContextoDecision {
  return {
    huella: "h",
    corrida_id: 1,
    fecha: "2026-12-18",
    perfil: caso1.perfil,
    tendencias: null,
    bonos_disponibles: caso1.bonos,
    letras_disponibles: caso1.letras,
    precios: caso1.precios,
    lotes: {},
    planes: caso1.casos.caso1_cinco_claves.planes,
    comisiones: c,
    tenencias_valuadas: { items: [] },
  } as unknown as ContextoDecision;
}

function resolver(c: ContextoDecision["comisiones"], brokers: string[] = []): ResultadoDecision {
  return recalcular(ctxCon(c), {
    aporteArs: caso.aporte,
    horizonte: "moderado_3",
    modo: "aislado",
    ajustes: [],
    brokers,
    planBroker: "estandar",
    tenencias: [],
  });
}

/** Una comisión de tarifario para BRK_A en las tres clases que usa la compra. */
function tarifarioDe(broker: string, fecha: string, pct = "0.30"): FilaTarifa[] {
  return ["cedear", "bonos", "letras"].map((clase) => ({
    broker,
    plan: "estandar",
    clase,
    campo: "comision_pct",
    valor: pct,
    fecha,
  }));
}

function pantalla(c: ContextoDecision["comisiones"], brokers: string[] = []) {
  const resultado = resolver(c, brokers);
  const tarjetas = armarMetricas({
    resultado,
    aporte: Number(caso.aporte),
    plazoMeses: 3,
    fechaDato: "2026-12-18",
    plan: ctxCon(c).planes.moderado_3,
    nombresBrokers: NOMBRES,
    comisiones: c,
    hoy: HOY,
  });
  const resumen = resumirBrokers(resultado, NOMBRES, c, HOY);
  return { resultado, tarjetas, resumen };
}

describe("«Decidir hoy»: de dónde sale el costo (G25)", () => {
  it("con tarifario de hoy dice «Tarifario de X al dd/mm/aaaa» y «costos al 19 dic»", async () => {
    const user = userEvent.setup();
    const c = comisiones({
      tarifario: tarifarioDe("BRK_A", "2026-12-19"),
      estado: { BRK_A: {} },
    });
    const { resultado, tarjetas, resumen } = pantalla(c, ["BRK_A"]);
    expect(resultado.costosPorBroker[0]?.procedencia).toBe("tarifario");
    render(
      <>
        <FilaMetricas tarjetas={tarjetas} cargando={false} recalculadoSeq={0} />
        <ConvieneBroker resumen={resumen} />
      </>,
    );
    const tarjeta = document.querySelector("[data-metrica='costo']") as HTMLElement;
    expect(within(tarjeta).getByText("tarifario de Alfa · 19 dic")).toBeTruthy();
    await user.click(
      within(tarjeta).getByRole("button", { name: /Ver detalle de Costo con Alfa/ }),
    );
    expect(await screen.findByText("Tarifario de Alfa al 19/12/2026")).toBeTruthy();
    expect(screen.getByTestId("conviene-broker").textContent).toContain("Costos al 19 dic.");
  });

  it("de hace más de 30 días avisa «hace N días: puede haber cambiado» en la tarjeta, el detalle y el resumen", async () => {
    const user = userEvent.setup();
    const c = comisiones({
      tarifario: tarifarioDe("BRK_A", "2026-11-09"),
      estado: { BRK_A: { fecha_lectura: "2026-11-09", antiguedad_dias: 40, estado: "vieja" } },
    });
    const { tarjetas, resumen } = pantalla(c, ["BRK_A"]);
    render(
      <>
        <FilaMetricas tarjetas={tarjetas} cargando={false} recalculadoSeq={0} />
        <ConvieneBroker resumen={resumen} />
      </>,
    );
    const tarjeta = document.querySelector("[data-metrica='costo']") as HTMLElement;
    expect(tarjeta.textContent).toContain("tarifario de Alfa · 9 nov · hace 40 días");
    await user.click(
      within(tarjeta).getByRole("button", { name: /Ver detalle de Costo con Alfa/ }),
    );
    expect(
      (await screen.findAllByText("Hace 40 días: puede haber cambiado.")).length,
    ).toBeGreaterThan(0);
    expect(screen.getByTestId("conviene-broker").textContent).toContain("Costos al 9 nov.");
  });

  it("lo que cargó la persona dice «Cargado por vos»", () => {
    const c = comisiones();
    c.propias = ["cedear", "bonos", "letras"].map((clase) => ({
      broker: "BRK_A",
      plan: "estandar",
      clase,
      campo: "comision_pct",
      valor: "0.10",
      desde: "2026-12-01",
    }));
    const { tarjetas } = pantalla(c, ["BRK_A"]);
    const costo = tarjetas.find((t) => t.id === "costo");
    expect(costo?.procedencia).toBe("cargado por vos");
    expect(costo?.detalle.procedencia).toBe("Cargado por vos el 01/12/2026");
  });

  it("Bull: marca «orientativo» y «Estimado»", () => {
    const catalogo = structuredClone(CATALOGO) as NonNullable<CatalogoCostos>;
    const c = comisiones({
      catalogo,
      tarifario: [
        ...tarifarioDe("BRK_C", "2026-12-19"),
        ...["cedear", "bonos", "letras"].flatMap((clase) => [
          { broker: "BRK_C", plan: "estandar", clase, campo: "incluye_iva", valor: null },
        ]),
      ],
      estado: { BRK_C: { orientativo: true } },
    });
    const { resultado, tarjetas } = pantalla(c, ["BRK_C"]);
    expect(resultado.costosPorBroker[0]?.incierto).toBe(true);
    const costo = tarjetas.find((t) => t.id === "costo");
    expect(costo?.procedencia).toContain("orientativo");
    expect(costo?.contexto).toContain("estimado");
    expect(costo?.detalle.lineas.join(" ")).toContain("orientativos");
  });

  it("derechos supuestos de IOL: se ve en la tarjeta, el detalle, el resumen y la tabla (angosta y ancha)", () => {
    const catalogo = structuredClone(CATALOGO) as NonNullable<CatalogoCostos>;
    for (const clase of Object.values(catalogo.mercado?.derechos ?? {})) {
      Object.assign(clase, { supuesto: true });
    }
    const c = comisiones({ catalogo });
    const { resultado, tarjetas, resumen } = pantalla(c, ["BRK_A", "BRK_C"]);
    const a = resultado.costosPorBroker.find((f) => f.broker === "BRK_A");
    expect(a?.incierto).toBe(true);
    const costo = tarjetas.find((t) => t.id === "costo");
    expect(costo?.contexto).toContain("estimado: derechos de IOL supuestos");
    expect(costo?.detalle.lineas.join(" ")).toContain("Derechos de IOL: supuesto declarado");
    expect(resumen.secundarias.join(" ")).toContain("Derechos de IOL: supuesto declarado");
    render(
      <CompararBrokers
        filas={resultado.costosPorBroker}
        modo={resultado.brokersModo}
        empatados={resultado.brokersEmpatados}
        principal={caso.principal}
        nombres={NOMBRES}
        comisiones={c}
        hoy={HOY}
      />,
    );
    const fila = document.querySelector("[data-broker='BRK_A']") as HTMLElement;
    expect(fila.textContent).toContain("Estimado: derechos de IOL supuestos");
    expect(fila.textContent).toContain("Derechos de IOL: supuesto declarado");
  });

  it("N5: en la fila angosta la marca «Estimado» está en el mismo renglón que el porcentaje y la fuente", () => {
    const catalogo = structuredClone(CATALOGO) as NonNullable<CatalogoCostos>;
    const c = comisiones({ catalogo });
    const { resultado } = pantalla(c, ["BRK_A", "BRK_C"]);
    render(
      <CompararBrokers
        filas={resultado.costosPorBroker}
        modo={resultado.brokersModo}
        empatados={resultado.brokersEmpatados}
        principal={caso.principal}
        nombres={NOMBRES}
        comisiones={c}
        hoy={HOY}
      />,
    );
    const gama = document.querySelector("[data-broker='BRK_C']") as HTMLElement;
    const resumenAngosto = gama.querySelector("th span.mt-1") as HTMLElement;
    expect(resumenAngosto.textContent).toMatch(/Estimado/);
    const alfa = document.querySelector("[data-broker='BRK_A']") as HTMLElement;
    expect((alfa.querySelector("th span.mt-1") as HTMLElement).textContent).not.toMatch(/Estimado/);
  });

  it("N1: «X: IVA o derechos sin confirmar; podría costar menos» cuando un estimado podría ganar", () => {
    // Alfa cuesta 0,67 % del aporte; Gama 0,73 % con IVA y derechos pero 0,55 % solo de comisión: si incluyera IVA y
    // derechos, ganaría.
    const { resultado, resumen } = pantalla(comisiones(), ["BRK_A", "BRK_C"]);
    expect(resultado.brokerElegido).toBe("BRK_A");
    const texto = resumen.secundarias.join(" | ");
    expect(texto).toMatch(/Gama: IVA o derechos sin confirmar; podría costar menos\./);
  });

  it("OG-8: con tramos por volumen avisa que es la tarifa del primer tramo", () => {
    const tramos: FilaTarifa[] = ["cedear", "bonos", "letras"].map((clase) => ({
      broker: "BRK_A",
      plan: "estandar",
      clase,
      campo: "comision_tramos",
      valor: [
        { desde: "0", comision_pct: "0.60" },
        { desde: "5000000", comision_pct: "0.40" },
      ],
      fecha: "2026-12-19",
    }));
    const c = comisiones({ tarifario: tramos, estado: { BRK_A: {} } });
    const { tarjetas, resumen } = pantalla(c, ["BRK_A"]);
    const costo = tarjetas.find((t) => t.id === "costo");
    expect(costo?.detalle.lineas).toContain(
      "Tarifa del primer tramo; con más volumen podría ser menor.",
    );
    expect(resumen.secundarias).toContain(
      "Tarifa del primer tramo; con más volumen podría ser menor.",
    );
  });

  it("una lectura retenida sin confirmar avisa que por ahora se usa la anterior", () => {
    const c = comisiones({
      tarifario: tarifarioDe("BRK_A", "2026-12-19"),
      estado: { BRK_A: { retenida: true } },
    });
    const { resumen } = pantalla(c, ["BRK_A"]);
    expect(resumen.secundarias.join(" ")).toContain("tarifa nueva de Alfa sin confirmar");
  });

  it("nunca dice «s/d»: ni con todos los brokers, ni con uno sin tarifa, ni sin fecha", () => {
    const sinFecha = comisiones({
      tarifario: tarifarioDe("BRK_A", ""),
      estado: { BRK_A: { fecha_lectura: null } },
    });
    for (const [c, brokers] of [
      [comisiones(), []],
      [comisiones(), ["BRK_S"]],
      [sinFecha, ["BRK_A", "BRK_S"]],
    ] as const) {
      const { resultado, tarjetas, resumen } = pantalla(c, [...brokers]);
      render(
        <>
          <FilaMetricas tarjetas={tarjetas} cargando={false} recalculadoSeq={0} />
          <CompararBrokers
            filas={resultado.costosPorBroker}
            modo={resultado.brokersModo}
            empatados={resultado.brokersEmpatados}
            principal={caso.principal}
            nombres={NOMBRES}
            comisiones={c}
            hoy={HOY}
          />
        </>,
      );
      expect(document.body.textContent ?? "").not.toMatch(/s\/d/);
      expect(JSON.stringify(resumen)).not.toMatch(/s\/d/);
      cleanup();
    }
  });
});
