# Diferencias de golden master

## 01_corrida_mensual.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.planes.avisos[3]` | `Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 20 puntos.` | `Plan sensible a los supuestos: si liquidez en pesos rinde menos de lo esperado, algún peso cambia 40 puntos.` | `valor distinto` |
| `raiz.planes.avisos[7]` | `Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 30 puntos.` | `El costo de comprar y vender se reparte en 24 meses: si vendés al terminar el plazo, te queda menos que lo esperado y en un escenario malo perdés más.` | `valor distinto` |
| `raiz.planes.huella` | `75fc0ac93347f682` | `006939381fce66ee` | `valor distinto` |
| `raiz.planes.planes[0].tope` | `0.15034866283227866` | `0.14610792345994775` | `-0.0042407393723309095` |
| `raiz.planes.planes[1].tope` | `0.20417077837081377` | `0.19588193589790884` | `-0.008288842472904928` |
| `raiz.planes.planes[2].tope` | `0.19044956321628326` | `0.18710904847599488` | `-0.003340514740288375` |
| `raiz.planes.planes[3].tope` | `0.25781379151239575` | `0.2513181235639429` | `-0.0064956679484528546` |

## 02_planes_grilla.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.grilla[0].resultado.avisos.len` | `0` | `1` | `largo 0 != 1` |
| `raiz.grilla[0].resultado.metricas.contribuciones.bonos_usd` | `0.16100538` | `0.16023078` | `-0.0007746000000000142` |
| `raiz.grilla[0].resultado.metricas.contribuciones.energia` | `0.018511140000000006` | `0.01833271` | `-0.0001784300000000072` |
| `raiz.grilla[0].resultado.metricas.contribuciones.mercado_amplio` | `0.07124586` | `0.06967667` | `-0.001569189999999998` |
| `raiz.grilla[0].resultado.metricas.contribuciones.refugio` | `0.0092777` | `0.009038830000000001` | `-0.00023886999999999867` |
| `raiz.grilla[0].resultado.metricas.contribuciones.tecnologia_ia` | `0.034639899999999994` | `0.0342739` | `-0.00036599999999999133` |
| `raiz.grilla[0].resultado.metricas.cvar` | `0.31699766999999995` | `0.31387057999999995` | `-0.003127089999999999` |
| `raiz.grilla[0].resultado.metricas.esperado` | `0.058456341937499975` | `0.06355632316964283` | `0.00509998123214285` |
| `raiz.grilla[0].resultado.metricas.p10` | `-0.09145265000000001` | `-0.0869482` | `0.004504450000000007` |
| `raiz.grilla[0].resultado.metricas.p50` | `0.0576541` | `0.0626057` | `0.0049516000000000004` |
| `raiz.grilla[0].resultado.metricas.p90` | `0.23130369999999997` | `0.23741269999999998` | `0.006109000000000003` |
| `raiz.grilla[0].resultado.metricas.peor.valor` | `-0.37070724999999993` | `-0.3678436` | `0.00286364999999994` |
| `raiz.grilla[0].resultado.metricas.prob_perdida` | `0.2803571428571429` | `0.27482142857142866` | `-0.005535714285714255` |
| `raiz.grilla[0].resultado.metricas.var` | `0.14278490000000002` | `0.13860405` | `-0.004180850000000014` |
| `raiz.grilla[0].resultado.real.cvar` | `0.30331336` | `0.30020219` | `-0.0031111699999999964` |
| `raiz.grilla[0].resultado.real.esperado` | `0.0693612527142857` | `0.07446126937499999` | `0.005100016660714288` |
| `raiz.grilla[0].resultado.real.p10` | `-0.13548824999999998` | `-0.13159535` | `0.003892899999999977` |
| `raiz.grilla[0].resultado.real.p90` | `0.2988151` | `0.30519425` | `0.00637915` |
| `raiz.grilla[1].resultado.avisos.len` | `0` | `1` | `largo 0 != 1` |
| `raiz.grilla[1].resultado.metricas.contribuciones.bonos_usd` | `0.16100538` | `0.16023078` | `-0.0007746000000000142` |
| `raiz.grilla[1].resultado.metricas.contribuciones.energia` | `0.018511140000000006` | `0.01833271` | `-0.0001784300000000072` |
| `raiz.grilla[1].resultado.metricas.contribuciones.mercado_amplio` | `0.07124586` | `0.06967667` | `-0.001569189999999998` |
| `raiz.grilla[1].resultado.metricas.contribuciones.refugio` | `0.0092777` | `0.009038830000000001` | `-0.00023886999999999867` |
| `raiz.grilla[1].resultado.metricas.contribuciones.tecnologia_ia` | `0.034639899999999994` | `0.0342739` | `-0.00036599999999999133` |
| `raiz.grilla[1].resultado.metricas.cvar` | `0.31699766999999995` | `0.31387057999999995` | `-0.003127089999999999` |
| `raiz.grilla[1].resultado.metricas.esperado` | `0.058456341937499975` | `0.06355632316964283` | `0.00509998123214285` |
| `raiz.grilla[1].resultado.metricas.p10` | `-0.09145265000000001` | `-0.0869482` | `0.004504450000000007` |
| `raiz.grilla[1].resultado.metricas.p50` | `0.0576541` | `0.0626057` | `0.0049516000000000004` |
| `raiz.grilla[1].resultado.metricas.p90` | `0.23130369999999997` | `0.23741269999999998` | `0.006109000000000003` |
| `raiz.grilla[1].resultado.metricas.peor.valor` | `-0.37070724999999993` | `-0.3678436` | `0.00286364999999994` |
| `raiz.grilla[1].resultado.metricas.prob_perdida` | `0.2803571428571429` | `0.27482142857142866` | `-0.005535714285714255` |
| `raiz.grilla[1].resultado.metricas.var` | `0.14278490000000002` | `0.13860405` | `-0.004180850000000014` |
| `raiz.grilla[1].resultado.real.cvar` | `0.30331336` | `0.30020219` | `-0.0031111699999999964` |
| `raiz.grilla[1].resultado.real.esperado` | `0.0693612527142857` | `0.07446126937499999` | `0.005100016660714288` |
| `raiz.grilla[1].resultado.real.p10` | `-0.13548824999999998` | `-0.13159535` | `0.003892899999999977` |
| `raiz.grilla[1].resultado.real.p90` | `0.2988151` | `0.30519425` | `0.00637915` |
| `raiz.grilla[2].resultado.avisos.len` | `0` | `1` | `largo 0 != 1` |
| `raiz.grilla[2].resultado.metricas.contribuciones.bonos_usd` | `0.16100538` | `0.16023078` | `-0.0007746000000000142` |
| `raiz.grilla[2].resultado.metricas.contribuciones.energia` | `0.018511140000000006` | `0.01833271` | `-0.0001784300000000072` |
| `raiz.grilla[2].resultado.metricas.contribuciones.mercado_amplio` | `0.07124586` | `0.06967667` | `-0.001569189999999998` |
| `raiz.grilla[2].resultado.metricas.contribuciones.refugio` | `0.0092777` | `0.009038830000000001` | `-0.00023886999999999867` |
| `raiz.grilla[2].resultado.metricas.contribuciones.tecnologia_ia` | `0.034639899999999994` | `0.0342739` | `-0.00036599999999999133` |
| `raiz.grilla[2].resultado.metricas.cvar` | `0.31699766999999995` | `0.31387057999999995` | `-0.003127089999999999` |
| `raiz.grilla[2].resultado.metricas.esperado` | `0.058456341937499975` | `0.06355632316964283` | `0.00509998123214285` |
| `raiz.grilla[2].resultado.metricas.p10` | `-0.09145265000000001` | `-0.0869482` | `0.004504450000000007` |
| `raiz.grilla[2].resultado.metricas.p50` | `0.0576541` | `0.0626057` | `0.0049516000000000004` |
| `raiz.grilla[2].resultado.metricas.p90` | `0.23130369999999997` | `0.23741269999999998` | `0.006109000000000003` |
| `raiz.grilla[2].resultado.metricas.peor.valor` | `-0.37070724999999993` | `-0.3678436` | `0.00286364999999994` |
| `raiz.grilla[2].resultado.metricas.prob_perdida` | `0.2803571428571429` | `0.27482142857142866` | `-0.005535714285714255` |
| `raiz.grilla[2].resultado.metricas.var` | `0.14278490000000002` | `0.13860405` | `-0.004180850000000014` |
| … | (+7754 más) | | |

