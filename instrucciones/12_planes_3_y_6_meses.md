# 12 · Planes a 3 y 6 meses e inicio interactivo

Este documento agrega dos cosas al sistema:

1. **Un motor determinista de planes tácticos**: cuatro planes (riesgo moderado y alto, a 3 y a 6 meses) que
   buscan el mayor rendimiento esperado en dólares sin pasar un tope de pérdida, con cada paso justificado
   por datos, fórmulas y pruebas históricas.
2. **Un inicio interactivo**: la cifra grande "Tu aporte de diciembre" pasa a ser un campo donde escribís el
   monto que quieras; al cambiarlo, o al cambiar el plan, el horizonte o el riesgo, se recalculan al instante
   el reparto, el riesgo en pesos y dólares y la lista de compras.

Se apoya en lo que ya existe: `analitica.py`, `renta_fija.py`, `cartera.py`, `backtest.py`, `proyecciones.py`,
el perfil, la base y el panel. No reemplaza al plan mensual de largo plazo: es una capa aparte.

Las reglas de `CLAUDE.md` y del doc 09 §3 siguen valiendo. En especial: el código calcula y pone los límites,
la IA solo explica; un dato faltante es "s/d"; una regla solo se usa si aprueba la prueba histórica; nada se
ejecuta solo.

---

## 1. Qué es y qué no es

- **Cuatro planes**: {moderado, alto} × {3, 6 meses}. Además, el plan mensual de largo plazo muestra su
  riesgo a 12 meses con el mismo motor, para poder comparar los tres en el inicio.
- **Moneda de medida**: dólares al CCL. Todo se muestra también en pesos.
- **"Determinista"** quiere decir tres cosas, y las tres se prueban:
  1. Con la misma base, la misma configuración y la misma versión, el plan sale idéntico. No hay azar; si
     algún día lo hubiera, con semilla fija. Se guarda una **huella** (SHA-256) de las entradas.
  2. Cada número sale de una fórmula escrita acá, con su dato, su fuente y su fecha.
  3. La IA no decide pesos ni topes.
- **"Maximizar la ganancia"** quiere decir: el mayor rendimiento esperado en dólares **sujeto a un tope de
  pérdida en los peores casos**. Sin ese tope, la respuesta matemática siempre es concentrar todo en lo más
  volátil.
- **Límite honesto, que el panel dice con estas palabras**: a 3 y 6 meses lo único que se conoce por
  adelantado es el *carry* (la TIR de un bono, la TEM de una letra, la tasa de caución). Lo que hagan las
  acciones en ese plazo es casi todo ruido. El plan gana por carry, control de riesgo y reglas que aprobaron
  la prueba histórica, no por adivinar precios.
- **Texto fijo en el panel y el informe**: "Sugerencia generada por reglas con los datos del día. No es
  asesoramiento financiero. Los rangos son escenarios, no promesas."

---

## 2. Perfiles de riesgo

