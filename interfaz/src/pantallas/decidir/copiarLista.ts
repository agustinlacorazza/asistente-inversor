import { TEXTOS } from "../../textos";
import { avisar } from "../../ui";
import { textoListaCompras } from "./resumenes";

/** Copia la lista de compras al portapapeles y avisa si salió o no. */
export async function copiarListaDeCompras(
  filas: Parameters<typeof textoListaCompras>[0],
): Promise<void> {
  try {
    await navigator.clipboard.writeText(textoListaCompras(filas));
    avisar.exito(TEXTOS.decidir.listaCopiada);
  } catch {
    avisar.info("No pudimos copiar al portapapeles en esta ventana.");
  }
}
