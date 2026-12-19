# G24 · Revisión del Economista (ganancia esperada y costos con varios brokers)

Revisé contra `g24_casos_economista.md` y `g24_contrato_ts.md`: `dominio/planes/ganancia.py`, `dominio/costos/{tarifas,comparar_brokers,calculo}.py`,
`dominio/cartera/compras_multibroker.py`, `aplicacion/aprobacion_decision.py`, `interfaz/src/motor/{ganancia,brokers,costos,contraInflacion,redondeo,tarifas,index}.ts`,
`pantallas/decidir/{metricaGanancia,metricas,brokersTexto,costosFormato,ConvieneBroker,CompararBrokers,avisos}`, los textos `decidirMetricas.ts`,
`decidirAvisos.ts` y `textos/index.ts` (bloque `brokers`), y V5-111 a V5-120. Corrí `test_g24_ganancia_y_brokers.py` (verde) y
`vitest src/motor/g24 src/formato` (102 pruebas verdes). No toqué código ni git. No miré datos de la persona.

## Veredicto: APROBADO CON UNA OBJECIÓN QUE BLOQUEA (B1) y el resto puede esperar

El núcleo económico está bien: la fórmula, el plazo, el rango, el mundo en dólares, el redondeo, la neutralidad de color, los «s/d», el
costo de pesos contra pesos y el desempate. La objeción que bloquea es de **dos números de otras tarjetas de la misma fila** que
siguen midiendo con el reparto objetivo y no con lo que se compra (la misma falla que OG-1, trasladada). No toca la tarjeta de ganancia.

## 1. Puntos de control

| Control | Estado |
|---|---|
| Ganancia = aporte × rendimiento real esperado al plazo, en pesos reales | OK. `pesos(A × E)` con `E = contraInflacion.esperado` de la clave del plan; el nominal solo en el globo |
| Pesos de lo que se compra (OG-1) | OK. `pesosDeCompra`; ventas → «s/d» (V5-112); G1-g da 3.000 y no 11.500; el sobrante cuenta como liquidez |
| Rango p10–p90 (OG-2) | OK. En el mundo en dólares se desplaza con `esperado − esperadoUsd` y se rotula «estimado» (caso G1-d) |
| Textos «por encima de la inflación» y «promedio de los escenarios» | OK (`contextoSobre/Bajo/Igual`). Con esperado ≤ 0 o plan no justificado el título es «Resultado esperado» (I-G7) |
| Nunca verde ni rojo | OK. `tono = neutral`, ícono y cifra en gris, signo `+`/`−` y palabra; el `lector` dice «por debajo de la inflación» |
| `s/d` y nunca `$ 0` falso | OK (sin aporte, sin plan, sin inflación en dólares, NaN/∞). V5-113 (real sin inflación muestra el real sin nominal) me parece razonable |
| Redondeo | OK. BigInt mitad al par, fracción a 8 decimales con el empate exacto resuelto (`fraccionACadena8`), cero sin signo, paridad Python/TS ± 1 |
| Costos pesos con pesos | OK. Una sola lista base para todos (V5-116, C-3); total = comisión + derechos + IVA sea como lo publique cada broker |
| Broker «sin dato» no gana | OK. Una línea sin tarifa deja al broker entero «s/d»; va al final, sin costo ni porcentaje (I-C2, I-C3) |
| Tramo de menor volumen | OK en dominio y en TS (`desde` más chico sin importar el orden; sin `desde` → «s/d»). La UI aún no muestra el aviso (ver N8) |
| Desempate | OK: menor total, principal si está entre los empatados, primero del catálogo. `huellaEntrada` usa la selección normalizada |
| «No incluye caución» | OK en la tarjeta de costo, en la secundaria de «Conviene…» y en la tabla (OG-6) |
| Costos del modelo dentro de la ganancia (OG-7) | OK: línea `costosDelModelo` en el globo |
| I-G9 (nada de pesos a la IA) | OK: la ganancia solo se usa en `aprobacion_decision.py` y `ganancia.py` |

