# Diferencias de golden master

## 01_corrida_mensual.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.planes.avisos[3]` | `Plan sensible a los supuestos: si liquidez en pesos rinde menos de lo esperado, algún peso cambia 20 puntos.` | `Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 20 puntos.` | `valor distinto` |
| `raiz.planes.avisos[5]` | `No se calculan impuestos.` | `La parte argentina tiene poca historia y cambios de reglas: evidencia débil.` | `valor distinto` |
| `raiz.planes.avisos[6]` | `La parte argentina tiene poca historia y cambios de reglas: evidencia débil.` | `No se calculan impuestos.` | `valor distinto` |
| `raiz.planes.avisos[7]` | `Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 25 puntos.` | `Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 30 puntos.` | `valor distinto` |
| `raiz.planes.huella` | `b2419cf8be8ae428` | `cd32bd688b169eea` | `valor distinto` |
| `raiz.planes.planes[0].clases.dolares` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[0].clases.mercado_amplio` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[0].clases.pesos` | `<ausente>` | `20` | `clave nueva` |
| `raiz.planes.planes[0].clases.liquidez` | `90` | `80` | `-10` |
| `raiz.planes.planes[0].cvar` | `0.17030490501694912` | `0.15142360205614225` | `-0.018881302960806867` |
| `raiz.planes.planes[0].esperado` | `0.0004570747661016925` | `0.001684631036897713` | `0.0012275562707960205` |
| `raiz.planes.planes[0].p10` | `-0.08130949999999999` | `-0.0856906` | `-0.004381100000000013` |
| `raiz.planes.planes[0].p90` | `0.09401435000000001` | `0.10377100000000002` | `0.009756650000000006` |
| `raiz.planes.planes[0].posiciones.len` | `4` | `2` | `largo 4 != 2` |
| `raiz.planes.planes[0].posiciones[0].peso` | `2.8571428571428568` | `20.0` | `17.142857142857142` |
| `raiz.planes.planes[0].posiciones[0].ticker` | `SPY` | `S0080` | `valor distinto` |
| `raiz.planes.planes[0].posiciones[1].peso` | `2.142857142857143` | `80.0` | `77.85714285714286` |
| `raiz.planes.planes[0].posiciones[1].ticker` | `VEA` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[0].prob_perdida` | `0.5064406779661016` | `0.5116444882014042` | `0.005203810235302586` |
| `raiz.planes.planes[0].tope` | `0.1486839011569014` | `0.15034866283227866` | `0.0016647616753772687` |
| `raiz.planes.planes[1].clases.acciones_ar` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[1].clases.dolares` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[1].clases.pesos` | `<ausente>` | `20` | `clave nueva` |
| `raiz.planes.planes[1].clases.liquidez` | `90` | `80` | `-10` |
| `raiz.planes.planes[1].cvar` | `0.17362714461016945` | `0.15142360205614225` | `-0.022203542554027206` |
| `raiz.planes.planes[1].esperado` | `7.455080677966006e-05` | `0.001684631036897713` | `0.001610080230118053` |
| `raiz.planes.planes[1].p10` | `-0.08443350000000001` | `-0.0856906` | `-0.0012570999999999971` |
| `raiz.planes.planes[1].p90` | `0.10084925` | `0.10377100000000002` | `0.0029217500000000146` |
| `raiz.planes.planes[1].posiciones.len` | `6` | `2` | `largo 6 != 2` |
| `raiz.planes.planes[1].posiciones[0].peso` | `1.25` | `20.0` | `18.75` |
| `raiz.planes.planes[1].posiciones[0].ticker` | `BYMA` | `S0080` | `valor distinto` |
| `raiz.planes.planes[1].posiciones[1].peso` | `1.25` | `80.0` | `78.75` |
| `raiz.planes.planes[1].posiciones[1].ticker` | `CEPU` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[1].prob_perdida` | `0.5172881355932202` | `0.5116444882014042` | `-0.005643647391815998` |
| `raiz.planes.planes[1].tope` | `0.20502617334152903` | `0.20417077837081377` | `-0.0008553949707152675` |
| `raiz.planes.planes[2].clases.mercado_amplio` | `25` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[2].clases.liquidez` | `55` | `80` | `25` |
| `raiz.planes.planes[2].cvar` | `0.16577335310344823` | `0.1968917598705659` | `0.031118406767117662` |
| `raiz.planes.planes[2].esperado` | `0.011393072689655169` | `0.006528306592936153` | `-0.004864766096719016` |
| `raiz.planes.planes[2].p10` | `-0.11602015` | `-0.14389860000000002` | `-0.027878450000000013` |
| `raiz.planes.planes[2].p90` | `0.11692430000000002` | `0.1585998` | `0.04167549999999999` |
| `raiz.planes.planes[2].posiciones.len` | `4` | `2` | `largo 4 != 2` |
| `raiz.planes.planes[2].posiciones[0].peso` | `14.285714285714285` | `20.0` | `5.714285714285715` |
| `raiz.planes.planes[2].posiciones[0].ticker` | `SPY` | `S0150` | `valor distinto` |
| `raiz.planes.planes[2].posiciones[1].peso` | `10.714285714285714` | `80.0` | `69.28571428571429` |
| `raiz.planes.planes[2].posiciones[1].ticker` | `VEA` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[2].prob_perdida` | `0.39310344827586213` | `0.4843942759296666` | `0.09129082765380447` |
| `raiz.planes.planes[2].tope` | `0.1908620489327412` | `0.19044956321628326` | `-0.00041248571645793874` |
| `raiz.planes.planes[3].clases.mercado_amplio` | `25` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[3].clases.liquidez` | `55` | `80` | `25` |
| … | (+11 más) | | |

## 02_planes_grilla.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.grilla[0].resultado.costo_estimado` | `1080.0` | `1050.0` | `-30.0` |
| `raiz.grilla[0].resultado.metricas.contribuciones.bonos_usd` | `0.0775580622857142` | `0.16100538` | `0.0834473177142858` |
| `raiz.grilla[0].resultado.metricas.contribuciones.energia` | `0.013299558571428581` | `0.018511140000000006` | `0.005211581428571425` |
| `raiz.grilla[0].resultado.metricas.contribuciones.liquidez` | `0.018994999428571437` | `0.01520646` | `-0.0037885394285714375` |
| `raiz.grilla[0].resultado.metricas.contribuciones.mercado_amplio` | `0.058771171999999997` | `0.07124586` | `0.012474687999999998` |
| `raiz.grilla[0].resultado.metricas.contribuciones.pesos` | `0.009396592285714288` | `0.0071112300000000005` | `-0.0022853622857142873` |
| `raiz.grilla[0].resultado.metricas.contribuciones.refugio` | `0.006049978857142858` | `0.0092777` | `0.003227721142857142` |
| `raiz.grilla[0].resultado.metricas.contribuciones.tecnologia_ia` | `0.0228561662857143` | `0.034639899999999994` | `0.011783733714285694` |
| `raiz.grilla[0].resultado.metricas.cvar` | `0.20692652971428563` | `0.31699766999999995` | `0.11007114028571433` |
| `raiz.grilla[0].resultado.metricas.esperado` | `0.058156320799999994` | `0.058456341937499975` | `0.00030002113749998116` |
| `raiz.grilla[0].resultado.metricas.p10` | `-0.07856620000000002` | `-0.09145265000000001` | `-0.012886449999999994` |
| `raiz.grilla[0].resultado.metricas.p50` | `0.047609` | `0.0576541` | `0.010045100000000001` |
| `raiz.grilla[0].resultado.metricas.p90` | `0.21858335` | `0.23130369999999997` | `0.012720349999999964` |
| `raiz.grilla[0].resultado.metricas.peor.valor` | `-0.37687465000000003` | `-0.37070724999999993` | `0.006167400000000101` |
| `raiz.grilla[0].resultado.metricas.prob_perdida` | `0.29714285714285715` | `0.2803571428571429` | `-0.016785714285714237` |
| `raiz.grilla[0].resultado.metricas.var` | `0.11443130000000001` | `0.14278490000000002` | `0.028353600000000007` |
| `raiz.grilla[0].resultado.real.cvar` | `0.22800974828571424` | `0.30331336` | `0.07530361171428573` |
| `raiz.grilla[0].resultado.real.esperado` | `0.06906127394285716` | `0.0693612527142857` | `0.00029997877142853846` |
| `raiz.grilla[0].resultado.real.p10` | `-0.13228135` | `-0.13548824999999998` | `-0.0032068999999999848` |
| `raiz.grilla[0].resultado.real.p90` | `0.2949081` | `0.2988151` | `0.003906999999999994` |
| `raiz.grilla[0].resultado.real.prob_perder` | `0.3634285714285715` | `0.3644642857142857` | `0.0010357142857141954` |
| `raiz.grilla[1].resultado.costo_estimado` | `5400.0` | `5250.0` | `-150.0` |
| `raiz.grilla[1].resultado.metricas.contribuciones.bonos_usd` | `0.0775580622857142` | `0.16100538` | `0.0834473177142858` |
| `raiz.grilla[1].resultado.metricas.contribuciones.energia` | `0.013299558571428581` | `0.018511140000000006` | `0.005211581428571425` |
| `raiz.grilla[1].resultado.metricas.contribuciones.liquidez` | `0.018994999428571437` | `0.01520646` | `-0.0037885394285714375` |
| `raiz.grilla[1].resultado.metricas.contribuciones.mercado_amplio` | `0.058771171999999997` | `0.07124586` | `0.012474687999999998` |
| `raiz.grilla[1].resultado.metricas.contribuciones.pesos` | `0.009396592285714288` | `0.0071112300000000005` | `-0.0022853622857142873` |
| `raiz.grilla[1].resultado.metricas.contribuciones.refugio` | `0.006049978857142858` | `0.0092777` | `0.003227721142857142` |
| `raiz.grilla[1].resultado.metricas.contribuciones.tecnologia_ia` | `0.0228561662857143` | `0.034639899999999994` | `0.011783733714285694` |
| `raiz.grilla[1].resultado.metricas.cvar` | `0.20692652971428563` | `0.31699766999999995` | `0.11007114028571433` |
| `raiz.grilla[1].resultado.metricas.esperado` | `0.058156320799999994` | `0.058456341937499975` | `0.00030002113749998116` |
| `raiz.grilla[1].resultado.metricas.p10` | `-0.07856620000000002` | `-0.09145265000000001` | `-0.012886449999999994` |
| `raiz.grilla[1].resultado.metricas.p50` | `0.047609` | `0.0576541` | `0.010045100000000001` |
| `raiz.grilla[1].resultado.metricas.p90` | `0.21858335` | `0.23130369999999997` | `0.012720349999999964` |
| `raiz.grilla[1].resultado.metricas.peor.valor` | `-0.37687465000000003` | `-0.37070724999999993` | `0.006167400000000101` |
| `raiz.grilla[1].resultado.metricas.prob_perdida` | `0.29714285714285715` | `0.2803571428571429` | `-0.016785714285714237` |
| `raiz.grilla[1].resultado.metricas.var` | `0.11443130000000001` | `0.14278490000000002` | `0.028353600000000007` |
| `raiz.grilla[1].resultado.real.cvar` | `0.22800974828571424` | `0.30331336` | `0.07530361171428573` |
| `raiz.grilla[1].resultado.real.esperado` | `0.06906127394285716` | `0.0693612527142857` | `0.00029997877142853846` |
| `raiz.grilla[1].resultado.real.p10` | `-0.13228135` | `-0.13548824999999998` | `-0.0032068999999999848` |
| `raiz.grilla[1].resultado.real.p90` | `0.2949081` | `0.2988151` | `0.003906999999999994` |
| `raiz.grilla[1].resultado.real.prob_perder` | `0.3634285714285715` | `0.3644642857142857` | `0.0010357142857141954` |
| `raiz.grilla[2].resultado.costo_estimado` | `540000.0` | `525000.0` | `-15000.0` |
| `raiz.grilla[2].resultado.metricas.contribuciones.bonos_usd` | `0.0775580622857142` | `0.16100538` | `0.0834473177142858` |
| `raiz.grilla[2].resultado.metricas.contribuciones.energia` | `0.013299558571428581` | `0.018511140000000006` | `0.005211581428571425` |
| `raiz.grilla[2].resultado.metricas.contribuciones.liquidez` | `0.018994999428571437` | `0.01520646` | `-0.0037885394285714375` |
| `raiz.grilla[2].resultado.metricas.contribuciones.mercado_amplio` | `0.058771171999999997` | `0.07124586` | `0.012474687999999998` |
| `raiz.grilla[2].resultado.metricas.contribuciones.pesos` | `0.009396592285714288` | `0.0071112300000000005` | `-0.0022853622857142873` |
| `raiz.grilla[2].resultado.metricas.contribuciones.refugio` | `0.006049978857142858` | `0.0092777` | `0.003227721142857142` |
| `raiz.grilla[2].resultado.metricas.contribuciones.tecnologia_ia` | `0.0228561662857143` | `0.034639899999999994` | `0.011783733714285694` |
| … | (+11545 más) | | |

