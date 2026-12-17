# Informe de etapa — E31 Paso 1 (Fase 2 de Diseño: Componentes)

- **Rama:** `v3/e31-rediseno-interfaz`
- **Base:** Paso 0 (`2bb5c3f`)
- **Alcance:** Fase 2 de `instrucciones/18_rediseno_interfaz/DESIGN_SYSTEM_AND_UX_SPEC.md` (sin reconstruir pantallas heredadas que se rehacen en v4).

## Qué se implementó

### Primitivas de interfaz (`interfaz/src/ui/`)
- `Icono.tsx`: `strokeWidth` 1.5 uniforme e íconos nuevos para tablas, alertas y navegación (`ArrowUpDown`, `ArrowUp`, `ArrowDown`, `MoreHorizontal`, `Pencil`, `ShieldCheck`, `ShieldAlert`, `CircleAlert`, `ChevronRight`, `ChevronUp`, `Minimize2`, `Maximize2`, `Target`, `Wallet`, `Compass`, `Radar`, `ListChecks`).
- `Boton.tsx` y `BotonIcono.tsx`: 5 variantes (`primario`, `secundario`, `fantasma`, `peligro`, `enlace`), 3 tamaños (`sm`, `md`, `lg`), soporte de `ref` React 19 y `aria-busy`; botón de icono `28×28`.
- `Tarjeta.tsx`, `Alerta.tsx`, `Chip.tsx`, `Pestanas.tsx`: superficie plana de nivel 1 sin sombra, alertas planas sin borde grueso lateral, pestañas con subrayado `2px --acento` y contador opcional.
- `Campo.tsx`, `CampoMonto.tsx`, `Segmentado.tsx`, `Selector.tsx`, `ControlesFormulario.tsx`: foco visible incluso en `forced-colors`, `CampoMonto` con prefijo `$` interno al editar, foco automático opcional y cancelación con `Escape`.
- `Dialogo.tsx`, `PanelLateral.tsx`, `Aviso.tsx`, `PaletaComandos.tsx`: capas flotantes con `--sombra-flotante`, `DialogoConfirmacion` enfocando `Cancelar` ante acciones `peligro`, `PanelLateral` ancho `720px` opcional y notificaciones en `bottom-left`.
- `Esqueleto.tsx`, `EstadoVacio.tsx`, `EstadoError.tsx`: retraso anti-parpadeo de `150ms` más `EsqueletoKpi`, `EsqueletoTabla` y `EsqueletoGrafico`.
- `Tabla.tsx`: `TablaFinanciera` (con alias `Tabla`), filtro rápido integrado, barra de peso inline (`pesoBarra`), columna sticky y menú de acciones por fila.

### Dominio y gráficos (`interfaz/src/dominio/`, `interfaz/src/graficos/`)
- Nuevo `KpiCard.tsx` (cifra tabular, delta opcional, chispa `aria-hidden` y edición inline con `Enter`/`Escape`).
- Actualización de `BarraAsignacion.tsx` (`8px` de altura) y `TarjetaProgreso.tsx` (píldora minimizable y enlace `"Ver detalle"`).
- `MarcoGrafico.tsx`, `GraficoLineas.tsx`, `GraficoBarras.tsx`, `GraficoAbanico.tsx`, `GraficoDispersion.tsx`: retícula hairline sólida sin guiones, crosshair interactivo con teclado (`←`/`→`) y tooltip en superficie flotante.
- Actualización de `Muestrario.tsx`, `e2e.spec.ts`, `componentes.test.tsx` (`8/8`) y `dominio.test.tsx` (`9/9`).

## Verificación
- `scripts\verificar.ps1`: **12/12 OK** (`392.27s`).
  - `pytest`: `646 passed, 1 skipped, 1 deselected`.
  - `interfaz verificar`: `tsc`, `eslint`, `prettier`, Vitest `9/9` archivos (`44/44` tests).
  - `Playwright`: `9/9` (`a11y`, `e2e`, `visual`).
  - `validar_paleta.py`: OK en claro y oscuro.

## Capturas regeneradas y revisadas
Se regeneraron 23 snapshots en `interfaz/e2e/visual.spec.ts-snapshots/` y se inspeccionaron visualmente en claro y oscuro:
- `este-mes-1280x820-claro-visual-win32.png`
- `este-mes-1280x820-oscuro-visual-win32.png`
- `bonos-1280x820-oscuro-visual-win32.png`
- `planes-1280x820-oscuro-visual-win32.png`
- `observatorio-vision-1280x820-claro-visual-win32.png`
