# Informe — Inversor v4 Fase 1: Fundaciones y navegación

- **Rama:** `v4/f01-fundaciones` (encadenada desde `v3/e32-progreso-ia`, `34c56e6`)
- **Fecha:** 17/12/2026

## Alcance implementado

1. **Navegación de 5 hubs + pie y redirecciones obligatorias (`SPEC_V4 §1.1–1.2`):**
   - `interfaz/src/funciones/navegacion.ts` y `interfaz/src/textos/index.ts`: barra lateral reducida exactamente a los 5 hubs (`Decidir hoy` `/decidir`, `Mi cartera` `/cartera`, `Mercados` `/mercados`, `Estrategia y futuro` `/estrategia`, `Observatorio y sistema` `/observatorio`) más el pie (`Configuración` → `/observatorio?pestana=configuracion` y `Muestrario UI` solo en modo depuración).
   - `interfaz/src/pantallas/hubs/`: nuevos contenedores `DecidirHub.tsx` (incluye panel lateral de 720 px para `?panel=informe`), `CarteraHub.tsx`, `MercadosHub.tsx`, `EstrategiaHub.tsx`, `ObservatorioSistemaHub.tsx` con pestañas subrayadas sincronizadas con la URL.
   - `interfaz/src/rutas/enrutador.tsx`: validación Zod en `validateSearch` (cualquier valor desconocido cae en la pestaña por defecto), `z.config({ jitless: true })` para cumplir CSP + Trusted Types sin violaciones en Chrome, y todas las redirecciones obligatorias desde las rutas v3 (`/mes`, `/informe`, `/informe/$corrida`, `/actividad`, `/actividad/$trabajo`, `/costos`, `/argentina`, `/mundo`, `/acciones`, `/bonos`, `/pesos`, `/fondos`, `/planes`, `/planes/$id`, `/proyecciones`, `/estrategias`, `/historial`, `/historial/$corrida`, `/sistema`, `/sistema/$seccion`, `/registros`).
2. **Barra superior de 48 px, selector global de moneda y salud de datos (`§1.3`):**
   - Backend: `GET /api/v1/salud/datos` (`codigo/inversor/api/rutas/sistema.py` y `api/esquemas/sistema.py`) clasifica el estado agregado en `al_dia`, `con_avisos` o `critico` y expone fuentes y avisos agrupados; nuevas preferencias en `CLAVES_PREFERENCIAS` (`sin_solo_color`, `moneda_vista`, `objetivo_vista`, `aporte_inteligente`, `modo_rebalanceo`, `broker_vista`). Regenerados `codigo/openapi.json` y `interfaz/src/api/esquema.d.ts`.
   - Frontend: `MonedaVistaProvider` / `SelectorMoneda.tsx` (`ARS` · `USD` · `ARS reales`) y `IndicadorDatos.tsx` (chip + panel lateral `Salud de datos` de 480 px). Se retiró `BandaAvisosDatos` del cuerpo de `EsteMes.tsx` salvo cuando `salud.estado === "critico"`.
3. **Tema oscuro por defecto y diccionario humano (`§3.1–3.5`):**
   - `interfaz/src/funciones/preferencias.ts`: `"oscuro"` pasa a ser el tema inicial cuando no hay preferencia guardada.
   - `interfaz/src/textos/etiquetas.ts` y `metricas.ts` + script/claves `interfaz/src/textos/__claves__.json`: traducción completa de `CLASES` (`mercado_amplio`, `tecnologia_ia`, etc.) e instrumentos, acompañada de regla ESLint `no-restricted-syntax` anti-`snake_case` en JSX (`interfaz/eslint.config.mjs`).
   - `interfaz/src/dominio/Cifra.tsx`: ante valores faltantes/no finitos muestra `<Chip tono="neutral">Sin dato</Chip>` con globo explicativo; `formatearCifra` conserva `"s/d"` para exportaciones CSV.

## Verificaciones ejecutadas

- `uv run pytest codigo/tests/integracion/api/test_salud_datos_api.py -q`: `3 passed`.
- `npm --prefix interfaz run verificar` (`tsc`, `eslint`, `prettier`, `vitest`): `10` archivos, `49 passed`.
- `npm --prefix interfaz run test:e2e -- --project=visual --update-snapshots`: `2 passed` (capturas revisadas en claro y oscuro para barra superior, 5 hubs, contrastes y ausencias de cortes).
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1`: **12/12 OK** (`404.35 s`):
  - `uv sync --frozen`, `ruff`, `mypy` (17 archivos), `lint-imports` (6/6), `pytest` (`659 passed, 1 skipped, 1 deselected`), `pip-audit`, `OpenAPI`, `interfaz verificar`, `vite build`, `Playwright` (`9/9 passed`, 0 violaciones CSP/Axe), `npm audit` (0 vuln.), `validar_paleta.py` OK.
