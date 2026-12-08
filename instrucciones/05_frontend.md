# 05 · Panel web (Streamlit + Plotly)

Se ejecuta con `uv run inversor app` (equivale a `streamlit run app/Inicio.py`) y abre en `http://localhost:8501`. Solo lee la base; las acciones que escriben (correr el mes, aprobar) llaman a funciones del CLI.

## Reglas de diseño

- Todo en dólares por defecto, con selector "US$ / pesos / pesos reales".
- Selector de período: 1 mes, 3 meses, año en curso, 1 año, 3 años, 5 años, máximo.
- Cada gráfico tiene título, fuente y fecha del último dato; los datos viejos se muestran con un ícono de advertencia.
- Las proyecciones siempre como abanico (P10–P90) con la mediana marcada y la leyenda "escenario, no promesa".
- Paleta consistente por clase de activo (renta variable, bonos USD, pesos, refugio) y por ley de bonos (local vs NY). Validar contraste en modo claro y oscuro.
- Tablas con formato argentino (1.234,56) y descarga a CSV.
- Lógica de cálculo fuera de las páginas: las páginas solo llaman a `repo.py` y `analitica/` (y se cachean con `st.cache_data`).

## Páginas

### 1. Inicio — "Este mes"
- Titular del informe, fecha y estado de la corrida (ok / con avisos).
- Tarjetas: CCL y variación mensual, inflación del mes vs REM, riesgo país, S&P 500 mes, TIR promedio de la curva GD.
- **Recomendación**: dona de asignación objetivo + tabla (instrumento, peso, peso estratégico, diferencia, precio de referencia) + "compras sugeridas para tu aporte de $X" con cantidades redondeadas.
- "Por qué cambia respecto del mes pasado" y "riesgos" (texto del informe).
- Botones: **Aprobar plan del mes** (registra fecha y versión), **Descargar informe** (HTML/PDF).

### 2. Argentina
- Inflación mensual (barras) vs expectativa REM (línea); inflación interanual.
- CCL, MEP y oficial con las **bandas cambiarias** sombreadas; brecha.
- Tasas: BADLAR, TAMAR, plazo fijo, caución vs inflación esperada (tasa real).
- Reservas brutas y variación mensual.
- Riesgo país (línea) con eventos marcados.
- Calendario de pagos de deuda en dólares de los próximos 12 meses (barras).
- Resumen del analista A1: mes y año.

### 3. Mundo
- S&P 500, Nasdaq 100, Russell 2000 base 100.
- Tasas del Tesoro 3m / 10y y pendiente.
- Petróleo WTI y Brent; oro; bitcoin; DXY; VIX.
- Tecnología/IA (QQQ, SMH, BOTZ) vs mercado amplio.
- Resumen del analista A2.

### 4. Renta variable
- Mapa de calor: retorno por instrumento × período (1m, 3m, 6m, 12m, año).
- Dispersión riesgo–retorno 12 meses (volatilidad vs retorno), coloreada por tema.
- Tabla de tendencia (sobre/bajo promedio de 200 días) y puntaje.
- Acciones argentinas en dólares (CCL) vs Merval.
- CEDEARs: CCL implícito vs CCL de referencia (prima/descuento).

### 5. Bonos en dólares
- **Curva TIR vs duración**, ley local y ley NY con colores distintos y curva ajustada.
- Diferencial AL vs GD por año.
- Histórico de TIR de un bono elegido.
- Flujos proyectados del bono elegido (barras de interés y capital) y valor residual.
- Sensibilidad: precio ante TIR ±100/200/300 pb.

### 6. Pesos
- **Curva de letras** TEM vs días; puntos por volumen.
- Tasa real esperada por plazo (contra REM).
- Breakeven cambiario por letra vs techo de la banda (líneas horizontales).
- Caución por plazo; cuentas remuneradas y plazo fijo de bancos principales.

### 7. Fondos
- Rendimiento por categoría (money market, T+1, renta fija, dólares) en 1m/3m/12m.
- Ranking de fondos por categoría con tamaño.

### 8. Proyecciones (simulador)
- Entradas: aporte mensual, capital inicial, horizonte, asignación (por defecto la recomendada; editable con deslizadores que respetan límites), meta opcional.
- Salidas: **abanico del valor de la cartera** en el tiempo (P10/P50/P90) con la línea de lo aportado; probabilidad de alcanzar la meta; peor año probable (P5); tabla por horizonte (1/3/5/10 años).
- Escenarios de bonos (TIR de salida, reestructuración) y de pesos (CCL según REM / techo de banda / salto).
- Pruebas de estrés históricas sobre la cartera actual (2008, 2018 AR, 2020, 2022).

### 9. Estrategias y backtests
- Curvas de capital de cada estrategia vs referencias (escala log).
- Caídas (drawdown) en el tiempo.
- % de ventanas de 36 meses en que gana a la referencia; estado aprobada/desactivada.

### 10. Historial
- Línea de tiempo de recomendaciones mensuales (barras apiladas de pesos por mes).
- Resultado de cada recomendación a 1/3/6/12 meses vs estrategia fija y S&P 500.
- Acceso a cada informe pasado.

### 11. Datos y sistema
- Estado de cada fuente: última actualización, filas, errores.
- Avisos de calidad de la última corrida.
- Costo de IA por corrida y por mes; métricas del verificador.
- Botones: actualizar datos, correr análisis mensual (con confirmación).

## Criterios de aceptación del panel

- Abre en menos de 5 segundos con la base de un año.
- Ninguna página falla si falta una serie: muestra "sin datos" y sigue.
- Los valores mostrados coinciden con los del informe del mismo mes (test que compara).