## 06_informes_texto.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.html` | `<!doctype html><html lang='es'><meta charset='utf-8'><title>Informe 2026-12-08</title><style>body{font:15px/1.6 system-ui,sans-serif;max-width:820px;margin:32px auto;padding:0 16px;color:#1a1a19}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left}blockquote{color:#666;border-left:3px solid #ccc;margin:0;padding-left:12px}h2{margin-top:32px}</style><body><h1>Informe de inversión — diciembre de 2026</h1><p>Generado el 08/12/2026.</p><blockquote>Información generada automáticamente con fines educativos. No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola.</blockquote><h2>Avisos de datos</h2><ul><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li></ul><h2>En resumen</h2><ul><li>Argentina: la inflación de noviembre de 2026 fue 1,8%; el CCL bajó 1,4%, a $1.110; el riesgo país bajó 17 pb, a 142 puntos.</li><li>Mundo, último mes: el S&amp;P 500 bajó 1,3%, a US$831,02; el Nasdaq bajó 4,3%, a US$2.478,32; el petróleo subió 2,7%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li>Este mes: 35% mercado amplio, 10% tecnología e IA, 5% energía, 5% refugio, 30% bonos en dólares, 15% pesos.</li></ul><h2>Cartera sugerida</h2><table><tr><th>Instrumento</th><th>Clase</th><th>Peso</th><th>Motivo</th></tr><tr><td>SPY</td><td>Mercado amplio</td><td>20,0%</td><td>Peso del perfil</td></tr><tr><td>VEA</td><td>Mercado amplio</td><td>15,0%</td><td>Peso del perfil</td></tr><tr><td>QQQ</td><td>Tecnología e IA</td><td>10,0%</td><td>Peso del perfil</td></tr><tr><td>XLE</td><td>Energía</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GLD</td><td>Refugio</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GD29</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 13,6%, duración 1,1, ley Nueva York</td></tr><tr><td>AL30</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 14,2%, duración 1,4, ley argentina</td></tr><tr><td>S0150</td><td>Pesos</td><td>5,0%</td><td>TEM 2,65%, vence 07/05/2027</td></tr><tr><td>LIQUIDEZ</td><td>Pesos</td><td>10,0%</td><td>Caución o fondo money market: reserva y excedente de los límites</td></tr></table><h2>Compras con un aporte de $500.000</h2><table><tr><th>Instrumento</th><th>Cantidad</th><th>Precio</th><th>Monto</th></tr><tr><td>SPY</td><td>1</td><td>$92.241,67</td><td>$92.242</td></tr><tr><td>VEA</td><td>3</td><td>$28.700,79</td><td>$86.102</td></tr><tr><td>QQQ</td><td>0</td><td>$275.088,36</td><td>$0</td></tr><tr><td>XLE</td><td>0</td><td>$249.685,14</td><td>$0</td></tr><tr><td>GLD</td><td>0</td><td>$146.669,54</td><td>$0</td></tr><tr><td>GD29</td><td>130</td><td>$575,63</td><td>$74.833</td></tr><tr><td>AL30</td><td>129</td><td>$580,85</td><td>$74.930</td></tr><tr><td>S0150</td><td>28.493</td><td>$0,88</td><td>$25.000</td></tr><tr><td>LIQUIDEZ</td><td>—</td><td>—</td><td>$146.893</td></tr></table><ul><li>QQQ: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>XLE: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>GLD: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li></ul><h2>Por qué</h2><ul><li>El reparto base sale de tu perfil; las reglas solo lo mueven si demostraron en la prueba histórica que aportan.</li><li>Reglas probadas y desactivadas por no superar a tu asignación fija: Filtro de tendencia, Rotación de sectores.</li><li>GD29: rinde 13,6% anual en dólares si cumple todos los pagos, 9,9% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>AL30: rinde 14,2% anual en dólares si cumple todos los pagos, 10,4% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>S0150: paga 2,65% mensual contra una inflación esperada que deja 1,09% de margen. Le gana al dólar solo si el CCL queda por debajo de $1.265 al 07/05/2027.</li></ul><h2>Riesgos</h2><ul><li>45% de la cartera depende de Argentina (bonos y pesos).</li><li>15% está en pesos: un salto del dólar reduce su valor en dólares.</li><li>En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de 18,9%.</li><li>Repetir &#x27;Covid 2020&#x27; costaría cerca de 9,3% de la cartera.</li></ul><h2>Cambios contra el mes anterior</h2><ul><li>Primera recomendación: no hay un mes anterior para comparar.</li></ul><h2>Límites que actuaron</h2><ul><li>Letra reducida de 10.0% a 5.0%: la deuda del Tesoro argentino no puede superar 35%.</li></ul><h2>Planes a 3 y 6 meses</h2><blockquote>Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. Los rangos son escenarios, no promesas.</blockquote><p>Prueba histórica: todavía sin hacer.</p><table><tr><th>Plan</th><th>Plazo</th><th>Esperado</th><th>Rango 10 a 90</th><th>Peor 5%</th><th>Reparto</th></tr><tr><td>Moderado</td><td>3 meses</td><td>+0,2%</td><td>-8,6% a +10,4%</td><td>-15,1%</td><td>S0080 20%, LIQUIDEZ 80%</td></tr><tr><td>Alto</td><td>3 meses</td><td>+0,2%</td><td>-8,6% a +10,4%</td><td>-15,1%</td><td>S0080 20%, LIQUIDEZ 80%</td></tr><tr><td>Moderado</td><td>6 meses</td><td>+0,7%</td><td>-14,4% a +15,9%</td><td>-19,7%</td><td>S0150 20%, LIQUIDEZ 80%</td></tr><tr><td>Alto</td><td>6 meses</td><td>+0,7%</td><td>-14,4% a +15,9%</td><td>-19,7%</td><td>S0150 20%, LIQUIDEZ 80%</td></tr></table><p>Resultados en dólares al final del plazo. &quot;Peor 5%&quot; es la pérdida promedio en el 5% de los escenarios más malos.</p><ul><li>Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).</li><li>Sin la inflación esperada de EE. UU. (s/d): se supone que el dólar sube igual que la inflación argentina, así que lo que está en dólares sale levemente optimista contra la inflación.</li><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li><li>Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 20 puntos.</li><li>El planificador todavía no pasó la prueba histórica.</li><li>La parte argentina tiene poca historia y cambios de reglas: evidencia débil.</li><li>No se calculan impuestos.</li><li>Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 30 puntos.</li></ul><h2>Argentina</h2><h3>Último mes</h3><ul><li><strong>Precios.</strong> La inflación de noviembre de 2026 fue 1,8% (27,0% en un año); las consultoras esperan 20,1% para los próximos 12 meses.</li><li><strong>Dólar y reservas.</strong> El dólar CCL bajó 1,4%, a $1.110; el dólar oficial bajó 1,4%, a $977; las reservas del BCRA subieron 4,5%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 17 pb, a 142 puntos; las acciones argentinas bajaron 1,8%, a US$124,34; la tasa BADLAR bajó 0,1 pp, a 28,4%.</li></ul><h3>Último año</h3><ul><li><strong>Dólar y reservas.</strong> El dólar CCL subió 19,9%, a $1.110; el dólar oficial subió 19,9%, a $977; las reservas del BCRA subieron 5,7%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 28 pb, a 142 puntos; las acciones argentinas subieron 5,0%, a US$124,34; la tasa BADLAR bajó 6,3 pp, a 28,4%.</li></ul><h2>Mundo</h2><h3>Último mes</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 bajó 1,3%, a US$831,02; el índice de emergentes se mantuvo en US$369,93; Brasil bajó 13,2%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 bajó 4,3%, a US$2.478,32; el índice de semiconductores bajó 3,9%, a US$2.026,70; el de robótica e IA bajó 3,3%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 2,7%, a US$50,43; el Brent subió 6,5%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,1 pp, a 2,8%; el índice dólar se mantuvo en 116,7; la volatilidad VIX subió 1,2, a 17,1.</li></ul><h3>Último año</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 subió 49,4%, a US$831,02; el índice de emergentes subió 25,2%, a US$369,93; Brasil subió 43,6%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 subió 114,4%, a US$2.478,32; el índice de semiconductores subió 74,3%, a US$2.026,70; el de robótica e IA subió 88,7%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 18,9%, a US$50,43; el Brent bajó 0,7%, a US$50,43; el oro subió 13,7%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,2 pp, a 2,8%; el índice dólar bajó 10,3%, a 116,7; la volatilidad VIX bajó 6,9, a 17,1.</li></ul></body></html>` | `<!doctype html><html lang='es'><meta charset='utf-8'><title>Informe 2026-12-08</title><style>body{font:15px/1.6 system-ui,sans-serif;max-width:820px;margin:32px auto;padding:0 16px;color:#1a1a19}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left}blockquote{color:#666;border-left:3px solid #ccc;margin:0;padding-left:12px}h2{margin-top:32px}</style><body><h1>Informe de inversión — diciembre de 2026</h1><p>Generado el 08/12/2026.</p><blockquote>Información generada automáticamente con fines educativos. No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola.</blockquote><h2>Avisos de datos</h2><ul><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li></ul><h2>En resumen</h2><ul><li>Argentina: la inflación de noviembre de 2026 fue 1,8%; el CCL bajó 1,4%, a $1.110; el riesgo país bajó 17 pb, a 142 puntos.</li><li>Mundo, último mes: el S&amp;P 500 bajó 1,3%, a US$831,02; el Nasdaq bajó 4,3%, a US$2.478,32; el petróleo subió 2,7%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li>Este mes: 35% mercado amplio, 10% tecnología e IA, 5% energía, 5% refugio, 30% bonos en dólares, 15% pesos.</li></ul><h2>Cartera sugerida</h2><table><tr><th>Instrumento</th><th>Clase</th><th>Peso</th><th>Motivo</th></tr><tr><td>SPY</td><td>Mercado amplio</td><td>20,0%</td><td>Peso del perfil</td></tr><tr><td>VEA</td><td>Mercado amplio</td><td>15,0%</td><td>Peso del perfil</td></tr><tr><td>QQQ</td><td>Tecnología e IA</td><td>10,0%</td><td>Peso del perfil</td></tr><tr><td>XLE</td><td>Energía</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GLD</td><td>Refugio</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GD29</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 13,6%, duración 1,1, ley Nueva York</td></tr><tr><td>AL30</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 14,2%, duración 1,4, ley argentina</td></tr><tr><td>S0150</td><td>Pesos</td><td>5,0%</td><td>TEM 2,65%, vence 07/05/2027</td></tr><tr><td>LIQUIDEZ</td><td>Pesos</td><td>10,0%</td><td>Caución o fondo money market: reserva y excedente de los límites</td></tr></table><h2>Compras con un aporte de $500.000</h2><table><tr><th>Instrumento</th><th>Cantidad</th><th>Precio</th><th>Monto</th></tr><tr><td>SPY</td><td>1</td><td>$92.241,67</td><td>$92.242</td></tr><tr><td>VEA</td><td>3</td><td>$28.700,79</td><td>$86.102</td></tr><tr><td>QQQ</td><td>0</td><td>$275.088,36</td><td>$0</td></tr><tr><td>XLE</td><td>0</td><td>$249.685,14</td><td>$0</td></tr><tr><td>GLD</td><td>0</td><td>$146.669,54</td><td>$0</td></tr><tr><td>GD29</td><td>130</td><td>$575,63</td><td>$74.833</td></tr><tr><td>AL30</td><td>129</td><td>$580,85</td><td>$74.930</td></tr><tr><td>S0150</td><td>28.493</td><td>$0,88</td><td>$25.000</td></tr><tr><td>LIQUIDEZ</td><td>—</td><td>—</td><td>$146.893</td></tr></table><ul><li>QQQ: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>XLE: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>GLD: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li></ul><h2>Por qué</h2><ul><li>El reparto base sale de tu perfil; las reglas solo lo mueven si demostraron en la prueba histórica que aportan.</li><li>Reglas probadas y desactivadas por no superar a tu asignación fija: Filtro de tendencia, Rotación de sectores.</li><li>GD29: rinde 13,6% anual en dólares si cumple todos los pagos, 9,9% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>AL30: rinde 14,2% anual en dólares si cumple todos los pagos, 10,4% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>S0150: paga 2,65% mensual contra una inflación esperada que deja 1,09% de margen. Le gana al dólar solo si el CCL queda por debajo de $1.265 al 07/05/2027.</li></ul><h2>Riesgos</h2><ul><li>45% de la cartera depende de Argentina (bonos y pesos).</li><li>15% está en pesos: un salto del dólar reduce su valor en dólares.</li><li>En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de 18,9%.</li><li>Repetir &#x27;Covid 2020&#x27; costaría cerca de 9,3% de la cartera.</li></ul><h2>Cambios contra el mes anterior</h2><ul><li>Primera recomendación: no hay un mes anterior para comparar.</li></ul><h2>Límites que actuaron</h2><ul><li>Letra reducida de 10.0% a 5.0%: la deuda del Tesoro argentino no puede superar 35%.</li></ul><h2>Planes a 3 y 6 meses</h2><blockquote>Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. Los rangos son escenarios, no promesas.</blockquote><p>Prueba histórica: todavía sin hacer.</p><table><tr><th>Plan</th><th>Plazo</th><th>Esperado</th><th>Rango 10 a 90</th><th>Peor 5%</th><th>Reparto</th></tr><tr><td>Moderado</td><td>3 meses</td><td>+0,2%</td><td>-8,6% a +10,4%</td><td>-15,1%</td><td>S0080 20%, LIQUIDEZ 80%</td></tr><tr><td>Alto</td><td>3 meses</td><td>+0,2%</td><td>-8,6% a +10,4%</td><td>-15,1%</td><td>S0080 20%, LIQUIDEZ 80%</td></tr><tr><td>Moderado</td><td>6 meses</td><td>+0,7%</td><td>-14,4% a +15,9%</td><td>-19,7%</td><td>S0150 20%, LIQUIDEZ 80%</td></tr><tr><td>Alto</td><td>6 meses</td><td>+0,7%</td><td>-14,4% a +15,9%</td><td>-19,7%</td><td>S0150 20%, LIQUIDEZ 80%</td></tr></table><p>Resultados en dólares al final del plazo. &quot;Peor 5%&quot; es la pérdida promedio en el 5% de los escenarios más malos.</p><ul><li>Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).</li><li>Sin la inflación esperada de EE. UU. (s/d): se supone que el dólar sube igual que la inflación argentina, así que lo que está en dólares sale levemente optimista contra la inflación.</li><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li><li>Plan sensible a los supuestos: si liquidez en pesos rinde menos de lo esperado, algún peso cambia 40 puntos.</li><li>El planificador todavía no pasó la prueba histórica.</li><li>La parte argentina tiene poca historia y cambios de reglas: evidencia débil.</li><li>No se calculan impuestos.</li><li>El costo de comprar y vender se reparte en 24 meses: si vendés al terminar el plazo, te queda menos que lo esperado y en un escenario malo perdés más.</li></ul><h2>Argentina</h2><h3>Último mes</h3><ul><li><strong>Precios.</strong> La inflación de noviembre de 2026 fue 1,8% (27,0% en un año); las consultoras esperan 20,1% para los próximos 12 meses.</li><li><strong>Dólar y reservas.</strong> El dólar CCL bajó 1,4%, a $1.110; el dólar oficial bajó 1,4%, a $977; las reservas del BCRA subieron 4,5%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 17 pb, a 142 puntos; las acciones argentinas bajaron 1,8%, a US$124,34; la tasa BADLAR bajó 0,1 pp, a 28,4%.</li></ul><h3>Último año</h3><ul><li><strong>Dólar y reservas.</strong> El dólar CCL subió 19,9%, a $1.110; el dólar oficial subió 19,9%, a $977; las reservas del BCRA subieron 5,7%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 28 pb, a 142 puntos; las acciones argentinas subieron 5,0%, a US$124,34; la tasa BADLAR bajó 6,3 pp, a 28,4%.</li></ul><h2>Mundo</h2><h3>Último mes</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 bajó 1,3%, a US$831,02; el índice de emergentes se mantuvo en US$369,93; Brasil bajó 13,2%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 bajó 4,3%, a US$2.478,32; el índice de semiconductores bajó 3,9%, a US$2.026,70; el de robótica e IA bajó 3,3%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 2,7%, a US$50,43; el Brent subió 6,5%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,1 pp, a 2,8%; el índice dólar se mantuvo en 116,7; la volatilidad VIX subió 1,2, a 17,1.</li></ul><h3>Último año</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 subió 49,4%, a US$831,02; el índice de emergentes subió 25,2%, a US$369,93; Brasil subió 43,6%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 subió 114,4%, a US$2.478,32; el índice de semiconductores subió 74,3%, a US$2.026,70; el de robótica e IA subió 88,7%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 18,9%, a US$50,43; el Brent bajó 0,7%, a US$50,43; el oro subió 13,7%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,2 pp, a 2,8%; el índice dólar bajó 10,3%, a 116,7; la volatilidad VIX bajó 6,9, a 17,1.</li></ul></body></html>` | `valor distinto` |
| `raiz.markdown` | `# Informe de inversión — diciembre de 2026

Generado el 08/12/2026.

> Información generada automáticamente con fines educativos. No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola.

## Avisos de datos
- Algunos cronogramas de bonos no están verificados contra el prospecto.

## En resumen
- Argentina: la inflación de noviembre de 2026 fue 1,8%; el CCL bajó 1,4%, a $1.110; el riesgo país bajó 17 pb, a 142 puntos.
- Mundo, último mes: el S&P 500 bajó 1,3%, a US$831,02; el Nasdaq bajó 4,3%, a US$2.478,32; el petróleo subió 2,7%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.
- Este mes: 35% mercado amplio, 10% tecnología e IA, 5% energía, 5% refugio, 30% bonos en dólares, 15% pesos.

## Cartera sugerida

| Instrumento | Clase | Peso | Motivo |
|---|---|---:|---|
| SPY | Mercado amplio | 20,0% | Peso del perfil |
| VEA | Mercado amplio | 15,0% | Peso del perfil |
| QQQ | Tecnología e IA | 10,0% | Peso del perfil |
| XLE | Energía | 5,0% | Peso del perfil |
| GLD | Refugio | 5,0% | Peso del perfil |
| GD29 | Bonos en dólares | 15,0% | TIR 13,6%, duración 1,1, ley Nueva York |
| AL30 | Bonos en dólares | 15,0% | TIR 14,2%, duración 1,4, ley argentina |
| S0150 | Pesos | 5,0% | TEM 2,65%, vence 07/05/2027 |
| LIQUIDEZ | Pesos | 10,0% | Caución o fondo money market: reserva y excedente de los límites |

## Compras con un aporte de $500.000

| Instrumento | Cantidad | Precio | Monto |
|---|---:|---:|---:|
| SPY | 1 | $92.241,67 | $92.242 |
| VEA | 3 | $28.700,79 | $86.102 |
| QQQ | 0 | $275.088,36 | $0 |
| XLE | 0 | $249.685,14 | $0 |
| GLD | 0 | $146.669,54 | $0 |
| GD29 | 130 | $575,63 | $74.833 |
| AL30 | 129 | $580,85 | $74.930 |
| S0150 | 28.493 | $0,88 | $25.000 |
| LIQUIDEZ | — | — | $146.893 |

- QQQ: No alcanza para 1 unidad: acumúlalo para el mes que viene.
- XLE: No alcanza para 1 unidad: acumúlalo para el mes que viene.
- GLD: No alcanza para 1 unidad: acumúlalo para el mes que viene.

## Por qué
- El reparto base sale de tu perfil; las reglas solo lo mueven si demostraron en la prueba histórica que aportan.
- Reglas probadas y desactivadas por no superar a tu asignación fija: Filtro de tendencia, Rotación de sectores.
- GD29: rinde 13,6% anual en dólares si cumple todos los pagos, 9,9% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.
- AL30: rinde 14,2% anual en dólares si cumple todos los pagos, 10,4% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.
- S0150: paga 2,65% mensual contra una inflación esperada que deja 1,09% de margen. Le gana al dólar solo si el CCL queda por debajo de $1.265 al 07/05/2027.

## Riesgos
- 45% de la cartera depende de Argentina (bonos y pesos).
- 15% está en pesos: un salto del dólar reduce su valor en dólares.
- En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de 18,9%.
- Repetir 'Covid 2020' costaría cerca de 9,3% de la cartera.

## Cambios contra el mes anterior
- Primera recomendación: no hay un mes anterior para comparar.

## Límites que actuaron
- Letra reducida de 10.0% a 5.0%: la deuda del Tesoro argentino no puede superar 35%.

## Planes a 3 y 6 meses

> Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. Los rangos son escenarios, no promesas.

Prueba histórica: todavía sin hacer.

| Plan | Plazo | Esperado | Rango 10 a 90 | Peor 5% | Reparto |
|---|---|---:|---|---:|---|
| Moderado | 3 meses | +0,2% | -8,6% a +10,4% | -15,1% | S0080 20%, LIQUIDEZ 80% |
| Alto | 3 meses | +0,2% | -8,6% a +10,4% | -15,1% | S0080 20%, LIQUIDEZ 80% |
| Moderado | 6 meses | +0,7% | -14,4% a +15,9% | -19,7% | S0150 20%, LIQUIDEZ 80% |
| Alto | 6 meses | +0,7% | -14,4% a +15,9% | -19,7% | S0150 20%, LIQUIDEZ 80% |

Resultados en dólares al final del plazo. "Peor 5%" es la pérdida promedio en el 5% de los escenarios más malos.

- Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).
- Sin la inflación esperada de EE. UU. (s/d): se supone que el dólar sube igual que la inflación argentina, así que lo que está en dólares sale levemente optimista contra la inflación.
- Algunos cronogramas de bonos no están verificados contra el prospecto.
- Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 20 puntos.
- El planificador todavía no pasó la prueba histórica.
- La parte argentina tiene poca historia y cambios de reglas: evidencia débil.
- No se calculan impuestos.
- Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 30 puntos.

## Argentina

### Último mes
- **Precios.** La inflación de noviembre de 2026 fue 1,8% (27,0% en un año); las consultoras esperan 20,1% para los próximos 12 meses.
- **Dólar y reservas.** El dólar CCL bajó 1,4%, a $1.110; el dólar oficial bajó 1,4%, a $977; las reservas del BCRA subieron 4,5%, a US$62.038.
- **Deuda, acciones y tasas.** El riesgo país bajó 17 pb, a 142 puntos; las acciones argentinas bajaron 1,8%, a US$124,34; la tasa BADLAR bajó 0,1 pp, a 28,4%.

### Último año
- **Dólar y reservas.** El dólar CCL subió 19,9%, a $1.110; el dólar oficial subió 19,9%, a $977; las reservas del BCRA subieron 5,7%, a US$62.038.
- **Deuda, acciones y tasas.** El riesgo país bajó 28 pb, a 142 puntos; las acciones argentinas subieron 5,0%, a US$124,34; la tasa BADLAR bajó 6,3 pp, a 28,4%.

## Mundo

### Último mes
- **Bolsas.** El S&P 500 bajó 1,3%, a US$831,02; el índice de emergentes se mantuvo en US$369,93; Brasil bajó 13,2%, a US$1.078,46.
- **Tecnología e inteligencia artificial.** El Nasdaq 100 bajó 4,3%, a US$2.478,32; el índice de semiconductores bajó 3,9%, a US$2.026,70; el de robótica e IA bajó 3,3%, a US$1.840,42.
- **Energía y refugio.** El petróleo WTI subió 2,7%, a US$50,43; el Brent subió 6,5%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.
- **Tasas y riesgo.** La tasa del Tesoro a 10 años subió 0,1 pp, a 2,8%; el índice dólar se mantuvo en 116,7; la volatilidad VIX subió 1,2, a 17,1.

### Último año
- **Bolsas.** El S&P 500 subió 49,4%, a US$831,02; el índice de emergentes subió 25,2%, a US$369,93; Brasil subió 43,6%, a US$1.078,46.
- **Tecnología e inteligencia artificial.** El Nasdaq 100 subió 114,4%, a US$2.478,32; el índice de semiconductores subió 74,3%, a US$2.026,70; el de robótica e IA subió 88,7%, a US$1.840,42.
- **Energía y refugio.** El petróleo WTI subió 18,9%, a US$50,43; el Brent bajó 0,7%, a US$50,43; el oro subió 13,7%, a US$1.321,37.
- **Tasas y riesgo.** La tasa del Tesoro a 10 años subió 0,2 pp, a 2,8%; el índice dólar bajó 10,3%, a 116,7; la volatilidad VIX bajó 6,9, a 17,1.
` | `# Informe de inversión — diciembre de 2026

Generado el 08/12/2026.

> Información generada automáticamente con fines educativos. No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola.

## Avisos de datos
- Algunos cronogramas de bonos no están verificados contra el prospecto.

## En resumen
- Argentina: la inflación de noviembre de 2026 fue 1,8%; el CCL bajó 1,4%, a $1.110; el riesgo país bajó 17 pb, a 142 puntos.
- Mundo, último mes: el S&P 500 bajó 1,3%, a US$831,02; el Nasdaq bajó 4,3%, a US$2.478,32; el petróleo subió 2,7%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.
- Este mes: 35% mercado amplio, 10% tecnología e IA, 5% energía, 5% refugio, 30% bonos en dólares, 15% pesos.

## Cartera sugerida

| Instrumento | Clase | Peso | Motivo |
|---|---|---:|---|
| SPY | Mercado amplio | 20,0% | Peso del perfil |
| VEA | Mercado amplio | 15,0% | Peso del perfil |
| QQQ | Tecnología e IA | 10,0% | Peso del perfil |
| XLE | Energía | 5,0% | Peso del perfil |
| GLD | Refugio | 5,0% | Peso del perfil |
| GD29 | Bonos en dólares | 15,0% | TIR 13,6%, duración 1,1, ley Nueva York |
| AL30 | Bonos en dólares | 15,0% | TIR 14,2%, duración 1,4, ley argentina |
| S0150 | Pesos | 5,0% | TEM 2,65%, vence 07/05/2027 |
| LIQUIDEZ | Pesos | 10,0% | Caución o fondo money market: reserva y excedente de los límites |

## Compras con un aporte de $500.000

| Instrumento | Cantidad | Precio | Monto |
|---|---:|---:|---:|
| SPY | 1 | $92.241,67 | $92.242 |
| VEA | 3 | $28.700,79 | $86.102 |
| QQQ | 0 | $275.088,36 | $0 |
| XLE | 0 | $249.685,14 | $0 |
| GLD | 0 | $146.669,54 | $0 |
| GD29 | 130 | $575,63 | $74.833 |
| AL30 | 129 | $580,85 | $74.930 |
| S0150 | 28.493 | $0,88 | $25.000 |
| LIQUIDEZ | — | — | $146.893 |

- QQQ: No alcanza para 1 unidad: acumúlalo para el mes que viene.
- XLE: No alcanza para 1 unidad: acumúlalo para el mes que viene.
- GLD: No alcanza para 1 unidad: acumúlalo para el mes que viene.

## Por qué
- El reparto base sale de tu perfil; las reglas solo lo mueven si demostraron en la prueba histórica que aportan.
- Reglas probadas y desactivadas por no superar a tu asignación fija: Filtro de tendencia, Rotación de sectores.
- GD29: rinde 13,6% anual en dólares si cumple todos los pagos, 9,9% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.
- AL30: rinde 14,2% anual en dólares si cumple todos los pagos, 10,4% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.
- S0150: paga 2,65% mensual contra una inflación esperada que deja 1,09% de margen. Le gana al dólar solo si el CCL queda por debajo de $1.265 al 07/05/2027.

## Riesgos
- 45% de la cartera depende de Argentina (bonos y pesos).
- 15% está en pesos: un salto del dólar reduce su valor en dólares.
- En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de 18,9%.
- Repetir 'Covid 2020' costaría cerca de 9,3% de la cartera.

## Cambios contra el mes anterior
- Primera recomendación: no hay un mes anterior para comparar.

## Límites que actuaron
- Letra reducida de 10.0% a 5.0%: la deuda del Tesoro argentino no puede superar 35%.

## Planes a 3 y 6 meses

> Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. Los rangos son escenarios, no promesas.

Prueba histórica: todavía sin hacer.

| Plan | Plazo | Esperado | Rango 10 a 90 | Peor 5% | Reparto |
|---|---|---:|---|---:|---|
| Moderado | 3 meses | +0,2% | -8,6% a +10,4% | -15,1% | S0080 20%, LIQUIDEZ 80% |
| Alto | 3 meses | +0,2% | -8,6% a +10,4% | -15,1% | S0080 20%, LIQUIDEZ 80% |
| Moderado | 6 meses | +0,7% | -14,4% a +15,9% | -19,7% | S0150 20%, LIQUIDEZ 80% |
| Alto | 6 meses | +0,7% | -14,4% a +15,9% | -19,7% | S0150 20%, LIQUIDEZ 80% |

Resultados en dólares al final del plazo. "Peor 5%" es la pérdida promedio en el 5% de los escenarios más malos.

- Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).
- Sin la inflación esperada de EE. UU. (s/d): se supone que el dólar sube igual que la inflación argentina, así que lo que está en dólares sale levemente optimista contra la inflación.
- Algunos cronogramas de bonos no están verificados contra el prospecto.
- Plan sensible a los supuestos: si liquidez en pesos rinde menos de lo esperado, algún peso cambia 40 puntos.
- El planificador todavía no pasó la prueba histórica.
- La parte argentina tiene poca historia y cambios de reglas: evidencia débil.
- No se calculan impuestos.
- El costo de comprar y vender se reparte en 24 meses: si vendés al terminar el plazo, te queda menos que lo esperado y en un escenario malo perdés más.

## Argentina

### Último mes
- **Precios.** La inflación de noviembre de 2026 fue 1,8% (27,0% en un año); las consultoras esperan 20,1% para los próximos 12 meses.
- **Dólar y reservas.** El dólar CCL bajó 1,4%, a $1.110; el dólar oficial bajó 1,4%, a $977; las reservas del BCRA subieron 4,5%, a US$62.038.
- **Deuda, acciones y tasas.** El riesgo país bajó 17 pb, a 142 puntos; las acciones argentinas bajaron 1,8%, a US$124,34; la tasa BADLAR bajó 0,1 pp, a 28,4%.

### Último año
- **Dólar y reservas.** El dólar CCL subió 19,9%, a $1.110; el dólar oficial subió 19,9%, a $977; las reservas del BCRA subieron 5,7%, a US$62.038.
- **Deuda, acciones y tasas.** El riesgo país bajó 28 pb, a 142 puntos; las acciones argentinas subieron 5,0%, a US$124,34; la tasa BADLAR bajó 6,3 pp, a 28,4%.

## Mundo

### Último mes
- **Bolsas.** El S&P 500 bajó 1,3%, a US$831,02; el índice de emergentes se mantuvo en US$369,93; Brasil bajó 13,2%, a US$1.078,46.
- **Tecnología e inteligencia artificial.** El Nasdaq 100 bajó 4,3%, a US$2.478,32; el índice de semiconductores bajó 3,9%, a US$2.026,70; el de robótica e IA bajó 3,3%, a US$1.840,42.
- **Energía y refugio.** El petróleo WTI subió 2,7%, a US$50,43; el Brent subió 6,5%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.
- **Tasas y riesgo.** La tasa del Tesoro a 10 años subió 0,1 pp, a 2,8%; el índice dólar se mantuvo en 116,7; la volatilidad VIX subió 1,2, a 17,1.

### Último año
- **Bolsas.** El S&P 500 subió 49,4%, a US$831,02; el índice de emergentes subió 25,2%, a US$369,93; Brasil subió 43,6%, a US$1.078,46.
- **Tecnología e inteligencia artificial.** El Nasdaq 100 subió 114,4%, a US$2.478,32; el índice de semiconductores subió 74,3%, a US$2.026,70; el de robótica e IA subió 88,7%, a US$1.840,42.
- **Energía y refugio.** El petróleo WTI subió 18,9%, a US$50,43; el Brent bajó 0,7%, a US$50,43; el oro subió 13,7%, a US$1.321,37.
- **Tasas y riesgo.** La tasa del Tesoro a 10 años subió 0,2 pp, a 2,8%; el índice dólar bajó 10,3%, a 116,7; la volatilidad VIX bajó 6,9, a 17,1.
` | `valor distinto` |

