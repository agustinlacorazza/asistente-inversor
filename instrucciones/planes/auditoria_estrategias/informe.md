# Auditoría de las estrategias de los planes (21/12/2026)

Pedido de la persona: «un 1 % sobre la inflación es muy poco; auditá las estrategias y hacé pruebas dummy para ver
cómo generar un mejor impacto».

Alcance: cómo arma Inversor el rendimiento esperado de cada clase, cómo elige el reparto (`planificador.elegir`,
`frontera.fronteras`) y qué palanca mueve el resultado. **No se abrieron los datos de la persona**: los
experimentos usan escenarios inventados con las funciones reales del motor y la configuración del repo
(`codigo/config/planes.json` y los límites de `codigo/config/perfil.json`). Reproducir:

```powershell
uv run python instrucciones\planes\auditoria_estrategias\banco_estrategias.py .
```

No se cambió código del motor. Ningún número de acá es una predicción: sirven para comparar palancas entre sí.

## 1. Conclusión corta

1. **El optimizador ya está en el techo.** En todos los experimentos el plan elegido queda a una o dos décimas
   del mejor esperado posible de su frontera (columna «techo»). El 1 % no sale de una mala búsqueda: sale de los
   supuestos de rendimiento, de los costos y del plazo.
2. **Con los supuestos de hoy, ninguna clase espera mucho más.** A 6 meses, el 100 % en el S&P 500 espera +1,7 %
   real; tecnología +2,2 %; bonos en dólares +0,7 %; letra +0,4 %; caución −0,5 %; oro y bitcoin −0,6 %. Ningún
   reparto puede superar al mejor de sus ingredientes.
3. **El costo de compra y venta se come casi toda la prima a 3 meses.** Cada plan cobra el 1,2 % ida y vuelta
   entero dentro del plazo, como si vendieras todo al final. Para alguien que aporta todos los meses y mantiene,
   eso exagera el costo. Es la palanca legítima más grande (E3).
4. **La «chance máxima de perderle a la inflación» es inalcanzable a 3 y 6 meses.** Con un esperado de 1–2 % y
   movimientos de ±15–25 %, la chance de quedar debajo de la inflación ronda 45–50 % para cualquier reparto con
   acciones. Cuando ningún reparto cumple, la regla actual la ignora en silencio (eso hace que «Moderado» salga
   más riesgoso que «Más riesgo»); cuando apenas alguno cumple, lo elige aunque espere mucho menos (eso deja el
   50 % en liquidez en tu «Más riesgo · 6 meses» y baja el esperado a +0,4 %).
5. **El «escenario muy malo» depende mucho del multiplicador de la prueba histórica** (E1: con ×2 la pérdida
   del peor 5 % se duplica y el esperado no cambia). No se muestra en ninguna pantalla.

## 2. Cómo calcula hoy el esperado (auditoría del código)

| Clase | Fórmula (`escenarios_plan.esperado_instrumento`, `escenarios_reales.esperado_real`) | Comentario |
|---|---|---|
| Acciones y CEDEARs | tasa de EE. UU. + beta × prima (4,62 % anual, Damodaran) − costo ida y vuelta, pasado a pesos con «el dólar sube la inflación argentina menos la de EE. UU.» | Conservador y con fuente. No supone que el peso se deprecie en términos reales. |
| Oro y bitcoin | tasa de EE. UU. − costo | Sin prima: solo entran para diversificar. Casi nunca se eligen. |
| Bonos en dólares | TIR al plazo − pérdida por impago (máx. entre 3 % anual × 60 % y la mitad del spread) − costo | La mitad del spread como pérdida es un supuesto del equipo. |
| Letras en pesos | TEA hasta el vencimiento (y caución después) contra la inflación esperada del REM − la mitad del costo | Tope del 20 % por ser un solo instrumento (`max_por_instrumento` del perfil). |
| Liquidez | caución a 7 días renovada contra la inflación esperada | Suele quedar debajo de la inflación. |
| Dólares sin invertir | −costo | No entran salvo último recurso. |

Reglas de elección: grilla de repartos dentro de los límites; de los que no pasan el tope de pérdida del peor 5 %
(el de la cartera de referencia: 50 % S&P + 50 % letra del Tesoro para «Moderado», 100 % S&P para «Más riesgo»)
y no esperan menos que el piso (0 real o la liquidez), se prefieren los que cumplen la chance máxima de perder; si
ninguno la cumple se ignora; después gana el de mayor esperado, salvo empate técnico (`robustez_pp`).

## 3. Experimentos (datos inventados)

Supuestos base del banco: tasa de EE. UU. 4 %, prima 4,62 %, inflación de EE. UU. 2,7 %, costo 1,2 % ida y vuelta,
letra +2 % real anual, caución −1 % real anual, bono TIR 9,5 % con spread 5,5 %, dólar real con desvío 17 % anual
y 10 % de chance anual de un salto del 30 %. «Esperado», «chance» y «cola 5 %» son sobre la inflación del plazo.