## 06_informes_texto.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.html` | `<!doctype html><html lang='es'><meta charset='utf-8'><title>Informe 2026-12-08</title><style>body{font:15px/1.6 system-ui,sans-serif;max-width:820px;margin:32px auto;padding:0 16px;color:#1a1a19}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left}blockquote{color:#666;border-left:3px solid #ccc;margin:0;padding-left:12px}h2{margin-top:32px}</style><body><h1>Informe de inversión — diciembre de 2026</h1><p>Generado el 08/12/2026.</p><blockquote>Información generada automáticamente con fines educativos. No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola.</blockquote><h2>Avisos de datos</h2><ul><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li></ul><h2>En resumen</h2><ul><li>Argentina: la inflación de noviembre de 2026 fue 1,8%; el CCL bajó 1,4%, a $1.110; el riesgo país bajó 17 pb, a 142 puntos.</li><li>Mundo, último mes: el S&amp;P 500 bajó 1,3%, a US$831,02; el Nasdaq bajó 4,3%, a US$2.478,32; el petróleo subió 2,7%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li>Este mes: 35% mercado amplio, 10% tecnología e IA, 5% energía, 5% refugio, 30% bonos en dólares, 15% pesos.</li></ul><h2>Cartera sugerida</h2><table><tr><th>Instrumento</th><th>Clase</th><th>Peso</th><th>Motivo</th></tr><tr><td>SPY</td><td>Mercado amplio</td><td>20,0%</td><td>Peso del perfil</td></tr><tr><td>VEA</td><td>Mercado amplio</td><td>15,0%</td><td>Peso del perfil</td></tr><tr><td>QQQ</td><td>Tecnología e IA</td><td>10,0%</td><td>Peso del perfil</td></tr><tr><td>XLE</td><td>Energía</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GLD</td><td>Refugio</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GD29</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 13,6%, duración 1,1, ley Nueva York</td></tr><tr><td>AL30</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 14,2%, duración 1,4, ley argentina</td></tr><tr><td>S0150</td><td>Pesos</td><td>5,0%</td><td>TEM 2,65%, vence 07/05/2027</td></tr><tr><td>LIQUIDEZ</td><td>Pesos</td><td>10,0%</td><td>Caución o fondo money market: reserva y excedente de los límites</td></tr></table><h2>Compras con un aporte de $500.000</h2><table><tr><th>Instrumento</th><th>Cantidad</th><th>Precio</th><th>Monto</th></tr><tr><td>SPY</td><td>1</td><td>$92.241,67</td><td>$92.242</td></tr><tr><td>VEA</td><td>3</td><td>$28.700,79</td><td>$86.102</td></tr><tr><td>QQQ</td><td>0</td><td>$275.088,36</td><td>$0</td></tr><tr><td>XLE</td><td>0</td><td>$249.685,14</td><td>$0</td></tr><tr><td>GLD</td><td>0</td><td>$146.669,54</td><td>$0</td></tr><tr><td>GD29</td><td>130</td><td>$575,63</td><td>$74.833</td></tr><tr><td>AL30</td><td>129</td><td>$580,85</td><td>$74.930</td></tr><tr><td>S0150</td><td>28.493</td><td>$0,88</td><td>$25.000</td></tr><tr><td>LIQUIDEZ</td><td>—</td><td>—</td><td>$146.893</td></tr></table><ul><li>QQQ: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>XLE: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>GLD: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li></ul><h2>Por qué</h2><ul><li>El reparto base sale de tu perfil; las reglas solo lo mueven si demostraron en la prueba histórica que aportan.</li><li>Reglas probadas y desactivadas por no superar a tu asignación fija: Filtro de tendencia, Rotación de sectores.</li><li>GD29: rinde 13,6% anual en dólares si cumple todos los pagos, 9,9% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>AL30: rinde 14,2% anual en dólares si cumple todos los pagos, 10,4% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>S0150: paga 2,65% mensual contra una inflación esperada que deja 1,09% de margen. Le gana al dólar solo si el CCL queda por debajo de $1.265 al 07/05/2027.</li></ul><h2>Riesgos</h2><ul><li>45% de la cartera depende de Argentina (bonos y pesos).</li><li>15% está en pesos: un salto del dólar reduce su valor en dólares.</li><li>En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de 18,9%.</li><li>Repetir &#x27;Covid 2020&#x27; costaría cerca de 9,3% de la cartera.</li></ul><h2>Cambios contra el mes anterior</h2><ul><li>Primera recomendación: no hay un mes anterior para comparar.</li></ul><h2>Límites que actuaron</h2><ul><li>Letra reducida de 10.0% a 5.0%: la deuda del Tesoro argentino no puede superar 35%.</li></ul><h2>Planes a 3 y 6 meses</h2><blockquote>Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. Los rangos son escenarios, no promesas.</blockquote><p>Prueba histórica: todavía sin hacer.</p><table><tr><th>Plan</th><th>Plazo</th><th>Esperado</th><th>Rango 10 a 90</th><th>Peor 5%</th><th>Reparto</th></tr><tr><td>Moderado</td><td>3 meses</td><td>+0,0%</td><td>-8,1% a +9,4%</td><td>-17,0%</td><td>SPY 3%, VEA 2%, DOLARES 5%, LIQUIDEZ 90%</td></tr><tr><td>Alto</td><td>3 meses</td><td>+0,0%</td><td>-8,4% a +10,1%</td><td>-17,4%</td><td>BYMA 1%, CEPU 1%, ALUA 1%, PAMP 1%, DOLARES 5%, LIQUIDEZ 90%</td></tr><tr><td>Moderado</td><td>6 meses</td><td>+1,1%</td><td>-11,6% a +11,7%</td><td>-16,6%</td><td>SPY 14%, VEA 11%, S0150 20%, LIQUIDEZ 55%</td></tr><tr><td>Alto</td><td>6 meses</td><td>+1,1%</td><td>-11,6% a +11,7%</td><td>-16,6%</td><td>SPY 14%, VEA 11%, S0150 20%, LIQUIDEZ 55%</td></tr></table><p>Resultados en dólares al final del plazo. &quot;Peor 5%&quot; es la pérdida promedio en el 5% de los escenarios más malos.</p><ul><li>Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).</li><li>Sin la inflación esperada de EE. UU. (s/d): se supone que el dólar sube igual que la inflación argentina, así que lo que está en dólares sale levemente optimista contra la inflación.</li><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li><li>Plan sensible a los supuestos: si liquidez en pesos rinde menos de lo esperado, algún peso cambia 20 puntos.</li><li>El planificador todavía no pasó la prueba histórica.</li><li>No se calculan impuestos.</li><li>La parte argentina tiene poca historia y cambios de reglas: evidencia débil.</li><li>Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 25 puntos.</li></ul><h2>Argentina</h2><h3>Último mes</h3><ul><li><strong>Precios.</strong> La inflación de noviembre de 2026 fue 1,8% (27,0% en un año); las consultoras esperan 20,1% para los próximos 12 meses.</li><li><strong>Dólar y reservas.</strong> El dólar CCL bajó 1,4%, a $1.110; el dólar oficial bajó 1,4%, a $977; las reservas del BCRA subieron 4,5%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 17 pb, a 142 puntos; las acciones argentinas bajaron 1,8%, a US$124,34; la tasa BADLAR bajó 0,1 pp, a 28,4%.</li></ul><h3>Último año</h3><ul><li><strong>Dólar y reservas.</strong> El dólar CCL subió 19,9%, a $1.110; el dólar oficial subió 19,9%, a $977; las reservas del BCRA subieron 5,7%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 28 pb, a 142 puntos; las acciones argentinas subieron 5,0%, a US$124,34; la tasa BADLAR bajó 6,3 pp, a 28,4%.</li></ul><h2>Mundo</h2><h3>Último mes</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 bajó 1,3%, a US$831,02; el índice de emergentes se mantuvo en US$369,93; Brasil bajó 13,2%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 bajó 4,3%, a US$2.478,32; el índice de semiconductores bajó 3,9%, a US$2.026,70; el de robótica e IA bajó 3,3%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 2,7%, a US$50,43; el Brent subió 6,5%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,1 pp, a 2,8%; el índice dólar se mantuvo en 116,7; la volatilidad VIX subió 1,2, a 17,1.</li></ul><h3>Último año</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 subió 49,4%, a US$831,02; el índice de emergentes subió 25,2%, a US$369,93; Brasil subió 43,6%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 subió 114,4%, a US$2.478,32; el índice de semiconductores subió 74,3%, a US$2.026,70; el de robótica e IA subió 88,7%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 18,9%, a US$50,43; el Brent bajó 0,7%, a US$50,43; el oro subió 13,7%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,2 pp, a 2,8%; el índice dólar bajó 10,3%, a 116,7; la volatilidad VIX bajó 6,9, a 17,1.</li></ul></body></html>` | `<!doctype html><html lang='es'><meta charset='utf-8'><title>Informe 2026-12-08</title><style>body{font:15px/1.6 system-ui,sans-serif;max-width:820px;margin:32px auto;padding:0 16px;color:#1a1a19}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left}blockquote{color:#666;border-left:3px solid #ccc;margin:0;padding-left:12px}h2{margin-top:32px}</style><body><h1>Informe de inversión — diciembre de 2026</h1><p>Generado el 08/12/2026.</p><blockquote>Información generada automáticamente con fines educativos. No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola.</blockquote><h2>Avisos de datos</h2><ul><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li></ul><h2>En resumen</h2><ul><li>Argentina: la inflación de noviembre de 2026 fue 1,8%; el CCL bajó 1,4%, a $1.110; el riesgo país bajó 17 pb, a 142 puntos.</li><li>Mundo, último mes: el S&amp;P 500 bajó 1,3%, a US$831,02; el Nasdaq bajó 4,3%, a US$2.478,32; el petróleo subió 2,7%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li>Este mes: 35% mercado amplio, 10% tecnología e IA, 5% energía, 5% refugio, 30% bonos en dólares, 15% pesos.</li></ul><h2>Cartera sugerida</h2><table><tr><th>Instrumento</th><th>Clase</th><th>Peso</th><th>Motivo</th></tr><tr><td>SPY</td><td>Mercado amplio</td><td>20,0%</td><td>Peso del perfil</td></tr><tr><td>VEA</td><td>Mercado amplio</td><td>15,0%</td><td>Peso del perfil</td></tr><tr><td>QQQ</td><td>Tecnología e IA</td><td>10,0%</td><td>Peso del perfil</td></tr><tr><td>XLE</td><td>Energía</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GLD</td><td>Refugio</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GD29</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 13,6%, duración 1,1, ley Nueva York</td></tr><tr><td>AL30</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 14,2%, duración 1,4, ley argentina</td></tr><tr><td>S0150</td><td>Pesos</td><td>5,0%</td><td>TEM 2,65%, vence 07/05/2027</td></tr><tr><td>LIQUIDEZ</td><td>Pesos</td><td>10,0%</td><td>Caución o fondo money market: reserva y excedente de los límites</td></tr></table><h2>Compras con un aporte de $500.000</h2><table><tr><th>Instrumento</th><th>Cantidad</th><th>Precio</th><th>Monto</th></tr><tr><td>SPY</td><td>1</td><td>$92.241,67</td><td>$92.242</td></tr><tr><td>VEA</td><td>3</td><td>$28.700,79</td><td>$86.102</td></tr><tr><td>QQQ</td><td>0</td><td>$275.088,36</td><td>$0</td></tr><tr><td>XLE</td><td>0</td><td>$249.685,14</td><td>$0</td></tr><tr><td>GLD</td><td>0</td><td>$146.669,54</td><td>$0</td></tr><tr><td>GD29</td><td>130</td><td>$575,63</td><td>$74.833</td></tr><tr><td>AL30</td><td>129</td><td>$580,85</td><td>$74.930</td></tr><tr><td>S0150</td><td>28.493</td><td>$0,88</td><td>$25.000</td></tr><tr><td>LIQUIDEZ</td><td>—</td><td>—</td><td>$146.893</td></tr></table><ul><li>QQQ: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>XLE: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>GLD: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li></ul><h2>Por qué</h2><ul><li>El reparto base sale de tu perfil; las reglas solo lo mueven si demostraron en la prueba histórica que aportan.</li><li>Reglas probadas y desactivadas por no superar a tu asignación fija: Filtro de tendencia, Rotación de sectores.</li><li>GD29: rinde 13,6% anual en dólares si cumple todos los pagos, 9,9% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>AL30: rinde 14,2% anual en dólares si cumple todos los pagos, 10,4% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>S0150: paga 2,65% mensual contra una inflación esperada que deja 1,09% de margen. Le gana al dólar solo si el CCL queda por debajo de $1.265 al 07/05/2027.</li></ul><h2>Riesgos</h2><ul><li>45% de la cartera depende de Argentina (bonos y pesos).</li><li>15% está en pesos: un salto del dólar reduce su valor en dólares.</li><li>En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de 18,9%.</li><li>Repetir &#x27;Covid 2020&#x27; costaría cerca de 9,3% de la cartera.</li></ul><h2>Cambios contra el mes anterior</h2><ul><li>Primera recomendación: no hay un mes anterior para comparar.</li></ul><h2>Límites que actuaron</h2><ul><li>Letra reducida de 10.0% a 5.0%: la deuda del Tesoro argentino no puede superar 35%.</li></ul><h2>Planes a 3 y 6 meses</h2><blockquote>Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. Los rangos son escenarios, no promesas.</blockquote><p>Prueba histórica: todavía sin hacer.</p><table><tr><th>Plan</th><th>Plazo</th><th>Esperado</th><th>Rango 10 a 90</th><th>Peor 5%</th><th>Reparto</th></tr><tr><td>Moderado</td><td>3 meses</td><td>+0,2%</td><td>-8,6% a +10,4%</td><td>-15,1%</td><td>S0080 20%, LIQUIDEZ 80%</td></tr><tr><td>Alto</td><td>3 meses</td><td>+0,2%</td><td>-8,6% a +10,4%</td><td>-15,1%</td><td>S0080 20%, LIQUIDEZ 80%</td></tr><tr><td>Moderado</td><td>6 meses</td><td>+0,7%</td><td>-14,4% a +15,9%</td><td>-19,7%</td><td>S0150 20%, LIQUIDEZ 80%</td></tr><tr><td>Alto</td><td>6 meses</td><td>+0,7%</td><td>-14,4% a +15,9%</td><td>-19,7%</td><td>S0150 20%, LIQUIDEZ 80%</td></tr></table><p>Resultados en dólares al final del plazo. &quot;Peor 5%&quot; es la pérdida promedio en el 5% de los escenarios más malos.</p><ul><li>Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).</li><li>Sin la inflación esperada de EE. UU. (s/d): se supone que el dólar sube igual que la inflación argentina, así que lo que está en dólares sale levemente optimista contra la inflación.</li><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li><li>Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 20 puntos.</li><li>El planificador todavía no pasó la prueba histórica.</li><li>La parte argentina tiene poca historia y cambios de reglas: evidencia débil.</li><li>No se calculan impuestos.</li><li>Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 30 puntos.</li></ul><h2>Argentina</h2><h3>Último mes</h3><ul><li><strong>Precios.</strong> La inflación de noviembre de 2026 fue 1,8% (27,0% en un año); las consultoras esperan 20,1% para los próximos 12 meses.</li><li><strong>Dólar y reservas.</strong> El dólar CCL bajó 1,4%, a $1.110; el dólar oficial bajó 1,4%, a $977; las reservas del BCRA subieron 4,5%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 17 pb, a 142 puntos; las acciones argentinas bajaron 1,8%, a US$124,34; la tasa BADLAR bajó 0,1 pp, a 28,4%.</li></ul><h3>Último año</h3><ul><li><strong>Dólar y reservas.</strong> El dólar CCL subió 19,9%, a $1.110; el dólar oficial subió 19,9%, a $977; las reservas del BCRA subieron 5,7%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 28 pb, a 142 puntos; las acciones argentinas subieron 5,0%, a US$124,34; la tasa BADLAR bajó 6,3 pp, a 28,4%.</li></ul><h2>Mundo</h2><h3>Último mes</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 bajó 1,3%, a US$831,02; el índice de emergentes se mantuvo en US$369,93; Brasil bajó 13,2%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 bajó 4,3%, a US$2.478,32; el índice de semiconductores bajó 3,9%, a US$2.026,70; el de robótica e IA bajó 3,3%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 2,7%, a US$50,43; el Brent subió 6,5%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,1 pp, a 2,8%; el índice dólar se mantuvo en 116,7; la volatilidad VIX subió 1,2, a 17,1.</li></ul><h3>Último año</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 subió 49,4%, a US$831,02; el índice de emergentes subió 25,2%, a US$369,93; Brasil subió 43,6%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 subió 114,4%, a US$2.478,32; el índice de semiconductores subió 74,3%, a US$2.026,70; el de robótica e IA subió 88,7%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 18,9%, a US$50,43; el Brent bajó 0,7%, a US$50,43; el oro subió 13,7%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,2 pp, a 2,8%; el índice dólar bajó 10,3%, a 116,7; la volatilidad VIX bajó 6,9, a 17,1.</li></ul></body></html>` | `valor distinto` |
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
| Moderado | 3 meses | +0,0% | -8,1% a +9,4% | -17,0% | SPY 3%, VEA 2%, DOLARES 5%, LIQUIDEZ 90% |
| Alto | 3 meses | +0,0% | -8,4% a +10,1% | -17,4% | BYMA 1%, CEPU 1%, ALUA 1%, PAMP 1%, DOLARES 5%, LIQUIDEZ 90% |
| Moderado | 6 meses | +1,1% | -11,6% a +11,7% | -16,6% | SPY 14%, VEA 11%, S0150 20%, LIQUIDEZ 55% |
| Alto | 6 meses | +1,1% | -11,6% a +11,7% | -16,6% | SPY 14%, VEA 11%, S0150 20%, LIQUIDEZ 55% |

