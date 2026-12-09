# Diferencias autorizadas en instantáneas golden — Etapa E10

## Archivo modificado
- `codigo/tests/golden/instantaneas/07_api_actual.json`

## Motivo autorizado (`12_etapas_y_prompts.md` · E10)
La etapa E10 retira definitivamente `codigo/inversor/api/rutas/legado.py` (`/api/estado`, `/api/plan/paquete`, `/api/salud`, `/api/sesion`, etc.).
Se actualizó `test_07_api_actual` en `codigo/tests/golden/test_golden.py` para consultar las rutas activas de versión 3:
- `GET /api/v1/informes/ultimo` (`InformeAPI`)
- `GET /api/v1/planes/paquete`

## Grupos restantes
Los grupos `01_corrida_mensual`, `02_planes`, `03_proyecciones_estres`, `04_backtest`, `05_renta_fija`, `06_informes_texto` y `08_corrida_ia_simulada` se mantienen con **0 diferencias**.
