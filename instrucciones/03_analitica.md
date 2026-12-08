# 03 · Analítica

Todo lo de este documento es código determinístico y testeado. Los agentes solo leen sus resultados.

## 1. Universo de inversión (`config/universo.yaml`)

Cada instrumento con clase, tema, fecha de alta y motivo de inclusión. Propuesta inicial:

| Clase | Instrumentos | Vehículo en Argentina |
|---|---|---|
| Mercado amplio EE.UU. | SPY, DIA, IWM | CEDEAR |
| Tecnología e IA | QQQ, XLK, SMH, SOXX, BOTZ, XLC; referencia: NVDA, MSFT, GOOGL, META, AMZN | CEDEAR |
| Energía y petróleo | XLE, URA, crudo WTI (`CL=F`) y Brent (`BZ=F`) como indicadores | CEDEAR XLE/URA; acciones locales |
| Otros sectores | XLF, XLV, XLI, XLY, XLP, XLU, XLB | CEDEAR |
| Internacional | VEA, EEM, EWZ, FXI | CEDEAR |
| Refugio y cripto | GLD, SLV, IBIT | CEDEAR |
| Acciones argentinas | Merval; energía (YPFD, VIST, PAMP, TGSU2, CEPU), bancos (GGAL, BMA), otras líderes | BYMA |
| Bonos soberanos en dólares | AL29/30/35/41, AE38, GD29/30/35/38/41/46; BOPREAL y nuevos (AO27, AN29 …) a medida que se carga su cronograma | BYMA, especie D |
| Pesos | Letras/capitalizables (S…, T…), bonos CER (TZX…), TAMAR, dollar linked (D…), caución 1–30 días | BYMA |
| Fondos | Money market, renta fija pesos, T+1, dólares (ArgentinaDatos por categoría) | FCI |
| Obligaciones negociables | Selección líquida en dólares (fase 2) | BYMA |
| Indicadores (no invertibles) | UST 3m/5y/10y, DXY, VIX, riesgo país, REM, reservas, bandas | — |

Regla anti-sesgo: los backtests usan solo instrumentos cuya `alta` sea anterior a la fecha simulada, y el universo no se cambia mirando resultados. Cada cambio de universo queda registrado con fecha y motivo.

## 2. Métricas por clase

**Renta variable** (en dólares; CEDEARs también medidos como precio en pesos / CCL):
retorno 1, 3, 6, 12 meses y desde inicio de año; volatilidad 6 y 12 meses; máxima caída 1 y 3 años; distancia al máximo; tendencia (precio vs promedio 200 días); correlación con S&P 500; prima del CCL implícito del CEDEAR vs CCL de referencia.

**Bonos en dólares**: TIR (convención de mercado: 30/360, capitalización semestral; además TIR anual efectiva), duración modificada, convexidad, paridad, valor técnico, intereses corridos, próximo pago, rendimiento corriente, **diferencial AL vs GD del mismo año** (prima por ley), spread contra el Tesoro de EE.UU. de igual duración (interpolando 3m/5y/10y), y curva TIR–duración separada por ley.

**Pesos**:
- Letras y capitalizables: TNA, TEA, TEM y curva TEM–días.
- **Tasa real esperada** = (1 + TEM) / (1 + inflación esperada mensual) − 1, con la inflación esperada tomada del REM (serie BCRA 29, convertida a mensual) y, cuando haya bonos CER, la inflación implícita (breakeven) letra vs CER del mismo plazo.
- **Breakeven cambiario**: CCL al vencimiento que iguala invertir en pesos vs dólares; comparado con el techo de la banda cambiaria (serie 1188) y con su evolución proyectada.
- Caución: TNA por plazo; carry contra la letra más corta.

**Fondos**: rendimiento 1, 3, 6, 12 meses por fondo y categoría; comparación contra caución/plazo fijo; tamaño del fondo.

**Macro Argentina (mes y año)**: inflación mensual e interanual vs REM; tasas (BADLAR, TAMAR, plazo fijo); reservas y su variación; base monetaria y M2; CCL, MEP, oficial y brecha; posición del dólar dentro de la banda; riesgo país; rendimiento en dólares del Merval; calendario de vencimientos de deuda en dólares de los próximos 12 meses (desde `flujos_bonos`).

**Macro mundo (mes y año)**: S&P 500, Nasdaq, Dow, Russell; tasas del Tesoro 3m/5y/10y y pendiente; DXY; crudo WTI y Brent; oro; bitcoin; volatilidad (VIX); desempeño de tecnología/IA vs mercado; emergentes y Brasil.

## 3. Motor de bonos (`analitica/renta_fija.py`)

- Cronogramas en `config/bonos/*.yaml` con: cupones por período, fechas de pago, amortizaciones, convención, ley, y **fuente (URL + página)**. Los del canje 2020 se cargan desde el prospecto oficial; deben revisarse los de 2038, 2041 y 2046, que en el prototipo vinieron de un resumen no textual.
- Funciones puras: `flujos(ticker)`, `tir(precio, fecha_liquidacion)`, `duracion`, `convexidad`, `paridad`, `precio_desde_tir`.
- Liquidación T+1 hábil (calendario de feriados argentinos en un archivo de datos).
- **Test de aceptación**: para 3 bonos y una fecha dada, la TIR y la paridad deben coincidir con las publicadas por el broker con ±0,15 puntos porcentuales. Guardar esos valores de referencia en `tests/fixtures/`.
- Los bonos sin cronograma cargado aparecen en el informe como "sin analizar", nunca con TIR inventada.