El tope se fija **contra una cartera de referencia**, calculada con los mismos escenarios del día. Así se
recalibra solo con el mercado y se explica en una frase ("este plan no pierde, en sus peores casos, más de lo
que perdería el S&P 500").

**Tope de riesgo** = CVaR 95% al horizonte de la referencia (pérdida promedio en el 5% de peores escenarios).

| | Moderado | Alto |
|---|---|---|
| Referencia del tope | 50% S&P 500 + 50% letra del Tesoro de EE.UU. | 100% S&P 500 |
| Renta variable máxima (acciones, ETF, oro y cripto) | 60% | 90% |
| Riesgo Argentina máximo (bonos, pesos y acciones AR) | 40% | 60% |
| Máximo por instrumento | 20% | 25% |
| Máximo por tema (tecnología, energía) | 15% | 35% |
| Cripto | 0% | 5% |
| Acciones argentinas | 0% | 15% |
| Liquidez mínima | 5% | 5% |

- Los límites duros del perfil del usuario (por ejemplo, `max_deuda_tesoro_ar`) siguen siendo techo para los
  dos planes. Si un límite del plan es más laxo que el del perfil, vale el del perfil.
- **El usuario solo puede bajar el tope**, nunca subirlo por encima del de su plan: el control "Riesgo que
  aceptás" del inicio va desde el plan de menor riesgo posible hasta el tope del perfil elegido.
- El plan **largo plazo** (el mensual de hoy) no tiene tope: se muestra su riesgo a 12 meses como
  información.

**Por qué estas referencias**: son carteras que cualquier inversor entiende, su riesgo se mide con los mismos
escenarios (no hay que inventar números) y se mueven con el mercado: si el mundo se vuelve más riesgoso, el
tope en dinero sube, pero sigue significando "no peor que la referencia".

---

## 3. Datos

| Dato | Uso | Estado |
|---|---|---|
| Precios diarios en dólares de ETF y acciones (Yahoo, `px:`) | Escenarios y betas | Existe, ajustado por dividendos y splits (`fuentes.yahoo` usa `adjclose`; si falta, cae a `close`: registrar cuál se usó) |
| Precio y volumen de CEDEAR; CCL implícito (data912 `arg_cedears`) | Precio de compra, filtro de liquidez | Existe |
| Flujos, TIR y duración de AL/GD (`config/bonos.json`, `renta_fija.py`) | Carry y reprecio de bonos | Existe. 2038, 2041 y 2046 sin verificar: avisar en el plan |
| Historia de precios de bonos D (data912 `/historical/bonds/{t}`) | Validación con bonos reales desde 2020 | **Falta**. Tiene errores de carga en 2021 (doc 02): filtrar saltos |
| Riesgo país (ArgentinaDatos) | Shocks de tasa de los bonos | Existe |
| CCL, MEP, oficial (ArgentinaDatos, DolarApi) | Escenarios cambiarios | Existe |
| Banda cambiaria, REM de inflación (BCRA) | Escenarios de pesos | Existe |
| REM de tipo de cambio esperado | Escenario cambiario central | **Falta. Verificar** si la API del BCRA lo publica. Si no, se usa el escenario por inflación y queda dicho |
| Futuros de dólar | Devaluación implícita del mercado | s/d (sin fuente gratuita confiable). Opcional, fuera de esta versión |
| Letras/LECAP, caución, plazos fijos (fotos del día) | Carry en pesos | Existe |
| BADLAR y TAMAR (historia) | Sustituto de la tasa de letras en la validación | Existe |
| Letra del Tesoro de EE.UU. a 3 meses (`^IRX`) | Tasa sin riesgo y referencia moderada | Existe |
| Bitcoin en dólares (Yahoo `BTC-USD`) | Sustituto de IBIT antes de 2024 | **Falta**: agregar a `universo.json` como indicador |
| EFA (Yahoo) | Sustituto de VEA antes de 2007 | **Falta**: igual |
| Prima de riesgo de las acciones | Expectativa de renta variable | **Parámetro con fuente y fecha** en `planes.json` (por ejemplo, la prima implícita que publica A. Damodaran, NYU Stern). Sin fuente cargada es s/d: la renta variable rinde solo la tasa sin riesgo y el plan lo avisa |
| Costos por clase (comisión, derechos, diferencia compra-venta) | Se restan del rendimiento | Hoy hay uno solo (0,6% por operación). **Pasar a uno por clase** en `planes.json` |

Chequeos nuevos en `ingesta.chequeos`: historia de bonos con saltos > 15% en un día (aviso), sustitutos que
no cubren el período pedido (aviso), prima sin fuente (aviso).

---

## 4. Clases e instrumentos del plan

El plan reparte entre **9 clases** y elige los instrumentos de cada una con reglas fijas.

| Clase | Instrumentos | Regla dentro de la clase |
|---|---|---|
| `mercado_amplio` | Vehículos del perfil (SPY, VEA) | En las proporciones del perfil |
| `tecnologia_ia` | QQQ (perfil) | Si la rotación de sectores está aprobada a ese horizonte, la regla del backtest |
| `energia` | XLE (perfil) | Igual |
| `refugio` | GLD | — |
| `cripto` | IBIT (CEDEAR) | Solo si hay CEDEAR con volumen; si no, la clase queda en 0 con el motivo |
| `acciones_ar` | Universo `acciones_ar` | Las 4 más operadas con 3 años de historia, en partes iguales |
| `bonos_usd` | AL/GD con cronograma | `cartera.elegir_bonos` con duración máxima según el horizonte (3 meses: 3; 6 meses: 4; configurable) |
| `pesos` | Letras/LECAP | **Inmunización**: la de vencimiento entre H − 30 días y H, con la mayor TEM. Si no hay, la más cercana antes de H y el resto del plazo en caución |
| `liquidez` | Caución o fondo money market | — |

- **Elegibilidad**: un instrumento sin precio local con volumen no entra (no se puede comprar). Queda listado
  con el motivo.
- **Liquidez de la orden**: si el monto de un instrumento supera el 5% del volumen diario promedio de 20 días
  (configurable), se avisa "orden grande para la liquidez: dividila". No bloquea.
- **Por qué inmunizar los pesos**: si la letra vence en el horizonte, su resultado en pesos queda fijo desde
  hoy y el único riesgo es el dólar. Una letra más larga sumaría riesgo de precio sin que el plan lo pida.

---

## 5. Motor de expectativas (`codigo/inversor/expectativas.py`)

Rendimiento esperado en dólares al horizonte de cada instrumento. Notación: H en meses, h = H / 12 en años.
Cada resultado se guarda **por componentes** (carry, paso del tiempo, prima, inclinación, pérdida esperada,
costo), con fuente, fecha y un nivel de confianza.

| Clase | Fórmula | Confianza |
|---|---|---|
| Tasa sin riesgo | r_f = (1 + IRX / 100)^h − 1 | Alta |
| Renta variable (ETF, acciones, acciones AR) | μ = r_f + β̃ · π · h + τ − c | Baja |
| Oro y cripto | μ = r_f − c (prima 0: no generan flujos) | Baja |
| Bonos USD | μ = HPR(y₀ → y₀) − PD_H · (1 − R) − c | Alta |
| Letra/LECAP | μ = Σₑ qₑ · [(1 + r$) / (1 + dₑ) − 1] − c | Alta en pesos, media en dólares |
| Liquidez (caución) | Como la letra, con r$ = (1 + TNA · 7 / 365)^(30 · H / 7) − 1 | Media |

Definiciones:

- **β̃ (beta ajustada)** = 0,67 · β + 0,33, con β = cov(r_i, r_SPY) / var(r_SPY) sobre rendimientos semanales
  de 3 años en dólares. El ajuste hacia 1 (Blume) corrige el error de estimación. Las acciones argentinas usan
  su serie en dólares (ADR o local / CCL).
- **π (prima de mercado)**: valor anual de `planes.json`, con fuente y fecha. Sin fuente: s/d, π = 0 y aviso.
- **τ (inclinación)**: solo si la regla (tendencia o rotación) **aprobó la validación a ese horizonte**
  (§8). τ = 0,5 × exceso anual medio de la regla en la prueba × h × señal (señal −1, 0 o +1), con
  |τ| ≤ 2 puntos × h. Se usa la mitad de lo ganado en la prueba porque lo medido en el pasado sobreestima
  lo que se gana después.
- **HPR(y₀ → y)**: rendimiento al horizonte de un bono = (cupones y amortizaciones cobrados entre hoy y H +
  precio en H) / precio hoy − 1. El precio en H se calcula **con los flujos reales** del cronograma
  (`renta_fija.flujos`) descontados a la TIR y, desde la fecha H. Con y = y₀ es el carry más el paso del
  tiempo. No se aproxima por duración: así la convexidad queda incluida.
- **PD_H** = 1 − (1 − PD_anual)^h y **R** el recupero, ambos de `perfil.proyecciones`.
- **r$**: rendimiento en pesos de la letra hasta su vencimiento (valor final / precio − 1) más, si vence antes
  de H, la caución de hoy hasta H (supuesto visible).
- **dₑ**: suba del CCL hasta H en cada escenario de `perfil.proyecciones.escenarios_pesos`, con probabilidad qₑ:
  - *acompaña la inflación*: (1 + inflación mensual del REM)^H − 1, o el REM de tipo de cambio si existe.
  - *techo de la banda*: `banda_en(fecha H)` / CCL hoy − 1, nunca negativo.
  - *salto*: el mayor entre el techo y `salto_cambiario_pct`.
- **CCL de equilibrio** (ya existe): el dólar a partir del cual la letra pierde contra comprar dólares hoy.
- **c**: costo de ida y vuelta de la clase (comisión, derechos y diferencia compra-venta), de `planes.json`.

---

## 6. Motor de escenarios y riesgo (`escenarios.py`, `riesgo.py`)

### Escenarios conjuntos

1. Fechas: fines de mes (`backtest.fines_de_mes`) desde `inicio_comun`, la primera fecha en que existen todas
   las series necesarias o sus sustitutos declarados (VEA → EFA, IBIT → BTC-USD).
2. Para cada ventana superpuesta s de H meses se toma, **de las mismas fechas**:
   - el rendimiento en dólares de cada clase de renta variable (con sus vehículos y proporciones);
   - el cambio del riesgo país Δy_s;
   - la suba del CCL d_s.

   Así se conserva que, cuando cae el S&P 500, suelen subir el riesgo país y el dólar.
3. Con los instrumentos de **hoy**:
   - bonos: HPR(y₀ → y₀ + Δy_s);
   - letra y liquidez: (1 + r$) / (1 + d_s) − 1.
4. **Recentrado**: a cada clase se le suma una constante para que su promedio ponderado sea exactamente su μ
   (§5). La historia aporta la **forma** del riesgo (cuánto se mueve y con qué) y las fórmulas aportan el
   **centro**. El promedio histórico nunca se usa como pronóstico: es demasiado ruidoso.
5. **Estrés**: se agregan los episodios de `perfil.proyecciones.estres` (acciones y oro reales de cada período;
   bonos y pesos con los supuestos del perfil) más un escenario de **default** (bonos al valor de recupero,
   pesos con el salto, acciones con la peor ventana histórica). Juntos suman `peso_estres_pct` de la
   probabilidad (4% por defecto) en partes iguales; las ventanas históricas comparten el resto.
6. Resultado: matriz **R** de S escenarios × K clases, vector de probabilidades **p** y vector **μ**.
7. **Referencias**: se evalúan con los mismos escenarios. El S&P 500 es la columna de SPY recentrada a su μ;
   la letra del Tesoro de EE.UU. rinde r_f en todos los escenarios.

No se usa remuestreo al azar: las ventanas reales más el estrés alcanzan y el resultado es exactamente
reproducible.

### Métricas de una cartera w (pesos por clase que suman 1)

- r_s = Σₖ wₖ · R[s][k]; rendimiento esperado E = Σₖ wₖ · μₖ (igual a Σₛ pₛ · r_s por el recentrado).
- **VaR 95%**: menos el cuantil del 5% de r con probabilidades p.
- **CVaR 95%**: menos el promedio ponderado del 5% de probabilidad con peores r_s, tomando la fracción justa
  del último escenario que entra (definición discreta exacta de Rockafellar y Uryasev).
- **Probabilidad de pérdida**: Σₛ pₛ · [r_s < 0].
- **Percentiles 10, 50 y 90**, ponderados.
- **Contribución de cada clase al riesgo**: wₖ × promedio de R[s][k] en los escenarios de la cola. Las
  contribuciones suman el CVaR, lo que permite decir "tecnología aporta el 38% del riesgo".
- **Peor escenario** y su nombre (fecha de la ventana o episodio de estrés).

---

## 7. Planificador (`planificador.py`)

1. **Instrumentos dentro de cada clase**, con las reglas del §4.
2. **Grilla exhaustiva de pesos por clase**, sin optimizador:
   - Pasos de 10 puntos sobre las 9 clases (unas 44.000 combinaciones antes de podar), recorridas en forma
     recursiva acumulando el vector de rendimientos por escenario y podando las ramas que ya violan un
     límite. La grilla se evalúa **una vez por horizonte** y después se filtra por los límites de cada
     perfil.
   - **Frontera**: las combinaciones que ninguna otra supera a la vez en E (más alto) y CVaR (más bajo).
   - **Refinamiento a 5 puntos**: desde cada punto de la frontera se prueban los pasos de ±5 entre cada par de
     clases; se repite hasta que la frontera no cambia (como mucho 3 vueltas), en orden fijo.
   - **Por qué grilla**: no necesita librerías, es exacta dentro de la grilla, es reproducible y deja la
     frontera completa para mostrarla y para que el inicio interactivo elija sobre ella sin recalcular.
3. **Regla de elección**:
   1. Admisibles: puntos de la frontera del perfil con CVaR ≤ tope.
   2. Se busca el mayor E.
   3. **Robustez**: entre los admisibles con E a menos de 0,25 puntos del máximo, gana el de menor CVaR. Esa
      diferencia de rendimiento el modelo no la puede distinguir; así se evitan soluciones extremas.
   4. Desempate: el más parecido al plan de largo plazo (distancia L1 de pesos por clase); si sigue el
      empate, orden fijo de clases.
4. **Sensibilidad**: para cada clase se mueve μₖ en ±δₖ, con δₖ = error estándar de la media de esa clase
   (desvío de R[·][k] / √(ventanas independientes)), y se vuelve a elegir. Mover μₖ en δ desplaza todos los
   escenarios de esa clase en δ, así que el CVaR cambia exactamente en −wₖ · δ: se recalcula sin volver a
   evaluar la grilla. Si algún peso cambia más de 15 puntos en alguna variante, el plan sale marcado
   **"sensible a supuestos"** y se muestra cuál supuesto lo mueve.
5. **Montos**: pesos por instrumento = peso de la clase × proporción dentro de la clase; las compras con
   `cartera.compras` (unidades enteras, lo que sobra a liquidez).
6. **Paquete interactivo** (§9.3): todo lo que el inicio necesita para recalcular sin volver al servidor.

### Salida de un plan (JSON)

```
{ "perfil": "alto", "horizonte": 6, "fecha": "2026-12-08", "huella": "…", "version_motor": "1.0",
  "estado": "ok | parcial | sin_plan", "motivo": "…",
  "tope": {"cvar": 0.142, "referencia": "100% S&P 500"},
  "clases": {"mercado_amplio": 30, …}, "posiciones": [{"ticker", "clase", "peso", "precio", "motivo"}],
  "metricas": {"esperado", "p10", "p50", "p90", "var", "cvar", "prob_perdida", "peor": {"nombre", "valor"},
               "contribuciones": {…}},
  "expectativas": {"<ticker>": {"componentes": {…}, "confianza": "alta|media|baja", "fuentes": […]}},
  "frontera": [{"clases": {…}, "esperado", "cvar"}], "referencias": [{"nombre", "esperado", "cvar"}],
  "sensibilidad": {"estable": true, "mayor_cambio_pp": 5, "por": "tecnologia_ia +δ"},
  "validacion": {"estado": "aprobado | evidencia_debil | inclinaciones_apagadas", …},
  "disparadores": […], "calendario": […], "avisos": […] }
```

Si falta un dato crítico (CCL, S&P 500 o precios de bonos, como hoy), el estado es `sin_plan` con el motivo;
nunca se completa con valores inventados.

---

## 8. Validación: nada se usa sin aprobar

Prueba histórica mes a mes **del planificador completo**: en cada fin de mes t desde `inicio_validacion`
(al menos 5 años después de `inicio_comun`), el planificador decide **solo con datos hasta t** (la misma
protección que `backtest.simular`, con `bisect_right`) y se mide el resultado real a H.

Para el pasado, lo que no tiene historia se sustituye y se etiqueta:

- Bonos antes de 2020: un bono sintético con la duración del elegido y TIR = Tesoro de EE.UU. del mismo plazo
  más el riesgo país. Desde 2020, los bonos reales con la historia de data912.
- Letras: la tasa BADLAR o de plazo fijo de esa fecha como sustituto de la TEM.
- La prima π es constante (la de la configuración): se marca como posible ventaja de ver el futuro.

| Prueba | Criterio | Si falla |
|---|---|---|
| **Calibración del riesgo** | Proporción de ventanas en que la pérdida real superó el VaR 95% predicho, compatible con 5% (test de Kupiec, p > 0,05), sobre ventanas **sin superponer** | Los escenarios se escalan con el menor factor que pasa la prueba, se aplica en adelante y se avisa |
| **Cobertura** | El rango del 10 al 90 contiene entre el 70% y el 90% de los resultados reales | Se avisa en el plan |
| **Valor agregado** | Le gana a su referencia de igual riesgo en ≥ 60% de las ventanas (`minimo_ventanas_ganadas_pct`) y su peor caída no es más de 5 puntos peor | Se apagan las inclinaciones τ: el plan queda en "carry + control de riesgo" y lo dice |
| **Reglas a cada horizonte** | Tendencia y rotación se prueban a 3 y a 6 meses por separado | La que no aprueba, no se usa a ese horizonte |

- Los parámetros se fijan **antes** de correr la validación. Cambiar uno obliga a correrla de nuevo y queda
  registrado con la versión. Nunca se eligen umbrales mirando el resultado.
- La parte argentina tiene poca historia y cambios de régimen (cepo, canje, bandas): sus resultados se
  etiquetan **"evidencia débil"**, como pide el doc 03.
- Se guarda en la base como cualquier backtest y se muestra en el plan y en "Datos y fuentes".

---

## 9. Inicio interactivo: "Tu inversión de diciembre"

Reemplaza y amplía el doc 10 §4. Si la etapa 12 ya hizo el aporte editable, esto se construye encima; si
no, lo incluye.

### 9.1 Qué ve el usuario

Encabezado de **Este mes**, de arriba abajo:

1. **¿Cuánto vas a invertir?** La cifra grande es un campo editable con formato argentino (`1.234.567`).
   Al lado, el selector $ / US$ (en US$ se convierte al CCL del día; se guarda en pesos) y el equivalente en la
   otra moneda. Guardar con Enter o con el botón; Escape cancela. Se recuerda por mes (`aportes`).
2. **Plan**: control segmentado *Largo plazo* | *Moderado* | *Alto*.
3. **Horizonte**: *3 meses* | *6 meses* (deshabilitado en *Largo plazo*, que muestra su riesgo a 12 meses).
4. **Riesgo que aceptás**: deslizador solo en Moderado y Alto, desde el plan de menor riesgo posible hasta
   el tope del perfil. Marcas en las referencias ("como 50/50", "como S&P 500"). Debajo, en palabras: "En el
   5% de los peores casos perderías en promedio $ 87.000 (US$ 61) de tu monto".
5. **Resultado al instante**:
   - la barra segmentada del reparto (componente actual), con leyenda;
   - cuatro mosaicos: **resultado esperado** (US$ y $), **rango probable** (10 a 90), **probabilidad de
     perder** y **peor 5% (CVaR)** en dinero;
   - "Comparado con": las referencias y el plan de largo plazo, en una línea cada una;
   - barra de **contribución al riesgo** por clase.
6. **Ajustar a mano** (desplegable): un deslizador por clase con candado, el límite de cada uno a la vista y
   los incumplimientos en rojo al lado del control ("Riesgo Argentina 45%: el máximo es 40%"). Botón
   **Volver al sugerido**. Mientras hay un ajuste manual, el encabezado dice "Tu ajuste (no es el plan del
   sistema)".
