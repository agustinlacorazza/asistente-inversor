# 05 · Motor financiero (dominio)

El motor es el corazón del sistema y la parte con más trabajo probado. Esta versión **no cambia fórmulas** salvo
donde este documento lo dice explícitamente; cambia dónde vive el código, cómo se prueba y tres mejoras de
fondo: calibración de rangos (§7), prueba estadística de reglas (§6) y simulación vectorizada (§7.2).

Referencias de fórmulas que siguen vigentes: `03_analitica.md`, `12_planes_3_y_6_meses.md` y el código actual.

## 1. Principios

1. **Puro y determinista**: todo el dominio recibe datos y devuelve resultados; semilla fija cuando hay azar.
2. **Moneda explícita**: cada monto es `Monto(valor, moneda)`; cada conversión usa un `TipoDeCambio` con
   procedencia. La moneda de medida de riesgo y rendimiento es **dólares al CCL**; todo se muestra también en
   pesos.
3. **Honestidad estadística**: los criterios se fijan antes de mirar los resultados, se evalúan fuera de
   muestra, y se informa cuántas cosas se probaron en total.
4. **Límites duros** del perfil y del plan: se verifican al final de cada cálculo; si algo los viola, es un
   error (`LimiteViolado`), nunca un redondeo silencioso.

## 2. Renta fija en dólares (`dominio/renta_fija`)

- **Flujos**: desde los cronogramas de `bonos.json` (amortización e intereses por fecha), con valor residual y
  cupón corrido. Fecha de liquidación: T+1 hábil (configurable).
- **TIR**: tasa `y` que iguala el precio sucio a los flujos descontados, `P = Σ CFᵢ / (1 + y)^(tᵢ)`, con `tᵢ` en
  años (actual/365, como hoy). Raíz con `scipy.optimize.brentq` en `[-0,5; 5]`. Debe coincidir con la
  implementación actual en ≤ 1e-8 (prueba de caracterización).
- **Duración modificada, convexidad, paridad, vida promedio**: fórmulas actuales, sin cambios.
- **Spread**: TIR del bono − tasa del Tesoro de EE.UU. interpolada linealmente al mismo plazo con `^IRX`,
  `^FVX` y `^TNX`.
- **Verificación externa**: tabla `tests/unidad/renta_fija/referencias_broker.json` con TIR y paridad de AL30,
  GD30 y GD35 tomadas de la pantalla de un broker por la persona (fecha, precio usado, valor mostrado). La
  prueba exige diferencia ≤ 0,15 puntos de TIR. Hasta que la persona cargue esos valores, la prueba queda
  marcada como "pendiente de datos" (se saltea con un mensaje claro, no se inventan valores).
- **Cronogramas sin verificar** (2038, 2041, 2046): el campo `verificado: false` se mantiene y se muestra.

## 3. Pesos (`dominio/pesos`)

- **Letras**: TEM `= (VN / precio)^(30 / días) − 1` con días corridos hasta el vencimiento; TNA y TEA derivadas.
- **Caución**: curva por plazo; si no hay operaciones, `s/d` y se usa la tasa de plazo fijo con aviso.
- **Plazo fijo y FCI**: tasas y rendimientos a 1, 3 y 12 meses con su fecha real (la fuente tiene días
  incompletos; se conserva `fci_cerca_de`).
- **Resultado en dólares de una posición en pesos**: tres caminos del CCL (el de las bandas, el de la
  inflación esperada del REM y uno de estrés), como hoy.

## 4. Renta variable y contexto (`dominio/renta_variable`, `dominio/mercado`)

Sin cambios de fórmula: rendimientos a 1, 3, 6 y 12 meses, volatilidad, caída desde máximos, promedio de 200
días, tablero macro y "situación". Todo valor con su procedencia.

## 5. Cartera del mes (`dominio/cartera`)

### 5.1 Asignación y límites

Asignación del perfil por clase → vehículos por clase → bandas de ajuste (IA o reglas aprobadas) → límites.

Límites duros (del perfil, se validan en este orden y se informa cuál actuó en "Límites que actuaron"):

| Límite | Campo | Qué pasa si se excede |
|---|---|---|
| Deuda del Tesoro argentino | `max_deuda_tesoro_ar` | Se recorta y el excedente va a liquidez |
| Por instrumento | `max_por_instrumento` | Se recorta y se reparte en la clase |
| Por tema | `max_por_tema` | Se recorta y el excedente va a mercado amplio |
| Liquidez mínima | `min_liquidez` | Se completa desde la clase más grande |
| Banda por clase / instrumento | `banda_clase_pp` / `banda_instrumento_pp` | El ajuste propuesto se acota a la banda |

### 5.2 Compras

