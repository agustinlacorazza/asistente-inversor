import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import js from "@eslint/js";
import jsxA11y from "eslint-plugin-jsx-a11y";
import reactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";

/**
 * Reglas de la interfaz. Las de DS6 a DS13 (G27) se agrupan por id: cada grupo tiene sus selectores y una lista de
 * archivos con excepción temporal en `scripts/baseline_reglas.json` (el trinquete: la lista solo puede encogerse;
 * `src/pruebas/reglas/baselineReglas.test.ts` falla si un archivo listado ya no rompe la regla).
 */
const GRUPOS_G27 = {
  DS6: [
    {
      selector: "Literal[value=/text-\\[(?!(12|13|14|16|22|24|28|32)px\\])\\d+(\\.\\d+)?px\\]/]",
      message: "Tamaño de letra fuera de la escala (12, 13, 14, 16, 22, 24, 28, 32).",
    },
    {
      selector:
        "TemplateElement[value.raw=/text-\\[(?!(12|13|14|16|22|24|28|32)px\\])\\d+(\\.\\d+)?px\\]/]",
      message: "Tamaño de letra fuera de la escala (12, 13, 14, 16, 22, 24, 28, 32).",
    },
    {
      selector: "Literal[value=/texto-micro/]",
      message: "`--texto-micro` (11 px) se retiró: todo el texto mide 12 o más.",
    },
    {
      selector: "TemplateElement[value.raw=/texto-micro/]",
      message: "`--texto-micro` (11 px) se retiró: todo el texto mide 12 o más.",
    },
    {
      selector: "JSXAttribute[name.name='fontSize'][value.expression.value<12]",
      message: "Tamaño de letra fuera de la escala (12, 13, 14, 16, 22, 24, 28, 32).",
    },
    {
      selector: "JSXAttribute[name.name='fontSize'][value.value<12]",
      message: "Tamaño de letra fuera de la escala (12, 13, 14, 16, 22, 24, 28, 32).",
    },
  ],
  DS7: [
    {
      selector:
        "Literal[value=/(^|[\\s:])-?(leading|top|right|bottom|left|inset|inset-x|inset-y|translate-x)-\\[(\\d*[13579]|\\d*[02468][26]|\\d*[13579][048]|[26]|\\d+\\.\\d+)px\\]/]",
      message:
        "Interlineado o posición fuera de la grilla de 4 px: usá un múltiplo de 4 (o un token).",
    },
  ],
  DS8: [
    {
      selector: "JSXText[value=/^\\s*(Sin dato|s\\/d)\\s*$/]",
      message: "Usá <SinDato /> o TEXTOS.estados.sinDato, no el literal.",
    },
    {
      selector: "Literal[value=/^(Sin dato|s\\/d)$/]",
      message: "Usá <SinDato /> o TEXTOS.estados.sinDato, no el literal.",
    },
    {
      selector: "TemplateElement[value.raw=/(^|[^\\p{L}])(Sin dato|s\\/d)([^\\p{L}]|$)/u]",
      message: "Usá <SinDato /> o TEXTOS.estados.sinDato, no el literal.",
    },
  ],
  DS9: [
    {
      selector:
        "Property[key.name=/^(mercado_amplio|tecnologia_ia|bonos_usd|acciones_ar)$/][value.type='Literal'][value.value=/[A-Za-zÁ-ú]{3}/]",
      message: "Las etiquetas de clase viven solo en textos/etiquetas.ts (un solo diccionario).",
    },
  ],
  DS10: [
    {
      selector: "JSXOpeningElement[name.name='svg']",
      message: "Todo gráfico vive en `src/graficos/` y usa `MarcoGrafico`.",
    },
  ],
  DS13: [
    {
      selector:
        "JSXAttribute[name.name='key'] > JSXExpressionContainer > Identifier[name=/^(i|j|n|idx|index|indice)$/]",
      message: "Clave por posición: sacá la clave del contenido o de un id (ver ui/claves.ts).",
    },
    {
      selector:
        "JSXAttribute[name.name='key'] TemplateLiteral Identifier[name=/^(i|j|idx|index|indice)$/]",
      message: "Clave por posición: sacá la clave del contenido o de un id (ver ui/claves.ts).",
    },
    {
      selector:
        "JSXAttribute[name.name='key'] CallExpression[callee.object.name='Math'][callee.property.name='random']",
      message: "Clave al azar: usá una clave estable.",
    },
    {
      selector: "MemberExpression[object.name='Math'][property.name='random']",
      message: "Mismas entradas, mismo resultado: sin azar sin semilla.",
    },
  ],
};