7. **Qué comprar** (la tabla actual) se actualiza con cada cambio. Es la lista de **movimientos**.
8. Botones: **Guardar este plan**, **Copiar órdenes** (doc 10 §6) y **Ver justificación** (lleva a la pestaña
   Planes, §10).

Accesibilidad y uso:

- Deslizadores con teclado (flechas 1 punto, RePág/AvPág 5) y `aria-valuetext` con el porcentaje.
- Una región `aria-live="polite"` anuncia el resultado, con espera de 400 ms para no hablar en cada tecla.
- El modo privado (doc 10 §6) oculta todos los montos, también los nuevos.
- Monto que no alcanza para ninguna unidad: aviso, todo a liquidez. Monto muy grande: avisos de liquidez.
- Dato faltante: "s/d", nunca un número inventado.
- Todo texto insertado pasa por `esc`.

### 9.2 Estado y cálculo

Todo el inicio es una **función pura** del paquete del servidor y de un estado chico:

```
estado = {
  monto_ars,               // número > 0
  moneda_vista,            // "ARS" | "USD"
  plan,                    // "largo" | "moderado" | "alto"
  horizonte,               // 3 | 6 (12 para "largo")
  tope,                    // CVaR elegido, dentro de [mínimo, tope del perfil]
  manual,                  // null | {clase: %}  (ajuste a mano)
  bloqueadas,              // [clase]           (candados)
  permitir_ventas          // false por defecto (solo con cartera real, etapa 14)
}

vista = calcular(paquete, estado)
  1. pesosClase   = manual ?? elegir(paquete.frontera[plan][horizonte], tope)   (largo: filas del mes)
  2. infracciones = validar(pesosClase, paquete.limites[plan], tope)
  3. metricas     = evaluar(paquete.escenarios[horizonte], pesosClase)
  4. pesosInstr   = aInstrumentos(pesosClase, paquete.dentro_de_clase[plan][horizonte])
  5. movimientos  = mover(pesosInstr, monto_ars, paquete.instrumentos, cartera_actual?, permitir_ventas)
  6. dinero       = enDinero(metricas, monto_ars, paquete.ccl)
  → {pesosClase, infracciones, metricas, pesosInstr, movimientos, dinero}
```

