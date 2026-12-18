# Inversor 5 · Documento estructural: qué está mal y qué hay que cambiar

> **Para quién:** quien vaya a programar Inversor 5, y la persona que lo usa.
> **Qué es:** la auditoría completa de los cálculos a 3, 6 y 12 meses y a largo plazo, de "Guardar plan" y del
> design system, recalculada con los datos reales de la base. Termina en la lista de cambios por módulo, las etapas
> y las pruebas que tienen que pasar.
> **Reemplaza** las secciones 4–6 de `inversor5_rendimiento_definicion.md`. Los hallazgos H1–H15 de ese documento
> siguen valiendo y acá se citan por su número. Este documento agrega H16–H30 y define el cambio de fondo.
> **Fecha de los datos:** corrida #2 de desarrollo, 17/12/2026 (perfil de **ejemplo**, no el de la persona).
> **Aviso:** describe cómo calcula un programa. No es asesoramiento financiero personalizado.

---

## 0. En una página

**La premisa de Inversor**, en palabras de la persona: *dar siempre el mejor cálculo posible para que la inversión
tenga un retorno positivo que le gane a la inflación del país mes a mes*.

**Lo que encontramos, en orden de gravedad:**

1. **El sistema optimiza otra cosa.** Todos los planes miden y maximizan el rendimiento **en dólares**. La premisa
   está **en pesos, contra la inflación del INDEC**. Ningún número de la pantalla responde "¿le gano a la
   inflación?" (H16).
2. **El modelo del dólar exagera la devaluación a corto plazo.** A 3 meses supone que el CCL sube en promedio
   **11,5 %** (equivale a ~55 % anual), con una inflación esperada (REM) de 23,5 % anual. Por eso, a 3 meses todo lo
   que está en pesos "pierde" 6 % en dólares, y el optimizador nunca elige el carry en pesos (H17).
3. **A 3 y 6 meses los costos se comen todo.** Se descuenta 1,2 % ida y vuelta en cada plazo y no hay prima de las
   acciones. Las acciones esperan −0,15 % a 3 meses. El optimizador termina eligiendo **"dólares quietos"** (65 %
   del plan moderado a 3 meses), el activo que en pesos reales perdió 1,7 % por año desde 2014 y 21,7 % por año
   desde 2024 (H4, H6, H18).
4. **Los planes de hoy esperan perder plata.** Con el arreglo de la caución aplicado: moderado 3 m **−1,0 %**,
   alto 3 m −0,4 %, moderado 6 m −0,2 %, alto 6 m +1,0 % (en US$) (§3.2).
5. **El modelo está demasiado seguro de sí mismo.** En la prueba histórica, el rango del 10 al 90 % acertó entre
   49 % y 54 % de las veces, cuando tendría que acertar 80 %. Y los planes no le ganaron a su referencia (38–53 %
   de las veces) (H19).
6. **Hay cuatro modelos de rendimiento que no coinciden** para el mismo reparto: escenarios de 12 meses (0,1 % antes
   del arreglo), Monte Carlo (8,15 % anual), prueba histórica (9,9 % anual) y frontera de 3/6 meses (H7).
7. **No existe el instrumento que mejor encaja con la premisa.** Los bonos CER (capital ajustado por inflación) ya
   se descargan desde la Fase 7, pero no son una clase del planificador. La clase "pesos" queda vacía porque la
   fuente de letras falla (H2, H20).
8. **"Guardar plan" no se entiende porque mezcla tres cosas:**
   - los planes que el sistema guarda solo en cada corrida (8 de las 9 filas de la base de desarrollo);
   - un botón que guarda con un monto propio (500.000 por defecto), distinto del de "Decidir hoy";
   - una aprobación aparte en "Decidir hoy".

   El seguimiento que justificaría todo eso (motivos de revisión y acierto del sistema) se calcula, pero **la
   pantalla no lo muestra** (H24–H27).
9. **El design system está aplicado en lo grueso** (tokens, oscuro por defecto, sin negritas ni mayúsculas, sin
   colores fijos). Falla en los detalles:
   - 112 espaciados fuera de la grilla;
   - texto de 11 px;
   - 32 "Sin dato" como texto plano;
   - gráficos sin crosshair ni "Ver como tabla";
   - etiquetas duplicadas fuera de `etiquetas.ts`;
   - fuentes no incluidas;
   - un KPI sin moneda ni plazo (§6).

**Lo que dice la historia sobre la premisa (§2, recalculado mes a mes desde 2014):**

| | Rendimiento real anual (pesos, sobre la inflación) | Meses que le ganó a la inflación | Ventanas de 12 meses que le ganó |
|---|---|---|---|
| CEDEAR de SPY (al CCL) | **+11,2 %** | 51 % | 64 % |
| Reparto del perfil de ejemplo | +5,8 % | 50 % | 60 % |
| 50 % SPY + 50 % caución | +4,3 % | 52 % | 60 % |
| Dólar CCL quieto | −1,7 % | 40 % | 37 % |
| Plazo fijo a 30 días | −5,8 % | 43 % | 30 % |

Conclusión del comité: **ningún activo le gana a la inflación todos los meses.** El mejor llega a ~53 % de los
meses. "Mes a mes" no puede ser una promesa. Lo que sí se puede medir y maximizar es:
- (a) el rendimiento **real** esperado en pesos;
- (b) la **probabilidad de terminar por encima de la inflación** al final de cada plazo;
- (c) el **seguimiento mensual** de cuánto se le ganó o perdió a la inflación acumulada.

La propuesta cambia la moneda de medida y el objetivo del motor a eso, sin prometer lo imposible.

**La propuesta en una frase:** un solo motor de escenarios en **pesos reales**, con supuestos citados y escalados
por plazo, que elige entre más instrumentos (CER, LECAP, caución, bonos en dólares, CEDEAR) el reparto con **mayor
rendimiento real esperado** sin pasar un tope de pérdida y con una probabilidad mínima de ganarle a la inflación.
Se usa igual a 3, 6, 12 meses y a largo plazo, y "Mi plan" es lo que la persona aprueba y el sistema sigue mes a
mes contra el INDEC.

