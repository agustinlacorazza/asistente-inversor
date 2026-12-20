import { useEffect, useRef, useState, type RefObject } from "react";

/**
 * Dice si la barra de decisión está pegada bajo la cabecera (el centinela de arriba salió de la pantalla). Sin
 * `IntersectionObserver` (pruebas de unidad) queda en «no pegada».
 */
export function useBarraPegada(): [RefObject<HTMLDivElement | null>, boolean] {
  const centinela = useRef<HTMLDivElement | null>(null);
  const [pegada, setPegada] = useState(false);

  useEffect(() => {
    const el = centinela.current;
    if (!el || typeof IntersectionObserver === "undefined") return undefined;
    const observador = new IntersectionObserver(
      ([entrada]) => {
        if (entrada) setPegada(!entrada.isIntersecting);
      },
      // La cabecera mide 48 px: el centinela «sale» cuando pasa bajo ella.
      { rootMargin: "-48px 0px 0px 0px", threshold: 0 },
    );
    observador.observe(el);
    return () => observador.disconnect();
  }, []);

  return [centinela, pegada];
}