### OG-1 a OG-5

- **OG-1 resuelta** (`pesos_de_compra`, tests G1-g y con ventas, paridad con vectores).
- **OG-2 resuelta** (`p10`, `p90`, `rangoEstimado`, `fuente`, `liquidez`; la fuente es `fuente_inflacion`, no el `supuesto`).
- **OG-3 resuelta en el código** (normalización, orden por catálogo, huella). Falta una prueba de punta a punta del orden (N7).
- **OG-4 resuelta en lo bloqueante.** (a) lista única, OK. (d) `costoTotal = null`, OK. (b) `incierto` se propaga **solo del elegido**;
  (c) la mitad del texto sobre «un broker incierto que podría ganar» quedó sin hacer (N1). Acepto la parte V5-114, ver abajo.
- **OG-5 justificada.** V5-111 deja los derechos en `null`: honra «ningún valor sin fuente» y evita el falso positivo de los brokers
  que «incluyen derechos». Costo asumido: casi todo es «Sin dato» hasta G25. De acuerdo, con el ajuste de texto de N2.

### Sobre la decisión V5-114 («Conviene operar en X» con al menos dos brokers con dato)

La acepto: es exactamente mi caso C-1 (A y B con tarifa, S sin dato → «Conviene operar en BRK_A»), y C-6 (uno solo con dato) queda
como «El más barato entre los que tienen tarifa». Mi texto de C-6 decía «todos los elegidos con dato», que contradecía a C-1; V5-114
reconcilia bien. Condición que se cumple: cuando hay «s/d» sale la línea «Pudimos comparar N de M brokers». Sugiero (N4) que el
titular lo diga también cuando N < M.

## 2. Objeción que BLOQUEA la unión

### B1. Dos tarjetas de la fila miden con el reparto objetivo y no con la compra

Mismo defecto que OG-1 (anti-caso 3 de mi documento), en dos cifras que se leen al lado de la ganancia.

1. **«Queda en liquidez»** (`metricas.ts::tarjetaLiquidez`): el **monto** sale de `compras.liquidez` (lo que de verdad queda: incluye el
   sobrante por unidades, la plata sin precio y los costos del broker elegido) y el **porcentaje «del aporte»** sale de
   `pesosPorClase[liquidez]` (el objetivo). Son dos números de la misma tarjeta que no se corresponden. Con CEDEAR de precio alto la
   diferencia es de varios puntos; en `rebalanceo_compra` con el aporte entero a liquidez, la tarjeta diría, por ejemplo, «$ 1,00 M · 20 % del aporte».
   Arreglo mínimo: porcentaje = `compras.liquidez / aporte × 100` (o `pesosDeCompra[liquidez]`).
2. **«Escenario muy malo»** (`tarjetaEscenarioMalo`): `−riesgo.cvar × aporte` con `riesgo` calculado con `pesosPorClase`. Es un monto en pesos del aporte,
   y en los modos de rebalanceo el aporte no se reparte como el objetivo: si todo va a liquidez, la tarjeta mostraría una pérdida grande
   sobre plata que está en caución. Arreglo: calcular el cvar con los pesos de la compra (ya se evalúa `contraCompra`; falta el cvar), o, si no
   alcanza el tiempo, «s/d» con motivo en `rebalanceo_compra` y `rebalanceo_compra_venta`, como se hizo con la ganancia.

Con el modo por defecto (`aislado`) la diferencia es chica pero existe (1.); en rebalanceo es de otro orden (2.). Es el único punto que
afecta un número. Ajuste de poco código; prueba pedida: caso G1-g leído en las seis tarjetas (las seis coherentes con 100 % a liquidez).

## 3. Objeciones que NO bloquean (textos y ajustes)

Ordenadas por importancia. Las N1 a N3 conviene cerrarlas antes de G25, porque G25 hace que aparezcan brokers con tarifa y «incierto».