---

## 1. El comité: quién mira qué

Así se reparte el trabajo dentro del código (cada rol es un módulo con pruebas, no una persona):

| Rol | Pregunta que responde | Módulo |
|---|---|---|
| **Economista** | ¿Cuánta inflación y cuánto dólar esperamos, y con qué fuente? | `dominio/supuestos/macro.py` (nuevo) |
| **Estratega** | ¿Cuánto espera rendir cada clase en pesos reales a cada plazo? | `dominio/supuestos/expectativas.py` (unifica `escenarios_plan.esperado_instrumento` y `proyecciones/expectativas.py`) |
| **Riesgo** | ¿Qué tan mal puede salir, y el modelo acierta sus rangos? | `dominio/riesgo/escenarios.py` (un solo generador) + `calibracion.py` |
| **CIO** | ¿Qué reparto rinde más dentro del riesgo elegido? | `dominio/planes/optimizador.py` (uno para todos los plazos) |
| **Operaciones** | ¿Qué compro, cuánto cuesta y cuándo reviso? | `dominio/planes/ordenes.py` + `seguimiento.py` |
| **Auditor** | ¿Cada número tiene fuente, fecha y prueba histórica? | `procedencia` + `scripts/verificar.ps1` |
| **La IA** | Explica, no decide (regla de `AGENTS.md`) | sin cambios |

---

## 2. La premisa medida contra la historia

**Método** (script reproducible en §11):
- Rendimientos de fin de mes a fin de mes, en pesos.
- Inflación mensual del INDEC (`bcra:inflacion_mensual`).
- Real = (1 + r) / (1 + inflación) − 1.
- CEDEAR = precio en dólares × CCL.
- Caución ≈ BADLAR, porque no hay historia diaria de caución.
- Bonos reales con cupones cobrados.
- Cada estrategia se definió **antes** de mirar resultados; no se ajustó ningún parámetro.

### 2.1 Enero 2014 – noviembre 2026 (155 meses)

| Estrategia | Real anual | Gana el mes | Gana a 12 m | Peor 12 m | Peor mes | Caída máx. |
|---|---|---|---|---|---|---|
| CEDEAR de SPY al CCL | **11,2 %** | 51 % | 64 % | −37,4 % | −24,0 % | −55,6 % |
| Perfil de ejemplo (bonos ≈ EMB) + reserva en US$ | 5,9 % | 47 % | 59 % | −42,8 % | −23,6 % | −58,5 % |
| Perfil de ejemplo (bonos ≈ EMB) + reserva en caución | 5,8 % | 50 % | 60 % | −39,2 % | −20,6 % | −55,4 % |
| 50 % SPY + 50 % caución | 4,3 % | 52 % | 60 % | −33,4 % | −12,9 % | −47,9 % |
| Letra del Tesoro de EE. UU. al CCL | −0,2 % | 41 % | 41 % | −51,0 % | −24,6 % | −63,7 % |
| Dólar CCL quieto | −1,7 % | 40 % | 37 % | −53,5 % | −24,9 % | −69,5 % |
| Regla "pesos si la tasa supera la última inflación conocida; si no, SPY" | −3,3 % | 53 % | 50 % | −42,0 % | −24,0 % | −70,2 % |
| Caución (BADLAR) | −4,8 % | 44 % | 35 % | −33,6 % | −11,5 % | −53,5 % |
| Plazo fijo a 30 días | −5,8 % | 43 % | 30 % | −34,3 % | −11,7 % | −57,9 % |

### 2.2 Octubre 2021 – noviembre 2026 (62 meses, con bonos AL30/GD30 reales)

| Estrategia | Real anual | Gana el mes | Gana a 12 m | Peor 12 m | Caída máx. |
|---|---|---|---|---|---|
| Bonos AL30/GD30 | 0,0 % | 48 % | 73 % | −50,6 % | −53,9 % |
| Perfil de ejemplo + reserva en caución | −2,7 % | 44 % | 49 % | −30,8 % | −39,8 % |
| CEDEAR de SPY | −5,5 % | 44 % | 43 % | −37,4 % | −55,6 % |
| Plazo fijo | −10,8 % | 31 % | 27 % | −34,3 % | −46,7 % |
| Dólar CCL quieto | −15,9 % | 37 % | 14 % | −53,5 % | −68,3 % |

### 2.3 Enero 2024 – noviembre 2026 (35 meses, régimen actual)

| Estrategia | Real anual | Gana el mes | Gana a 12 m | Peor 12 m | Caída máx. |
|---|---|---|---|---|---|
| Bonos AL30/GD30 | **4,6 %** | 49 % | 83 % | −14,7 % | −15,9 % |
| Perfil de ejemplo + reserva en caución | −2,9 % | 43 % | 54 % | −22,4 % | −28,4 % |
| Caución (BADLAR) | −5,4 % | 40 % | 62 % | −18,1 % | −19,7 % |
| Plazo fijo | −6,3 % | 37 % | 58 % | −18,8 % | −20,4 % |
| CEDEAR de SPY | −8,1 % | 40 % | 46 % | −34,8 % | −44,8 % |
| Dólar CCL quieto | −21,7 % | 31 % | 4 % | −48,3 % | −56,4 % |

### 2.4 Qué aprende el comité

1. **"Mes a mes" no se puede garantizar con ningún activo.** El techo histórico es ~50 % de los meses. La meta
   honesta es ganarle a la inflación **acumulada** de cada plazo y mostrar el mes a mes como seguimiento, no como
   promesa.
2. **El tipo de cambio real manda.**
   - Desde 2021 el peso se apreció en términos reales: el CCL quieto perdió 15,9 % real por año. Todo lo dolarizado
     sufrió en pesos, y el S&P 500 también.
   - En 14 años, en cambio, lo dolarizado con rendimiento (SPY) le ganó con amplitud a todo lo que estuvo en pesos.
   - Un modelo que suponga siempre devaluación, como el de hoy (H17), o siempre apreciación, se equivoca de
     régimen. Hace falta modelar el **tipo de cambio real con reversión** y escenarios de los dos lados.
