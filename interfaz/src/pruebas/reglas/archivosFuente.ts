import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import ts from "typescript";

/** Utilidades de las pruebas de reglas: recorren `src/` sin red y sin datos de la persona. */
export const RAIZ_SRC = resolve(process.cwd(), "src");

export function archivosDe(dir: string, extensiones: readonly string[]): string[] {
  const salida: string[] = [];
  for (const nombre of readdirSync(dir)) {
    const ruta = join(dir, nombre);
    if (statSync(ruta).isDirectory()) {
      if (nombre === "node_modules" || nombre === "__vectores__") continue;
      salida.push(...archivosDe(ruta, extensiones));
    } else if (extensiones.some((e) => nombre.endsWith(e))) {
      salida.push(ruta);
    }
  }
  return salida.sort();
}

export const relativo = (ruta: string): string => relative(RAIZ_SRC, ruta).replace(/\\/g, "/");

export const esPrueba = (ruta: string): boolean => /\.test\.(ts|tsx)$/.test(ruta);

export function leer(ruta: string): string {
  return readFileSync(ruta, "utf-8");
}

/** Los literales de cadena (y el texto suelto de JSX) de un archivo, con su línea. */
export function literalesDeTexto(
  codigo: string,
  nombre = "archivo.tsx",
): { texto: string; linea: number }[] {
  const fuente = ts.createSourceFile(
    nombre,
    codigo,
    ts.ScriptTarget.ES2022,
    true,
    ts.ScriptKind.TSX,
  );
  const salida: { texto: string; linea: number }[] = [];
  const agregar = (nodo: ts.Node, texto: string) => {
    if (texto.trim()) {
      salida.push({
        texto,
        linea: fuente.getLineAndCharacterOfPosition(nodo.getStart(fuente)).line + 1,
      });
    }
  };
  const visitar = (nodo: ts.Node) => {
    if (ts.isStringLiteral(nodo) || ts.isNoSubstitutionTemplateLiteral(nodo))
      agregar(nodo, nodo.text);
    else if (ts.isTemplateHead(nodo) || ts.isTemplateMiddle(nodo) || ts.isTemplateTail(nodo))
      agregar(nodo, nodo.text);
    else if (ts.isJsxText(nodo)) agregar(nodo, nodo.text);
    ts.forEachChild(nodo, visitar);
  };
  visitar(fuente);
  return salida;
}