- Cada cambio del usuario modifica `estado` y vuelve a llamar a `calcular`. No hay otro estado escondido.
- El estado se guarda en `sessionStorage` para que recargar no pierda el trabajo; el monto se guarda en el
  servidor (`/api/aporte`).
- Presupuesto de tiempo: `calcular` < 5 ms con S = 400 escenarios y K = 9 clases. Se recalcula en
  `requestAnimationFrame`, sin esperar al servidor.

### 9.3 Paquete interactivo (`GET /api/plan/paquete`)

Lo arma Python en cada corrida y lo guarda en la base (no se recalcula al pedirlo):

| Campo | Contenido |
|---|---|
| `clases` | Las 9 clases en orden fijo, con nombre y color |
| `instrumentos` | ticker, clase, precio en $ por unidad, unidad (CEDEAR, nominal), volumen promedio en $, moneda, costo de la clase |
| `dentro_de_clase` | Por plan y horizonte: {clase: {ticker: proporción}} decidido con las reglas del §4 |
| `escenarios` | Por horizonte (3, 6, 12): matriz R (S × K) redondeada a 6 decimales, probabilidades p, nombres de los escenarios |
| `esperado` | Por horizonte: vector μ |
| `limites` | Por plan: los del §2 combinados con los del perfil |
| `frontera` | Por plan y horizonte: los puntos de la frontera (pesos por clase, E, CVaR), como mucho 400 |
| `topes` | Por plan y horizonte: mínimo posible, tope del perfil y valor por defecto |
| `referencias` | Por horizonte: E y CVaR de cada referencia |
| `largo` | Pesos por clase del plan mensual de la corrida |
| `ccl`, `fecha`, `huella`, `version_motor` | Para mostrar y para verificar |

