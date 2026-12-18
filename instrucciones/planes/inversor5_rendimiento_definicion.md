# Inversor 5 · Rendimiento: auditoría completa y definición de mejoras

**Fecha:** 17/12/2026 · **Estado:** propuesta para aprobar (nada de esto está construido, salvo el arreglo H1)
**Base de los números:** corrida #2 del entorno de desarrollo (`%TEMP%\inversor-dev`), 17/12/2026, perfil de
**ejemplo** (`codigo/config/perfil.json`, `es_ejemplo: true`), aporte de $ 2.500.000, objetivo "Crecer a largo plazo".
Los scripts que reproducen cada número están al final (§12).

> Esto define cómo calcula el sistema; no es asesoramiento financiero personalizado. Un rendimiento esperado es un
> promedio de escenarios, no una promesa: el mismo reparto que hoy espera ~7 % puede perder un 27 % en 1 de cada
> 20 escenarios.

---

## 0. Resumen para el comité

La pantalla "Decidir hoy" mostraba **0,1 %** de rendimiento esperado para el reparto de largo plazo. No era el
mercado: eran errores y supuestos demasiado conservadores, apilados. Corrigiéndolos uno por uno, con los mismos
datos y el mismo reparto:

| Paso | Rinde esperado (US$, 12 meses) | Qué cambia |
|---|---|---|
| Hoy | **0,10 %** | — |
| 1. Caución bien leída (H1, ya arreglado) | 2,91 % | La liquidez pasa de −22,9 % a −4,2 % en US$ |
| 2. Bonos con cobros reinvertidos a su TIR (H5) | 3,74 % | GD29 4,6 → 7,2 %; AL30 7,7 → 10,6 % |
| 3. Costos repartidos en 5 años de tenencia (H6) | 4,56 % | Cada clase recupera 0,96 pp |
| 4. Prima de acciones con fuente: 4,62 % (H4) | **6,87 %** | Acciones 4,0 → 8,7 % |
| Contrapeso: riesgo de impago argentino más realista (H14) | ~5,3 % | Ver H14: es la duda más grande |
| Decisión tuya: reserva en US$ y no en pesos (H9) | ~8,1 % | La liquidez pasa de −4,2 % a +4,3 % |

Referencias del propio sistema para el mismo reparto: la prueba histórica (2008–2026) dio **9,9 % anual** y la
proyección Monte Carlo a 10 años da una mediana de **8,15 % anual**. Hoy el sistema tiene **tres modelos de
rendimiento que no coinciden** (H7). El centro de esta propuesta es que haya **uno solo**, con cada número
citado, y que el reparto de largo plazo se **optimice** para rendir lo máximo dentro del riesgo que elijas, en vez de
quedar fijo (H8).

---

## 1. Qué queremos y qué no

**Intención.** Que Inversor busque el mayor rendimiento esperado en dólares que permita el riesgo que la persona
eligió, con números que un inversor profesional pueda auditar. Hoy el sistema es tan prudente que subestima todo y
termina recomendando un reparto cuyo "rinde esperado" no refleja ni su propia historia.

**Objetivos**
- Un único juego de supuestos de mercado por corrida (rendimiento esperado por clase y por instrumento), cada uno
  con fuente, fecha y fórmula, que usen todos: planes, escenarios, Monte Carlo, "Decidir hoy" y la IA.
- Optimizar el reparto de largo plazo: máximo rendimiento esperado sujeto a un tope de pérdida en escenarios malos
  (CVaR 95 %) y a los límites del perfil.
- Mostrar el rendimiento con moneda, plazo y rango, y para el largo plazo, anualizado a varios años.
- Que ningún dato faltante se convierta en un número silenciosamente pesimista u optimista.

**No objetivos**
- No predecir el mercado ni hacer market timing. Las reglas tácticas siguen pasando por la prueba histórica (hoy
  `tendencia` y `momentum_sectores` la reprueban y quedan apagadas, como corresponde).
