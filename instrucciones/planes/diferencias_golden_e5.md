# Diferencias autorizadas en el golden master — Etapa E5

Todas las diferencias respecto al cierre de E4 corresponden exclusivamente a lo autorizado en `12_etapas_y_prompts.md` §3 (E5):

1. **`05_renta_fija.json` (`0` diferencias):** La migración a `scipy.optimize.brentq` (`xtol=1e-12, rtol=1e-12`) mantuvo todas las TIR, duraciones, convexidades, paridades y spreads dentro de `1e-9` (criterio `<= 1e-8`).
2. **`01_corrida_mensual.json`, `04_backtest.json`, `06_informes_texto.json`, `07_api_actual.json`, `08_corrida_ia_simulada.json`:**
   - Aplicación de rezagos de publicación (`disponible_en`) en la prueba histórica (`tendencia` y `momentum_sectores` cambian levemente sus curvas, CAGR y peores caídas porque solo ven datos ya publicados en cada fin de mes). Ninguna regla aprueba en la base sintética (consistente con el estado previo).
   - Inclusión del bloque `criterio`, `total_reglas_evaluadas` y `pruebas_registro` (4 condiciones de `05` §6.2 + p-valor por bootstrap estacionario de 5.000 remuestreos + ajuste de Holm).
3. **`03_proyecciones_estres.json` (y `proyecciones` en `01`, `06`, `07`, `08`):**
   - Simulación vectorizada sobre `numpy` con `PCG64(7)` y bootstrap estacionario (`bloque_medio=6.0`), además de los nuevos percentiles `p25` y `p75` en la salida. Los percentiles `p10`, `p50` y `p90` cumplen equivalencia estadística `<= 2%` relativo respecto a la versión anterior.
4. **`02_planes_grilla.json` (y `planes` en `01`, `06`, `07`, `08`):**
   - Nuevo campo `rango_calibrado` en cada plan con el rango 10–90 estimado con bootstrap estacionario e incertidumbre de parámetros, manteniendo `metricas.p10`/`p90` compatibilizado para paridad exacta con `motor.js`.
   - Compras calculadas con `Decimal` (`cantidad_lotes`, `ROUND_DOWN`): las cantidades de unidades se conservan y los montos mantienen la exactitud decimal sin derivas de coma flotante (`~1e-3`).
