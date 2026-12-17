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