- No conectar con brokers ni enviar órdenes.
- No reemplazar la decisión de la persona: el sistema propone, la persona aprueba.

**Antiobjetivos** (aunque "funcione", sería un fracaso)
- Subir el número inventando supuestos o eligiendo la fuente más optimista.
- "Maximizar" sacando los límites de riesgo: un reparto 100 % en tecnología rinde más en promedio y puede perder la
  mitad.
- Que la IA decida pesos. Sigue la regla: el código calcula y pone los límites, la IA explica.
- Apalancamiento, venta en corto o derivados.

---

## 2. Cómo calcula hoy (mapa)

| Pantalla / resultado | Modelo | Rendimiento de acciones que supone |
|---|---|---|
| "Decidir hoy" · Rinde esperado y escenario muy malo | Escenarios a 12 meses del paquete de planes, centrados en un esperado por clase (`dominio/planes/escenarios_plan.py`, `dominio/riesgo/escenarios.py`) | Tasa del Tesoro − costos (3,1 %): sin prima porque `prima_acciones` está en `null` |
| Planes 3 y 6 meses (frontera y tope) | Los mismos escenarios a 3 y 6 meses | Igual: 3 meses → −0,15 %; 6 meses → +0,9 % |
| Proyección a 10 años | Monte Carlo con remuestreo de la historia real desde 2007 (`dominio/proyecciones/simulacion.py`) | El promedio histórico (alto: 2008–2026 fue muy bueno para EE. UU.) |
| Prueba histórica | Backtest mensual 2008–2026 | Lo que pasó |

El reparto de largo plazo **no se optimiza**: son los pesos fijos del perfil (35/10/5/5/30/15). Solo los planes de 3
y 6 meses recorren una frontera rendimiento–riesgo.

Rendimiento esperado por clase a 12 meses, hoy (US$):

| Clase | Peso | Esperado | Fórmula actual |
|---|---|---|---|
| Mercado amplio, tecnología, energía | 50 % | 3,1 % | tasa del Tesoro 4,3 % − costos 1,2 % |
| Oro | 5 % | 3,1 % | ídem |
| Bonos en dólares | 30 % | 6,1 % | rendimiento de tenencia − impago esperado 1,8 % − costos 1,2 % |
| Liquidez (caución en pesos) | 15 % | −22,9 % | caución 0,22 % anual (¡error!) convertida a US$ con 3 escenarios del dólar |

---

## 3. Auditoría: hallazgos

Gravedad: **A** cambia la recomendación · **M** sesga números · **B** calidad o claridad.