3. **El carry en pesos sin cobertura de inflación perdió** contra la inflación en los tres períodos: el plazo fijo
   y la caución (BADLAR) tuvieron tasa real negativa. El instrumento que **por contrato** sigue a la inflación es el
   **bono CER**, que hoy no está en el planificador (H20).
4. **La regla simple de "carry si la tasa supera la inflación conocida" no aprueba**: rindió −3,3 % real por año. Se
   registra y no se usa (regla de `AGENTS.md`: solo se usa lo que aprueba la prueba).
5. **Diversificar entre dólar con rendimiento y pesos con cobertura** recorta las caídas. 50/50 SPY y caución tuvo
   una caída máxima de −47,9 % contra −55,6 % de SPY solo, con más meses ganados. El optimizador tiene que poder
   ver esa combinación en la misma moneda.

---

## 3. Los cálculos de hoy, plazo por plazo

### 3.1 Cómo calcula hoy (resumen)

- **Expectativa por clase** (`dominio/planes/escenarios_plan.esperado_instrumento`), en **dólares**:
  - Acciones: `rf·h/12 + β·prima·h/12 + inclinación − costo`.
  - Bonos: `TIR → hpr − pérdida esperada − costo`.
  - Pesos y caución: `pesos_en_dolares(r_pesos, escenarios_dolar, costo)`.
  - Dólares quietos: `−costo`.
- **Escenarios** (`construir_matriz`): ventanas históricas del plazo + episodios de estrés + default; después se
  **corren** para que su media sea la expectativa.
- **Optimizador** (`dominio/planes/planificador.py`): grilla de pasos de 10 y luego 5 puntos. Maximiza la
  esperanza con CVaR 95 % ≤ el de la referencia (moderado: 50 % SPY + 50 % letra de EE. UU.; alto: 100 % SPY).
- **Largo plazo:** pesos fijos del perfil, sin optimizar (H8). Se muestra su riesgo a 12 meses.
- **Proyección a 10 años:** bootstrap de la historia **sin** las expectativas (H7).

### 3.2 Recalculado (base copiada, 2.500.000 ARS, sin prueba histórica)

| Plan | Hoy, con caución arreglada | + prima Damodaran 4,62 % | Reparto con prima |
|---|---|---|---|
| Moderado 3 m | **−1,02 %** (65 % dólares quietos) | −0,75 % | 55 % dólares quietos, 20 % oro, 20 % acciones |
| Alto 3 m | −0,41 % | +0,06 % | 60 % acciones, 20 % oro, 15 % dólares quietos |
| Moderado 6 m | −0,20 % | +0,11 % | 50 % dólares quietos, 20 % oro, 25 % acciones |
| Alto 6 m | +1,04 % | +2,09 % | 60 % acciones, 15 % oro, 10 % bonos, 5 % acciones AR |
| Largo plazo (12 m) | 2,91 % | 6,87 % (con H5 y costos repartidos) | perfil fijo |

Esperado por clase a 3 meses, **en US$**, con la prima:

| Mercado amplio | Tecnología | Energía | Oro | Acciones AR | Bonos US$ | Pesos | Dólares quietos | Caución |
|---|---|---|---|---|---|---|---|---|
| 0,94 % | 1,24 % | 0,52 % | −0,15 % | 0,93 % | 0,83 % | **0 (sin letras)** | −1,20 % | **−5,96 %** |

Si se apaga "dólares quietos", **el plan moderado deja de existir**: ningún reparto entra en su tope. Eso confirma
que el moderado no está eligiendo por rendimiento, sino refugiándose en el único activo que el modelo cree que no
se mueve.

### 3.3 Hallazgos nuevos (H16–H23)

| # | Gravedad | Qué pasa | Evidencia | Cambio (§5) |
|---|---|---|---|---|
| H16 | **Alta** | **Moneda y objetivo equivocados.** Todo se mide en US$ y la premisa es en pesos reales. Un plan que "gana 2 % en dólares" puede perder 15 % contra la inflación si el peso se aprecia, como en 2021–2026. | `escenarios_plan.py`, `planificador.py`; tabla §2.2 | C1 |
| H17 | **Alta** | **El dólar a corto plazo está sesgado a la devaluación.** Escenarios: 60 % "acompaña la inflación" (+5,8 % en 3 m), 30 % "va al techo de la banda" (+16,7 % en 3 m) y 10 % "salto" (max(techo, 30 %)). Esperanza a 3 m: **+11,5 %**. Además: (a) la probabilidad del salto no se escala por plazo, así que el mismo 10 % vale a 3 que a 12 meses; (b) el techo de la banda es del dólar **oficial** y se compara con el **CCL**; (c) no hay escenario de apreciación, que fue lo que pasó desde 2021. | `mercado.escenarios_dolar`, `expectativas.ccl_escenarios`; banda 2.036,79 al 04/01/2027, CCL 1.744,65 | C2 |
| H18 | Alta | **"Dólares quietos" como refugio.** Tiene esperanza −costo y casi nada de riesgo en dólares, así que el optimizador lo usa para cumplir el tope. En pesos reales es el peor activo de la tabla 2.3 (−21,7 % por año). | Planes 1–9 de la base: 10–65 % en `DOLARES` | C1, C4 |
| H19 | Alta | **Rangos mal calibrados.** El 10–90 % acertó 49–54 % (meta: 80 %). Existe el `factor` para ensancharlos, pero no corrige lo suficiente o no se aplica a todos los plazos. | Avisos de los planes 1–8 | C3 |
| H20 | Alta | **Faltan los instrumentos de la premisa.** Los bonos CER, TAMAR y duales se descargan (Fase 7) pero no son clases del planificador. "Pesos" depende solo de letras, y su fuente falla (H2). | `CLASES`; aviso "Letras en pesos quedó afuera" | C5 |
| H21 | Media | **El costo no depende del plazo de tenencia.** 1,2 % por cada plan de 3 meses supone vender todo a los 3 meses. Si el plan se renueva, el costo real por período es menor. Además el costo sale del perfil "× 2", sin fuente. | `planes.json` `costos_ida_y_vuelta_pct: null` | C4 |
| H22 | Media | **El horizonte "largo" usa escenarios de 12 meses** para un objetivo de años y no se optimiza (H8). | `_PLAN_A_CLAVE` | C6 |
| H23 | Baja | La pérdida esperada por impago se descuenta igual en todos los bonos, sin mirar el spread de mercado de cada uno (H14). | `perdida_esperada()` | C2 |

