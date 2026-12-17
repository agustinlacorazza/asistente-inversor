# ADR-002 · Tipografía autoalojada (Inter Variable y JetBrains Mono Variable)

- **Estado:** Aprobada (Fase 1 · E31)
- **Fecha:** 2026-12-16
- **Contexto:** La persona solicitó adoptar **Inter** en el rediseño visual de Inversor 3 (`instrucciones/18_rediseno_interfaz/DESIGN_SYSTEM_AND_UX_SPEC.md` §2.4). A la vez, la especificación de seguridad y CSP del proyecto (`07_frontend.md` §2, `R2`) prohíbe cargar fuentes tipográficas desde Internet (`Google Fonts`, CDNs) y fija `font-src 'self'`.
- **Decisión:**
  1. Configurar en [`interfaz/src/estilos/base.css`](file:///d:/trading/interfaz/src/estilos/base.css) las reglas `@font-face` autoalojadas apuntando a rutas locales bajo `interfaz/public/fuentes/`:
     - `/fuentes/InterVariable.woff2` (Inter 4.x, licencia SIL OFL 1.1)
     - `/fuentes/JetBrainsMono-Variable.woff2` (JetBrains Mono, licencia SIL OFL 1.1)
  2. Definir en [`interfaz/src/estilos/tokens.css`](file:///d:/trading/interfaz/src/estilos/tokens.css) pilas de respaldo nativas equivalentes para Windows 11 (`"Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif` y `"Cascadia Mono", Consolas, ui-monospace, monospace`) de modo que ninguna vista ni prueba dependa de la presencia física inmediata de los `.woff2`.
  3. Activar globalmente `font-variant-numeric: tabular-nums` y `font-feature-settings: "cv11" 1, "ss01" 1` en `body`, además de `.cifra-tecnica` con `slashed-zero`.
- **Consecuencias:**
  - Cero tráfico saliente hacia servidores externos de fuentes y compatibilidad total con la CSP `font-src 'self'`.
  - No se agregan paquetes npm (`@fontsource/*` queda prohibido por R1).
  - **Pendiente anotado en `avance_v3.md`:** `interfaz/public/fuentes/` no contiene todavía `InterVariable.woff2`, `JetBrainsMono-Variable.woff2` ni sus archivos `OFL.txt` (en modo autónomo no se descargan desde la red); mientras tanto, la aplicación renderiza con `"Segoe UI Variable Text"` y `"Cascadia Mono"` sin degradación visual ni advertencias de CSP.