## 4. Pruebas históricas (`analitica/backtest.py`)

Motor genérico: recibe una función `decidir(datos_hasta_fecha) -> pesos` y simula fin de mes a fin de mes.

Reglas obligatorias:
1. **Sin ver el futuro**: la función recibe solo datos con fecha ≤ fecha de decisión. Un test lo verifica inyectando datos futuros y comprobando que no cambian la decisión.
2. **Costos**: comisión + derechos de mercado + diferencial compra-venta por clase (configurable; base: 0,6% por operación en CEDEARs, 0,5% en bonos) y diferencia CCL de compra/venta.
3. **Referencia**: siempre contra (a) S&P 500 comprado y mantenido, (b) la asignación estratégica sin cambios tácticos, (c) reparto igual del universo.
4. **Ventanas**: período completo, últimos 3 y 5 años, y ventanas móviles de 36 meses. Reportar CAGR, volatilidad, máxima caída, Sharpe, % de ventanas en que le gana a la referencia.
5. **Aprobación** de una estrategia táctica: gana a la asignación estratégica en ≥ 60% de las ventanas de 36 meses, con máxima caída no peor en más de 5 puntos. Si no, queda **desactivada** y el informe lo dice.
6. **Datos argentinos**: la historia de bonos y pesos es corta y con quiebres (cepo, canjes); las estrategias que incluyan esas clases se prueban sobre el período disponible y se marcan como "evidencia débil".

Estrategias candidatas iniciales (`analitica/estrategias.py`), cada una testeada por separado:
- `estrategica_fija`: la asignación del perfil, rebalanceando con el aporte (sin vender).
- `tendencia_por_clase`: reduce una clase a la mitad de su peso cuando su índice está debajo del promedio de 200 días.
- `momentum_sectores` (la del prototipo): rotación entre sectores con mejor puntaje — hoy **no aprobada**.
- `carry_pesos`: peso en pesos sube si la tasa real esperada > 1% mensual y el breakeven cambiario está por encima del techo de la banda; baja en caso contrario.
- `valor_bonos`: favorece bonos con mayor spread sobre el Tesoro ajustado por duración, con límite por ley.

## 5. Construcción de la cartera (`analitica/cartera.py`)

1. **Asignación estratégica** desde `config/perfil.yaml` (perfil, horizonte, tolerancia máxima a caídas). Ejemplo para perfil moderado en dólares a 5+ años: 50% renta variable (35% amplio, 10% tecnología/IA, 5% energía), 30% renta fija en dólares, 15% pesos de corto plazo, 5% refugio. Es un punto de partida editable, no una recomendación.
2. **Ajustes tácticos**: solo de estrategias aprobadas, dentro de bandas: ±10 puntos por clase, ±5 por instrumento.
3. **Límites duros** (en código): máximo 15% por instrumento de renta variable individual, 20% por ETF amplio, 35% en deuda del Tesoro argentino sumando AL, GD, letras y CER (por eso parte de los pesos va a caución o fondos money market), 15% en un solo tema sectorial, mínimo 5% en pesos líquidos para emergencias, sin apalancamiento ni opciones.
4. **Aporte mensual**: se compra lo que está debajo del objetivo; no se vende salvo que una clase supere su banda en más de 10 puntos.
5. **Selección dentro de cada clase**: regla explícita (p. ej., en bonos: mejor relación spread/duración con al menos uno de ley NY; en pesos: plazo según tasa real esperada y banda), documentada y testeada.
6. Salida: tabla de pesos objetivo, compras sugeridas para el aporte del mes, y la explicación de cada diferencia con el mes anterior.

## 6. Proyecciones (`analitica/proyecciones.py`)

Todas en dólares (y opcionalmente en pesos reales), con aportes mensuales del perfil, para horizontes de 1, 3, 5 y 10 años. Se presentan como abanico P10 / P50 / P90.

| Clase | Método |
|---|---|
| Renta variable | Bootstrap por bloques de 12 meses sobre retornos mensuales en dólares desde 1993 (SPY) o desde el inicio de cada ETF; 10.000 caminos; semilla fija |
| Bonos en dólares | Flujos del cronograma reinvertidos a la TIR actual (escenario base); escenarios de TIR de salida −300/+300 pb; escenario de reestructuración con quita configurable (por defecto recupero 40%) y probabilidad que fija el usuario |
| Pesos | Tasa de la letra/caución vs camino del CCL en tres escenarios: (a) inflación REM y CCL acompañando, (b) CCL al techo de la banda, (c) salto cambiario configurable |
| Cartera | Combinación por meses comunes (bootstrap conjunto, conserva correlaciones); resultados: valor esperado, probabilidad de superar la inflación en dólares de EE.UU., peor año P5, probabilidad de llegar a una meta |
| Histórico de estrés | Reproducir 2008, 2018 (Argentina), 2020, 2022 sobre la cartera actual |

Toda proyección se guarda en `proyecciones` con la corrida y los supuestos, y se rotula "escenario, no promesa".

## 7. Seguimiento y autoevaluación

Cada mes, para cada recomendación pasada (1, 3, 6, 12 meses): retorno en dólares **incluyendo cupones y amortizaciones**, contra la asignación estratégica y contra el S&P 500. Se guarda en `resultados` y alimenta a los agentes ("qué dijimos y cómo salió").