| Experimento | Plazo | Perfil | Esperado | Anualizado | Chance de perderle | Cola 5 % | Liquidez | Renta variable | Techo |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| E0 reglas actuales | 3 m | Moderado | +0,1 % | +0,3 % | 50 % | −9,7 % | 30 % | 50 % | +0,1 % |
| E0 reglas actuales | 3 m | Más riesgo | +0,2 % | +0,8 % | 50 % | −15,7 % | 5 % | 75 % | +0,3 % |
| E0 reglas actuales | 6 m | Moderado | +1,2 % | +2,4 % | 48 % | −19,0 % | 5 % | 60 % | +1,3 % |
| E0 reglas actuales | 6 m | Más riesgo | +1,5 % | +3,1 % | 47 % | −24,0 % | 5 % | 85 % | +1,6 % |
| E1 escenarios ×2 | 6 m | Más riesgo | +1,5 % | +3,1 % | 50 % | **−49,3 %** | 5 % | 85 % | +1,6 % |
| E2 regla que no ignora la chance máxima | todos | ambos | sin plan | | | | | | |
| **E3 costo repartido en 24 meses** | 3 m | Más riesgo | **+1,0 %** | **+4,2 %** | 45 % | −14,2 % | 5 % | 70 % | +1,2 % |
| **E3 costo repartido en 24 meses** | 6 m | Más riesgo | **+2,4 %** | **+4,8 %** | 46 % | −24,5 % | 5 % | 85 % | +2,5 % |
| E4 sin chance máxima | todos | ambos | igual que E0 | | | | | | |
| E5 dólar más calmo | 6 m | Moderado | +1,1 % | +2,2 % | 45 % | −14,7 % | 10 % | 55 % | +1,3 % |
| E6 prima 6 % | 6 m | Más riesgo | +2,1 % | +4,3 % | 46 % | −24,4 % | 5 % | 85 % | +2,3 % |
| E7 letra +5 % real | 6 m | Más riesgo | +1,6 % | +3,2 % | 45 % | −19,3 % | 10 % | 70 % | +1,7 % |
| E8 E3 + E5 | 6 m | Más riesgo | +1,3 % | +2,5 % | 40 % | −9,6 % | 25 % | 40 % | +2,5 % |
| E9 mismo plan a 12 meses | 12 m | Más riesgo | +4,1 % | +4,1 % | 45 % | −33,5 % | 5 % | 85 % | +4,4 % |
| E9 mismo plan a 24 meses | 24 m | Moderado | +8,4 % | +4,1 % | 42 % | −38,4 % | 5 % | 60 % | +8,8 % |

Lectura:

- **E3 (costos)**: sube el esperado sin cambiar el riesgo. A 3 meses lo multiplica por cinco. Es corrección de un
  supuesto, no un ajuste para que dé lindo, pero igual tiene que pasar la prueba histórica.
- **E8 «Más riesgo · 6 m»**: cuando la chance máxima (40 %) se vuelve alcanzable, la regla elige el reparto que la
  cumple aunque espere +1,3 % en vez de +2,4 %. Es lo mismo que pasa en tu pantalla (50 % en liquidez, +0,4 %).
- **E6 (prima)** y **E7 (letra)** mueven el resultado, pero son supuestos de mercado: subirlos para mostrar más
  sería inventar rendimiento.
- **E9 (plazo)**: anualizado da lo mismo (3–4 % real), pero el monto crece. El problema no es «1 % por 6 meses»
  sino que 3 y 6 meses son plazos donde casi nada le gana con claridad a la inflación.
- **E1 (multiplicador)**: no cambia el esperado; solo agranda el «escenario muy malo». Tiene que mostrarse.

## 4. Qué haría, en orden

Correcciones (errores del sistema, no de estrategia):

1. **Regla de la chance máxima.** Cuando ningún reparto la cumple, no ignorarla en silencio: decirlo en la tarjeta
   del plan («ningún reparto llega a tu máximo de X %; este es el de menor chance» o «sin plan»). Y que
   «Moderado» nunca pueda salir con más riesgo que «Más riesgo». Decisión de la persona: cuál de las dos.
2. **Mostrar el multiplicador** de la prueba histórica y los avisos del plan en «Planes» y en «Decidir hoy».

Mejoras de modelo (cada una con su prueba histórica antes de usarse, sin tocar parámetros para que apruebe):

3. **Costos como los paga alguien que aporta y mantiene**: repartir el ida y vuelta en un plazo de tenencia
   declarado en el perfil (por ejemplo 24 meses) y usar las tarifas reales de tu broker (G25) en vez del 0,6 % de
   respaldo. Es la palanca grande y legítima.
4. **Más de una letra o bono CER** en la clase «pesos», para que el tope de 20 % por instrumento no limite a 20 %
   la parte en pesos cuando la letra rinde por encima de la inflación con poco riesgo.
5. **Chance máxima por plazo realista**: 30–40 % a 3–6 meses es inalcanzable con acciones. Alternativas: medirla
   como «chance de perder más de X %», o fijarla solo para 12 meses o más. Decisión de la persona.
6. **Plazo como eje**: para el aporte mensual de largo plazo, que la recomendación principal sea la de 12 meses o
   más; los planes de 3 y 6 meses, para plata que vas a necesitar pronto.

Lo que **no** haría: subir la prima de las acciones, suponer que el dólar le gana a la inflación, sacar los topes
de pérdida o encender reglas que no pasaron la prueba. Todas muestran un número más grande sin que sea más
probable.

## 5. Límites de esta auditoría

- Los escenarios son inventados; la volatilidad real del dólar y de la inflación argentina puede ser mayor o menor.
- No se reprodujo el paquete real de la persona ni se corrió la prueba histórica con las mejoras.
- No es asesoramiento financiero: describe cómo se comporta el modelo de Inversor.