## 07_api_actual.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.paquete.tenencia_costo_meses` | `<ausente>` | `24` | `clave nueva` |
| `raiz.paquete.escenarios.12.R[0][0]` | `-0.052912` | `-0.04758` | `0.005332000000000003` |
| `raiz.paquete.escenarios.12.R[0][1]` | `0.115605` | `0.121853` | `0.0062480000000000036` |
| `raiz.paquete.escenarios.12.R[0][2]` | `0.377316` | `0.38512` | `0.007804000000000033` |
| `raiz.paquete.escenarios.12.R[0][3]` | `0.067847` | `0.074112` | `0.006264999999999993` |
| `raiz.paquete.escenarios.12.R[0][6]` | `0.126624` | `0.132903` | `0.006279000000000007` |
| `raiz.paquete.escenarios.12.R[1][0]` | `-0.013947` | `-0.008396` | `0.005550999999999999` |
| `raiz.paquete.escenarios.12.R[1][1]` | `0.175528` | `0.182111` | `0.0065830000000000055` |
| `raiz.paquete.escenarios.12.R[1][2]` | `0.211437` | `0.218301` | `0.006863999999999981` |
| `raiz.paquete.escenarios.12.R[1][3]` | `0.159711` | `0.166514` | `0.0068030000000000035` |
| `raiz.paquete.escenarios.12.R[1][6]` | `0.129026` | `0.135319` | `0.006292999999999993` |
| `raiz.paquete.escenarios.12.R[2][0]` | `0.000409` | `0.006041` | `0.005632000000000001` |
| `raiz.paquete.escenarios.12.R[2][1]` | `0.238563` | `0.2455` | `0.006936999999999999` |
| `raiz.paquete.escenarios.12.R[2][2]` | `0.323814` | `0.331315` | `0.007501000000000035` |
| `raiz.paquete.escenarios.12.R[2][3]` | `0.256465` | `0.263836` | `0.007371000000000016` |
| `raiz.paquete.escenarios.12.R[2][6]` | `0.124922` | `0.131192` | `0.006269999999999998` |
| `raiz.paquete.escenarios.12.R[3][0]` | `0.017206` | `0.022932` | `0.005726000000000002` |
| `raiz.paquete.escenarios.12.R[3][1]` | `0.094546` | `0.100676` | `0.0061299999999999966` |
| `raiz.paquete.escenarios.12.R[3][2]` | `0.312642` | `0.32008` | `0.007438` |
| `raiz.paquete.escenarios.12.R[3][3]` | `0.352532` | `0.360467` | `0.00793499999999997` |
| `raiz.paquete.escenarios.12.R[3][6]` | `0.121832` | `0.128084` | `0.0062520000000000076` |
| `raiz.paquete.escenarios.12.R[4][0]` | `-0.033609` | `-0.028168` | `0.005441000000000001` |
| `raiz.paquete.escenarios.12.R[4][1]` | `-0.025535` | `-0.020078` | `0.005457` |
| `raiz.paquete.escenarios.12.R[4][2]` | `0.098732` | `0.104958` | `0.006225999999999995` |
| `raiz.paquete.escenarios.12.R[4][3]` | `0.340009` | `0.347871` | `0.00786199999999998` |
| `raiz.paquete.escenarios.12.R[4][6]` | `0.12098` | `0.127228` | `0.0062480000000000036` |
| `raiz.paquete.escenarios.12.R[5][0]` | `-0.07898` | `-0.073795` | `0.005184999999999995` |
| `raiz.paquete.escenarios.12.R[5][1]` | `-0.029354` | `-0.023918` | `0.005436000000000003` |
| `raiz.paquete.escenarios.12.R[5][2]` | `0.051314` | `0.057271` | `0.005957000000000004` |
| `raiz.paquete.escenarios.12.R[5][3]` | `0.394772` | `0.402954` | `0.008181999999999967` |
| `raiz.paquete.escenarios.12.R[5][6]` | `0.123965` | `0.13023` | `0.006265000000000007` |
| `raiz.paquete.escenarios.12.R[6][0]` | `-0.138286` | `-0.133435` | `0.004850999999999994` |
| `raiz.paquete.escenarios.12.R[6][1]` | `-0.145584` | `-0.140799` | `0.004784999999999984` |
| `raiz.paquete.escenarios.12.R[6][2]` | `-0.156811` | `-0.152033` | `0.0047780000000000045` |
| `raiz.paquete.escenarios.12.R[6][3]` | `0.370097` | `0.378134` | `0.008037000000000016` |
| `raiz.paquete.escenarios.12.R[6][6]` | `0.123268` | `0.129529` | `0.006261000000000003` |
| `raiz.paquete.escenarios.12.R[7][0]` | `-0.120823` | `-0.115873` | `0.004949999999999996` |
| `raiz.paquete.escenarios.12.R[7][1]` | `-0.078058` | `-0.072894` | `0.005164000000000002` |
| `raiz.paquete.escenarios.12.R[7][2]` | `-0.205378` | `-0.200876` | `0.004502000000000006` |
| `raiz.paquete.escenarios.12.R[7][3]` | `0.331985` | `0.339799` | `0.007814000000000043` |
| `raiz.paquete.escenarios.12.R[7][6]` | `0.125494` | `0.131768` | `0.006274000000000002` |
| `raiz.paquete.escenarios.12.R[8][0]` | `-0.072988` | `-0.067769` | `0.005219000000000001` |
| `raiz.paquete.escenarios.12.R[8][1]` | `-0.070512` | `-0.065307` | `0.005205000000000001` |
| `raiz.paquete.escenarios.12.R[8][2]` | `-0.238891` | `-0.234579` | `0.0043119999999999825` |
| `raiz.paquete.escenarios.12.R[8][3]` | `0.303261` | `0.310907` | `0.007645999999999986` |
| `raiz.paquete.escenarios.12.R[8][6]` | `0.124071` | `0.130336` | `0.006265000000000007` |
| `raiz.paquete.escenarios.12.R[9][0]` | `-0.063923` | `-0.058653` | `0.005269999999999997` |
| `raiz.paquete.escenarios.12.R[9][1]` | `-0.138013` | `-0.133186` | `0.004826999999999998` |
| `raiz.paquete.escenarios.12.R[9][2]` | `-0.229308` | `-0.224941` | `0.00436700000000001` |
| `raiz.paquete.escenarios.12.R[9][3]` | `0.201126` | `0.208173` | `0.007046999999999998` |
| … | (+7659 más) | | |

