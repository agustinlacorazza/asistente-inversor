# Plan de etapa E31 — Rediseño de la interfaz de Inversor (`v3/e31-rediseno-interfaz`)

- **Fecha:** 2026-12-16
- **Rama:** `v3/e31-rediseno-interfaz` (creada desde `main` en `77aca27`)
- **Especificación maestra:** `instrucciones/18_rediseno_interfaz/DESIGN_SYSTEM_AND_UX_SPEC.md`
- **Complementos:** `instrucciones/13_estado_del_arte/07_frontend.md`, `08_diseno_visual.md`, `AGENTS.md`
- **Alcance estricto:** `interfaz/` + documentación de etapa (`instrucciones/planes/`, nota en `08_diseno_visual.md`, `ESTADO.md`). Sin cambios en `codigo/` (backend/API/motor/golden) ni paquetes npm nuevos.

---

## Fases de trabajo

### Fase 0 — Preparación y línea base
- Crear rama `v3/e31-rediseno-interfaz` desde `main`.
- Escribir este plan y ejecutar línea base (`npm run verificar` y `npx playwright test` en `interfaz/`).
- Commitear Fase 0.

### Fase 1 — Tokens, tipografía, ADR-002 y marco base
1. `interfaz/src/estilos/tokens.css`: paleta plana, acento único `#7AA2F7`/`#2F5BD3`, tokens de superficie/borde/texto/semánticos §2.1–2.2, escala tipográfica, espaciado 4 px, radios `--radio-sm/md/lg/xl/pill`, movimiento y `--sombra-flotante` (conservando `--s1..--s8`, `--gris1`, `--gris2`, `--z-*`).
2. `interfaz/src/estilos/base.css`: quitar `radial-gradient`, agregar `@font-face` autoalojados (`Inter Variable`, `JetBrains Mono Variable` con respaldo nativo), `tabular-nums` + `font-feature-settings: "cv11" 1, "ss01" 1` global y `.cifra-tecnica`.
3. `instrucciones/planes/ADR-002-tipografia-autoalojada.md` (anotando pendiente si no están los `.woff2` en `interfaz/public/fuentes/`).
4. `src/textos/index.ts` y `src/funciones/navegacion.ts`: textos en `TEXTOS`, 18 ítems en 4 grupos + pie fijo, eliminación de "Órdenes · Inactivo".
5. `src/ui/EncabezadoPagina.tsx` + `src/rutas/__raiz.tsx`: barra lateral colapsable (`232px`/`56px`, persistida en `localStorage`), barra superior `48px` con migas + `IndicadorTrabajo` + `FrescuraDatos` (panel lateral de avisos) + buscador `240px` (`Ctrl K`), pie con `v3.1.0` + botón tema, atajos globales (`Ctrl K`, `G R`, `G O`, `N`, `[`).
6. Pruebas de componente para `EncabezadoPagina` y navegación. Verificar `npm run verificar` + `validar_paleta.py` + revisión en servidor de pruebas. Commit.

### Fase 2 — Componentes core y Muestrario
- Pruebas primero + implementación/actualización de `KpiCard`, `TablaFinanciera` (`Tabla`), gráficos (`src/graficos/`), `Boton`, formularios/controles, `Dialogo` confirmación, `PanelLateral`, `TarjetaProgreso`, `Globo`, `sonner` (`bottom-left`), `Chip`, `Pestanas` subrayadas, `PaletaComandos`, `Esqueleto` (delay 150 ms) y `EstadoVacio`/`EstadoError`.
- Actualizar `Muestrario.tsx` y verificar `npm run verificar` + `playwright test e2e/a11y.spec.ts` (axe claro/oscuro sin violaciones). Commit.

### Fase 3 — Rediseño de pantallas y E2E
- Resumen actual (`EsteMes.tsx`) según §3.7 completo (acceso desde `EncabezadoPagina`, perfil en cabecera, 4 `KpiCard` con Aporte editable, `TablaFinanciera` + Composición + Límites + Contexto de mercado, Fundamentos con pestañas `?fundamento=`, Observatorio teaser, Explicación con IA en acordeón colapsado, confirmación de "Aprobar corrida", "Generar informe" deshabilitado con progreso durante trabajo en curso).
- Observatorio (`Observatorio.tsx`) según §3.8 y `?pestana=`.
- Resto de pantallas aplicando plantillas A–F (§3.8).
- Actualizar `e2e/e2e.spec.ts`, `e2e/a11y.spec.ts` y sumar recorrido de "Generar informe" deshabilitado con progreso. Commit.

### Fase 4 — Auditoría, capturas visuales y cierre
- Barrido §6/§7 (cero degradés fuera de tramas, cero sombras en nivel 1, cero `uppercase`/`font-bold` fuera de logo, cero valores fuera de grilla 4 px, cero HEX literales en `.tsx`).
- Actualizar `visual.spec.ts` y regenerar snapshots (`--update-snapshots`), revisar capturas, anotar `08_diseno_visual.md`, correr `scripts\verificar.ps1` (`12/12 OK`), redactar informe + `avance_v3.md` + `ESTADO.md`, commitear y **parar sin unir a `main`**.

---

## Línea base previa (16/12/2026, antes de editar `interfaz/`)

- `npm --prefix interfaz run verificar`: **OK** (`tsc -b --noEmit`, `eslint .`, `prettier --check`, `vitest run` `8/8` archivos / `37/37` pruebas).
- `npm --prefix interfaz run build`: **OK** (`index.js` `99.14 kB` gzip; `index.css` `7.66 kB` gzip).
- `npm --prefix interfaz run test:e2e`: **OK** (`9/9` Playwright: `a11y`, `e2e`, `visual`).