const BASE = [
  {
    selector: "JSXAttribute[name.name='dangerouslySetInnerHTML']",
    message: "Prohibido dangerouslySetInnerHTML (regla de seguridad 07 §9).",
  },
  {
    selector: "Literal[value=/^#[0-9a-fA-F]{3,8}$/]",
    message: "Usá tokens CSS de 08 §2 en lugar de colores hexadecimales sueltos.",
  },
  {
    selector:
      "Literal[value=/(^|[\\s:])-?(p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap|gap-x|gap-y|space-x|space-y)-(0\\.5|1\\.5|2\\.5|3\\.5|7|9|11|14)([\\s\\]]|$)/]",
    message:
      "Espaciado fuera de la grilla de 4 px (4 8 12 16 20 24 32 40 48 64): usá p-1, p-2, p-3, p-4…",
  },
  {
    selector:
      "Literal[value=/(^|[\\s:])-?(p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap|gap-x|gap-y|space-x|space-y|h|w|min-h|min-w|max-h|max-w|size)-\\[(\\d*[13579]|\\d*[02468][26]|\\d*[13579][048]|[26]|\\d+\\.\\d+)px\\]/]",
    message: "Medida fuera de la grilla de 4 px: usá un múltiplo de 4 (o un token).",
  },
  {
    selector: "Literal[value=/var\\(--(gris|azul|verde|ambar|rojo|serie)-\\d/]",
    message: "No uses primitivas de color: usá un token semántico (--texto, --borde, --positivo…).",
  },
  {
    selector: "TemplateElement[value.raw=/var\\(--(gris|azul|verde|ambar|rojo|serie)-\\d/]",
    message: "No uses primitivas de color: usá un token semántico.",
  },
  {
    selector: "Literal[value=/\\b(rgba?|hsla?|oklch|oklab|color-mix)\\(/]",
    message: "Colores solo en estilos/tokens.css.",
  },
  {
    selector: "JSXText[value=/^\\s*[a-z]+(_[a-z]+)+\\s*$/]",
    message: "No muestres claves internas en snake_case en JSX; usá textos/etiquetas.ts.",
  },
  {
    selector: "JSXExpressionContainer > Literal[value=/^[a-z]+(_[a-z]+)+$/]",
    message: "No muestres claves internas en snake_case en JSX; usá textos/etiquetas.ts.",
  },
];

/** Archivos que ciertas reglas no miran nunca (donde el literal o el elemento es legítimo). Sin solapamientos entre sí. */
const EXCEPCIONES_PERMANENTES = [
  { files: ["**/*.test.{ts,tsx}", "e2e/**"], grupos: ["DS6", "DS7", "DS8", "DS9", "DS10", "DS13"] },
  { files: ["src/textos/**", "src/formato/**", "src/motor/**"], grupos: ["DS8", "DS9"] },
  { files: ["src/ui/SinDato.tsx"], grupos: ["DS8"] },
  { files: ["src/graficos/**", "src/ui/Icono.tsx"], grupos: ["DS10"] },
];

export function leerBaseline() {
  const ruta = resolve(dirname(fileURLToPath(import.meta.url)), "../scripts/baseline_reglas.json");
  return JSON.parse(readFileSync(ruta, "utf-8"));
}

const selectores = (grupos) => [...BASE, ...grupos.flatMap((g) => GRUPOS_G27[g])];
const TODOS = Object.keys(GRUPOS_G27);

/** Bloques `no-restricted-syntax` sin los grupos eximidos (por baseline y por excepción permanente). */
function bloquesDeExcepciones(baseline) {
  const bloques = EXCEPCIONES_PERMANENTES.map(({ files, grupos }) => ({
    files,
    rules: {
      "no-restricted-syntax": ["error", ...selectores(TODOS.filter((g) => !grupos.includes(g)))],
    },
  }));
  const exentos = new Map(); // archivo -> Set(grupos)
  for (const [grupo, archivos] of Object.entries(baseline)) {
    if (!TODOS.includes(grupo)) continue;
    for (const f of archivos) {
      if (!exentos.has(f)) exentos.set(f, new Set());
      exentos.get(f).add(grupo);
    }
  }
  const porFirma = new Map();
  for (const [archivo, grupos] of exentos) {
    const firma = [...grupos].sort().join(",");
    if (!porFirma.has(firma)) porFirma.set(firma, []);
    porFirma.get(firma).push(archivo);
  }
  for (const [firma, archivos] of porFirma) {
    const eximidos = firma.split(",");
    bloques.push({
      files: archivos,
      rules: {
        "no-restricted-syntax": [
          "error",
          ...selectores(TODOS.filter((g) => !eximidos.includes(g))),
        ],
      },
    });
  }
  return bloques;
}

export function crearConfig({ conBaseline = true } = {}) {
  const baseline = conBaseline ? leerBaseline() : {};
  return tseslint.config(
    {
      ignores: ["dist/**", "node_modules/**", "src/api/esquema.d.ts", "../software/**"],
    },
    js.configs.recommended,
    ...tseslint.configs.strict,
    jsxA11y.flatConfigs.strict,
    {
      files: ["**/*.{ts,tsx}"],
      plugins: {
        "react-hooks": reactHooks,
      },
      rules: {
        ...reactHooks.configs.recommended.rules,
        "no-eval": "error",
        "no-implied-eval": "error",
        "no-new-func": "error",
        "no-restricted-properties": [
          "error",
          { property: "innerHTML", message: "Prohibido innerHTML (regla de seguridad 07 §9)." },
          {
            object: "document",
            property: "write",
            message: "Prohibido document.write (regla de seguridad 07 §9).",
          },
        ],
        "no-restricted-syntax": ["error", ...selectores(TODOS)],
        "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
      },
    },
    ...bloquesDeExcepciones(baseline),
  );
}

export { GRUPOS_G27, TODOS as IDS_REGLAS };
