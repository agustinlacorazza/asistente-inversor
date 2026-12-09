# Avance de construcciÃ³n â€” Inversor 3 (Modo autÃ³nomo)

- **Commit base en `main`:** `7258ddb`
- **Respaldo inicial de datos/informes:** `D:\respaldo_inversor_20261208-1836`
- **Orden configurado:** `E0, E1, E2, E3, E4, E5, E5b, E6, E7a, E7b, E8a, E8b, E9, E10, E11, E12, E14` (`E13` excluida)

## Estado actual
- **Etapa en curso:** `E10` Â· Pantallas de lectura y operaciÃ³n completa (en preparaciÃ³n)
- **Ãšltima etapa completada:** `E9` (`main` al dÃ­a)
- **Pendientes para la persona:**
  - (E0/E2) Probar manualmente doble clic en el Ã­cono **Inversor** del escritorio y confirmar en "Actualizar informe" que Claude figura listo si tenÃ©s sesiÃ³n `ant` o clave cargada.
  - (E3) Al abrir la app con tus archivos reales (`perfil_usuario.json` / `planes_usuario.json`), validar si tienen alguna clave mal escrita o secciÃ³n nueva (`bonos`, `pesos`, `backtest`, `proyecciones`): ahora se reportan explÃ­citamente con archivo y campo.
  - (E4) Opcional: correr `uv run pytest -m red` o una descarga real con `$env:INVERSOR_DATOS = "$env:TEMP\inversor-e4"` para confirmar las 6 fuentes externas en vivo.
  - (E5) Correr `uv run inversor calibrar` con tus datos reales y pegar el resultado en `ESTADO.md`. Cuando operes o mires la pantalla de un broker, cargar TIR y paridad de AL30, GD30 y GD35 en `codigo/tests/unidad/renta_fija/referencias_broker.json` para activar la verificaciÃ³n externa (`05` Â§2).
  - (E5b) Revisar y confirmar en `codigo/config/comisiones.json` (o en tus comisiones propias) las alÃ­cuotas vigentes de derechos BYMA y de tus brokers elegidos (`balanz`, `cocos`, `iol`, `bull`, `ppi`, `ieb`), y definir tus brokers en `perfil_usuario.json` (o desde la pantalla en E10).
  - (E6) Opcional en modo desarrollo: recorrido manual de la interfaz actual sobre FastAPI para inspeccionar visualmente el panel "Ver actividad" en vivo.
  - (E7a) RevisiÃ³n visual manual de `11` Â§10.1 (Ã­cono en barra de tareas/Alt+Tab sin agrupar con Python/Edge, DWM tema oscuro, enlace externo en navegador, exportar CSV y "Abrir carpeta").
  - (E7b) Escanear `dist\Inversor` / el instalador final manualmente con **Bitdefender Antivirus** (`WinDefend` estÃ¡ detenido por su presencia). Al finalizar E14 (`3.0.0`), completar bienvenida/importaciÃ³n desde el instalador real y revisar `11` Â§10.1 ("Desde E7b").
  - (E8a) En la app real, cargar tus claves de IA en el Administrador de credenciales (o migrar `ia.bin` previa desde la interfaz) y verificar una prueba de conexiÃ³n en vivo contra tu proveedor elegido y/o servidor Ollama local. Los precios/lÃ­mites pagos sin fuente verificada en `codigo/config/ia.json` quedan en `null` hasta confirmar catÃ¡logo vigente.
  - (E8b) Una vez configurada una clave real, probar generar un informe y mirar en Actividad el avance por secciÃ³n contra los presupuestos de `14` Â§5.5; si querÃ©s medir una configuraciÃ³n mÃ¡s barata con llamadas reales, correr `uv run inversor evaluar-ia` confirmando con `SI`.
  - (E9) RevisiÃ³n visual opcional de las capturas generadas en `instrucciones/planes/capturas_e9/` (`muestrario_claro.png`, `muestrario_oscuro.png`).

## Registro de etapas
| Etapa | Rama | Commit final | Pruebas | Estado |
|---|---|---|---|---|
| E0 | `v3/e00-preparacion` | `8603e4f` | `220` pytest + `7/7` JS + humo `3.14.6` (`ok`) + `pip-audit` (`0` hallazgos) | Hecha |
| E1 | `v3/e01-golden` | `7a01bde` | `230` pytest (`8/8` golden en `9.1s`, `2/2` guardia) + `7/7` JS | Hecha |
| E2 | `v3/e02-capas` | `dfc442f` | `235` pytest (`5/5` arquitectura, `8/8` golden 0 diffs) + `lint-imports` (`5/5`) + `7/7` JS | Hecha |
| E3 | `v3/e03-nucleo-config` | `1cc8279` | `253` pytest (`9` nucleo, `7` config, `2` CLI cÃ³digo 2, `8/8` golden 0 diffs) + `mypy --strict` (`13/13`) + `7/7` JS | Hecha |
| E4 | `v3/e04-fuentes` | `e330e7e` | `302` pytest (`47` contratos `7Ã—6`, migraciÃ³n 4, `2` rezagos/calidad, `8/8` golden 0 diffs) + `mypy` (`13/13`) + `7/7` JS | Hecha |
| E5 | `v3/e05-motor` | `6506efe` | `317` pytest (`8` propiedades `500` ej., `2` rendimiento `<=300ms`/`<=50ms`, `1` skip broker, `8/8` golden autorizado) + `7/7` JS | Hecha |
| E5b | `v3/e05b-brokers-costos` | `ca45984` | `329` pytest (`6` prop. costos `500` ej., `4` ejemplos/catÃ¡logo, `1` minimizaciÃ³n IA, `8/8` golden 0 diffs) + `inversor costos` + `7/7` JS | Hecha |
| E6 | `v3/e06-api-fastapi` | `9547cc4` | `374` pytest (`45` seguridad + API, `8/8` golden autorizado, migraciones 6-7, trabajos/SSE) + OpenAPI OK + `lint-imports` `6/6` + `7/7` JS | Hecha |
| E7a | `v3/e07a-escritorio-ventana` | `f7de34f` | `31/31` escritorio (`arranque_ms <= 2500` real, mutex, reemplazo, modo seguro) + `363` pytest en `verificar.ps1` + OpenAPI OK + `7/7` JS | Hecha |
| E7b | `v3/e07b-empaquetado-velopack` | `b21df5c` | `empaquetar.ps1` (`1.372 s`) + `probar_actualizacion.ps1` (`8/8` pasos, delta `0.57 MB`, esquema futuro) + `372` pytest en `verificar.ps1` + OpenAPI OK + `7/7` JS | Hecha |
| E8a | `v3/e08a-pasarela-ia` | `dd37b1d` | `61` pasarela+seguridad+API Â§5 + `387` pytest en `verificar.ps1` (`8/8` golden 0 diffs) + `16/16` `mypy` + `6/6` `lint-imports` + OpenAPI OK + `pip-audit` `0` + `7/7` JS | Hecha |
| E8b | `v3/e08b-ia-grafo` | `790c050` | `5/5` `ia_grafo` + `evaluar-ia --simulada` (`10/10`, `adoptar=SI`) + `392` pytest en `verificar.ps1` (`8/8` golden autorizado en `08`) + `OpenAPI OK` + `6/6` `lint-imports` | Hecha |
| E9 | `v3/e09-interfaz-base` | `e5befec` | `18/18` Vitest + `build` `193.66 KB` gzip + `a11y` 0 violaciones WCAG 2.2 AA / CSP + `npm audit 0` + `392` pytest | Hecha |