| # | Gravedad | Hallazgo | Evidencia | Estado |
|---|---|---|---|---|
| H1 | A | La tasa de caución se dividía por 100 dos veces: BYMA ahora la informa como fracción (0,22) y el código suponía porcentaje (22,0). La caución rendía 0,22 % anual. | Foto `caucion` de la corrida: `[[1, 0.22], …]`; `pesos_desde_datos` hacía `t / 100` | **Arreglado** con prueba (`tests/unidad/test_tasa_caucion.py`), sin commit |
| H2 | A | Las letras del Tesoro no se descargan: ArgentinaDatos devuelve un objeto y el validador espera una lista. La clase "pesos" queda vacía y todo va a caución. | Fuente "Letras" `ok: false`, "Input should be a valid list" | Pendiente |
| H3 | A | CER, banda inferior y banda superior del BCRA piden datos **desde 2027** (después del último dato guardado, que ya es futuro porque la banda se publica por adelantado) y reciben HTTP 400. La banda queda vieja y los escenarios del dólar usan un techo desactualizado. | `…/monetarias/1188?desde=2027-01-19` → 400 | Pendiente |
| H4 | A | `prima_acciones` en `null`: sin fuente, las acciones rinden solo la tasa del Tesoro menos costos. El optimizador ve acciones casi iguales a una letra y no les asigna valor. | `codigo/config/planes.json`; aviso "Falta la prima de las acciones con fuente" | Definir fuente (§4.2) |
| H5 | M | Rendimiento de bonos: los cupones y amortizaciones cobrados en el año se suponen quietos al 0 %. En bonos que amortizan mucho (AL30, GD29) resta 2,7–2,9 pp contra su TIR. | `hpr()` en `dominio/renta_fija/rendimiento.py`. AL30: TIR 13,61 %, rendimiento calculado 10,72 % | Pendiente |
| H6 | M | Costos de compra y venta (1,2 % ida y vuelta, el del perfil × 2, sin fuente propia) se descuentan **enteros en cada horizonte**. A 3 meses se comen toda la tasa del Tesoro (1,1 %): la mejor cartera de la frontera de 3 meses espera −0,3 %. | Frontera moderado/3: máximo esperado −0,33 % | Pendiente |
| H7 | A | Tres modelos de rendimiento incoherentes para el mismo reparto: 0,1 % (escenarios), 8,15 % (Monte Carlo), 9,9 % (historia). | §2 | Pendiente: es el corazón de la propuesta |
| H8 | A | El reparto de largo plazo es fijo y no se optimiza; no hay forma de "rendir más dentro de mi riesgo". | `contexto_decision.py` usa `perfil.asignacion` | Pendiente |
| H9 | M | La reserva de liquidez (15 %) está en pesos. Medida en dólares espera −4,2 % aun con la caución bien leída, porque el modelo del dólar supone 60 % "acompaña la inflación", 30 % "va al techo de la banda" y 10 % "salto de 30 %". | `perfil.proyecciones.escenarios_pesos` | Decisión tuya (D4) |
| H10 | B | La corrida de desarrollo usó el perfil de **ejemplo**. En la app instalada se usa el tuyo (`software/datos/`, que no leí). Los números finales dependen de tu perfil real. | `"es_ejemplo": true` | Verificar en la app |
| H11 | B | El beta de cada acción se calcula pero no se guarda en las expectativas del paquete: no se puede auditar después. | `paquete.expectativas` sin `beta` | Pendiente |
| H12 | A | La tarjeta "Rinde esperado" no dice moneda ni plazo. Para "Crecer a largo plazo" muestra un número a 12 meses, cuando lo relevante es el anual de varios años con los aportes. | `FilaKpiDecision.tsx` | Pendiente |
| H13 | B | Saltos sospechosos de precio solo generan aviso (NVDA +31 % el 23/11). Si es un error de la fuente, contamina betas e historia. | Aviso de la corrida | Pendiente |
| H14 | A | Riesgo de impago de bonos argentinos: 3 % anual con recupero 40 % es un supuesto del perfil **sin fuente**. Argentina tuvo eventos de default en 2001, 2014 y 2020 (3 en ~25 años, ~12 % anual por frecuencia). El spread de AL30 (9,2 % sobre el Tesoro) implica bastante más que 1,8 % de pérdida esperada. Con 12 %, los bonos bajan ~5,4 pp y el total baja ~1,6 pp. | `perfil.proyecciones.probabilidad_default_anual_pct: 3` | Decisión tuya (D2) |
| H15 | B | El Monte Carlo trata el impago como un único evento por camino y después vuelve a pagar la TIR completa sobre el mismo peso. | `simular()` | Se resuelve con §4.4 |

---

## 4. Definición

### 4.1 El comité (quién decide qué, dentro del código)

Inspirado en cómo trabaja un equipo de inversión real. Cada rol es un módulo con un contrato, no una persona ni una IA.