---

## 4. "Guardar plan": cómo funciona hoy y qué se propone

### 4.1 Cómo funciona hoy (leído del código y de la base)

- **En cada corrida**, `aplicacion/planes.persistir` guarda **solos** los cuatro planes del sistema
  (moderado/alto × 3/6) con `origen='sistema'`. Por eso la lista "Planes guardados en seguimiento" se llena de
  planes que la persona nunca eligió. En la base de desarrollo, 8 de 9 filas.
- **En la pestaña Planes**, cada tarjeta tiene "Guardar plan". El botón:
  - manda solo `plan`, `horizonte` y el `monto` del campo de esa pestaña (500.000 por defecto, o el aporte del
    informe), que **no es** el monto de "Decidir hoy";
  - no manda el tope ni el ajuste a mano;
  - muestra "Esperado: x %" sin decir que es en dólares ni a qué plazo.
- **El servidor** (`guardar_ajuste`) recalcula, valida límites y guarda el plan, sus posiciones y el precio de cada
  una para medirlo después.
- **El seguimiento:**
  - `cerrar_vencidos` calcula el resultado real cuando pasa el plazo y lo guarda en `plan_resultados`;
  - `guardados()` devuelve además **motivos de revisión** (`disparadores`) y **el acierto acumulado del
    sistema**. La pantalla **no muestra ninguna de las dos cosas**: solo plan, inicio, monto y un estado
    ("Parcial", que en realidad significa "tiene avisos").
- **En paralelo**, "Decidir hoy" tiene su propio "Aprobar" (`/api/v1/decidir/aprobaciones`) y "Armar lote de
  órdenes" (`/api/v1/ordenes/lotes`), que **no** crean un plan seguido.

### 4.2 ¿Aporta valor?

Sí, pero no como está. Seguir un plan aporta dos cosas reales:
1. **Para la persona:** saber si lo que eligió le está ganando a la inflación y cuándo revisar (vencimiento, desvío,
   regla que dejó de aprobar).
2. **Para el sistema:** es la única prueba **fuera de la historia** de que el motor acierta (cobertura del rango,
   veces que se superó la pérdida prevista). Sin eso, el H19 no se puede corregir con datos reales.

Lo que **no** aporta:
- un botón de guardar separado de la decisión;
- guardar opciones que la persona no eligió y mostrárselas como propias;
- un monto distinto del que se está decidiendo.

### 4.3 Propuesta: "Mi plan" (un solo concepto)

1. **Se guarda al aprobar.** El botón "Aprobar este plan" de "Decidir hoy" crea **el** plan seguido, con el monto,
   el plazo, el riesgo y el ajuste a mano de esa pantalla. Desaparece "Guardar plan" de la pestaña Planes, que pasa
   a llamarse **"Comparar"** y es solo de lectura, con un enlace "Usar este en Decidir hoy".
2. **Los planes del sistema siguen guardándose**, pero en una tabla de **calibración** (`planes_sistema`), que no
   aparece en la lista de la persona. Alimentan el "¿Cuánto acierta Inversor?" de Seguimiento.
3. **Una tarjeta "Mi plan" en Inicio y en Seguimiento** muestra:
   - **Contra la inflación:** "Desde que empezaste (dd/mm): +x % real. Le ganaste a la inflación n de m meses."
   - **Contra lo previsto:** "Va x %; lo esperado a esta altura era y % (rango a–b)."
   - **Revisar:** los motivos de revisión que hoy se calculan y no se muestran (vencimiento, desvío de pesos > 5
     puntos, regla que dejó de aprobar, dato viejo).
   - **Cierre:** al vencer, el resultado final y la pregunta "¿Renovar con los datos de hoy?".
4. **Un plan vigente a la vez por horizonte.** Aprobar uno nuevo del mismo horizonte cierra el anterior con su
   resultado. Nada se borra (regla de `AGENTS.md`).
5. **Estados en palabras:** "En curso", "Para revisar", "Terminado: le ganó a la inflación" / "Terminado: no le
   ganó". Se elimina "Parcial".

Boceto de la tarjeta:

```
┌ Mi plan · Moderado 6 meses · desde 02/12 ────────────── En curso ┐
│ Contra la inflación   +1,8 % real      le ganó 3 de 4 meses       │
│ Contra lo previsto    +4,1 % en pesos  esperado +3,5 % (−2 a +9)  │
│ Revisar               Vence LECAP S30E7 el 30/01                  │
│                                   [Ver detalle]  [Revisar ahora]  │
└───────────────────────────────────────────────────────────────────┘
```

---

## 5. Definición del algoritmo (estado del arte)

### C1 · Moneda de medida y objetivo

- **Moneda de medida:** pesos **reales**, deflactados con el IPC del INDEC. Se muestran también en pesos nominales
  y en dólares.
- **Objetivo del optimizador**, para cada plazo h ∈ {3, 6, 12, largo}:

  ```
  max  E[r_real(w)]
  s.a. CVaR95_real(w) ≤ tope_perfil(h)
       P(r_real(w) < 0) ≤ p_max_perfil(h)        ← "probabilidad de perderle a la inflación"
       límites por clase, por instrumento, por tema, Argentina y liquidez (los de hoy)
       Σw = 1, w ≥ 0
  ```

  - CVaR por el método de Rockafellar–Uryasev: programa lineal sobre los escenarios. Reemplaza la grilla de
    pasos de 5 puntos, que es más lenta y menos precisa. Sin dependencia nueva: se resuelve con un simplex propio
    o queda la grilla si no se aprueba ninguna. **La lista cerrada de `03_backend.md` §2 manda**: si hace falta
    `scipy`, va por ADR.
  - `p_max`: moderado 35 % y alto 45 % a 3 m; 30/40 % a 6 m; 25/35 % a 12 m. Son valores iniciales para que la
    persona los apruebe (D3). No se ajustan para que la prueba apruebe.
