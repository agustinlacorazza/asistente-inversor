import js from "@eslint/js";
import jsxA11y from "eslint-plugin-jsx-a11y";
import reactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";

export default tseslint.config(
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
        {
          property: "innerHTML",
          message: "Prohibido innerHTML (regla de seguridad 07 §9).",
        },
        {
          object: "document",
          property: "write",
          message: "Prohibido document.write (regla de seguridad 07 §9).",
        },
      ],
      "no-restricted-syntax": [
        "error",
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
          message:
            "No uses primitivas de color: usá un token semántico (--texto, --borde, --positivo…).",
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
      ],
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
    },
  },
);
