import { useCallback, useState } from "react";

const CLAVE = "inversor:decidir:panel-ia";
type Preferencia = "abierto" | "cerrado";

function leer(): Preferencia | null {
  try {
    const v = window.localStorage.getItem(CLAVE);
    return v === "abierto" || v === "cerrado" ? v : null;
  } catch {
    return null;
  }
}

function guardar(v: Preferencia): void {
  try {
    window.localStorage.setItem(CLAVE, v);
  } catch {
    // Sin almacenamiento, el panel simplemente no recuerda lo que elegiste.
  }
}

/**
 * Si el panel de IA está abierto. Acoplado, recuerda lo que la persona eligió (y, si nunca eligió, arranca abierto solo
 * cuando hay algo que ver: propuestas o un análisis en curso). Como cajón, siempre arranca cerrado.
 */
export function usePanelIA(acoplable: boolean, abiertoPorDefecto: boolean) {
  const [preferencia, setPreferencia] = useState<Preferencia | null>(leer);
  const [cajon, setCajon] = useState(false);

  const abierto = acoplable ? (preferencia ? preferencia === "abierto" : abiertoPorDefecto) : cajon;

  const fijar = useCallback(
    (valor: boolean) => {
      if (acoplable) {
        const nueva: Preferencia = valor ? "abierto" : "cerrado";
        guardar(nueva);
        setPreferencia(nueva);
      } else {
        setCajon(valor);
      }
    },
    [acoplable],
  );

  return { abierto, abrir: () => fijar(true), cerrar: () => fijar(false) };
}
