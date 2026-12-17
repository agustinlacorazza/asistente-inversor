# Informe final — Rediseño (E31), Línea de Tiempo IA (E32) e Inversor v4 (Fases 1–8)

- **Fecha de cierre:** 17/12/2026
- **Rama final:** `v4/f08-cierre` (encadenada desde `v3/e31-rediseno-interfaz` → `v3/e32-progreso-ia` → `v4/f01-fundaciones` … `v4/f08-cierre`)
- **Rama `main`:** intacta en `77aca27` (no se unió ninguna rama ni se ejecutó `git push` ni `scripts\publicar.ps1`).
- **Alcance de Fase 8:** únicamente **Pulido y cierre**. **PPI** (`adaptadores/brokers/`, `ADR-003` y envío real a broker) quedó excluido por instrucción explícita; los intentos de envío `ppi_*` devuelven HTTP `403`.
- **Nota sobre `instrucciones/18_arquitectura_y_capas_v3.md`:** ese archivo fue creado por el asistente previamente en esta conversación ante tu pedido de armar un `.md` con la arquitectura y capas de la app, y permaneció sin tocar ni commitear durante toda la corrida de E31, E32 y v4.

---

## 1. Cómo abrir la aplicación ahora

Para levantar el servidor local y abrir la interfaz en modo desarrollo sin tocar tus datos reales ni publicar instaladores:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\abrir_desarrollo.ps1
```

También podés iniciar directamente con el entorno de pruebas (`INVERSOR_DATOS` temporal) ejecutando `uv run inversor app` apuntando a una carpeta temporal. Los archivos en `software/datos/`, `software/informes/` y `%APPDATA%\Inversor\` nunca se leyeron ni modificaron.

---

## 2. Resumen de lo construido

1. **Rediseño visual unificado (E31 · `v3/e31-rediseno-interfaz`):**
   - Limpieza de repositorio (`capturas_e9`, `capturas_e10`, `test-results/`, `tsconfig.tsbuildinfo`), elevación plana en nivel 1 (`--sombra-1: none`, `--sombra-flotante` solo en capas flotantes), foco visible en `forced-colors`, atajo `N` para abrir **Generar informe**, colapso único de barra lateral, versión dinámica sin hardcodear y textos centralizados en `TEXTOS`.
   - Componentes core de diseño (`KpiCard`, `Tabla` financiera exportable a CSV, gráficos D3 con crosshair y **Ver como tabla**, esqueletos con geometría real, capas flotantes y `Muestrario`).
2. **Línea de tiempo y estimación de la IA (E32 · `v3/e32-progreso-ia`):**
   - Motor puro en Python (`dominio/ia/estimador.py`) + telemetría local (`telemetria_repo.py`) + `GET /api/v1/ia/estimacion`.
   - **Antes de generar:** muestra el rango estimado (`P50`–`P85`), origen de la calibración según hardware (`GPU` o `CPU`, con advertencia sin modo rápido y nota sobre modelos de razonamiento) y conteo de llamadas pendientes vs cacheadas.
   - **Durante la corrida:** `LineaTiempoIA` en `TarjetaProgreso`, `DecidirHoy` y `PreguntaleIA` con barra ponderada, tiempo restante humano (sin segundos exactos cuando falta mucho y sin congelarse en cero) y etapas como hechas, en curso o pendientes.
   - **Al terminar:** la línea de tiempo y tiempos reales quedan persistidos en el detalle del trabajo (**Observatorio y sistema → Salud → Trabajos**).
   - Timeout adaptativo para modelos locales en Ollama (`analisis_ia.py` / `pasarela.py`).
3. **Inversor v4 (Fases 1–8 · `v4/f01-fundaciones` a `v4/f08-cierre`):**
   - **Fase 1 (`v4/f01-fundaciones`):** consolidación de 18 pantallas en **5 hubs** (`Decidir hoy`, `Mi cartera`, `Mercados`, `Estrategia y futuro`, `Observatorio y sistema`) con redirecciones desde todas las rutas v3, barra superior de `48 px` con `SelectorMoneda` (`ARS` / `USD` / `ARS reales`) e `IndicadorDatos` (`GET /api/v1/salud/datos`), tema oscuro por defecto, `Sin dato` en `Cifra`, `etiquetas.ts`/`metricas.ts` y regla ESLint anti-`snake_case`.
   - **Fase 2 (`v4/f02-evidencia`):** catálogo citable (`aplicacion/evidencia.py`), esquema de propuestas v2, reparación única, `construir_detallado`, migración `17` (`propuestas_ia`, `consultas_ia`, `aprobaciones_decision`), evento SSE `propuesta_lista` y `GET /api/v1/decidir/propuestas`.
   - **Fase 3 (`v4/f03-motor`):** `compras_con_costos.py` con modos de rebalanceo y comisiones por broker, `scripts/exportar_vectores_motor.py` (`3.000` vectores + paso `[13]` en `scripts\verificar.ps1`), motor determinista TypeScript (`interfaz/src/motor/` sobre `BigInt` con paridad exacta `6/6` al centavo y rendimiento `p95 < 50 ms`) y `GET /api/v1/decidir/contexto`.
   - **Fase 4 (`v4/f04-decidir`):** `DecidirHoy.tsx` en 3 pasos con recálculo instantáneo local sin red, tarjetas de propuestas con **Aplicar** / **Ignorar**, `PanelEvidencia`, `BarraLimites`, `FilaKpiDecision`, `POST /api/v1/decidir/aprobaciones` con autoridad Python (`409` ante contexto vencido o divergencia) y `recorrido 19` E2E.
   - **Fase 5 (`v4/f05-consultas`):** `PreguntaleIA.tsx` + `aplicacion/consulta_ia.py` con saneamiento estricto que bloquea montos/tenencias en navegador y servidor (27 casos), migración `18`, trabajo SSE `consulta_ia` con `LineaTiempoIA`, y tablero `PresupuestoIA` (`GET /api/v1/ia/calidad?meses=3`).
   - **Fase 6 (`v4/f06-cartera`):** `dominio/ordenes/limites.py`, migración `19` (`lotes_orden`, `ordenes_v4`, `eventos_orden`), `aplicacion/ordenes.py` (`ppi_*` bloqueado con HTTP `403`), `Ordenes.tsx`/`LoteOrdenes.tsx` en `Mi cartera`, botón **Pasar a órdenes** desde `DecidirHoy`, límites de órdenes en `PerfilTab.tsx` y `"Sin dato"` explícito cuando falta arancel en costos.
   - **Fase 7 (`v4/f07-renta-fija`):** migraciones `20`–`21` (`instrumentos`, `verificaciones_cronograma`, `seguimiento_recomendaciones`), renta fija ampliada (`indexados.py`, `duales.py`, `dollar_linked.py`), `/api/v1/mercado/{instrumentos,instrumentos/{ticker}/flujos,verificaciones}`, estrategias `carry_pesos`, `valor_bonos` (parámetros fijados de antemano) y `reparto_igual`, seguimiento real 1/3/6/12 meses en US$ CCL con flujos (`GET /api/v1/seguimiento`) y pestañas `Pesos, CER y ON` + `Seguimiento`.
   - **Fase 8 (`v4/f08-cierre`):** eliminación de código muerto (`EsteMes.tsx`), barrido final de Diseño Fase 4 (`--sombra-1`/`--sombra-2`, `font-bold`, escalas y etiquetas humanas en `Planes.tsx`, `Bonos.tsx` y `Observatorio.tsx`), regeneración e inspección de las 30 capturas visuales, compilación de `software/web/`, actualización de `07_manual_de_uso.md`, `ESTADO.md`, `NOVEDADES.md` (`4.0.0` sin publicar) y este informe final.

---

## 3. Auditoría ítem por ítem de checklists (A, B, C y "Qué tiene que quedar")

### 3.1. Tres puntos de "Qué tiene que quedar"

- [x] **1. Diseño de A aplicado en todas las pantallas, en claro y oscuro:** verificado por compilación (`tsc`, `eslint`, `prettier`), auditoría estática (`Select-String` en `interfaz/src/` sin `--sombra-1`/`--sombra-2`, `font-bold`, hex literales ni `dangerouslySetInnerHTML`) e inspección visual de las 30 capturas en claro y oscuro (`1280x820` y `1024x680`).
- [x] **2. Forma de uso de B:** 5 espacios (`Decidir hoy`, `Mi cartera`, `Mercados`, `Estrategia y futuro`, `Observatorio y sistema`); **Decidir hoy** en 3 pasos; propuestas de IA en tarjetas **Aplicar / Ignorar**; recálculo al instante en el navegador (`interfaz/src/motor/`); **Preguntale a la IA**; tenencias reales, rebalanceo en 3 modos y costos por broker; checklist manual de órdenes con topes; renta fija ampliada (`Pesos, CER y ON`) y seguimiento real 1/3/6/12 (`Seguimiento`).
- [x] **3. Línea de tiempo de la IA (C):** rango pre-corrida + explicación del cálculo; barra ponderada, tiempo restante humano y etapas hechas/en curso/pendientes en vivo sin segundos falsos ni congelarse en cero; persistida en el detalle del trabajo; cálculo completo en Python.

### 3.2. Checklist de A (`DESIGN_SYSTEM_AND_UX_SPEC.md`)

- [x] Ningún paquete nuevo en `package.json` ni `package-lock.json`.
- [x] `tokens.css` conserva `--s1..--s8` y HEX de §2.1–2.2 (`validar_paleta.py` OK). `--sombra-1: none` y solo capas flotantes usan `--sombra-flotante`.
- [x] Sin `radial-gradient` ni `linear-gradient` en `src/` (solo `repeating-linear-gradient` accesible en `base.css` para `forced-colors`).
- [x] `font-variant-numeric: tabular-nums` global y tickers en fuente monoespaciada.
- [x] Una acción primaria por bloque/pantalla principal y "Generar informe" sincronizado con progreso en vivo mientras hay un trabajo activo (`N` abre el panel).
- [x] Buscador `Ctrl+K` de `240 px` que no se trunca a `>= 1024 px`; versión dinámica en el pie de la barra lateral.
- [x] Ítem viejo "Órdenes" eliminado de la barra lateral de navegación (la carga manual vive como pestaña dentro de **Mi cartera** según B).
- [x] Gráficos con botón **Ver como tabla**, crosshair, leyenda y `aria-describedby`.
- [x] Cifras con procedencia (`ⓘ`) y faltantes formateados de forma honesta (`s/d` en cifras numéricas y `Sin dato` en tarjetas/estados vacíos).
- [x] Esqueletos con geometría real, sin spinners de página completa; `TarjetaProgreso` sin tapar contenido ni cortarse a `1024 px`.
- [x] `axe-core` sin violaciones WCAG 2.2 AA en claro/oscuro, navegación completa por teclado y foco visible en `forced-colors`.
- [ ] **Excepción documentada (fuentes locales):** `interfaz/public/fuentes/` no contiene `InterVariable.woff2`, `JetBrainsMono-Variable.woff2` ni `OFL.txt` porque la instrucción prohibió descargar fuentes en esta corrida; anotado en `avance_v3.md`, `avance_v4.md` y `ESTADO.md`.

### 3.3. Checklist final de B (`SPEC_V4_ESTADO_DEL_ARTE.md` §7)

- [x] **5 hubs**, redirecciones Zod desde rutas v3 y sin claves técnicas crudas ni códigos internos visibles en tablas/tarjetas (`Planes`, `Bonos`, `Observatorio`, `Mi cartera`, `Decidir hoy`).
- [x] **Decidir hoy** recalcula sin red en `< 50 ms p95` (probado en `rendimiento.test.ts` y `paridad.test.ts` sobre `3.000` vectores); Python confirma autoritativamente al aprobar (`409` si cambia la corrida/saldo).
- [x] **Propuestas de la IA:** ninguna se descarta silenciosamente por formato de cita (`evidencia.py`); los ajustes acotados muestran su barra comparativa dentro de límites (`BarraLimites`).
- [x] **Preguntale a la IA:** nunca envía montos ni tenencias (bloqueo doble cliente/servidor y prueba de privacidad en `pytest`).
- [x] **Aporte inteligente:** 3 modos y comisiones reales por broker; comisiones faltantes nunca valen `0` (se informan explícitamente como `Sin dato`).
- [x] **Órdenes:** checklist manual completo con lote desde **Pasar a órdenes**, estados locales y topes; **PPI no habilitado por alcance** (`ppi_*` devuelve `403`, sin llamadas externas).
- [x] **Renta fija ampliada:** sin cronogramas inventados (`sin_cronograma` hasta citar prospecto); seguimiento 1/3/6/12 meses con flujos; `carry_pesos` y `valor_bonos` con parámetros fijados antes de correr el backtest (`0e86aba`).
- [x] **Migraciones aditivas:** migraciones `17`–`21` consecutivas sobre la `16` del Observatorio (numeración corrida según el criterio acordado cuando C/E32 reutilizó `telemetria_repo` y v4 agregó tablas 17–21); golden intacto (`9/9`); `scripts\verificar.ps1` en verde (`13/13`); ninguna dependencia nueva agregada.

### 3.4. Checklist de C (`17_estimacion_tiempo_y_progreso_ia.md`)

- [x] **Fase 1:** eventos SSE granulares por eje en `observatorio_ia.py`, sub-paso vivo en `TarjetaProgreso` y timeout adaptativo para modelos locales.
- [x] **Fase 2:** reutilización de `telemetria_repo.py`, `dominio/ia/estimador.py` puro con calibración por hardware/EWMA, endpoint `GET /api/v1/ia/estimacion` sincronizado en `openapi.json` y `esquema.d.ts`, y banda previa en `PanelGenerarInforme` (solo advertencia en CPU, sin modo rápido, más nota sobre modelos que razonan).
- [x] **Fase 3:** recalibración en vivo intra-corrida en `ia_avance`, rango humano sin segundos fijos lejanos ni congelamiento en cero en `LineaTiempoIA` y persistencia en detalle del trabajo.

---

## 4. Lista completa de capturas visuales inspeccionadas (30 PNGs)

Todas las capturas viven en `interfaz/e2e/visual.spec.ts-snapshots/` y fueron regeneradas sobre el build actual (`software/web/`) y revisadas mediante `read_file`:

1. `bonos-1280x820-claro-visual-win32.png`
2. `bonos-1280x820-oscuro-visual-win32.png`
3. `este-mes-1024x680-claro-visual-win32.png`
4. `este-mes-1024x680-oscuro-visual-win32.png`
5. `este-mes-1280x820-claro-visual-win32.png`
6. `este-mes-1280x820-oscuro-visual-win32.png`
7. `estrategias-1280x820-claro-visual-win32.png`
8. `estrategias-1280x820-oscuro-visual-win32.png`
9. `observatorio-1280x820-claro-visual-win32.png`
10. `observatorio-1280x820-oscuro-visual-win32.png`
11. `observatorio-escenarios-1024x680-claro-visual-win32.png`
12. `observatorio-escenarios-1280x820-claro-visual-win32.png`
13. `observatorio-historial-1024x680-claro-visual-win32.png`
14. `observatorio-historial-1280x820-claro-visual-win32.png`
15. `observatorio-hoy-1024x680-claro-visual-win32.png`
16. `observatorio-hoy-1280x820-claro-visual-win32.png`
17. `observatorio-vision-1024x680-claro-visual-win32.png`
18. `observatorio-vision-1280x820-claro-visual-win32.png`
19. `planes-1024x680-claro-visual-win32.png`
20. `planes-1024x680-oscuro-visual-win32.png`
21. `planes-1280x820-claro-visual-win32.png`
22. `planes-1280x820-oscuro-visual-win32.png`
23. `proyecciones-1280x820-claro-visual-win32.png`
24. `proyecciones-1280x820-oscuro-visual-win32.png`
25. `sistema-ia-1024x680-claro-visual-win32.png`
26. `sistema-ia-1024x680-oscuro-visual-win32.png`
27. `sistema-ia-1280x820-claro-visual-win32.png`
28. `sistema-ia-1280x820-oscuro-visual-win32.png`
29. `sistema-perfil-1280x820-claro-visual-win32.png`
30. `sistema-perfil-1280x820-oscuro-visual-win32.png`

---

## 5. Pendientes que requieren intervención humana

1. **Fuentes tipográficas locales (`ADR-002`):** agregar `InterVariable.woff2`, `JetBrainsMono-Variable.woff2` y sus licencias `OFL.txt` en `interfaz/public/fuentes/` si querés servir fuentes empaquetadas sin depender de las del sistema operativo.
2. **Referencias reales de mercado (`referencias_broker.json`):** cargar cotizaciones/TIR reales tomadas de tu broker en `codigo/tests/unidad/renta_fija/referencias_broker.json` para contrastar las fórmulas contra pantalla real (`test_contra_broker.py`).
3. **Prospectos de renta fija ampliada:** completar URLs y flujos verificados en `codigo/config/bonos.json["instrumentos_ampliados"]` para habilitar el análisis completo de los instrumentos que hoy figuran en estado `"sin_cronograma"`.
4. **Integración automática con broker (PPI / E13):** quedó excluida por alcance; requerirá tu confirmación explícita, documentación oficial vigente y pruebas iniciales en entorno sandbox.
5. **Unión de ramas y publicación:** las ramas `v3/e31-rediseno-interfaz` .. `v4/f08-cierre` están listas pero **no unidas a `main`**, ni pusheadas, ni publicadas como instalador `4.0.0`.