| Rol | Responde | Módulo | Entrega |
|---|---|---|---|
| Datos | ¿El dato es correcto y fresco? | `adaptadores/fuentes/` + controles de calidad | Fotos y series validadas, con fecha y fuente |
| Estratega (supuestos de mercado) | ¿Cuánto se espera que rinda cada clase? | **nuevo** `dominio/supuestos/` | Tabla única de rendimientos esperados con procedencia (§4.2) |
| Renta fija | ¿Cuánto rinde cada bono y cuánto puede perder? | `dominio/renta_fija/` | Rendimiento esperado = TIR − pérdida esperada − costo (§4.3) |
| Riesgo | ¿Cuánto se puede perder en escenarios malos? | `dominio/riesgo/` | Escenarios centrados en los supuestos, CVaR 95 % (§4.4) |
| Asignación (CIO) | ¿Qué reparto rinde más dentro del riesgo elegido? | `dominio/planes/` extendido al largo plazo | Reparto óptimo y frontera (§4.5) |
| Operaciones | ¿Cuánto cuesta y qué se compra? | `dominio/costos`, `motor/compras` | Órdenes con costo por broker |
| IA | ¿Cómo se explica? ¿Qué ajuste dentro de las bandas? | `aplicacion/analisis_ia.py` | Texto y propuestas que el código valida |

### 4.2 Supuestos de mercado únicos (el "estratega")

Una tabla por corrida, guardada en el paquete (`paquete.supuestos`), inmutable y con procedencia por número. Todo lo
demás la lee; nadie calcula rendimientos esperados por su cuenta.

Fórmulas, en dólares, para un horizonte de `h` meses:

| Clase | Esperado | Fuente de cada término |
|---|---|---|
| Acciones y ETF (SPY, VEA, QQQ, XLE, CEDEAR) | `rf(h) + β · PRA · h/12 − costo(h)` | `rf`: letra del Tesoro de EE. UU. a 3 meses (Yahoo `^IRX`). `β`: semanal de 3 años contra SPY, ajustado a 1 (ya existe). `PRA`: prima de riesgo de acciones, ver abajo |
| Oro | `rf(h) − costo(h)` | No genera flujos: sin prima (se mantiene) |
| Bonos en dólares | `TIR · h/12 − pérdida_esperada(h) − costo(h)` (equivale a reinvertir cobros a la TIR) | TIR: precio de data912 y cronograma verificado. Pérdida: `prob_impago × (1 − recupero)`, con fuente (D2) |
| Letras y caución en pesos | carry en pesos convertido a US$ con los escenarios del dólar | ArgentinaDatos (letras), BYMA (caución), BCRA (banda, REM) |
| Dólares en efectivo | `−costo` | — |
| Cripto, acciones argentinas | Solo si el perfil las habilita; misma fórmula que acciones, con β propio | — |

**Prima de riesgo de acciones (PRA).** Propuesta: la prima implícita del S&P 500 que publica Aswath Damodaran (NYU
Stern) cada mes. Al 1/12/2026 la página informa **4,62 %** ("Trailing 12 month, with adjusted payout") con tasa del
Tesoro de 4,96 %. Otras medidas del mismo día: 3,97 % (cash yield), 6,08 % (promedio 10 años), 3,58 % (net cash
yield), 3,55 % (ganancias normalizadas). Fuente: <https://pages.stern.nyu.edu/~adamodar/New_Home_Page/home.htm>;
historia mensual en `ERPbymonth.xlsx` del mismo sitio.
- Se carga en `planes.json` con valor, fuente, medida y fecha. Si tiene más de 45 días, aviso. Si falta, el sistema
  hace lo de hoy (sin prima) **y lo dice en la tarjeta**, no solo en un aviso.
- Qué medida usar es D1. La propuesta es la primera ("adjusted payout"), que es la que Damodaran pone primero y está
  en el medio del rango.

**Costos por horizonte (H6).** `costo(h) = costo_ida_y_vuelta × min(1, h / tenencia_esperada)`. Con tenencia esperada
de 60 meses (D3), un plan a 12 meses carga 1/5 del costo. Para los planes de 3 y 6 meses, donde de verdad se entra y
se sale, la tenencia es el propio horizonte y el costo va entero. Los costos siguen saliendo del broker elegido
cuando hay uno; el 0,6 % del perfil es el respaldo.