- Entrada: pesos por instrumento, aporte (`Monto` en ARS), precio de una unidad (CEDEAR) o de un nominal
  (bonos y letras) con su procedencia, lote mínimo por instrumento (`universo.json`: CEDEAR 1, bonos 1 nominal,
  letras 1 nominal; configurable).
- Cálculo con `Decimal`: `cantidad = floor(aporte × peso / precio_lote) × lote`. Lo que sobra por redondeo se
  reasigna en orden de mayor faltante relativo mientras alcance para un lote entero; el resto queda en
  liquidez (`sin_asignar`).
- Invariantes (pruebas de propiedades): el total comprado ≤ aporte; ninguna cantidad negativa; ningún límite
  violado después de redondear; con precio `s/d` el instrumento no se compra y se avisa.
- Costos: comisión del perfil aplicada a cada compra y mostrada.

## 6. Reglas y prueba histórica (`dominio/reglas`)

### 6.1 Mecánica (se mantiene)

Mes a mes, cada estrategia recibe solo la historia anterior a la fecha de decisión (con rezagos, ver
`04_datos_y_fuentes.md` §9) y devuelve pesos. Costos de ida y vuelta del perfil. Lo no asignado va al Tesoro de
EE.UU. a 3 meses. Referencia: la asignación estratégica fija.

### 6.2 Criterio de aprobación (nuevo, fijado de antemano)

Una regla **aprueba** solo si cumple las cuatro condiciones:

1. **Ventanas ganadas**: el porcentaje de ventanas de 12 meses en que le gana a la referencia es ≥
   `minimo_ventanas_ganadas_pct` del perfil (criterio actual).
2. **Ventaja con confianza**: el p-valor unilateral de que el exceso de rendimiento mensual medio sea ≤ 0,
   calculado con bootstrap estacionario (bloque medio de 6 meses, 5.000 remuestreos, semilla fija), es ≤ 0,05
   **después de ajustarlo con el método de Holm** por la cantidad total de reglas distintas que figuran en el
   registro de pruebas (no solo las de esa corrida).
3. **Riesgo**: su peor caída no es más de 5 puntos peor que la de la referencia.
4. **Estabilidad**: el exceso medio es positivo en la primera mitad y en la segunda mitad de la muestra por
   separado.

Se guarda un **registro de pruebas** (tabla nueva `pruebas_reglas`: fecha, regla, parámetros, resultado de
cada condición). La interfaz muestra cuántas reglas se probaron en total, incluidas las que no aprobaron.

Los parámetros de cada regla (por ejemplo, 200 días en el filtro de tendencia) están en la configuración y **no
se optimizan**. Cambiar un parámetro es una regla nueva que se suma al conteo de Holm.

### 6.3 Qué puede hacer una regla aprobada

Como hoy: solo el filtro de tendencia puede modificar la cartera; la rotación de sectores es informativa.
Agregar estrategias nuevas (carry en pesos, valor en bonos, reparto igual como referencia) queda para después
de la versión 3 y debe pasar este mismo criterio.

## 7. Riesgo y proyecciones (`dominio/riesgo`, `dominio/proyecciones`)

### 7.1 Riesgo de un reparto

Escenarios conjuntos (ventanas reales en las que se movieron juntas todas las clases, más episodios de estrés
con peso `peso_estres_pct`), con probabilidades. Medidas: VaR 95%, CVaR 95%, pérdida esperada, probabilidad de
perder. Misma definición que hoy (`riesgo.py`). En la versión 3 se calculan con arreglos de `numpy`.

### 7.2 Simulación de largo plazo (vectorizada)

- Matriz de rendimientos mensuales históricos por clase (`meses × clases`), centrada en los rendimientos
  esperados por fórmula (`expectativas.py`: el promedio histórico no se usa como pronóstico).
- **Bootstrap estacionario** (Politis y Romano) con bloque medio de 6 meses: conserva rachas y correlaciones
  entre clases. Generador `numpy.random.Generator(PCG64(semilla))`.
- 3.000 caminos × 120 meses en una sola operación vectorizada; aportes mensuales en dólares sumados por mes.
- Salidas: percentiles 10, 25, 50, 75 y 90 por mes; probabilidad de alcanzar la meta; peor caída típica.
- Presupuesto: ≤ 300 ms.

### 7.3 Calibración de rangos (nuevo)

Hoy el rango 10–90 de los planes contuvo cerca del 50% de los resultados reales en vez del 80%, y se escapó
más por arriba que por abajo (coherente con haber decidido no usar prima de las acciones).

Procedimiento, fijado de antemano:

1. **Método único**: el rango sale del bootstrap estacionario del §7.2 aplicado al horizonte del plan, más
   incertidumbre de parámetros (en cada camino, la media esperada de cada clase se sortea de su distribución
   bootstrap en vez de tomarse fija).
2. **Elección del bloque medio solo con la primera mitad de la historia** (opciones: 3, 6 o 12 meses), por la
   cobertura más cercana al 80%.
