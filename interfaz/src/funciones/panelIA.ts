import { useSyncExternalStore } from "react";

/**
 * Si el panel de IA de «Decidir hoy» está acoplado y abierto. La tarjeta flotante de progreso vive en la raíz de la
 * aplicación, fuera de la pantalla: este valor le dice que se pisaría con el panel y que arranque minimizada (G27 O3).
 */
let acopladoAbierto = false;
const oyentes = new Set<() => void>();

export function marcarPanelIAAcoplado(abierto: boolean): void {
  if (acopladoAbierto === abierto) return;
  acopladoAbierto = abierto;
  oyentes.forEach((f) => f());
}

function suscribir(f: () => void): () => void {
  oyentes.add(f);
  return () => {
    oyentes.delete(f);
  };
}

export function usePanelIAAcopladoAbierto(): boolean {
  return useSyncExternalStore(
    suscribir,
    () => acopladoAbierto,
    () => false,
  );
}
