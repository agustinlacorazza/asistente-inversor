# G23 · Revisión del Economista

Alcance: commits `18c7629` (backend) y `5283969` (frontend) de `v5/g23-decidir-por-plazo`, contra `g23_casos_economista.md`.
Leí `dominio/planes/decision.py`, `dominio/cartera/decision_plazo.py`, `aplicacion/contexto_decision.py`,
`aprobacion_decision.py`, el diff de `calculo.py` y `planes.py`, y en la interfaz `AvisoPlanDecision.tsx`, `DecidirHoy.tsx` y
los textos. No corrí pruebas (hay una verificación en curso) ni miré datos de la persona. Los números de las pruebas los
verifica la corrida de `verificar.ps1`, no esta revisión.

## Veredicto: APROBADO. Ninguna objeción bloquea la unión a `main`.

## Puntos de control

| Punto | Resultado |
|---|---|
| Mismo reparto que «Planes» en cada clave | Sí, por construcción: `elegir_reparto` es una sola función que usan `calcular` (Planes) y `reparto_de_decision` (Decidir hoy), con el mismo `tope`, `prob_max`, `robustez` y `piso`. Ya no hay segunda copia de la regla (O4). `largo` toma `paquete["largo"]` como Planes. |
| Ningún plan recomendado espera perderle a la inflación | Sí en las claves de plazo: `justificado=true` solo si `elegir` devolvió algo, y `elegir` exige `esperado ≥ piso = max(0, mu_liquidez)`. Mundo en pesos reales. La interfaz no dice «recomendado» cuando `justificado=false`. |
| Con el piso sin cumplir no hay renta variable | Sí: el refugio es solo liquidez y pesos, y en un plan no justificado `_aplicar_ajustes` descarta todo ajuste de IA que no sea de pesos (I12). `aprobacion` además no sigue como plan uno no justificado. |
| O1 (vehículos por plazo) | Resuelta: `filas_desde_plan` reparte con `dentro_de_clase` del plan, no con los del perfil. Cripto, acciones AR y dólares sin vehículo quedan en `recortes` con detalle, no se pierden. |
| O2 (refugio definido con números) | Resuelta: `reparto_refugio` (mejor de liquidez y pesos, empate a liquidez; pesos hasta el mínimo entre max de clase, Tesoro, Argentina y 100 − liquidez mínima). Más estricto que mi caso 2 (agrega Argentina y liquidez mínima), sin diferencia con el perfil de ejemplo. |
| O3 (`largo` sin piso) | Resuelta: `piso_del_plan` lo calcula con `piso_de_rendimiento`, `justificado` rotula y no reemplaza, con dos motivos distintos (menos que la liquidez, o menos que la inflación). |
| O4 (`pesos_clase` sale de `calcular`) | Resuelta, ver arriba. |
| O5 (`construirDetallado` mezcla reglas) | Resuelta: sin filtro de tendencia, sin restar liquidez mínima, liquidez como residual explícito, recortes anotados. |

## Decisiones del backend

- Refugio = mejor de liquidez y pesos con empate a liquidez: razonable y conservadora.
- Piso de `largo` a 12 meses: razonable. Es el mismo criterio de Planes.
- Ajustes de IA descartados en plan no justificado salvo pesos: razonable. Ver observación E1.
- Tolerancia 1e-6 en el piso de los ajustes: razonable. Los escenarios `R` van redondeados a 6 decimales. El CVaR usa 1e-9
  y no hay problema, porque la frontera se calcula sobre el mismo `R` ya redondeado (`armado._horizonte` redondea antes de
  `fronteras`).
- `ctx.planes` sin la clave pasa a 100 % liquidez con motivo `SIN_PLAN`: es exactamente lo que pedía (anti-caso 12, falla H7).
  El paquete con `estado ≠ ok` devuelve `{}` y el servidor y el motor lo tratan igual.

## Observaciones menores (no bloquean; las puede tomar el dev en G24 o en una limpieza)

- **E1.** En un refugio donde ganó liquidez (pesos rinde menos), la IA todavía puede subir pesos hasta la banda de 5 pp. Eso
  deja un reparto peor que 100 % liquidez, rotulado «no recomendado» pero aplicable. Sugerencia: en `origen == "refugio"`
  ignorar ajustes de pesos positivos si `pesos_clase[pesos] == 0`. No afecta ningún número del reparto base.
- **E2.** `_reparto_largo` compara con `1e-9` y la constante `TOLERANCIA_PISO` (1e-6) se usa solo en los controles de ajustes. Con
  datos reales un `largo` muy cerca del piso podría rotularse «no justificado» por redondeo. Usar la misma tolerancia en
  los dos lados, en Python y TS. El efecto es solo un rótulo, sin cambiar compras.
- **E3.** `decisiones_autonomas.md` no tiene todavía las entradas de G23 (O6 a O13 y la regla de refugio y de `largo`).
  Mi punto 5 del §7 pide que estén anotadas. Cerrarlo antes de la unión como trámite, sin cambiar el código.

## O6 a O13: qué falta en la interfaz (todo texto o presentación; cambios para el dev frontend en G24)

| # | Estado | Importancia antes de publicar |
|---|---|---|
| O6 (controlar piso y CVaR tras ajustes de IA) | Hecha en el servidor (`controles_de_riesgo` en la aprobación) y en el motor TS. | Verificar en G24 que la infracción se vea en pantalla, no solo en la aprobación. |
| O7 (mundo en dólares: «estimado, sin inflación histórica») | El `mundo` viaja en `ctx.planes[clave]` pero la interfaz no lo usa. | **Alta antes de publicar**: sin ese texto, «por encima de la inflación» se lee como real cuando es una estimación en dólares. Solo texto. |
| O8 (letras y CER: «no garantizado») | No hay texto. El calendario (`calendario`) viaja al contexto pero no se muestra la instrucción «al vencer, pasalo a caución». | **Alta**: el texto nunca debe decir garantizado, y el vencimiento de la letra es información accionable a 3 meses. Solo texto y presentación. |
| O8 (4), explicar por qué hay mucha liquidez a 3 meses | Falta la frase. | Media. |
| O9 (costos ya incluidos, sin doble resta) | A verificar en G24/G25. | Media. |
| O10 (modo por defecto) | Sí: por defecto es `aislado` (`aporteInteligente` falso). `comprar_vender` sigue disponible en plazos cortos sin confirmación con costo. | Media: pedir confirmación visible con el costo de 1,2 % estimado y «sin impuestos» cuando la clave es de 3 o 6 meses. No cambia números. |
| O11 (aviso por antigüedad del paquete) | `fecha_paquete` viaja en `procedencia` pero no hay aviso ni umbral. | **Alta**: sin él los «3 meses» pueden ser 2 en silencio. Umbral 7 días: «Los planes se generaron hace N días; regeneralos». Solo texto. |
| O12 («espera ganarle», nunca «le gana») | El texto nuevo no promete; revisar la pantalla de G24. | Media. |
| O13 (mostrar también el extra sobre la liquidez) | No está. | Media, es la cifra que más ayuda a decidir. Es un cálculo trivial con `piso`. |

Ninguna de las altas toca un número del reparto ni deja una recomendación que le pierde a la inflación: el reparto y su
rótulo ya son correctos. Son lo que impide que se lea de más. Pasan a G24 como condición para publicar (no para unir G23).

## Qué bloquea y qué no

- **Bloquea la unión a `main`:** nada.
- **Condición para publicar (G24):** O7, O8 («no garantizado» y vencimiento de la letra) y O11 (aviso a 7 días).
- **Trámite antes de unir:** E3 (registrar decisiones G23).