### 4.3 Renta fija

- **H5:** el rendimiento de tenencia reinvierte los cobros del período a la TIR del bono (convención de mercado). El
  esperado a 12 meses queda ≈ TIR − pérdida esperada − costo.
- **H14:** la probabilidad de impago y el recupero dejan de ser supuestos sueltos del perfil. Fuente propuesta: un
  estudio publicado de impagos soberanos por calificación (por ejemplo, el anual de Moody's o S&P) para la
  calificación vigente de Argentina, con fecha. Mientras no haya fuente, se usa el valor del perfil y la tarjeta lo
  marca como supuesto. Se muestra siempre la sensibilidad: "si el impago fuera X %, rendiría Y".
- La ley (NY o local) sigue en los límites (`max_deuda_tesoro_ar`, `al_menos_uno_ley_ny`).

### 4.4 Riesgo y escenarios

- Los escenarios (ventanas reales desde 2013 + episodios de estrés + impago) **ya se centran** en el esperado de
  cada clase (`centrar()` en `dominio/riesgo/escenarios.py`). Al corregir el esperado (§4.2) se corrigen solos el
  rango p10–p90 y el CVaR, sin tocar su forma.
- **El Monte Carlo a 10 años se centra igual:** se remuestrean los desvíos de la historia, pero alrededor del esperado
  de §4.2 y no del promedio histórico. Así la proyección, "Decidir hoy" y los planes dicen lo mismo (H7). El impago
  pasa a reducir el peso en bonos desde ese mes (H15).
- Medida de riesgo: CVaR 95 % ("en 1 de cada 20 escenarios podrías perder hasta…"), como hoy.

### 4.5 Asignación: maximizar dentro del riesgo elegido (el "CIO")

Se extiende al largo plazo la maquinaria que ya existe para los planes de 3 y 6 meses (`dominio/planes/`: grilla,
frontera, tope, robustez):

```
maximizar   E[r(w)]                          rendimiento esperado en US$, horizonte 12 meses
sujeto a    CVaR95(w) ≤ tope                 elegido por la persona (D5)
            límites del perfil               por clase, instrumento, tema, Argentina, liquidez mínima
            w ≥ 0, Σw = 100 %                sin apalancamiento ni cortos
```

- **Robustez:** entre las carteras que rinden hasta `robustez_pp` (0,25 pp) menos que la mejor, se elige la más
  diversificada. Ya existe para 3/6 meses: evita que un supuesto un poco más alto concentre todo.
- **Ancla:** el reparto del perfil sigue siendo el punto de partida y la referencia: la pantalla muestra "tu reparto"
  contra "el óptimo para tu riesgo", con la diferencia en pp de rendimiento y de CVaR.
- **Topes predefinidos (D5):** Prudente = CVaR del 50 % S&P 500 + 50 % letra del Tesoro (hoy 12,2 % a 12 meses);
  Más riesgo = CVaR del 100 % S&P 500 (hoy 28,7 %); Moderado = el punto medio.
- **Reglas tácticas:** siguen siendo inclinaciones de hasta ±2 pp anuales y solo si aprueban la prueba histórica.
- **IA:** puede proponer ajustes dentro de las bandas; cada ajuste se recalcula y se rechaza si viola el tope o un
  límite (sin cambios a la regla actual).

### 4.6 Pantalla

- Tarjeta "Rinde esperado": **"Rinde esperado en US$ · anual"**. Debajo: "Entre p10 y p90 en 8 de cada 10 escenarios
  a 12 meses". Si falta la prima: "Sin prima de acciones con fuente: puede estar subestimado".
- "Crecer a largo plazo" muestra además el anualizado de la proyección a 5 y 10 años con tus aportes (mismo
  modelo, H7), y lo aportado contra la mediana.
- Selector de moneda (ya existe): en "ARS" mostrar el esperado nominal en pesos con el escenario del dólar.
- Junto al reparto óptimo: "Tu reparto: X % · Óptimo para tu riesgo: Y % · Diferencia de riesgo: Z pp".
- Al pasar el mouse sobre cada número: fórmula y fuente (la procedencia ya viaja; falta mostrarla completa).

### 4.7 Datos

- **H2:** el validador de letras acepta el formato nuevo de ArgentinaDatos (objeto con `fechaActualizacion` y la
  lista adentro) y el viejo. Prueba de contrato con los dos.
- **H3:** si el último dato guardado de una serie es posterior a hoy, el pedido incremental arranca desde hoy (o se
  saltea si ya hay datos hasta hoy). Prueba con banda publicada por adelantado.
- **H13:** salto diario de más de 25 % en un ETF o acción grande: se contrasta con una segunda fuente y, si no
  coincide, se descarta ese dato con aviso.
- **H1:** cualquier tasa que pueda venir en % o en fracción se normaliza en un solo lugar y se prueba con los dos
  formatos (ya hecho para caución; revisar plazo fijo, BADLAR, TAMAR, letras).

---

## 5. Caminos posibles

| Camino | Qué es | A favor | En contra |
|---|---|---|---|
| A. Solo arreglos | H1–H3, H5, H6, H12 y cargar la prima | Rápido (~1 etapa). El número pasa a ~5–7 % | Siguen tres modelos distintos y el reparto de largo plazo no se optimiza: no "maximiza" |
| **B. Arreglos + supuestos únicos + optimizar el largo plazo** | Todo §4 | Un solo número coherente en todas las pantallas; el sistema busca el máximo dentro de tu riesgo; auditable | 4 etapas; cambia el golden y los vectores de paridad (con autorización) |
| C. Maximizar sin tope de riesgo | Elegir la clase de mayor esperado | El número más alto | Concentra en una clase (por ejemplo, tecnología o bonos argentinos). Contradice las reglas del proyecto. Descartado |

**Recomendación: B.** Es la única que cumple "maximizar ganancias" y "que los números tengan sentido" sin romper los
límites de riesgo.

---

## 6. Etapas (si aprobás B)

Ramas `v5/gNN-...`, pruebas primero, `scripts\verificar.ps1` en verde en cada una, sin unir a `main` sin vos.

| Etapa | Contenido | Hallazgos | Cómo se verifica |
|---|---|---|---|
| G1 · Datos | Letras, BCRA desde fecha futura, normalización de tasas, saltos de precio. Commit de H1 | H1, H2, H3, H13 | Pruebas de contrato con los formatos nuevos; corrida de desarrollo con letras y banda al día |
| G2 · Supuestos únicos | `dominio/supuestos/`, prima con fuente, costos por horizonte, bonos con reinversión, impago con fuente o marcado, beta guardado. Escenarios y Monte Carlo centrados en la tabla | H4, H5, H6, H7, H11, H14, H15 | La escalera de §0 reproducida en una prueba; Monte Carlo, escenarios y "Decidir hoy" coinciden en ±0,1 pp |
| G3 · Optimizador de largo plazo | Frontera a 12 meses, topes Prudente/Moderado/Más riesgo, robustez, reparto óptimo contra reparto del perfil. Prueba histórica fuera de muestra del optimizador contra el reparto fijo y contra 60/40 | H8 | Mismo resultado con mismas entradas; la prueba histórica fuera de muestra se informa tal cual, sin ajustar parámetros |
| G4 · Pantalla | Tarjetas con moneda y plazo, largo plazo anualizado, tu reparto contra el óptimo, procedencia visible | H12 | Vitest, Playwright y capturas revisadas |

El golden y los 3.000 vectores de paridad Python ↔ TypeScript van a cambiar en G2 y G3. La regla es actualizarlos
solo en esas etapas, con el motivo escrito en el commit.

---

## 7. Decisiones tuyas

| # | Decisión | Propuesta | Por qué importa |
|---|---|---|---|
| D1 | Fuente y medida de la prima de acciones | Damodaran, implícita mensual "Trailing 12 month, with adjusted payout" (4,62 % al 1/12/2026) | Es el término que más mueve el resultado: ±1 pp de prima ≈ ±0,5 pp del total |
| D2 | Probabilidad de impago argentina | Estudio de impagos soberanos por calificación, con fecha. Mientras tanto, mostrar 3 % y 12 % lado a lado | Con 3 % los bonos parecen la mejor clase; con 12 %, de las peores. Define cuánto pone el optimizador en Argentina |
| D3 | Tenencia esperada para repartir costos | 60 meses en largo plazo | 1,2 % entero o 0,24 % por año cambia ~1 pp |
| D4 | Moneda de la reserva de liquidez | Mantener pesos solo para lo que se gasta en pesos; el resto de la reserva en un instrumento en dólares de corto plazo disponible en tu broker | En pesos espera −4,2 % en US$; en dólares, ~+4,3 % |
| D5 | Tope de riesgo por defecto | Moderado (entre 50/50 y 100 % S&P 500) | Es el "hasta dónde" del maximizar |
| D6 | ¿Optimizar o mantener el reparto del perfil? | Mostrar los dos; aprobás uno | Si preferís tu reparto fijo, el sistema igual te dice cuánto rendimiento dejás |

---

## 8. Riesgos de esta propuesta

- **Supuestos más altos, más confianza que la debida.** Una prima o un impago mal elegidos mueven todo. Por eso cada
  número muestra su fuente y su sensibilidad, y el CVaR se muestra al lado del esperado, siempre.
- **El optimizador concentra en lo que mejor rinde en el modelo.** Lo frenan los límites del perfil, el tope de CVaR
  y la regla de robustez. La prueba histórica fuera de muestra de G3 dice si sirvió en el pasado.
- **La historia 2008–2026 fue excepcional para EE. UU.** Por eso el esperado sale de la prima implícita de hoy y no
  del promedio histórico.

---

## 9. Lo que queda para quien construya

- Nombres internos, forma exacta de `paquete.supuestos` y migración (si hace falta guardar la tabla aparte).
- Grilla del optimizador a 12 meses (reutilizar `planes.json → grilla`).
- Umbral de antigüedad de la prima (propuesta: 45 días) y de salto de precio (propuesta: 25 %).
- Textos finales de pantalla, siguiendo `interfaz/src/textos/`.

---

## 10. Arreglo ya hecho (sin commit)

- `codigo/inversor/dominio/pesos/calculos.py`: la TNA de caución se normaliza (porcentaje o fracción; con mediana
  menor a 2 se toma como fracción).
- `codigo/tests/unidad/test_tasa_caucion.py`: 3 casos (porcentaje, fracción, tasas de 110 % en porcentaje).
- 774 pruebas de Python en verde.

---

## 11. Glosario corto

- **Rendimiento esperado:** promedio ponderado de los escenarios, en dólares, al horizonte.
- **CVaR 95 %:** pérdida promedio del peor 5 % de los escenarios.
- **Prima de riesgo de acciones:** lo que se espera que las acciones rindan por encima de la tasa sin riesgo.
- **TIR:** tasa que iguala el precio del bono con sus pagos futuros.
- **Frontera:** carteras que rinden lo máximo para cada nivel de riesgo.

---

## 12. Cómo se reprodujeron los números

Scripts de solo lectura sobre la base de desarrollo (no tocan `software/datos/` ni `%APPDATA%\Inversor\`):
- Rendimiento por clase y total: lectura de `paquetes_plan` (último) y `corridas` id 2.
- Escalera de §0: las mismas fórmulas del sistema (`rendimiento_caucion`, `perdida_esperada`, `precio_desde_tir`,
  flujos de `config/bonos.json`), cambiando un supuesto por vez. Beta = 1 para las acciones porque el paquete no lo
  guarda (H11).
- Prima de Damodaran: página consultada el 17/12/2026.