## 08_corrida_ia_simulada.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.analisis_ia.huella_foto` | `f11f44346e5ed2744a25788f809ebb5a900cf69532e16038fda082ac9fc5a463` | `5012ca5b4a2e420514bc86b5851ebcd4f4a2858102238c4e5f79c3d8c1a1458c` | `valor distinto` |
| `raiz.planes.avisos[3]` | `Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 20 puntos.` | `Plan sensible a los supuestos: si liquidez en pesos rinde menos de lo esperado, algún peso cambia 40 puntos.` | `valor distinto` |
| `raiz.planes.avisos[7]` | `Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 30 puntos.` | `El costo de comprar y vender se reparte en 24 meses: si vendés al terminar el plazo, te queda menos que lo esperado y en un escenario malo perdés más.` | `valor distinto` |
| `raiz.planes.huella` | `75fc0ac93347f682` | `006939381fce66ee` | `valor distinto` |
| `raiz.planes.planes[0].tope` | `0.15034866283227866` | `0.14610792345994775` | `-0.0042407393723309095` |
| `raiz.planes.planes[1].tope` | `0.20417077837081377` | `0.19588193589790884` | `-0.008288842472904928` |
| `raiz.planes.planes[2].tope` | `0.19044956321628326` | `0.18710904847599488` | `-0.003340514740288375` |
| `raiz.planes.planes[3].tope` | `0.25781379151239575` | `0.2513181235639429` | `-0.0064956679484528546` |