**N1. «Conviene operar en X» sin mirar a los inciertos que no ganaron** (OG-4 c, segunda mitad). El costo incierto se calcula con el peor supuesto
(suma IVA y derechos), así que un broker `incierto` que quedó segundo con 4.794 podría costar 3.700 si resulta que los incluye y ganarle al elegido
con 4.431. Hoy solo se avisa si el **elegido** es incierto (`elegidoIncierto`). Pedido: si algún broker no elegido es `incierto` y su costo
optimista (solo comisiones, ya está en `soloComisionesArs`) es menor que el total del elegido, agregar la secundaria «X: IVA o derechos sin confirmar;
podría costar menos» y no mostrar el chip «Más barato» sin esa salvedad. No afecta a la inflación; es un ranking de costos. Con `derechos = null` casi no se da hoy.

**N2. Mensaje de «sin tarifa» cuando la causa son los derechos de mercado** (consecuencia de V5-111). Con la comisión propia cargada y `incluye_derechos`
sin declarar, el costo da «Faltan derechos de mercado para cedear», pero la pantalla dice «Todavía no hay tarifas de ningún broker» (`sinTarifasTodos`) y
«Ninguno de los brokers elegidos tiene tarifa» (`sinDatoVarios`), con el enlace «Cargar comisiones», que no resuelve nada. El mensaje le dice a la persona que
no cargó algo que sí cargó. Pedido: mostrar el motivo real del primero en el encabezado (p. ej. «Falta el dato de derechos de mercado: hasta que lo
tengamos, solo hay costo si tu broker informa que los incluye») y reservar «no hay tarifas» para cuando de verdad faltan.

**N3. Rótulo del nominal (`nominal`: «Equivale a unos +$ 67.257 en pesos de ese día…»).** El número y el cálculo están bien y siguen en el globo, nunca en el titular, con
inflación, plazo y fuente. Pero «Equivale a» lee como si los 5.700 reales valieran 67.257: no, 67.257 es cuánto crece el **aporte entero** en pesos del día final, y
casi todo (61.208) es solo inflación; la ganancia real en pesos de ese día es ≈ 6.049. La línea siguiente («De esos, 61.208 son solo por la inflación») lo
aclara, pero a destiempo. Propongo: «En pesos de ese día, tu aporte pasaría a valer unos +$ 67.257 más (inflación esperada de 6,12 % en 3 meses). De eso, $ 61.208 solo acompañan a la inflación.»
Además la inflación sale con 1 decimal («6,1 %») y mi spec pedía 2 («6,12 %»), para que cierre con 61.208.

**N4. Otros textos.**
- `queEs` de la ganancia: «lo que este reparto espera **ganarle** a la inflación» → «espera rendir por encima de la inflación» (ya lleva «No está garantizado»).
  Es el único «ganarle» de G24; no hay «ganarás», «seguro», «sin riesgo» ni «le gana» en los textos nuevos. Quedan «Le gana a la inflación esperada…» en
  `textos/metricas.ts:42` y `textos/index.ts:450/465` (Seguimiento), que no son de G24 y comparan un plan con la inflación; revisarlos en una pasada de textos.
- `rango`: «En 8 de cada 10 escenarios…» → «…escenarios **del modelo**…» (mi pedido original); sin eso se lee como probabilidad real.
- `ayudaTodos`/`ayudaVarios` («te mostramos el más barato»): cuando hay «s/d», prometen más de lo que se puede.
- Titular de «Conviene operar en X» con `sinDato > 0`: «Entre los que pudimos comparar, conviene operar en X».
- `repartoSuma`: «Este reparto suma +$ 2.700 más» repite «+» y «más».
- Mundo en dólares: `supuesto` («el dólar acompaña a la inflación») viaja en el resultado y no se muestra. El aviso dice «con la inflación esperada», pero lo que condiciona el real es ese supuesto del dólar; ponerlo en el globo.