Resultados en dólares al final del plazo. "Peor 5%" es la pérdida promedio en el 5% de los escenarios más malos.

- Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).
- Sin la inflación esperada de EE. UU. (s/d): se supone que el dólar sube igual que la inflación argentina, así que lo que está en dólares sale levemente optimista contra la inflación.
- Algunos cronogramas de bonos no están verificados contra el prospecto.
- Plan sensible a los supuestos: si liquidez en pesos rinde menos de lo esperado, algún peso cambia 20 puntos.
- El planificador todavía no pasó la prueba histórica.
- No se calculan impuestos.
- La parte argentina tiene poca historia y cambios de reglas: evidencia débil.
- Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 25 puntos.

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
` | `valor distinto` |

## 07_api_actual.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.paquete.robustez_por_plazo` | `<ausente>` | `{'3': 0.000625, '6': 0.00125, '12': 0.0025}` | `clave nueva` |
| `raiz.paquete.escenarios.12.R[0][0]` | `-0.059994` | `-0.052912` | `0.007081999999999998` |
| `raiz.paquete.escenarios.12.R[0][1]` | `0.103197` | `0.115605` | `0.012408000000000002` |
| `raiz.paquete.escenarios.12.R[0][2]` | `0.361075` | `0.377316` | `0.016241000000000005` |
| `raiz.paquete.escenarios.12.R[0][3]` | `0.061135` | `0.067847` | `0.006712000000000003` |
| `raiz.paquete.escenarios.12.R[0][6]` | `0.106454` | `0.126624` | `0.020169999999999993` |
| `raiz.paquete.escenarios.12.R[0][7]` | `-0.151034` | `-0.141802` | `0.00923199999999999` |
| `raiz.paquete.escenarios.12.R[0][9]` | `-0.163778` | `-0.159781` | `0.0039970000000000006` |
| `raiz.paquete.escenarios.12.R[1][0]` | `-0.021321` | `-0.013947` | `0.007374` |
| `raiz.paquete.escenarios.12.R[1][1]` | `0.162453` | `0.175528` | `0.013075000000000003` |
| `raiz.paquete.escenarios.12.R[1][2]` | `0.197152` | `0.211437` | `0.01428500000000002` |
| `raiz.paquete.escenarios.12.R[1][3]` | `0.152421` | `0.159711` | `0.007289999999999991` |
| `raiz.paquete.escenarios.12.R[1][6]` | `0.108813` | `0.129026` | `0.02021300000000001` |
| `raiz.paquete.escenarios.12.R[1][7]` | `-0.040574` | `-0.030141` | `0.010432999999999998` |
| `raiz.paquete.escenarios.12.R[1][9]` | `-0.054977` | `-0.050459` | `0.004518000000000001` |
| `raiz.paquete.escenarios.12.R[2][0]` | `-0.007072` | `0.000409` | `0.007481` |
| `raiz.paquete.escenarios.12.R[2][1]` | `0.224788` | `0.238563` | `0.01377500000000001` |
| `raiz.paquete.escenarios.12.R[2][2]` | `0.308204` | `0.323814` | `0.015610000000000013` |
| `raiz.paquete.escenarios.12.R[2][3]` | `0.248567` | `0.256465` | `0.007897999999999988` |
| `raiz.paquete.escenarios.12.R[2][6]` | `0.104782` | `0.124922` | `0.020140000000000005` |
| `raiz.paquete.escenarios.12.R[2][7]` | `-0.035489` | `-0.025` | `0.010488999999999998` |
| `raiz.paquete.escenarios.12.R[2][9]` | `-0.049968` | `-0.045426` | `0.004541999999999997` |
| `raiz.paquete.escenarios.12.R[3][0]` | `0.009599` | `0.017206` | `0.007606999999999999` |
| `raiz.paquete.escenarios.12.R[3][1]` | `0.082372` | `0.094546` | `0.012174000000000004` |
| `raiz.paquete.escenarios.12.R[3][2]` | `0.297164` | `0.312642` | `0.015477999999999992` |
| `raiz.paquete.escenarios.12.R[3][3]` | `0.34403` | `0.352532` | `0.00850200000000001` |
| `raiz.paquete.escenarios.12.R[3][6]` | `0.101747` | `0.121832` | `0.020084999999999992` |
| `raiz.paquete.escenarios.12.R[3][7]` | `-0.040133` | `-0.029695` | `0.010438000000000003` |
| `raiz.paquete.escenarios.12.R[3][9]` | `-0.054542` | `-0.050023` | `0.004519000000000002` |
| `raiz.paquete.escenarios.12.R[4][0]` | `-0.040836` | `-0.033609` | `0.007226999999999997` |
| `raiz.paquete.escenarios.12.R[4][1]` | `-0.036373` | `-0.025535` | `0.010838000000000004` |
| `raiz.paquete.escenarios.12.R[4][2]` | `0.085776` | `0.098732` | `0.012955999999999995` |
| `raiz.paquete.escenarios.12.R[4][3]` | `0.331586` | `0.340009` | `0.008423000000000014` |
| `raiz.paquete.escenarios.12.R[4][6]` | `0.100911` | `0.12098` | `0.020069000000000004` |
| `raiz.paquete.escenarios.12.R[4][7]` | `-0.009448` | `0.001324` | `0.010772` |
| `raiz.paquete.escenarios.12.R[4][9]` | `-0.024318` | `-0.019654` | `0.004663999999999998` |
| `raiz.paquete.escenarios.12.R[5][0]` | `-0.085868` | `-0.07898` | `0.006888000000000005` |
| `raiz.paquete.escenarios.12.R[5][1]` | `-0.04015` | `-0.029354` | `0.010795999999999997` |
| `raiz.paquete.escenarios.12.R[5][2]` | `0.038917` | `0.051314` | `0.012396999999999998` |
| `raiz.paquete.escenarios.12.R[5][3]` | `0.386004` | `0.394772` | `0.008767999999999998` |
| `raiz.paquete.escenarios.12.R[5][6]` | `0.103843` | `0.123965` | `0.020122` |
| `raiz.paquete.escenarios.12.R[5][7]` | `0.050324` | `0.061746` | `0.011422000000000002` |
| `raiz.paquete.escenarios.12.R[5][9]` | `0.034557` | `0.039503` | `0.004946000000000006` |
| `raiz.paquete.escenarios.12.R[6][0]` | `-0.14473` | `-0.138286` | `0.006444000000000005` |
| `raiz.paquete.escenarios.12.R[6][1]` | `-0.155087` | `-0.145584` | `0.009503000000000011` |
| `raiz.paquete.escenarios.12.R[6][2]` | `-0.166754` | `-0.156811` | `0.009943000000000007` |
| `raiz.paquete.escenarios.12.R[6][3]` | `0.361484` | `0.370097` | `0.008612999999999982` |
| `raiz.paquete.escenarios.12.R[6][6]` | `0.103158` | `0.123268` | `0.020110000000000003` |
| `raiz.paquete.escenarios.12.R[6][7]` | `0.135738` | `0.148089` | `0.012351` |
| `raiz.paquete.escenarios.12.R[6][9]` | `0.118689` | `0.124036` | `0.005346999999999991` |
| … | (+10538 más) | | |