Tamaño objetivo: menos de 500 KB. Se sirve con `ETag` = huella.

### 9.4 Algoritmos del motor interactivo (`software/web/motor.js`)

Archivo sin DOM, sin librerías y con funciones puras, para poder probarlo con `node`. Se publica como
`window.Motor` en el navegador y con `module.exports` si existe. Los cálculos de dinero se redondean recién al
mostrarlos.

1. **`evaluar(esc, w)`**: r_s = Σ wₖ · R[s][k]. Ordena los índices por r (desempate por índice) y acumula
   probabilidades para VaR, CVaR (con fracción del último escenario), percentiles 10, 50 y 90 y probabilidad
   de pérdida. Contribuciones = wₖ × promedio de R[·][k] en la cola. Es la misma definición que
   `riesgo.py`.
2. **`elegir(frontera, tope)`**: la regla del §7.3 sobre los puntos ya calculados. Como la frontera está
   ordenada por CVaR, es una búsqueda binaria más la ventana de robustez. Mover el deslizador de riesgo
   **solo recorre la frontera**: no hay optimización en el navegador.
3. **`validar(w, limites, tope)`**: devuelve la lista de incumplimientos, cada uno con clave, valor, límite y
   texto. Revisa suma 100, máximo por clase, renta variable, Argentina, cripto, acciones AR, liquidez mínima
   y CVaR ≤ tope.
4. **`ajustar(w, clase, nuevo, bloqueadas, limites)`**: mueve una clase y reparte la diferencia entre las no
   bloqueadas, en proporción a su peso actual (o en partes iguales si todas están en 0). Si una llega a 0 o a
   su máximo, se fija y el resto se reparte otra vez (llenado por niveles) hasta que la suma es 100 o no hay a
   quién repartir; en ese caso, el valor pedido se recorta y se avisa. Pasos de 1 punto y orden fijo de
   clases, para que sea determinista.
5. **`aInstrumentos(wClase, dentro)`**: peso de cada instrumento = peso de la clase × proporción.
6. **`mover(...)`**: arma la lista de movimientos `[{tipo, ticker, cantidad, precio, monto, costo, nota}]`.
   - Sin cartera cargada: **copia exacta de `cartera.compras`** (unidades enteras; lo que sobra va a lo que
     quedó más lejos de su objetivo si le falta al menos media unidad, y el resto a liquidez).
   - Con cartera real (etapa 14): copia de `cartera.compras_con_cartera` (doc 11 §4): compra faltantes sin
     vender. Con `permitir_ventas`, agrega las ventas necesarias para llegar al objetivo y su costo.
   - El plan táctico se aplica **al monto ingresado**, no a toda la cartera, salvo que el usuario elija
     "aplicar a toda la cartera" (solo con cartera real).
   - Aviso de liquidez si el monto supera el 5% del volumen diario promedio.
7. **`enDinero(m, monto, ccl)`**: resultado esperado, rango y CVaR en $ y US$; costo total estimado.
8. **`leerMonto(texto)`**: interpreta `1.234.567,50`, `1234567` y `US$ 2.000`. Rechaza negativos, cero y
   montos de 10.000 millones o más.

### 9.5 Paridad con Python y verdad en el servidor

- **Python es la fuente de verdad.** El navegador solo muestra una vista previa. Al tocar **Guardar este plan**,
  `POST /api/planes/guardar {plan, horizonte, tope, manual, monto}` hace que el servidor recalcule todo con
  `riesgo.py` y `planificador.py`, valide límites y tope (rechaza con 422 un ajuste que viole un límite) y
  guarde el resultado con su huella. El panel reemplaza la vista previa con los números del servidor.
- **Fixtures compartidos**: Python genera casos en `codigo/tests/fixtures/motor/*.json` (paquete de la base de
  prueba, estados de entrada y resultado esperado). La prueba `test_motor_js.py` corre
  `node software/web/pruebas/motor.prueba.js` y compara con tolerancia de 1e-9 en fracciones y exactitud en
  cantidades. Si `node` no está instalado, la prueba se salta con un aviso.

---

## 10. Pestaña "Planes"

Una página nueva con los mismos selectores del inicio, compartiendo el `estado`.

- **Encabezado**: resultado esperado, rango, probabilidad de perder, CVaR y estado de la validación
  (aprobado, evidencia débil o inclinaciones apagadas), con el texto fijo del §1.