**N5. I-C9 en pantalla angosta.** En la tabla «Comparar brokers» por debajo de 520 px la columna de tarifa se oculta y la marca «Estimado: falta confirmar IVA o derechos»
desaparece para los brokers inciertos. Debe verse también en la línea chica de la fila.

**N6. Redondeos de presentación.** `totalRedondeado` y `pesosCompacto` usan `Math.round` (mitad hacia arriba), no mitad al par; no afecta a ninguna comparación (se hace en centavos)
pero «Valor exacto» del costo muestra pesos enteros, sin centavos, y puede dejar la diferencia contra el principal en $ 1 distinta de la resta de los dos importes mostrados. Poner «Valor» en lugar de
«Valor exacto» o mostrar los centavos en el detalle. `promedioFueraArriba/Abajo` compara con los pesos ya redondeados (`gananciaArs > p90Ars`); si el promedio está justo
sobre el p90, podría elegir «abajo». Usar `g.esperado` crudo contra el rango.

**N7. Orden del catálogo (el punto que me pediste mirar).** Hoy llega en orden por construcción: `config("comisiones")` → `json.loads` → `dict` → Pydantic `dict[str, Any]`
→ JSON → `Object.keys` (los ids no son numéricos). `sort_keys` solo se usa para hashear. Con el catálogo real (`balanz, cocos, iol, bull, ppi, ieb`) IOL le gana a Bull en un empate. Pero **no hay
ninguna prueba** que lo fije de punta a punta: pedir un test de integración de `GET /decidir/contexto` que verifique `list(comisiones.catalogo.brokers) == [...]` en orden de archivo, y uno de
TS con ese orden. Si alguien serializa con claves ordenadas, el desempate cambia en silencio.

**N8. Para G25 (sin cambios en esta unión).**
- Los avisos `tramos_no_decrecientes` y `tramos_sin_desde` viajan en `lineas/avisos` pero no hay texto en la pantalla, ni el rótulo OG-8 «tarifa del primer tramo; con más volumen podría ser menor».
- OG-8 a OG-14 no están registradas en `decisiones_autonomas.md` (solo OG-5, OG-6 y OG-7). Mi §6 pide anotarlas antes de aprobar G25.
- Mapa de clase de costo (anterior a G24): `pesos → letras` hace que los bonos CER usen la comisión y los derechos de **letras** (0,001 % contra 0,01 % de bonos en la fuente de IOL); puede subestimar el costo
  de un CER. `cripto → cedear` es razonable (IBIT/GLD son CEDEAR). Revisarlo al cargar derechos.
- `alto_3` y `alto_6` del fixture dan «s/d» en todos por falta de tarifa de `acciones_ar`: coherente con la regla, solo hay que no leerlo como error.

## 4. Qué verifiqué y qué no

- Verifiqué a mano G1-a (5.700, 67.257 nominal, 61.208 solo inflación) y que las dos implementaciones dan lo mismo; leí los tests de G1-a a G1-g, C-1, C-3 a C-7, I-C1 a I-C6 y el desempate.
- No verifiqué visualmente la pantalla ni las capturas modificadas (`e2e/visual.spec.ts-snapshots`). No corrí `verificar.ps1` completo.
- Todos los valores de mercado de los fixtures son EJEMPLO INVENTADO; la tabla H5 sigue sin validar por mí.

## 5. Resumen para el líder

- **Bloquea:** B1 (tarjetas «Queda en liquidez» y «Escenario muy malo» con pesos objetivo).
- **No bloquea, cerrar antes de G25:** N1, N2, N3.
- **Textos y ajustes:** N4 a N8.
- **Promesas de rendimiento:** ninguna en G24; un solo «ganarle» en `queEs` para reescribir.
- **Nominal:** bien calculado y rotulado con plazo, inflación y fuente, pero «Equivale a» induce a error (N3).