## 08_corrida_ia_simulada.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.analisis_ia.huella_foto` | `b01ed9f4a480a0892fc2b3724e85d9008dbf38a35048a507f3d8567cda737b12` | `ff075573ea3bcb8db89a50117b26523959943320eefe94c073e713e1643c8f07` | `valor distinto` |
| `raiz.planes.avisos[3]` | `Plan sensible a los supuestos: si liquidez en pesos rinde menos de lo esperado, algún peso cambia 20 puntos.` | `Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 20 puntos.` | `valor distinto` |
| `raiz.planes.avisos[5]` | `No se calculan impuestos.` | `La parte argentina tiene poca historia y cambios de reglas: evidencia débil.` | `valor distinto` |
| `raiz.planes.avisos[6]` | `La parte argentina tiene poca historia y cambios de reglas: evidencia débil.` | `No se calculan impuestos.` | `valor distinto` |
| `raiz.planes.avisos[7]` | `Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 25 puntos.` | `Plan sensible a los supuestos: si mercado amplio rinde más de lo esperado, algún peso cambia 30 puntos.` | `valor distinto` |
| `raiz.planes.huella` | `b2419cf8be8ae428` | `cd32bd688b169eea` | `valor distinto` |
| `raiz.planes.planes[0].clases.dolares` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[0].clases.mercado_amplio` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[0].clases.pesos` | `<ausente>` | `20` | `clave nueva` |
| `raiz.planes.planes[0].clases.liquidez` | `90` | `80` | `-10` |
| `raiz.planes.planes[0].cvar` | `0.17030490501694912` | `0.15142360205614225` | `-0.018881302960806867` |
| `raiz.planes.planes[0].esperado` | `0.0004570747661016925` | `0.001684631036897713` | `0.0012275562707960205` |
| `raiz.planes.planes[0].p10` | `-0.08130949999999999` | `-0.0856906` | `-0.004381100000000013` |
| `raiz.planes.planes[0].p90` | `0.09401435000000001` | `0.10377100000000002` | `0.009756650000000006` |
| `raiz.planes.planes[0].posiciones.len` | `4` | `2` | `largo 4 != 2` |
| `raiz.planes.planes[0].posiciones[0].peso` | `2.8571428571428568` | `20.0` | `17.142857142857142` |
| `raiz.planes.planes[0].posiciones[0].ticker` | `SPY` | `S0080` | `valor distinto` |
| `raiz.planes.planes[0].posiciones[1].peso` | `2.142857142857143` | `80.0` | `77.85714285714286` |
| `raiz.planes.planes[0].posiciones[1].ticker` | `VEA` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[0].prob_perdida` | `0.5064406779661016` | `0.5116444882014042` | `0.005203810235302586` |
| `raiz.planes.planes[0].tope` | `0.1486839011569014` | `0.15034866283227866` | `0.0016647616753772687` |
| `raiz.planes.planes[1].clases.acciones_ar` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[1].clases.dolares` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[1].clases.pesos` | `<ausente>` | `20` | `clave nueva` |
| `raiz.planes.planes[1].clases.liquidez` | `90` | `80` | `-10` |
| `raiz.planes.planes[1].cvar` | `0.17362714461016945` | `0.15142360205614225` | `-0.022203542554027206` |
| `raiz.planes.planes[1].esperado` | `7.455080677966006e-05` | `0.001684631036897713` | `0.001610080230118053` |
| `raiz.planes.planes[1].p10` | `-0.08443350000000001` | `-0.0856906` | `-0.0012570999999999971` |
| `raiz.planes.planes[1].p90` | `0.10084925` | `0.10377100000000002` | `0.0029217500000000146` |
| `raiz.planes.planes[1].posiciones.len` | `6` | `2` | `largo 6 != 2` |
| `raiz.planes.planes[1].posiciones[0].peso` | `1.25` | `20.0` | `18.75` |
| `raiz.planes.planes[1].posiciones[0].ticker` | `BYMA` | `S0080` | `valor distinto` |
| `raiz.planes.planes[1].posiciones[1].peso` | `1.25` | `80.0` | `78.75` |
| `raiz.planes.planes[1].posiciones[1].ticker` | `CEPU` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[1].prob_perdida` | `0.5172881355932202` | `0.5116444882014042` | `-0.005643647391815998` |
| `raiz.planes.planes[1].tope` | `0.20502617334152903` | `0.20417077837081377` | `-0.0008553949707152675` |
| `raiz.planes.planes[2].clases.mercado_amplio` | `25` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[2].clases.liquidez` | `55` | `80` | `25` |
| `raiz.planes.planes[2].cvar` | `0.16577335310344823` | `0.1968917598705659` | `0.031118406767117662` |
| `raiz.planes.planes[2].esperado` | `0.011393072689655169` | `0.006528306592936153` | `-0.004864766096719016` |
| `raiz.planes.planes[2].p10` | `-0.11602015` | `-0.14389860000000002` | `-0.027878450000000013` |
| `raiz.planes.planes[2].p90` | `0.11692430000000002` | `0.1585998` | `0.04167549999999999` |
| `raiz.planes.planes[2].posiciones.len` | `4` | `2` | `largo 4 != 2` |
| `raiz.planes.planes[2].posiciones[0].peso` | `14.285714285714285` | `20.0` | `5.714285714285715` |
| `raiz.planes.planes[2].posiciones[0].ticker` | `SPY` | `S0150` | `valor distinto` |
| `raiz.planes.planes[2].posiciones[1].peso` | `10.714285714285714` | `80.0` | `69.28571428571429` |
| `raiz.planes.planes[2].posiciones[1].ticker` | `VEA` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[2].prob_perdida` | `0.39310344827586213` | `0.4843942759296666` | `0.09129082765380447` |
| `raiz.planes.planes[2].tope` | `0.1908620489327412` | `0.19044956321628326` | `-0.00041248571645793874` |
| `raiz.planes.planes[3].clases.mercado_amplio` | `25` | `<falta>` | `clave faltante` |
| … | (+12 más) | | |