- **Composición**: instrumento, clase, peso, monto, unidades y por qué, con números ("AL30: rinde 9,8% anual en
  dólares si cumple los pagos; a 6 meses, 4,9% más 0,3% por el paso del tiempo; costo 1,0%").
- **Frontera**: dispersión de E contra CVaR con todos los puntos admisibles, el plan elegido, las referencias y
  el plan de largo plazo marcados; tooltip con los pesos de cada punto.
- **Abanico**: percentiles 10, 50 y 90 a lo largo del horizonte, mes a mes.
- **Árbol de justificación**: dato → métrica → regla → peso. Cada número con fuente y fecha; cada regla con
  su resultado en la validación.
- **"Qué tendría que pasar para perder"**: el CCL de equilibrio de la letra y la suba de riesgo país que borra
  el carry de los bonos (la Δy que hace HPR = 0).
- **Calendario**: vencimientos, cupones y amortizaciones dentro del horizonte, y la fecha de revisión.
- **Disparadores de revisión**, deterministas y revisados en cada corrida y al abrir:
  - CCL por encima del de equilibrio;
  - riesgo país por encima del que borra el carry;
  - caída de la cartera del plan mayor que su VaR;
  - letra vencida antes de H (pasar a caución);
  - regla que pasó de aprobada a desactivada.
- **Sensibilidad**: si el plan es "sensible a supuestos", qué supuesto lo mueve y cuánto.
- **Planes guardados**: lista con fecha, plan, horizonte, monto y estado (en curso o cerrado con su
  resultado).

Gráficos con la skill `dataviz`: leyenda, tabla de datos y tooltip en cada uno; paleta validada en claro y
oscuro.

---

## 11. Persistencia, seguimiento y calibración

Migración **3** de `db.py` (la 2 ya creó las tablas de la cartera real). Todo el SQL en `db.py`; nada se
pisa.

```
paquetes_plan    (corrida_id INTEGER PRIMARY KEY, huella TEXT, version_motor TEXT, json TEXT, creado TEXT)
planes           (id INTEGER PRIMARY KEY, corrida_id INTEGER, fecha TEXT, perfil_riesgo TEXT,
                  horizonte_meses INTEGER, monto_ars REAL, origen TEXT,          -- 'sistema' | 'ajuste'
                  tope_cvar REAL, huella TEXT, version_motor TEXT, estado TEXT, json TEXT, creado TEXT)
plan_posiciones  (plan_id INTEGER, ticker TEXT, clase TEXT, peso REAL, precio REAL, moneda TEXT, ccl REAL,
                  PRIMARY KEY (plan_id, ticker))
plan_resultados  (plan_id INTEGER PRIMARY KEY, fecha_cierre TEXT, resultado_usd REAL, esperado_usd REAL,
                  p10 REAL, p90 REAL, var REAL, dentro_del_rango INTEGER, supero_var INTEGER, creado TEXT)
validaciones_plan(id INTEGER PRIMARY KEY, fecha TEXT, version_motor TEXT, horizonte INTEGER,
                  perfil_riesgo TEXT, json TEXT, creado TEXT)
```

- **Huella**: SHA-256 del JSON canónico (claves ordenadas) de las fotos usadas, las series hasta la fecha,
  `planes.json`, el perfil y la versión del motor. Correr de nuevo con las mismas entradas da la misma huella
  y el mismo plan.
- **Cierre automático**: cuando pasa el horizonte de un plan guardado, la corrida siguiente calcula su
  resultado real en dólares, con cupones y vencimientos (como `informe.seguimiento`), y lo guarda en
  `plan_resultados`.
- **"Cuánto acertó el sistema"**: tabla acumulada con la proporción de resultados dentro del rango 10–90 y de
  veces que se superó el VaR, comparada con lo esperado (80% y 5%). Es la única prueba honesta de que el motor
  sirve fuera de la historia.

---

## 12. API, línea de comandos, informe e IA

| Ruta | Qué hace |
|---|---|
| `GET /api/plan/paquete?corrida=ID` | Paquete interactivo (§9.3); `ETag` = huella |
| `POST /api/planes/guardar` | Recalcula en el servidor, valida y guarda (§9.5) |
| `POST /api/planes/generar` | Genera paquete y planes con los datos guardados, sin la corrida mensual completa; corre en un hilo con el avance de la etapa 11 |
| `GET /api/planes` | Planes guardados con su estado |
| `GET /api/planes/{id}` | Un plan completo |

- Todos los POST con el token `X-Inversor`. Validación en el servidor: plan en {moderado, alto, largo},
  horizonte en {3, 6} (12 solo para largo), tope dentro del rango del paquete, pesos que suman 100 ± 0,01,
  monto entre 1 y 10.000 millones.
- **Corrida mensual**: un paso nuevo, "Planes a 3 y 6 meses", después de las proyecciones. Si falla, el
  informe mensual igual se genera, con aviso (una fuente o un paso que falla no detiene la corrida).
- **Línea de comandos**:
  - `python software/iniciar.py plan --riesgo moderado|alto --meses 3|6 --monto 1000000 [--sin-bajar] [--json]`
  - `python software/iniciar.py plan validar` corre la validación del §8 y muestra la tabla.
- **Informe** (.md y .html): sección "Planes a 3 y 6 meses" con los cuatro planes en una tabla, su riesgo,
  el estado de la validación y el texto fijo.
- **IA (opcional)**: un rol nuevo explica el plan usando solo su JSON, con marcas `{{id}}` y el verificador
  actual. No cambia pesos ni topes. **No se le envía el monto**, solo porcentajes. Respeta el tope de gasto.

---

## 13. Configuración: `codigo/config/planes.json`

Se valida al cargar como el perfil (`perfil.validar`); cada campo con texto `_nota`. Ejemplo de forma (los
valores numéricos de prima y costos se completan desde su fuente al implementar; si no hay fuente, quedan en
`null` = s/d):

```
{
  "horizontes": [3, 6],
  "nivel_cvar": 0.95,
  "peso_estres_pct": 4,
  "inicio_comun": null,
  "inicio_validacion_anios_despues": 5,
  "sustitutos": {"VEA": "EFA", "IBIT": "BTC-USD"},
  "prima_acciones": {"valor_anual_pct": null, "fuente": null, "fecha": null},
  "costos_ida_y_vuelta_pct": {"cedear": null, "bonos_usd": null, "pesos": null, "acciones_ar": null,
                              "liquidez": 0},
  "grilla": {"paso_grueso": 10, "paso_fino": 5, "vueltas_max": 3, "puntos_frontera_max": 400},
  "robustez_pp": 0.25,
  "sensibilidad_pp": 15,
  "inclinacion": {"fraccion": 0.5, "maximo_pp_anual": 2},
  "liquidez_orden_pct_volumen": 5,
  "duracion_maxima_bonos": {"3": 3, "6": 4},
  "perfiles": {
    "moderado": {"referencia": {"SPY": 50, "^IRX": 50},
                 "limites": {"renta_variable": 60, "argentina": 40, "por_instrumento": 20, "por_tema": 15,
                             "cripto": 0, "acciones_ar": 0, "liquidez_minima": 5}},
    "alto":     {"referencia": {"SPY": 100},
                 "limites": {"renta_variable": 90, "argentina": 60, "por_instrumento": 25, "por_tema": 35,
                             "cripto": 5, "acciones_ar": 15, "liquidez_minima": 5}}
  }
}
```

Si el usuario tiene `software/datos/planes_usuario.json`, se superpone a este, igual que el perfil. Configuración
(doc 10 §5) puede editar los límites, solo dentro de rangos seguros.

---

## 14. Pruebas obligatorias

Todas sin red, con la base de prueba (`tests/base_de_prueba.py`) ampliada con riesgo país, historia de bonos y
sustitutos.

| Prueba | Qué verifica |
|---|---|
| Determinismo | Dos corridas sobre la misma base dan el mismo JSON y la misma huella |
| Límites | 5.000 combinaciones al azar (semilla fija) de perfil, topes y ajustes: ningún plan guardado viola un límite ni el tope |
| Monotonía | Más tope ⇒ E mayor o igual; E(alto) ≥ E(moderado) con los mismos datos; CVaR del plan ≤ tope siempre |
| Letra a mano | Letra de 90 días, TEM 2,4%, CCL fijo ⇒ en dólares 1,024³ − 1 menos costos |
| Bono a mano | Con TIR constante, HPR coincide con el carry calculado a mano desde el cronograma de AL30 |
| CVaR a mano | Vector de 20 escenarios con probabilidades distintas ⇒ VaR, CVaR (con fracción) y percentiles exactos |
| Contribuciones | Suman el CVaR |
| Recentrado | El promedio ponderado de cada clase es exactamente μ |
| Sensibilidad | El atajo del CVaR (−wₖ · δ) coincide con reevaluar la grilla |
| Sin futuro | Datos "envenenados" después de t no cambian ninguna decisión de la validación |
| Datos faltantes | Sin prima: renta variable = tasa sin riesgo y aviso; sin CCL: `sin_plan`; nunca un número inventado |
| Inmunización | A 3 meses se elige la letra que vence entre H − 30 días y H; si no hay, caución hasta H |
| Paridad JS | `motor.js` = Python en todos los fixtures (§9.5) |
| `ajustar` | Siempre suma 100, respeta candados y límites, y es determinista |
| `leerMonto` | Formatos argentinos válidos e inválidos |
| Servidor | POST sin token = 403; ajuste que viola un límite = 422; el guardado no confía en números del navegador |
| Migración | Una base en versión 2 pasa a 3 sin perder nada |
| Tiempo | Paquete y cuatro planes en menos de 30 s en la PC del usuario; `calcular` en menos de 5 ms |
| Panel | `node --check`; claro, oscuro y celular; teclado en los deslizadores; modo privado; sin errores en la consola |

---

## 15. Riesgos y fuera de alcance

| Riesgo | Cómo se mitiga |
|---|---|
| Sobreajuste | Pocos parámetros, fijados antes de la validación; inclinaciones a la mitad; umbral del 60% |
| Historia argentina corta y cambios de régimen | Estrés explícito, escenario de default, etiqueta "evidencia débil" |
| Error en el rendimiento esperado | Recentrado sobre fórmulas explícitas, regla de robustez y sensibilidad visible |
| Falsa precisión | Siempre rangos; cifras redondeadas; el panel dice qué es supuesto |
| Liquidez y diferencia compra-venta en CEDEAR | Filtro de elegibilidad, aviso por volumen y costos por clase |
| Brecha entre el CCL de CEDEAR y el de bonos | Entra en los escenarios con el CCL histórico; se muestra el CCL implícito |
| Impuestos | No se modelan; el plan lo dice |
| Diferencias entre JS y Python | Fixtures compartidos; el servidor recalcula al guardar |
| Uso como asesoramiento | Texto fijo; ningún movimiento se ejecuta solo; las órdenes siguen el doc 11 §6 |

**Fuera de alcance**: apalancamiento, opciones, ventas en corto, órdenes automáticas, operaciones en el día;
ON, CER, TAMAR y duales (después, con los flujos de PPI del doc 11).

---

## 16. Etapas y prompts

Es un carril propio que depende solo de la etapa 9 (hecha). La P8 usa la pantalla de carga de la etapa 11 y
el aporte de la etapa 12 si ya existen; si no, los incluye en lo mínimo. Cada etapa termina como dice el doc 09
§3 regla 6: pruebas en verde, `node --check`, panel probado (claro, oscuro, celular) si se tocó, `ESTADO.md` y
el 08 actualizados, y un commit en su rama.

| Etapa | Contenido | Depende de |
|---|---|---|
| P1 | Datos que faltan y `planes.json` | 9 |
| P2 | Escenarios y riesgo | P1 |
| P3 | Expectativas | P2 |
| P4 | Planificador y paquete | P3 |
| P5 | Validación histórica | P4 |
| P6 | Base, API, línea de comandos, informe | P4 |
| P7 | Motor interactivo en JS y paridad | P6 |
| P8 | Inicio interactivo y pestaña Planes | P7 (11 y 12 si existen) |
| P9 | Seguimiento, disparadores y calibración | P6 |

P5 puede hacerse en paralelo con P6 a P8 (toca archivos distintos). P9 después de P6.

### Etapa P1 · Datos y configuración

**Prompt**
> Etapa P1 del doc 12. Leé `CLAUDE.md` y el doc 12 completo. Agregá a la ingesta la historia de precios de
> bonos D de data912 (`/historical/bonds/{t}`) para los bonos de `bonos.json`, con filtro de saltos; `BTC-USD` y
> `EFA` a `universo.json`; y averiguá si la API del BCRA publica el REM de tipo de cambio (si no, anotalo en el
> 08 y seguí sin él). Creá `codigo/config/planes.json` con la forma del §13 y su validación, con superposición
> de `software/datos/planes_usuario.json`. La prima de las acciones y los costos: buscá la fuente, mostrame el
> valor con la URL y la fecha y esperá mi visto bueno antes de cargarlos; sin visto bueno quedan en `null`.
> Chequeos nuevos en `ingesta.chequeos` (§3). Pruebas sin red con respuestas grabadas.

**Aceptación**: la ingesta guarda las series nuevas y un fallo de esas fuentes no detiene la corrida;
`planes.json` inválido da un error claro; prima y costos con fuente o en `null`.

### Etapa P2 · Escenarios y riesgo

**Prompt**
> Etapa P2 del doc 12. Implementá `escenarios.py` y `riesgo.py` según el §6: ventanas superpuestas de H meses en
> dólares con las mismas fechas para renta variable, riesgo país y CCL; reprecio de bonos con flujos reales
> (`renta_fija`); letra y liquidez en dólares; recentrado al vector μ que se recibe como parámetro; escenarios
> de estrés y de default con `peso_estres_pct`; métricas con probabilidades (VaR, CVaR con fracción,
> percentiles, probabilidad de pérdida, contribuciones, peor escenario). Pruebas a mano del §14 (CVaR,
> contribuciones, recentrado, bono con TIR constante).

**Aceptación**: las pruebas a mano pasan; con la base de prueba, la matriz tiene las dimensiones esperadas y es
idéntica en dos corridas.

### Etapa P3 · Expectativas

**Prompt**
> Etapa P3 del doc 12. Implementá `expectativas.py` según el §5: tasa sin riesgo, beta ajustada, prima con
> fuente (o s/d), inclinaciones solo con regla aprobada (por ahora siempre apagadas: las enciende la P5),
> HPR y pérdida esperada de bonos, letras con inmunización y escenarios de CCL, caución, costos por clase.
> Cada expectativa con componentes, fuentes, fecha y confianza. Conectala con `escenarios.py`.

**Aceptación**: la letra y el bono a mano del §14; sin prima, aviso y renta variable igual a la tasa sin riesgo;
cada número del resultado tiene fuente.

### Etapa P4 · Planificador y paquete

**Prompt**
> Etapa P4 del doc 12. Implementá `planificador.py` según el §4 y el §7: instrumentos por clase, grilla
> recursiva de 10 puntos con poda, frontera, refinamiento a 5, regla de elección con robustez y desempate,
> sensibilidad con el atajo exacto del CVaR, montos con `cartera.compras` y la salida JSON del §7. Armá el
> paquete interactivo del §9.3. Medí el tiempo con la base de prueba y con una copia de la base real (nunca
> sobre la original) y contame si pasa de 30 s antes de optimizar.

**Aceptación**: las pruebas de determinismo, límites, monotonía, inmunización y sensibilidad del §14; los
cuatro planes y el paquete en menos de 30 s.

### Etapa P5 · Validación histórica

**Prompt**
> Etapa P5 del doc 12. Implementá la validación del §8 sobre el planificador completo: decisiones mes a mes sin
> ver el futuro, sustitutos etiquetados para bonos y letras, test de Kupiec sobre ventanas sin superponer,
> cobertura, valor agregado contra la referencia de igual riesgo, reglas probadas a 3 y 6 meses, factor de
> seguridad si falla la calibración y tabla `validaciones_plan`. Encendé las inclinaciones solo para las reglas
> que aprueben. Mostrame la tabla de resultados antes de dar la etapa por terminada.

**Aceptación**: la prueba con datos "envenenados"; los resultados guardados y visibles con `plan validar`;
lo que no aprueba queda apagado y el plan lo dice.

### Etapa P6 · Base, API, línea de comandos e informe

**Prompt**
> Etapa P6 del doc 12. Migración 3 de `db.py` con las tablas del §11 (todo el SQL en `db.py`); huella canónica;
> paso "Planes a 3 y 6 meses" en `pipeline.mensual` (si falla, el informe sigue con aviso); rutas del §12 con
> token y validación (`/api/planes/guardar` recalcula todo y rechaza con 422 lo que viole un límite);
> `iniciar.py plan` y `plan validar`; sección en el informe .md y .html; rol de IA opcional sin el monto y con
> el verificador.

**Aceptación**: la migración de una base en versión 2; 403 sin token y 422 con un límite violado; la corrida
mensual guarda el paquete y los cuatro planes; con `--sin-bajar` funciona sin red.

### Etapa P7 · Motor interactivo en JS

**Prompt**
> Etapa P7 del doc 12. Escribí `software/web/motor.js` con las funciones puras del §9.2 y §9.4 (`calcular`,
> `evaluar`, `elegir`, `validar`, `ajustar`, `aInstrumentos`, `mover` como copia exacta de `cartera.compras`,
> `enDinero`, `leerMonto`), sin DOM ni librerías. Generá los fixtures desde Python y escribí
> `software/web/pruebas/motor.prueba.js` con `assert` de node, llamado desde `test_motor_js.py`.

**Aceptación**: paridad en todos los fixtures; `calcular` < 5 ms con 400 escenarios; `node --check` limpio.

### Etapa P8 · Inicio interactivo y pestaña Planes

**Prompt**
> Etapa P8 del doc 12. Implementá el §9.1 en el encabezado de "Este mes" (monto editable con `$`/`US$` y
> `/api/aporte`, plan, horizonte, riesgo que aceptás, mosaicos, barra de reparto y de riesgo, ajuste a mano con
> candados, tabla de compras en vivo, guardar y copiar) y la pestaña Planes del §10 (frontera, abanico, árbol
> de justificación, qué tendría que pasar para perder, calendario, disparadores, sensibilidad y planes
> guardados). Estado en `sessionStorage`; todo texto con `esc`; accesibilidad del §9.1. Usá la skill `dataviz`
> para los gráficos y validá la paleta en claro y oscuro. Probalo en el navegador en escritorio y celular, con
> un monto chico (menos de una unidad), uno normal y uno muy grande.

**Aceptación**: cambiar el monto de 500.000 a 750.000 actualiza el reparto en dinero, el riesgo y las
compras al instante y sin generar una corrida; cambiar de Moderado a Alto o de 3 a 6 meses cambia el reparto
según la frontera; un ajuste a mano que viola un límite se marca y no se puede guardar; "Guardar este plan"
muestra los números del servidor; sin errores en la consola.

### Etapa P9 · Seguimiento y calibración

**Prompt**
> Etapa P9 del doc 12. Implementá el §11: cierre automático de planes vencidos con su resultado real en
> dólares (cupones y vencimientos incluidos), tabla "Cuánto acertó el sistema", disparadores del §10 revisados
> en cada corrida y al abrir el panel, y su aviso en el inicio. Pruebas con fechas simuladas (reloj falso).

**Aceptación**: un plan con horizonte vencido se cierra solo una vez y con el resultado correcto calculado a
mano; los disparadores aparecen y desaparecen según los datos.

---

## 17. Glosario para el panel

- **Carry**: lo que rinde un instrumento si los precios no cambian (cupones, tasa, paso del tiempo).
- **VaR 95%**: la pérdida que solo se supera en el 5% de los escenarios.
- **CVaR 95%**: la pérdida promedio dentro de ese 5% de peores escenarios. Es el tope de riesgo de los planes.
- **Frontera**: los repartos que no se pueden mejorar en rendimiento esperado sin sumar riesgo.
- **Inmunizar**: elegir una letra que vence en el horizonte para que su resultado en pesos quede fijo.
- **CCL de equilibrio**: el dólar a partir del cual quedarse en pesos rinde menos que pasarse a dólares hoy.
- **Evidencia débil**: la prueba histórica tiene pocos datos o cubre cambios de régimen; tomala con cuidado.
