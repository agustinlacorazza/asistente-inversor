# Plan de etapa E9 · Base de la interfaz nueva

**Rama:** `v3/e09-interfaz-base`
**Referencias:** `07_frontend.md`, `08_diseno_visual.md` (§1–§6 y §10), `09_seguridad.md` (§5), `12_etapas_y_prompts.md` § E9, `16_auditoria_y_contratos.md` (§2.1, §2.2, §5).

## Pasos de implementación

1. **Servido aislado `software/web3`:** en `api/dependencias.py`, `carpeta_web()` sirve `software/web3` cuando `INVERSOR_INTERFAZ=3` (manteniendo intacta la interfaz vieja hasta E10).
2. **Proyecto `interfaz/` con lista cerrada (`07` §2):** Vite, React 19, TypeScript `strict`, `@tanstack/react-router`, `@tanstack/react-query`, `openapi-typescript`, `openapi-fetch`, `zod`, `react-hook-form`, `radix-ui`, `cva`, `clsx`, `tailwind-merge`, `lucide-react`, `cmdk`, `d3-*`, `sonner`, Vitest, MSW, ESLint + `jsx-a11y`, Prettier, `@playwright/test` (`channel: "msedge"`), `@axe-core/playwright`.
3. **API y sesión:** `esquema.d.ts` generado desde `codigo/openapi.json`, `cliente.ts` (`credentials: "same-origin"`, `X-Inversor: 1`, errores `problem+json` por `codigo`), canje de `#k=` sin parpadeo y SSE.
4. **Tokens, formato y textos:** `tokens.css` (claro/oscuro, daltonismo, `tabular-nums`, sin fuentes externas ni hex en `.tsx`), `src/formato/` validado contra `formato_casos.json`, `src/textos/` en voseo rioplatense + glosario.
5. **Componentes base (`08` §6.1), marco y router:** todos los componentes en `src/ui/`, marco con barra lateral plegable, cabecera con frescura, pie legal, paleta de comandos (`Ctrl+K`), rutas de `07` §4 (pantallas "En construcción") y `/sistema/muestrario`.
6. **Pruebas y verificación:** Vitest + MSW, ESLint sin `innerHTML`/`dangerouslySetInnerHTML`, build a `software/web3/` `<= 250 KB` gzip, Playwright `a11y` con `0` violaciones axe y `0` violaciones CSP en claro/oscuro, y `scripts\verificar.ps1` en verde.