3. **Evaluación en la segunda mitad**, sin tocar nada: cobertura del rango 10–90 y proporción de escapes por
   arriba y por abajo.
4. **Resultado**: si la cobertura fuera de muestra está entre 72% y 88%, el rango se marca "calibrado". Si no,
   se marca "no calibrado" y la interfaz lo dice con números.

En cualquier caso, junto a todo rango la interfaz muestra: **"En la prueba histórica, este tipo de rango
contuvo el resultado real N de cada 10 veces."** Ese número sale de la evaluación fuera de muestra y tiene
procedencia.

No se reintroduce la prima de las acciones ni se cambian costos para mejorar la cobertura (decisión del
08/12/2026: los planes quedan sin prima y sin costos propuestos; `planes.json` conserva `null`).

Esto no contradice E5b (`16` D-32): `planes.json → costos_ida_y_vuelta_pct` sigue en `null` porque nadie inventa
un costo; desde E5b el costo de cada grupo sale del catálogo de comisiones con fuente, en el broker principal
(`13` §5.3). Sin brokers elegidos, o con un grupo `s/d`, se usa el genérico actual con su aviso. Ese cambio de
costo no se hace para mejorar la cobertura y no reabre la calibración: si E5b mueve los planes, la diferencia
se documenta con el golden (`11` §4).

## 8. Planes a 3 y 6 meses (`dominio/planes`)

Todo lo del documento 12 se mantiene: cuatro planes (moderado y alto × 3 y 6 meses), tope de CVaR, grilla y
frontera, inclinaciones solo de reglas aprobadas, referencias, huella del paquete, validación histórica cada 3
meses, seguimiento y disparadores de revisión.

Cambios de la versión 3:

- **Un solo motor.** `calcular(paquete, plan, horizonte, monto, tope, manual)` es la única implementación; la
  API lo expone en `POST /api/v1/planes/calculo` (≤ 50 ms p95). Se borra `motor.js` y su prueba se reemplaza
  por pruebas de la API con los mismos casos.
- **Paquete en memoria** por huella dentro del servidor (máximo 3 en memoria; se lee de la base si falta).
- **Montos con `Decimal`** en las compras del plan, igual que §5.2.
- **Calibración** del §7.3 aplicada a los rangos de los planes.

## 9. Cartera real (E12)

- **Tenencias** cargadas a mano o desde un CSV con una plantilla propia (`fecha, broker, ticker, cantidad,
  moneda`). Se ofrece una pantalla de mapeo de columnas para adaptar el archivo que exporte cada broker. No se
  leen capturas de pantalla ni se guardan datos de la cuenta (número, titular).
- **Valuación** con precios del día y su procedencia; instrumentos fuera del universo se muestran sin análisis.
- **Aporte inteligente**: el aporte del mes compra primero lo que está por debajo del objetivo (rebalanceo con
  flujo), sin sugerir ventas. Un interruptor "Rebalancear también vendiendo" (apagado por defecto) habilita
  sugerencias de venta, con su costo estimado.
- **Resultados** de cada recomendación a 1, 3, 6 y 12 meses contra la asignación fija.
- Privacidad: las tenencias y montos **nunca** se mandan a la IA (ver `06_ia.md` §5).

## 10. Pruebas de propiedades obligatorias (Hypothesis)

| Propiedad | Módulo |
|---|---|
| Para cualquier perfil válido y cualquier ajuste dentro o fuera de banda, la cartera final respeta todos los límites | cartera |
| Los pesos finales suman 100% (± 1e-9) | cartera, planes |
| Total de compras ≤ aporte; cantidades enteras de lotes, no negativas | cartera |
| CVaR ≥ VaR ≥ pérdida esperada condicionada a perder | riesgo |
| El plan elegido no supera el tope de CVaR del perfil | planes |
| Subir el tope de pérdida nunca baja el rendimiento esperado del plan elegido | planes |
| TIR: precio calculado con la TIR obtenida reproduce el precio de entrada (± 1e-8) | renta_fija |
| Duración > 0 para todo bono con flujos futuros; mayor plazo → mayor duración (mismos cupones) | renta_fija |
| `sumar_meses` nunca devuelve un día inexistente y es reversible en días ≤ 28 | núcleo |
| Una prueba histórica con datos que "se ven" antes de publicarse falla | reglas |
| Misma entrada → misma salida y misma huella | todo el dominio |

## 11. Lo que queda para después de la versión 3

Impuestos; bonos CER, TAMAR, duales y dólar linked; obligaciones negociables; BOPREAL y bonos nuevos (AO27,
AO28, AO29, AN29); estrategias de carry y valor; selector pesos / dólares / pesos reales en todo el panel.
Cada uno, cuando se haga, sigue este protocolo (etapa propia, pruebas, criterio del §6).