- **Referencias del tope:** en pesos reales.
  - Moderado: 50 % SPY al CCL + 50 % plazo fijo.
  - Alto: 100 % SPY al CCL.
- **Sale "dólares quietos" como clase optimizable.** Queda como opción manual ("quiero tener dólares sin
  invertir") y como referencia en la pantalla.

### C2 · Supuestos macro y expectativas (economista + estratega)

Un solo módulo, `dominio/supuestos/`, usado por los planes, la proyección y la prueba histórica.

- **Inflación esperada:** REM del BCRA (`bcra:rem_12m`) para 12 meses. Para plazos más cortos, las últimas
  mensuales con convergencia lineal al REM. Siempre con fuente y fecha.
- **Dólar (CCL) a h meses**, en tres escenarios **escalados por plazo**:
  - **central:** CCL × (1 + π_AR − π_US)^(h/12) × (TCR_medio / TCR_hoy)^(κ·h/12). El tipo de cambio real
    (TCR) revierte a su media de 10 años a una velocidad κ (vida media de 3 años: κ = ln 2 / 3). El TCR se
    calcula con el CCL, el IPC y el CPI de EE. UU. (serie a agregar: `fred:CPIAUCSL`, o s/d con aviso).
  - **devaluación:** probabilidad p(h) = 1 − (1 − λ)^(h/12), con λ = frecuencia histórica de saltos > 20 % del
    CCL en 12 meses desde 2003, calculada de la serie y no supuesta. Tamaño = mediana de esos saltos.
  - **apreciación:** simétrico, con frecuencia y tamaño históricos de caídas reales > 10 %.
  - **La banda del BCRA** se aplica al **oficial**: el techo del CCL es techo_oficial × (1 + brecha_hoy) y se usa
    solo como cota del escenario de devaluación.
  - **Prueba obligatoria:** la esperanza del CCL a 3 m no puede superar (1 + π_esperada)^(3/12) + 2 puntos sin
    un aviso explícito. Hoy daría 11,5 % contra ~5,4 %.
- **Prima de las acciones:**
  - Damodaran, prima implícita, en `planes.json` con fuente y fecha. Valor de la persona (D1): 4,62 % "trailing
    12 m con payout ajustado", la medida que él mismo usa por defecto.
  - Se actualiza a mano mensualmente; si tiene más de 60 días, aviso.
  - Beta guardado en las expectativas (H11).
- **Renta fija en dólares:**
  - cupones reinvertidos a la TIR (H5);
  - pérdida esperada por impago desde el spread de cada bono contra el Tesoro, con una fracción de prima de
    riesgo φ, en vez de 3 % fijo para todos:
    `pd_neutral = spread / (1 − R)` y `pd_real = φ · pd_neutral`, con φ = 0,5 (literatura de prima de crédito:
    la mitad del spread paga riesgo y la otra mitad, liquidez y aversión). φ y R = 40 % van con cita, para que
    la persona los apruebe (D2).
- **Pesos:**
  - **Bonos CER:** rendimiento real **conocido al comprar**, porque la TIR real sale de precio + CER. En pesos
    reales, esperanza = TIR real × h/12 − costo, y el riesgo de precio viene de la duración real.
  - **LECAP/BONCAP:** tasa nominal fija; real = (1 + TEM)^h / (1 + π)^h − 1, y el riesgo es la inflación
    sorpresa.
  - **Caución / money market:** tasa del día, renovada.
  - **TAMAR / duales:** con su fórmula, y s/d si falta un cronograma verificado (ya es así desde la Fase 7).
- **Costos:** por clase y con fuente (`config/comisiones.json`, que ya existe por broker). Se reparten según la
  **tenencia esperada**: `costo(h) = costo_ida_y_vuelta × min(1, h / tenencia_esperada)`, con tenencia 12 meses
  para CEDEAR y bonos, y el plazo exacto para letras y CER que se tienen hasta el vencimiento.

### C3 · Un solo generador de escenarios (riesgo)

- **Bootstrap estacionario por bloques** de rendimientos **mensuales conjuntos en pesos reales**, desde 2003:
  - CEDEAR con precio en US$ × CCL;
  - bonos con historia real desde 2021 y, antes, el sustituto EMB × riesgo país;
  - pesos con BADLAR/plazo fijo deflactados.
- Bloques de 6 meses, 10.000 caminos y semilla fija (regla de `AGENTS.md`).
- **Centrado en las expectativas de C2:** se corre cada clase para que su media a h meses sea la expectativa. Lo
  mismo que hoy, pero en una sola moneda y con una sola fuente de verdad.
- **Estrés:** los episodios del perfil (2008, 2018, 2020) con probabilidad total fija (`peso_estres_pct`), en pesos
  reales.
- **Calibración** (cierra H19): la prueba histórica de avance (walk-forward) mide la cobertura del rango 10–90.
  - Si queda debajo de 70 %, se ensanchan los escenarios con un factor `s` (desvío × s alrededor de la media), con
    `s` elegido por una regla fija y escrita **antes** de mirar resultados: el mínimo `s` en pasos de 0,1 que lleva
    la cobertura a ≥ 75 % en la mitad **vieja** de la historia, que después se valida en la mitad nueva.
  - Si en la mitad nueva no llega a 70 %, el plan muestra "rangos poco confiables" y no se oculta.
- **El Monte Carlo a 10 años usa el mismo generador** (cierra H7 y H15). Los cuatro números de la pantalla salen
  del mismo lugar.

### C4 · Optimizador único (CIO)

- **El mismo código para 3, 6, 12 meses y largo plazo.** Para "largo", el objetivo es el rendimiento real anual
  compuesto de 5 años, con escenarios de 60 meses del mismo generador y el tope de CVaR sobre la peor ventana de
  12 meses.
- **Robustez:**
  - la expectativa de cada clase se encoge un 25 % hacia la media de todas las clases (shrinkage) antes de
    optimizar;
  - se publica la sensibilidad que ya existe (`robustez_pp`, `sensibilidad_pp`).
- **Costos de cambiar:** si la persona ya tiene una cartera, la penalidad de rotación es el costo real de cada
  operación. No se propone vender algo para ganar menos que su costo.
- **Salida:** pesos por clase, instrumentos con las reglas de hoy y CER/LECAP inmunizados al plazo, la
  probabilidad de ganarle a la inflación, el rango 10–90 en pesos reales y la peor pérdida esperada en pesos.

### C5 · Clases nuevas

`CLASES` pasa de 10 a 12, con el mismo orden en Python y TypeScript (prueba de paridad):

| Clase | Instrumentos | Regla |
|---|---|---|
| `cer` (nueva) | Bonos CER con cronograma verificado | Inmunización: duración real ≈ plazo; si no hay, el más corto |
| `tasa_fija` (renombra `pesos`) | LECAP/BONCAP | Vencimiento entre h − 30 días y h, mayor TEM |
| `tamar` (nueva, opcional) | Bonos TAMAR | Solo con cronograma verificado |
| `dolares` | Sale del optimizador | Solo manual |

H2 se arregla en la misma etapa: el validador de letras acepta el objeto que devuelve ArgentinaDatos.

### C6 · Largo plazo con aportes

- "Crecer a largo plazo" muestra el **rendimiento real anual esperado a 5 años** y el rango, con los aportes
  mensuales del perfil, en vez del esperado a 12 meses.
- El reparto sale del optimizador (C4) con los límites del perfil como techo. El reparto fijo del perfil queda como
  "tu reparto actual", para comparar.

### C7 · Seguimiento mensual contra la inflación

- Cada corrida calcula, para "Mi plan" y para la cartera real:
  - rendimiento del mes en pesos;
  - inflación del mes (cuando el INDEC la publica: hasta ese día, "inflación estimada REM" marcada así);
  - real del mes y acumulado;
  - meses ganados sobre meses transcurridos.
- Tabla nueva `seguimiento_mensual(plan_id, mes, r_pesos, inflacion, fuente_inflacion, real, creado)`. Solo se
  agregan filas: nada se pisa.
- El acierto del sistema (cobertura, superación de la pérdida prevista) se calcula con `planes_sistema` y se
  muestra en Seguimiento.

---

## 6. Design system: auditoría

Referencia: `instrucciones/19_v4_estado_del_arte/SPEC_V4_ESTADO_DEL_ARTE.md` §3. Búsqueda automática en
`interfaz/src` (excluye pruebas).

| # | Regla | Estado | Evidencia | Cambio |
|---|---|---|---|---|
| DS1 | Colores solo por token | ✅ Cumple | 0 hex/rgb fuera de `estilos/` | — |
| DS2 | Oscuro por defecto | ✅ Cumple | `aplicarPreferenciasIniciales().tema === "oscuro"` (test) | — |
| DS3 | Pesos < 700 y sin mayúsculas sostenidas | ✅ Cumple | 0 `font-bold`/`uppercase` | — |
| DS4 | Sin degradados | ✅ Cumple | 0 `gradient` | — |
| DS5 | Sombra solo en nivel 2 | ✅ Cumple | 6 usos, todos en flotantes con `--sombra-flotante` | — |
| DS6 | Texto ≥ 12 px | ❌ | `pantallas/Seguimiento.tsx:222` y `:226`: `text-[11px]` en ejes de un SVG propio | Usar `--texto-ejes` (11 px está permitido **solo** en ejes de gráficos del marco común); pasar el gráfico a `MarcoGrafico` |
| DS7 | Grilla de 4 px (4, 8, 12…) | ❌ | **112** espaciados fuera de grilla (`*-0.5`, `*-1.5`, `*-2.5`, `*-3.5`, `*-7`…). Más usos: `rutas/__raiz.tsx` (6), `Observatorio.tsx` (6), `ResumenRiesgo.tsx` (6), `Registros.tsx` (5), `PreguntaleIA.tsx` (5) | Reemplazar por el valor de grilla más cercano; regla ESLint que los prohíba |
| DS8 | `Cifra` nula → chip "Sin dato" con globo | ❌ | **32** `"Sin dato"` como texto plano, por ejemplo en `Planes.tsx` | Usar `Cifra`/`Chip neutral` con motivo de procedencia |
| DS9 | Un solo diccionario de etiquetas (`textos/etiquetas.ts`) | ❌ | Diccionarios propios en `Planes.tsx`, `BarraAsignacion.tsx`, `motor/planes.ts`, `motor/asignacion.ts`, `motor/rebalanceo.ts` | Importar de `etiquetas.ts`; prueba que falle si aparece otro mapa de claves |
| DS10 | Gráficos con crosshair, ← → y "Ver como tabla"/"CSV" | ⚠️ Parcial | `GraficoLineas` tiene crosshair y teclado; `GraficoAbanico` y `GraficoBarras` no. "Ver como tabla" solo vive en `MarcoGrafico`, y `Seguimiento.tsx`, `GraficoDesvioDivergente.tsx` y `KpiCard.tsx` dibujan SVG propios | Crosshair en todos; todo gráfico dentro de `MarcoGrafico` |
| DS11 | Fuentes autoalojadas (`public/fuentes/` + OFL) | ❌ Pendiente de la persona | La carpeta no existe: se usa la pila de respaldo (Segoe UI) | La persona agrega los `.woff2` (ya anotado) |
| DS12 | Métricas traducidas (§3.4.2) | ⚠️ | La tarjeta "Rinde esperado" no dice moneda ni plazo (H12); "Comparador de planes" muestra "Esperado: x %" y "Banda a a b" en términos técnicos | Textos de §3.4.2 y moneda/plazo en todo KPI: "Rinde x % por encima de la inflación por año (estimado a 5 años)" |
| DS13 | Claves de lista estables | ❌ | `Math.random()` como clave en `Planes.tsx:238` y `Proyecciones.tsx:136` | Clave estable (id o índice + campos) |
| DS14 | Estilos en línea | ⚠️ Aceptable | 20 `style={{}}`, casi todos anchos de barras | Dejar solo los de ancho/posición calculados |
| DS15 | Verde/rojo solo para variaciones realizadas | ✅ Cumple en proyecciones | Ningún `text-positivo` en esperados. `Chip tono="positivo"` para "Vigente" es un estado, no una variación: se acepta | — |

---

## 7. Cambios por módulo (lista estructural)

### Python (`codigo/inversor/`)

| Archivo | Cambio | Hallazgos |
|---|---|---|
| `dominio/pesos/calculos.py` | Normalización de la TNA de caución (**ya hecho, con prueba**) | H1 |
| `adaptadores/fuentes/argentinadatos*.py` (letras) | Aceptar el objeto de respuesta; prueba con fixture real | H2 |
| `adaptadores/fuentes/bcra*.py` | No pedir `desde` posterior a hoy; para series publicadas por adelantado, pedir desde el último dato **≤ hoy** | H3 |
| `dominio/supuestos/macro.py` (nuevo) | Inflación esperada, TCR, escenarios del CCL escalados por plazo, banda aplicada al oficial | H16, H17 |
| `dominio/supuestos/expectativas.py` (nuevo; absorbe `escenarios_plan.esperado_instrumento` y `proyecciones/expectativas.py`) | Expectativas en pesos reales por clase, con prima con fuente, costos por tenencia, reinversión a TIR, impago desde el spread | H4, H5, H6, H14, H21, H23 |
| `dominio/riesgo/escenarios.py` (nuevo; reemplaza `construir_matriz` y el bootstrap de `proyecciones/simulacion.py`) | Generador único, centrado y calibrado | H7, H15, H19 |
| `dominio/riesgo/calibracion.py` (nuevo) | Regla fija del factor `s`, cobertura en las dos mitades | H19 |
| `dominio/planes/optimizador.py` (reemplaza la grilla de `planificador.py`; la grilla queda como respaldo) | CVaR lineal + probabilidad de perderle a la inflación + shrinkage + costo de rotación | H8, H18, H22 |
| `dominio/planes/armado.py` | Clases `cer`, `tasa_fija`, `tamar`; sin `dolares` en el optimizador | H18, H20 |
| `dominio/cartera/asignacion.py` | `CLASES` de 12 claves (paridad con TS) | H20 |
| `aplicacion/planes.py` | `persistir` → `planes_sistema`; `aprobar_plan` (nuevo) desde "Decidir hoy"; un vigente por horizonte | H24–H27 |
| `aplicacion/seguimiento_mensual.py` (nuevo) | Real del mes contra el INDEC/REM, acumulado y meses ganados | C7 |
| `adaptadores/base/migraciones/22_*.sql` | Tablas `planes_sistema`, `seguimiento_mensual`; columna `planes.aprobado_en`. **Solo agrega**, no borra | H24 |
| `api/rutas/planes.py`, `api/rutas/decidir.py` | `POST /api/v1/decidir/aprobaciones` crea el plan seguido; `POST /api/v1/planes` queda como alias deprecado; `GET /api/v1/mi-plan` | H25 |
| `config/planes.json` | Prima con fuente; `p_max`; referencias en pesos reales; costos desde `comisiones.json` | H4, H21 |
| `config/perfil.json` | `escenarios_pesos` reemplazado por parámetros históricos calculados (se conserva el bloque viejo para leer perfiles anteriores) | H17 |

### Interfaz (`interfaz/src/`)

| Archivo | Cambio | Hallazgos |
|---|---|---|
| `pantallas/DecidirHoy.tsx` | "Aprobar este plan" crea "Mi plan"; KPI en pesos reales con moneda y plazo; probabilidad de ganarle a la inflación | H12, H25 |
| `pantallas/Planes.tsx` → `Comparar.tsx` | Solo lectura; sin "Guardar plan"; enlace "Usar este en Decidir hoy"; etiquetas de `etiquetas.ts`; `Cifra` | H25, DS8, DS9, DS13 |
| `dominio/TarjetaMiPlan.tsx` (nuevo) | Tarjeta de §4.3 en Inicio y Seguimiento | H26 |
| `pantallas/Seguimiento.tsx` | Seguimiento mensual contra la inflación; acierto del sistema; gráfico en `MarcoGrafico` | H26, DS6, DS10 |
| `motor/riesgo.ts`, `motor/planes.ts` | 12 clases; vista previa en pesos reales (paridad con Python con los 3.000 vectores de hoy, regenerados **solo** en la etapa que lo autoriza) | C1, C5 |
| `graficos/GraficoAbanico.tsx`, `GraficoBarras.tsx` | Crosshair y teclado | DS10 |
| Todo `src/` | Grilla de 4 px y regla ESLint | DS7 |
| `textos/metricas.ts`, `textos/index.ts` | Textos nuevos ("por encima de la inflación", "probabilidad de ganarle a la inflación") | DS12 |

### Hallazgos de "Guardar plan" (referencia de la tabla)

| # | Qué pasa |
|---|---|
| H24 | Los planes del sistema se guardan en la misma tabla y se listan como si fueran de la persona |
| H25 | Tres formas de "guardar" (Planes, Aprobar, Lote) que no se conectan; el botón usa un monto distinto y no manda tope ni ajuste |
| H26 | Motivos de revisión y acierto calculados pero no mostrados |
| H27 | Estado "Parcial" sin significado para la persona |

---

## 8. Etapas

Ramas `v5/gNN-...`, pruebas primero, `scripts\verificar.ps1` en verde en cada una y sin unir a `main` sin la persona.

| Etapa | Contenido | Criterio de salida (verificable) |
|---|---|---|
| **G1 · Datos** | H1 (commit), H2, H3, CPI de EE. UU., H13 (salto sospechoso → excluye la observación del cálculo, con aviso) | Letras y bandas con `ok: true` en una corrida sin red simulada; pruebas de fuentes con fixtures reales |
| **G2 · Supuestos** | `dominio/supuestos/`: inflación esperada, CCL escalado por plazo, prima, renta fija con reinversión e impago por spread, costos por tenencia | Prueba: esperanza del CCL a 3 m ≤ inflación esperada + 2 pp con los datos del 17/12/2026; AL30 a 12 m = TIR − pérdida − costo ± 0,1 pp |
| **G3 · Escenarios únicos** | Generador por bloques en pesos reales, centrado, con estrés; Monte Carlo migrado | Mismo reparto → misma esperanza en planes y en Monte Carlo (± 0,1 pp); semilla fija → resultado idéntico |
| **G4 · Calibración y prueba de avance** | Factor `s` con regla fija; prueba walk-forward en pesos reales contra plazo fijo, CCL y 50/50 | Cobertura 10–90 ≥ 70 % en la mitad nueva, o aviso visible; informe de la prueba guardado en `validaciones_plan` |
| **G5 · Optimizador y clases** | CVaR lineal, `p_max`, shrinkage, costo de rotación; `cer`, `tasa_fija`, `tamar`; sin `dolares`; largo plazo optimizado a 5 años | Con los datos del 17/12, el moderado a 3 m existe sin dólares quietos; paridad Python/TS de 12 clases |
| **G6 · Mi plan y seguimiento** | Migración 22, aprobar = plan seguido, `planes_sistema`, seguimiento mensual, tarjeta | Prueba de integración: aprobar crea 1 plan vigente; aprobar otro del mismo plazo cierra el anterior; nada se borra |
| **G7 · Pantalla y design system** | KPIs en pesos reales, Comparar, DS6–DS13, regla ESLint de grilla | `validar_paleta.py`, axe claro/oscuro y Playwright verdes; 0 espaciados fuera de grilla; 0 "Sin dato" en texto plano |

---

## 9. Pruebas que definen "estado del arte" (se escriben antes del código)

1. **Premisa, en la historia:** la estrategia que elige el motor en cada fin de mes desde 2014 (walk-forward, sin
   mirar el futuro) tiene que:
   - (a) superar en rendimiento real anual al plazo fijo y al CCL quieto;
   - (b) ganarle a la inflación en ≥ 55 % de las ventanas de 12 meses;
   - (c) no tener una caída máxima peor que la de su referencia.

   Si no lo logra, **no se ajustan parámetros**: se publica el resultado y el plan muestra "sin ventaja probada".
2. **Coherencia:** el mismo reparto da la misma esperanza en Decidir hoy, Comparar, el informe y la proyección.
3. **Dólar:** la esperanza del CCL a h meses es monótona en h y no supera la inflación esperada + 2 pp a 3 meses
   salvo aviso.
4. **Calibración:** cobertura 10–90 medida y publicada, con regla fija.
5. **Determinismo:** misma base, configuración y versión → misma huella y mismo plan.
6. **Sin inventos:** todo supuesto tiene `fuente` y `fecha`, o el plan dice "s/d" y no usa ese supuesto.
7. **Seguimiento:** el real del mes usa la inflación del INDEC cuando está publicada y el REM marcado como
   estimación cuando no.
8. **Design system:** reglas DS6–DS13 automatizadas (ESLint + vitest) para que no vuelvan.

---

## 10. Decisiones de la persona (con propuesta)

| # | Decisión | Propuesta del comité |
|---|---|---|
| D1 | Prima de las acciones | Damodaran, 4,62 % (1/12/2026), actualizada a mano cada mes |
| D2 | Impago de bonos argentinos | Desde el spread de cada bono con φ = 0,5 y recupero 40 %. Alternativa: 12 % anual por frecuencia histórica |
| D3 | Probabilidad máxima de perderle a la inflación (`p_max`) | Moderado 35/30/25 %, alto 45/40/35 % a 3/6/12 m |
| D4 | Reserva de liquidez | Elegida por el optimizador entre caución, LECAP corta y CER corto. Sin dólares quietos salvo pedido manual |
| D5 | "Mi plan" reemplaza a "Guardar plan" | Sí, con un plan vigente por plazo |
| D6 | Dependencia para el programa lineal | Sin dependencia nueva (simplex propio, ~150 líneas con pruebas); si no alcanza, ADR para `scipy` |

---

## 11. Cómo se reprodujeron los números

Todo con la base de desarrollo (`%TEMP%\inversor-dev\inversor.db`) en solo lectura o en copia. Nunca se usó
`software/datos/` ni `%APPDATA%\Inversor\`. Sin llamadas a la IA ni a brokers.

- **§2 (historia contra la inflación):** script `inflacion.py` en el scratchpad de la sesión. Usa las series
  `bcra:inflacion_mensual`, `bcra:plazo_fijo`, `bcra:badlar`, `dolar:ccl`, `px:*`, `bono:AL30`, `bono:GD30` y los
  flujos de `config/bonos.json`. Bonos del perfil antes de 2021: EMB al CCL (sustituto declarado).
- **§3.2 (planes recalculados):** `replan.py` sobre una **copia** de la base. Llama a `aplicacion.planes.preparar`
  con `planes_config` reemplazado en memoria (prima 4,62 %, y luego sin dólares quietos), con `validar=False` y un
  monto de 2.500.000.
- **H17:** banda superior del BCRA 2.036,79 (04/01/2027) contra CCL 1.744,65 (17/12/2026);
  `escenarios_pesos = {60, 30, 10}`; `salto_cambiario_pct = 30`.
- **§6:** búsquedas con `grep` sobre `interfaz/src` (patrones en el historial de la sesión).

## 12. Qué queda hecho hoy

- Arreglo de la caución (H1) con su prueba: commiteado junto con este documento en la rama
  `v4/f09-fix-sse-ollama`, sin unir a `main`.
- Nada más del código cambió. La implementación empieza por G1 cuando la persona apruebe las decisiones D1–D6.
