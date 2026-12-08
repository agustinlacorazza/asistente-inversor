# 01 · Diagnóstico del prototipo actual

Revisión de `analisis.py`, `mercado.py`, `reglas.json` y `datos.db` tal como quedaron el 08/12/2026. Las referencias son a líneas de `analisis.py` salvo que se indique otro archivo.

## Qué funciona y conviene conservar

| Pieza | Dónde | Por qué vale |
|---|---|---|
| Motor de flujos y TIR de soberanos AL/GD | `flujos`, `analizar_bono` (l. 117–145) | Calcula TIR, duración y paridad desde el cronograma; base del motor de renta fija |
| Puntaje de tendencia y prueba histórica mes a mes | `puntaje`, `prueba_historica` (l. 30–86) | Esqueleto correcto de una prueba sin ver el futuro, con costos |
| Compuerta "si no le gana a la referencia, no se usa" | l. 86 y 273–275 | Evita aplicar una regla que perdió |
| Conversión a dólares vía CCL histórico | `mercado.valor_en`, `historia_ccl` | Medir todo en dólares es lo correcto en Argentina |
| Fuentes gratuitas probadas | data912, ArgentinaDatos, DolarApi, BYMA, Yahoo | Funcionan sin clave |
| Seguimiento de propuestas anteriores | `seguimiento` (l. 198–209) | Inicio del circuito de autoevaluación |

## Errores concretos

1. **Fechas inconsistentes**: `historia` usa `date.fromtimestamp` (hora local, l. 24) y `mercado.historia_yahoo` usa UTC. Una misma serie puede quedar corrida un día según la función.
2. **Un fallo de red tira toda la corrida**: `bajar` (mercado.py) no reintenta ni guarda copia; si data912 o ArgentinaDatos no responde, el programa se detiene sin informe.
3. **Porcentajes guardados desde texto formateado** (l. 341): se convierte "12,5%" de vuelta a número. Frágil y dependiente del formato.
4. **Datos faltantes tratados como cero**: en la prueba histórica, si falta el precio del mes siguiente se usa el de hoy (l. 73), o sea rendimiento 0 silencioso.
5. **Tabla `precios` mezcla cosas distintas**: historial diario de Yahoo y fotos del día de data912, con `moneda` en `None` para la deuda (l. 329). AL30 (pesos) y AL30D (dólares) quedan sin distinguir moneda.
6. **Reescribe 10 años de historia en cada corrida** (l. 327–328): 58.905 filas por vez; innecesario y lento.
7. **"Novedades" ruidosas**: cualquier ticker nuevo en `arg_corp` (más de 560 obligaciones negociables y sus variantes C/D/O) aparece como novedad.
8. **Caución no probada**: la consulta a BYMA devuelve ceros con el mercado cerrado; no hay prueba con el mercado abierto (l. 150–164).
9. **Problemas de codificación en Windows**: hizo falta `PYTHONIOENCODING=utf-8` para imprimir; los nombres con tilde de los fondos venían mal decodificados.
10. **Sin tests en el proyecto**: las verificaciones se hicieron a mano fuera del repositorio.

## Sesgos y problemas de método

1. **Universo elegido hoy**: la lista de índices de `reglas.json` se armó mirando el presente. Eso favorece cualquier prueba histórica (sesgo de selección). El universo debe definirse con reglas fijas y fechas de alta.
2. **La compuerta es una decisión de un solo intento**: compara todo el período una vez (l. 86). Si la regla gana por poco un mes y pierde el siguiente, la propuesta oscila. Debe evaluarse con ventanas móviles y margen mínimo.
3. **Los CEDEAR se miden por la acción de EE.UU.**, no por el CEDEAR en pesos dividido el CCL. Ignora la brecha entre el CCL implícito de cada CEDEAR y el CCL de referencia, y el diferencial de compra-venta local.
4. **TIR con convención distinta a la del mercado**: se usa ACT/365 con capitalización anual; el mercado argentino usa 30/360 y capitalización semestral para estos bonos. Las TIR no coinciden exactamente con las del broker.
5. **Selección de bonos solo por TIR más alta**: siempre elige ley local (AL/AE), que rinde más porque es más riesgosa, y concentra el 30% en un único deudor. Falta comparar AL contra GD (diferencial por legislación), y limitar por emisor.
6. **Margen de bonos contra la letra del Tesoro a 3 meses** (`^IRX`) aunque la duración sea de 1,4 a 3,4 años: debe compararse con el bono del Tesoro de plazo equivalente.
7. **Tasa real de letras contra la inflación pasada**: se compara la TEM con el último dato de INDEC. Lo correcto es contra la inflación esperada (REM del BCRA, serie 29) y contra la curva CER.
8. **Elegir la letra de mayor TEM** sesga a plazos largos sin evaluar si la pendiente compensa el riesgo. Falta una curva y una regla explícita de plazo.
9. **Ignora las bandas cambiarias**: el punto de equilibrio de la letra elegida (CCL ≈ $1.994) coincidía con el techo de la banda del BCRA ($1.994,71 al 04/12/2026, serie 1188). Ese dato cambia por completo la lectura del riesgo de estar en pesos y no aparecía en el análisis.
10. **Reparto 50/30/20 arbitrario**: no sale de un perfil de riesgo, horizonte ni objetivo.
11. **Seguimiento sin cupones ni amortizaciones**: subestima el resultado de los bonos.
12. **Sin contexto**: no explica qué pasó en el país y el mundo, ni por qué cambia la propuesta respecto del mes anterior.

## Faltantes respecto de lo que pediste

| Pedido | Estado |
|---|---|
| Índices de tecnología e IA | Parcial: QQQ, XLK, SMH. Faltan temas de IA (BOTZ, AIQ), semiconductores alternativos (SOXX) y grandes tecnológicas individuales como referencia |
| Petróleo y energía | XLE y URA; falta el precio del crudo (WTI `CL=F`, Brent `BZ=F`) y energía argentina (YPF, VIST, PAMP, TGS) |
| Acciones argentinas | Solo el Merval; faltan acciones líderes y sectores |
| Bonos existentes | Solo los AL/GD del canje 2020 |
| Bonos nuevos | Detecta tickers nuevos pero no los analiza (AO27, AN29, BOPREAL, etc. sin cronograma) |
| Bonos CER, dollar linked, TAMAR, duales, ONs, provinciales | No analizados |
| Letras | Sí (lista de ArgentinaDatos); falta curva y tasa real esperada |
| Cauciones | Consulta sin probar |
| Fondos (FCI) | No están en el análisis de mercado |
| Situación país y mundo, mensual y anual | No existe |
| Gráficos y proyecciones | No existen |
| Frontend ejecutable | Solo HTML estático |
| Sistema agéntico | No existe |

## Qué se reutiliza en el proyecto nuevo

- `flujos`/`analizar_bono` → `analitica/renta_fija.py`, corrigiendo la convención y con cronogramas en un archivo de datos con fuente.
- `puntaje`/`prueba_historica` → `analitica/backtest.py`, generalizado a cualquier estrategia y con prueba en ventanas.
- Clientes de data912, ArgentinaDatos, DolarApi, BYMA y Yahoo → `fuentes/`, con reintentos, caché y validación.
- `mercado.py` (análisis de tenencias propias) queda como módulo opcional `mi_cartera`, fuera del flujo principal.
