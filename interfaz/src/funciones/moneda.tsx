import { createContext, useCallback, useContext, useState, type ReactNode } from "react";
import { dolares, pesos } from "../formato";
import { guardarPreferencia, leerMonedaVistaInicial, type MonedaVista } from "./preferencias";

export interface OpcionesConversionMoneda {
  ccl?: number | null;
  ipcRatio?: number | null;
  fecha?: string;
}

export interface ResultadoMontoVista {
  texto: string | null;
  formatoEfectivo: "pesos" | "dolares";
  montoConvertido: number | null;
  avisoFaltante?: string;
}

export function convertirMontoEnVista(
  montoArs: number | null | undefined,
  moneda: MonedaVista,
  opciones: OpcionesConversionMoneda = {},
): ResultadoMontoVista {
  if (montoArs === null || montoArs === undefined || !Number.isFinite(montoArs)) {
    return { texto: null, formatoEfectivo: "pesos", montoConvertido: null };
  }
  if (moneda === "USD") {
    const ccl = opciones.ccl;
    if (!ccl || !Number.isFinite(ccl) || ccl <= 0) {
      return {
        texto: pesos(montoArs),
        formatoEfectivo: "pesos",
        montoConvertido: montoArs,
        avisoFaltante: `No hay CCL${opciones.fecha ? ` del ${opciones.fecha}` : ""}; se muestra en pesos`,
      };
    }
    const valUsd = montoArs / ccl;
    return { texto: dolares(valUsd), formatoEfectivo: "dolares", montoConvertido: valUsd };
  }
  if (moneda === "ARS_REAL") {
    const ratio = opciones.ipcRatio;
    if (!ratio || !Number.isFinite(ratio) || ratio <= 0) {
      return {
        texto: pesos(montoArs),
        formatoEfectivo: "pesos",
        montoConvertido: montoArs,
        avisoFaltante: `Sin índice IPC${opciones.fecha ? ` del ${opciones.fecha}` : ""}; se muestra en pesos`,
      };
    }
    const valReal = montoArs * ratio;
    return { texto: pesos(valReal), formatoEfectivo: "pesos", montoConvertido: valReal };
  }
  return { texto: pesos(montoArs), formatoEfectivo: "pesos", montoConvertido: montoArs };
}

interface ValorContextoMoneda {
  moneda: MonedaVista;
  cambiarMoneda: (nueva: MonedaVista) => void;
}

const ContextoMoneda = createContext<ValorContextoMoneda | null>(null);

export function MonedaVistaProvider({ children }: { children: ReactNode }) {
  const [moneda, setMoneda] = useState<MonedaVista>(leerMonedaVistaInicial);

  const cambiarMoneda = useCallback((nueva: MonedaVista) => {
    setMoneda(nueva);
    void guardarPreferencia("moneda_vista", nueva);
  }, []);

  return (
    <ContextoMoneda.Provider value={{ moneda, cambiarMoneda }}>{children}</ContextoMoneda.Provider>
  );
}

export function useMonedaVista(): ValorContextoMoneda {
  const ctx = useContext(ContextoMoneda);
  if (!ctx) {
    return {
      moneda: "ARS",
      cambiarMoneda: () => {},
    };
  }
  return ctx;
}
