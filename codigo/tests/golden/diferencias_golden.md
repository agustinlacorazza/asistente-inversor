# Diferencias de golden master

## 01_corrida_mensual.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.planes.avisos.len` | `9` | `8` | `largo 9 != 8` |
| `raiz.planes.avisos[1]` | `Falta la prima de las acciones con fuente: se las toma rindiendo solo la tasa del Tesoro, así que los planes las eligen menos de lo que podrían.` | `Algunos cronogramas de bonos no están verificados contra el prospecto.` | `valor distinto` |
| `raiz.planes.avisos[2]` | `Algunos cronogramas de bonos no están verificados contra el prospecto.` | `Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 30 puntos.` | `valor distinto` |
| `raiz.planes.avisos[5]` | `Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 35 puntos.` | `Plan sensible a los supuestos: si refugio rinde más de lo esperado, algún peso cambia 20 puntos.` | `valor distinto` |
| `raiz.planes.avisos[7]` | `Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 20 puntos.` | `Plan sensible a los supuestos: si liquidez en pesos rinde más de lo esperado, algún peso cambia 65 puntos.` | `valor distinto` |
| `raiz.planes.huella` | `917545bb7fbce9ca` | `4a8c797939202fc3` | `valor distinto` |
| `raiz.planes.planes[0].clases.energia` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[0].clases.refugio` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[0].clases.dolares` | `70` | `65` | `-5` |
| `raiz.planes.planes[0].clases.mercado_amplio` | `15` | `30` | `15` |
| `raiz.planes.planes[0].cvar` | `0.04797410552542372` | `0.052846263457627114` | `0.004872157932203393` |
| `raiz.planes.planes[0].esperado` | `-0.011793874047457624` | `-0.005563262549152544` | `0.00623061149830508` |
| `raiz.planes.planes[0].p10` | `-0.0323147` | `-0.03671225` | `-0.00439755` |
| `raiz.planes.planes[0].p90` | `0.010753799999999999` | `0.023789699999999997` | `0.013035899999999998` |
| `raiz.planes.planes[0].posiciones.len` | `6` | `4` | `largo 6 != 4` |
| `raiz.planes.planes[0].posiciones[0].peso` | `8.571428571428571` | `17.142857142857142` | `8.571428571428571` |
| `raiz.planes.planes[0].posiciones[1].peso` | `6.428571428571428` | `12.857142857142856` | `6.428571428571428` |
| `raiz.planes.planes[0].posiciones[2].peso` | `5.0` | `65.0` | `60.0` |
| `raiz.planes.planes[0].posiciones[2].ticker` | `XLE` | `DOLARES` | `valor distinto` |
| `raiz.planes.planes[0].posiciones[3].ticker` | `GLD` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[0].prob_perdida` | `0.7396610169491524` | `0.6257627118644067` | `-0.11389830508474574` |
| `raiz.planes.planes[0].tope` | `0.0731628251773628` | `0.06826562606986047` | `-0.004897199107502331` |
| `raiz.planes.planes[1].clases.bonos_usd` | `15` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[1].clases.refugio` | `20` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[1].clases.tecnologia_ia` | `<ausente>` | `10` | `clave nueva` |
| `raiz.planes.planes[1].clases.dolares` | `15` | `10` | `-5` |
| `raiz.planes.planes[1].clases.energia` | `5` | `15` | `10` |
| `raiz.planes.planes[1].clases.liquidez` | `5` | `25` | `20` |
| `raiz.planes.planes[1].cvar` | `0.12468449945762707` | `0.11609441908474576` | `-0.008590080372881309` |
| `raiz.planes.planes[1].esperado` | `-0.004669509891525424` | `0.0032556721559322014` | `0.007925182047457626` |
| `raiz.planes.planes[1].p10` | `-0.0538458` | `-0.06640555000000001` | `-0.012559750000000008` |
| `raiz.planes.planes[1].p90` | `0.0437643` | `0.07923914999999998` | `0.03547484999999998` |
| `raiz.planes.planes[1].posiciones.len` | `12` | `10` | `largo 12 != 10` |
| `raiz.planes.planes[1].posiciones[2].peso` | `5.0` | `10.0` | `5.0` |
| `raiz.planes.planes[1].posiciones[2].ticker` | `XLE` | `QQQ` | `valor distinto` |
| `raiz.planes.planes[1].posiciones[3].peso` | `20.0` | `15.0` | `-5.0` |
| `raiz.planes.planes[1].posiciones[3].ticker` | `GLD` | `XLE` | `valor distinto` |
| `raiz.planes.planes[1].posiciones[8].peso` | `7.5` | `10.0` | `2.5` |
| `raiz.planes.planes[1].posiciones[8].ticker` | `GD29` | `DOLARES` | `valor distinto` |
| `raiz.planes.planes[1].posiciones[9].peso` | `7.5` | `25.0` | `17.5` |
| `raiz.planes.planes[1].posiciones[9].ticker` | `AL30` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[1].prob_perdida` | `0.5444067796610168` | `0.4901694915254236` | `-0.0542372881355932` |
| `raiz.planes.planes[1].tope` | `0.1549027627255756` | `0.14510836451057094` | `-0.009794398215004663` |
| `raiz.planes.planes[2].clases.bonos_usd` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[2].clases.pesos` | `<ausente>` | `5` | `clave nueva` |
| `raiz.planes.planes[2].clases.mercado_amplio` | `15` | `25` | `10` |
| `raiz.planes.planes[2].clases.refugio` | `15` | `5` | `-10` |
| `raiz.planes.planes[2].cvar` | `0.06897959875862067` | `0.06568455606896549` | `-0.003295042689655178` |
| `raiz.planes.planes[2].esperado` | `-0.005381754937931033` | `0.000705273489655173` | `0.006087028427586206` |
| `raiz.planes.planes[2].p10` | `-0.04025205` | `-0.0430447` | `-0.0027926500000000007` |
| … | (+34 más) | | |

## 02_planes_grilla.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.grilla[0].resultado.metricas.contribuciones.bonos_usd` | `0.07752619885714276` | `0.0775580622857142` | `3.1863428571435315e-05` |
| `raiz.grilla[0].resultado.metricas.contribuciones.energia` | `0.014553522857142865` | `0.013299558571428581` | `-0.0012539642857142836` |
| `raiz.grilla[0].resultado.metricas.contribuciones.mercado_amplio` | `0.07052227999999998` | `0.058771171999999997` | `-0.011751107999999982` |
| `raiz.grilla[0].resultado.metricas.contribuciones.tecnologia_ia` | `0.026353263428571444` | `0.0228561662857143` | `-0.003497097142857144` |
| `raiz.grilla[0].resultado.metricas.cvar` | `0.22339683571428565` | `0.20692652971428563` | `-0.016470306000000018` |
| `raiz.grilla[0].resultado.metricas.esperado` | `0.03648581868571428` | `0.058156320799999994` | `0.021670502114285714` |
| `raiz.grilla[0].resultado.metricas.p10` | `-0.09625915000000002` | `-0.07856620000000002` | `0.01769295` |
| `raiz.grilla[0].resultado.metricas.p50` | `0.028119899999999993` | `0.047609` | `0.019489100000000006` |
| `raiz.grilla[0].resultado.metricas.p90` | `0.19141709999999998` | `0.21858335` | `0.02716625000000003` |
| `raiz.grilla[0].resultado.metricas.peor.valor` | `-0.39090244999999996` | `-0.37687465000000003` | `0.014027799999999924` |
| `raiz.grilla[0].resultado.metricas.prob_perdida` | `0.3542857142857143` | `0.29714285714285715` | `-0.05714285714285716` |
| `raiz.grilla[0].resultado.metricas.var` | `0.13069995` | `0.11443130000000001` | `-0.016268649999999996` |
| `raiz.grilla[1].resultado.metricas.contribuciones.bonos_usd` | `0.07752619885714276` | `0.0775580622857142` | `3.1863428571435315e-05` |
| `raiz.grilla[1].resultado.metricas.contribuciones.energia` | `0.014553522857142865` | `0.013299558571428581` | `-0.0012539642857142836` |
| `raiz.grilla[1].resultado.metricas.contribuciones.mercado_amplio` | `0.07052227999999998` | `0.058771171999999997` | `-0.011751107999999982` |
| `raiz.grilla[1].resultado.metricas.contribuciones.tecnologia_ia` | `0.026353263428571444` | `0.0228561662857143` | `-0.003497097142857144` |
| `raiz.grilla[1].resultado.metricas.cvar` | `0.22339683571428565` | `0.20692652971428563` | `-0.016470306000000018` |
| `raiz.grilla[1].resultado.metricas.esperado` | `0.03648581868571428` | `0.058156320799999994` | `0.021670502114285714` |
| `raiz.grilla[1].resultado.metricas.p10` | `-0.09625915000000002` | `-0.07856620000000002` | `0.01769295` |
| `raiz.grilla[1].resultado.metricas.p50` | `0.028119899999999993` | `0.047609` | `0.019489100000000006` |
| `raiz.grilla[1].resultado.metricas.p90` | `0.19141709999999998` | `0.21858335` | `0.02716625000000003` |
| `raiz.grilla[1].resultado.metricas.peor.valor` | `-0.39090244999999996` | `-0.37687465000000003` | `0.014027799999999924` |
| `raiz.grilla[1].resultado.metricas.prob_perdida` | `0.3542857142857143` | `0.29714285714285715` | `-0.05714285714285716` |
| `raiz.grilla[1].resultado.metricas.var` | `0.13069995` | `0.11443130000000001` | `-0.016268649999999996` |
| `raiz.grilla[2].resultado.metricas.contribuciones.bonos_usd` | `0.07752619885714276` | `0.0775580622857142` | `3.1863428571435315e-05` |
| `raiz.grilla[2].resultado.metricas.contribuciones.energia` | `0.014553522857142865` | `0.013299558571428581` | `-0.0012539642857142836` |
| `raiz.grilla[2].resultado.metricas.contribuciones.mercado_amplio` | `0.07052227999999998` | `0.058771171999999997` | `-0.011751107999999982` |
| `raiz.grilla[2].resultado.metricas.contribuciones.tecnologia_ia` | `0.026353263428571444` | `0.0228561662857143` | `-0.003497097142857144` |
| `raiz.grilla[2].resultado.metricas.cvar` | `0.22339683571428565` | `0.20692652971428563` | `-0.016470306000000018` |
| `raiz.grilla[2].resultado.metricas.esperado` | `0.03648581868571428` | `0.058156320799999994` | `0.021670502114285714` |
| `raiz.grilla[2].resultado.metricas.p10` | `-0.09625915000000002` | `-0.07856620000000002` | `0.01769295` |
| `raiz.grilla[2].resultado.metricas.p50` | `0.028119899999999993` | `0.047609` | `0.019489100000000006` |
| `raiz.grilla[2].resultado.metricas.p90` | `0.19141709999999998` | `0.21858335` | `0.02716625000000003` |
| `raiz.grilla[2].resultado.metricas.peor.valor` | `-0.39090244999999996` | `-0.37687465000000003` | `0.014027799999999924` |
| `raiz.grilla[2].resultado.metricas.prob_perdida` | `0.3542857142857143` | `0.29714285714285715` | `-0.05714285714285716` |
| `raiz.grilla[2].resultado.metricas.var` | `0.13069995` | `0.11443130000000001` | `-0.016268649999999996` |
| `raiz.grilla[3].resultado.clases.energia` | `5` | `<falta>` | `clave faltante` |
| `raiz.grilla[3].resultado.clases.refugio` | `5` | `<falta>` | `clave faltante` |
| `raiz.grilla[3].resultado.clases.dolares` | `70` | `65` | `-5` |
| `raiz.grilla[3].resultado.clases.mercado_amplio` | `15` | `30` | `15` |
| `raiz.grilla[3].resultado.compras.len` | `6` | `4` | `largo 6 != 4` |
| `raiz.grilla[3].resultado.compras[2].cantidad` | `0` | `61` | `61` |
| `raiz.grilla[3].resultado.compras[2].monto` | `0.0` | `65338.8629` | `65338.8629` |
| `raiz.grilla[3].resultado.compras[2].nota` | `No alcanza para 1 unidad: acumúlalo para el mes que viene.` | `` | `valor distinto` |
| `raiz.grilla[3].resultado.compras[2].precio` | `249685.14` | `1071.1289` | `-248614.0111` |
| `raiz.grilla[3].resultado.compras[2].ticker` | `XLE` | `DOLARES` | `valor distinto` |
| `raiz.grilla[3].resultado.compras[3].cantidad` | `0` | `None` | `tipo int != NoneType` |
| `raiz.grilla[3].resultado.compras[3].monto` | `0.0` | `34661.1371` | `34661.1371` |
| `raiz.grilla[3].resultado.compras[3].nota` | `No alcanza para 1 unidad: acumúlalo para el mes que viene.` | `` | `valor distinto` |
| `raiz.grilla[3].resultado.compras[3].precio` | `146669.54` | `None` | `tipo float != NoneType` |
| … | (+5841 más) | | |

## 06_informes_texto.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.html` | `<!doctype html><html lang='es'><meta charset='utf-8'><title>Informe 2026-12-08</title><style>body{font:15px/1.6 system-ui,sans-serif;max-width:820px;margin:32px auto;padding:0 16px;color:#1a1a19}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left}blockquote{color:#666;border-left:3px solid #ccc;margin:0;padding-left:12px}h2{margin-top:32px}</style><body><h1>Informe de inversión — diciembre de 2026</h1><p>Generado el 08/12/2026.</p><blockquote>Información generada automáticamente con fines educativos. No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola.</blockquote><h2>Avisos de datos</h2><ul><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li></ul><h2>En resumen</h2><ul><li>Argentina: la inflación de noviembre de 2026 fue 1,8%; el CCL bajó 1,4%, a $1.110; el riesgo país bajó 17 pb, a 142 puntos.</li><li>Mundo, último mes: el S&amp;P 500 bajó 1,3%, a US$831,02; el Nasdaq bajó 4,3%, a US$2.478,32; el petróleo subió 2,7%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li>Este mes: 35% mercado amplio, 10% tecnología e IA, 5% energía, 5% refugio, 30% bonos en dólares, 15% pesos.</li></ul><h2>Cartera sugerida</h2><table><tr><th>Instrumento</th><th>Clase</th><th>Peso</th><th>Motivo</th></tr><tr><td>SPY</td><td>Mercado amplio</td><td>20,0%</td><td>Peso del perfil</td></tr><tr><td>VEA</td><td>Mercado amplio</td><td>15,0%</td><td>Peso del perfil</td></tr><tr><td>QQQ</td><td>Tecnología e IA</td><td>10,0%</td><td>Peso del perfil</td></tr><tr><td>XLE</td><td>Energía</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GLD</td><td>Refugio</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GD29</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 13,6%, duración 1,1, ley Nueva York</td></tr><tr><td>AL30</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 14,2%, duración 1,4, ley argentina</td></tr><tr><td>S0150</td><td>Pesos</td><td>5,0%</td><td>TEM 2,65%, vence 07/05/2027</td></tr><tr><td>LIQUIDEZ</td><td>Pesos</td><td>10,0%</td><td>Caución o fondo money market: reserva y excedente de los límites</td></tr></table><h2>Compras con un aporte de $500.000</h2><table><tr><th>Instrumento</th><th>Cantidad</th><th>Precio</th><th>Monto</th></tr><tr><td>SPY</td><td>1</td><td>$92.241,67</td><td>$92.242</td></tr><tr><td>VEA</td><td>3</td><td>$28.700,79</td><td>$86.102</td></tr><tr><td>QQQ</td><td>0</td><td>$275.088,36</td><td>$0</td></tr><tr><td>XLE</td><td>0</td><td>$249.685,14</td><td>$0</td></tr><tr><td>GLD</td><td>0</td><td>$146.669,54</td><td>$0</td></tr><tr><td>GD29</td><td>130</td><td>$575,63</td><td>$74.833</td></tr><tr><td>AL30</td><td>129</td><td>$580,85</td><td>$74.930</td></tr><tr><td>S0150</td><td>28.493</td><td>$0,88</td><td>$25.000</td></tr><tr><td>LIQUIDEZ</td><td>—</td><td>—</td><td>$146.893</td></tr></table><ul><li>QQQ: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>XLE: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>GLD: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li></ul><h2>Por qué</h2><ul><li>El reparto base sale de tu perfil; las reglas solo lo mueven si demostraron en la prueba histórica que aportan.</li><li>Reglas probadas y desactivadas por no superar a tu asignación fija: Filtro de tendencia, Rotación de sectores.</li><li>GD29: rinde 13,6% anual en dólares si cumple todos los pagos, 9,9% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>AL30: rinde 14,2% anual en dólares si cumple todos los pagos, 10,4% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>S0150: paga 2,65% mensual contra una inflación esperada que deja 1,09% de margen. Le gana al dólar solo si el CCL queda por debajo de $1.265 al 07/05/2027.</li></ul><h2>Riesgos</h2><ul><li>45% de la cartera depende de Argentina (bonos y pesos).</li><li>15% está en pesos: un salto del dólar reduce su valor en dólares.</li><li>En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de 18,9%.</li><li>Repetir &#x27;Covid 2020&#x27; costaría cerca de 9,3% de la cartera.</li></ul><h2>Cambios contra el mes anterior</h2><ul><li>Primera recomendación: no hay un mes anterior para comparar.</li></ul><h2>Límites que actuaron</h2><ul><li>Letra reducida de 10.0% a 5.0%: la deuda del Tesoro argentino no puede superar 35%.</li></ul><h2>Planes a 3 y 6 meses</h2><blockquote>Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. Los rangos son escenarios, no promesas.</blockquote><p>Prueba histórica: todavía sin hacer.</p><table><tr><th>Plan</th><th>Plazo</th><th>Esperado</th><th>Rango 10 a 90</th><th>Peor 5%</th><th>Reparto</th></tr><tr><td>Moderado</td><td>3 meses</td><td>-1,2%</td><td>-3,2% a +1,1%</td><td>-4,8%</td><td>SPY 9%, VEA 6%, XLE 5%, GLD 5%, DOLARES 70%, LIQUIDEZ 5%</td></tr><tr><td>Alto</td><td>3 meses</td><td>-0,5%</td><td>-5,4% a +4,4%</td><td>-12,5%</td><td>SPY 20%, VEA 15%, XLE 5%, GLD 20%, BYMA 1%, CEPU 1%, ALUA 1%, PAMP 1%, GD29 8%, AL30 8%, DOLARES 15%, LIQUIDEZ 5%</td></tr><tr><td>Moderado</td><td>6 meses</td><td>-0,5%</td><td>-4,0% a +2,7%</td><td>-6,9%</td><td>SPY 9%, VEA 6%, GLD 15%, GD29 2%, AL30 2%, DOLARES 60%, LIQUIDEZ 5%</td></tr><tr><td>Alto</td><td>6 meses</td><td>+1,1%</td><td>-5,2% a +7,7%</td><td>-16,4%</td><td>SPY 20%, VEA 15%, GLD 20%, GD29 15%, AL30 15%, DOLARES 10%, LIQUIDEZ 5%</td></tr></table><p>Resultados en dólares al final del plazo. &quot;Peor 5%&quot; es la pérdida promedio en el 5% de los escenarios más malos.</p><ul><li>Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).</li><li>Falta la prima de las acciones con fuente: se las toma rindiendo solo la tasa del Tesoro, así que los planes las eligen menos de lo que podrían.</li><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li><li>El planificador todavía no pasó la prueba histórica.</li><li>No se calculan impuestos.</li><li>Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 35 puntos.</li><li>La parte argentina tiene poca historia y cambios de reglas: evidencia débil.</li><li>Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 20 puntos.</li><li>Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 25 puntos.</li></ul><h2>Argentina</h2><h3>Último mes</h3><ul><li><strong>Precios.</strong> La inflación de noviembre de 2026 fue 1,8% (27,0% en un año); las consultoras esperan 20,1% para los próximos 12 meses.</li><li><strong>Dólar y reservas.</strong> El dólar CCL bajó 1,4%, a $1.110; el dólar oficial bajó 1,4%, a $977; las reservas del BCRA subieron 4,5%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 17 pb, a 142 puntos; las acciones argentinas bajaron 1,8%, a US$124,34; la tasa BADLAR bajó 0,1 pp, a 28,4%.</li></ul><h3>Último año</h3><ul><li><strong>Dólar y reservas.</strong> El dólar CCL subió 19,9%, a $1.110; el dólar oficial subió 19,9%, a $977; las reservas del BCRA subieron 5,7%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 28 pb, a 142 puntos; las acciones argentinas subieron 5,0%, a US$124,34; la tasa BADLAR bajó 6,3 pp, a 28,4%.</li></ul><h2>Mundo</h2><h3>Último mes</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 bajó 1,3%, a US$831,02; el índice de emergentes se mantuvo en US$369,93; Brasil bajó 13,2%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 bajó 4,3%, a US$2.478,32; el índice de semiconductores bajó 3,9%, a US$2.026,70; el de robótica e IA bajó 3,3%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 2,7%, a US$50,43; el Brent subió 6,5%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,1 pp, a 2,8%; el índice dólar se mantuvo en 116,7; la volatilidad VIX subió 1,2, a 17,1.</li></ul><h3>Último año</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 subió 49,4%, a US$831,02; el índice de emergentes subió 25,2%, a US$369,93; Brasil subió 43,6%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 subió 114,4%, a US$2.478,32; el índice de semiconductores subió 74,3%, a US$2.026,70; el de robótica e IA subió 88,7%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 18,9%, a US$50,43; el Brent bajó 0,7%, a US$50,43; el oro subió 13,7%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,2 pp, a 2,8%; el índice dólar bajó 10,3%, a 116,7; la volatilidad VIX bajó 6,9, a 17,1.</li></ul></body></html>` | `<!doctype html><html lang='es'><meta charset='utf-8'><title>Informe 2026-12-08</title><style>body{font:15px/1.6 system-ui,sans-serif;max-width:820px;margin:32px auto;padding:0 16px;color:#1a1a19}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left}blockquote{color:#666;border-left:3px solid #ccc;margin:0;padding-left:12px}h2{margin-top:32px}</style><body><h1>Informe de inversión — diciembre de 2026</h1><p>Generado el 08/12/2026.</p><blockquote>Información generada automáticamente con fines educativos. No es asesoramiento financiero. Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola.</blockquote><h2>Avisos de datos</h2><ul><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li></ul><h2>En resumen</h2><ul><li>Argentina: la inflación de noviembre de 2026 fue 1,8%; el CCL bajó 1,4%, a $1.110; el riesgo país bajó 17 pb, a 142 puntos.</li><li>Mundo, último mes: el S&amp;P 500 bajó 1,3%, a US$831,02; el Nasdaq bajó 4,3%, a US$2.478,32; el petróleo subió 2,7%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li>Este mes: 35% mercado amplio, 10% tecnología e IA, 5% energía, 5% refugio, 30% bonos en dólares, 15% pesos.</li></ul><h2>Cartera sugerida</h2><table><tr><th>Instrumento</th><th>Clase</th><th>Peso</th><th>Motivo</th></tr><tr><td>SPY</td><td>Mercado amplio</td><td>20,0%</td><td>Peso del perfil</td></tr><tr><td>VEA</td><td>Mercado amplio</td><td>15,0%</td><td>Peso del perfil</td></tr><tr><td>QQQ</td><td>Tecnología e IA</td><td>10,0%</td><td>Peso del perfil</td></tr><tr><td>XLE</td><td>Energía</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GLD</td><td>Refugio</td><td>5,0%</td><td>Peso del perfil</td></tr><tr><td>GD29</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 13,6%, duración 1,1, ley Nueva York</td></tr><tr><td>AL30</td><td>Bonos en dólares</td><td>15,0%</td><td>TIR 14,2%, duración 1,4, ley argentina</td></tr><tr><td>S0150</td><td>Pesos</td><td>5,0%</td><td>TEM 2,65%, vence 07/05/2027</td></tr><tr><td>LIQUIDEZ</td><td>Pesos</td><td>10,0%</td><td>Caución o fondo money market: reserva y excedente de los límites</td></tr></table><h2>Compras con un aporte de $500.000</h2><table><tr><th>Instrumento</th><th>Cantidad</th><th>Precio</th><th>Monto</th></tr><tr><td>SPY</td><td>1</td><td>$92.241,67</td><td>$92.242</td></tr><tr><td>VEA</td><td>3</td><td>$28.700,79</td><td>$86.102</td></tr><tr><td>QQQ</td><td>0</td><td>$275.088,36</td><td>$0</td></tr><tr><td>XLE</td><td>0</td><td>$249.685,14</td><td>$0</td></tr><tr><td>GLD</td><td>0</td><td>$146.669,54</td><td>$0</td></tr><tr><td>GD29</td><td>130</td><td>$575,63</td><td>$74.833</td></tr><tr><td>AL30</td><td>129</td><td>$580,85</td><td>$74.930</td></tr><tr><td>S0150</td><td>28.493</td><td>$0,88</td><td>$25.000</td></tr><tr><td>LIQUIDEZ</td><td>—</td><td>—</td><td>$146.893</td></tr></table><ul><li>QQQ: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>XLE: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li><li>GLD: No alcanza para 1 unidad: acumúlalo para el mes que viene.</li></ul><h2>Por qué</h2><ul><li>El reparto base sale de tu perfil; las reglas solo lo mueven si demostraron en la prueba histórica que aportan.</li><li>Reglas probadas y desactivadas por no superar a tu asignación fija: Filtro de tendencia, Rotación de sectores.</li><li>GD29: rinde 13,6% anual en dólares si cumple todos los pagos, 9,9% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>AL30: rinde 14,2% anual en dólares si cumple todos los pagos, 10,4% más que un bono del Tesoro de EE.UU. de plazo similar. Esa diferencia es el precio del riesgo argentino.</li><li>S0150: paga 2,65% mensual contra una inflación esperada que deja 1,09% de margen. Le gana al dólar solo si el CCL queda por debajo de $1.265 al 07/05/2027.</li></ul><h2>Riesgos</h2><ul><li>45% de la cartera depende de Argentina (bonos y pesos).</li><li>15% está en pesos: un salto del dólar reduce su valor en dólares.</li><li>En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de 18,9%.</li><li>Repetir &#x27;Covid 2020&#x27; costaría cerca de 9,3% de la cartera.</li></ul><h2>Cambios contra el mes anterior</h2><ul><li>Primera recomendación: no hay un mes anterior para comparar.</li></ul><h2>Límites que actuaron</h2><ul><li>Letra reducida de 10.0% a 5.0%: la deuda del Tesoro argentino no puede superar 35%.</li></ul><h2>Planes a 3 y 6 meses</h2><blockquote>Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. Los rangos son escenarios, no promesas.</blockquote><p>Prueba histórica: todavía sin hacer.</p><table><tr><th>Plan</th><th>Plazo</th><th>Esperado</th><th>Rango 10 a 90</th><th>Peor 5%</th><th>Reparto</th></tr><tr><td>Moderado</td><td>3 meses</td><td>-0,6%</td><td>-3,7% a +2,4%</td><td>-5,3%</td><td>SPY 17%, VEA 13%, DOLARES 65%, LIQUIDEZ 5%</td></tr><tr><td>Alto</td><td>3 meses</td><td>+0,3%</td><td>-6,6% a +7,9%</td><td>-11,6%</td><td>SPY 20%, VEA 15%, QQQ 10%, XLE 15%, BYMA 1%, CEPU 1%, ALUA 1%, PAMP 1%, DOLARES 10%, LIQUIDEZ 25%</td></tr><tr><td>Moderado</td><td>6 meses</td><td>+0,1%</td><td>-4,3% a +4,1%</td><td>-6,6%</td><td>SPY 14%, VEA 11%, GLD 5%, S0150 5%, DOLARES 60%, LIQUIDEZ 5%</td></tr><tr><td>Alto</td><td>6 meses</td><td>+2,0%</td><td>-8,3% a +10,5%</td><td>-14,7%</td><td>SPY 20%, VEA 15%, QQQ 5%, XLE 5%, GLD 20%, GD29 5%, AL30 5%, S0150 20%, LIQUIDEZ 5%</td></tr></table><p>Resultados en dólares al final del plazo. &quot;Peor 5%&quot; es la pérdida promedio en el 5% de los escenarios más malos.</p><ul><li>Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).</li><li>Algunos cronogramas de bonos no están verificados contra el prospecto.</li><li>Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 30 puntos.</li><li>El planificador todavía no pasó la prueba histórica.</li><li>No se calculan impuestos.</li><li>Plan sensible a los supuestos: si refugio rinde más de lo esperado, algún peso cambia 20 puntos.</li><li>La parte argentina tiene poca historia y cambios de reglas: evidencia débil.</li><li>Plan sensible a los supuestos: si liquidez en pesos rinde más de lo esperado, algún peso cambia 65 puntos.</li></ul><h2>Argentina</h2><h3>Último mes</h3><ul><li><strong>Precios.</strong> La inflación de noviembre de 2026 fue 1,8% (27,0% en un año); las consultoras esperan 20,1% para los próximos 12 meses.</li><li><strong>Dólar y reservas.</strong> El dólar CCL bajó 1,4%, a $1.110; el dólar oficial bajó 1,4%, a $977; las reservas del BCRA subieron 4,5%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 17 pb, a 142 puntos; las acciones argentinas bajaron 1,8%, a US$124,34; la tasa BADLAR bajó 0,1 pp, a 28,4%.</li></ul><h3>Último año</h3><ul><li><strong>Dólar y reservas.</strong> El dólar CCL subió 19,9%, a $1.110; el dólar oficial subió 19,9%, a $977; las reservas del BCRA subieron 5,7%, a US$62.038.</li><li><strong>Deuda, acciones y tasas.</strong> El riesgo país bajó 28 pb, a 142 puntos; las acciones argentinas subieron 5,0%, a US$124,34; la tasa BADLAR bajó 6,3 pp, a 28,4%.</li></ul><h2>Mundo</h2><h3>Último mes</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 bajó 1,3%, a US$831,02; el índice de emergentes se mantuvo en US$369,93; Brasil bajó 13,2%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 bajó 4,3%, a US$2.478,32; el índice de semiconductores bajó 3,9%, a US$2.026,70; el de robótica e IA bajó 3,3%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 2,7%, a US$50,43; el Brent subió 6,5%, a US$50,43; el oro bajó 3,0%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,1 pp, a 2,8%; el índice dólar se mantuvo en 116,7; la volatilidad VIX subió 1,2, a 17,1.</li></ul><h3>Último año</h3><ul><li><strong>Bolsas.</strong> El S&amp;P 500 subió 49,4%, a US$831,02; el índice de emergentes subió 25,2%, a US$369,93; Brasil subió 43,6%, a US$1.078,46.</li><li><strong>Tecnología e inteligencia artificial.</strong> El Nasdaq 100 subió 114,4%, a US$2.478,32; el índice de semiconductores subió 74,3%, a US$2.026,70; el de robótica e IA subió 88,7%, a US$1.840,42.</li><li><strong>Energía y refugio.</strong> El petróleo WTI subió 18,9%, a US$50,43; el Brent bajó 0,7%, a US$50,43; el oro subió 13,7%, a US$1.321,37.</li><li><strong>Tasas y riesgo.</strong> La tasa del Tesoro a 10 años subió 0,2 pp, a 2,8%; el índice dólar bajó 10,3%, a 116,7; la volatilidad VIX bajó 6,9, a 17,1.</li></ul></body></html>` | `valor distinto` |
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
| Moderado | 3 meses | -1,2% | -3,2% a +1,1% | -4,8% | SPY 9%, VEA 6%, XLE 5%, GLD 5%, DOLARES 70%, LIQUIDEZ 5% |
| Alto | 3 meses | -0,5% | -5,4% a +4,4% | -12,5% | SPY 20%, VEA 15%, XLE 5%, GLD 20%, BYMA 1%, CEPU 1%, ALUA 1%, PAMP 1%, GD29 8%, AL30 8%, DOLARES 15%, LIQUIDEZ 5% |
| Moderado | 6 meses | -0,5% | -4,0% a +2,7% | -6,9% | SPY 9%, VEA 6%, GLD 15%, GD29 2%, AL30 2%, DOLARES 60%, LIQUIDEZ 5% |
| Alto | 6 meses | +1,1% | -5,2% a +7,7% | -16,4% | SPY 20%, VEA 15%, GLD 20%, GD29 15%, AL30 15%, DOLARES 10%, LIQUIDEZ 5% |

Resultados en dólares al final del plazo. "Peor 5%" es la pérdida promedio en el 5% de los escenarios más malos.

- Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).
- Falta la prima de las acciones con fuente: se las toma rindiendo solo la tasa del Tesoro, así que los planes las eligen menos de lo que podrían.
- Algunos cronogramas de bonos no están verificados contra el prospecto.
- El planificador todavía no pasó la prueba histórica.
- No se calculan impuestos.
- Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 35 puntos.
- La parte argentina tiene poca historia y cambios de reglas: evidencia débil.
- Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 20 puntos.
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
| Moderado | 3 meses | -0,6% | -3,7% a +2,4% | -5,3% | SPY 17%, VEA 13%, DOLARES 65%, LIQUIDEZ 5% |
| Alto | 3 meses | +0,3% | -6,6% a +7,9% | -11,6% | SPY 20%, VEA 15%, QQQ 10%, XLE 15%, BYMA 1%, CEPU 1%, ALUA 1%, PAMP 1%, DOLARES 10%, LIQUIDEZ 25% |
| Moderado | 6 meses | +0,1% | -4,3% a +4,1% | -6,6% | SPY 14%, VEA 11%, GLD 5%, S0150 5%, DOLARES 60%, LIQUIDEZ 5% |
| Alto | 6 meses | +2,0% | -8,3% a +10,5% | -14,7% | SPY 20%, VEA 15%, QQQ 5%, XLE 5%, GLD 20%, GD29 5%, AL30 5%, S0150 20%, LIQUIDEZ 5% |

Resultados en dólares al final del plazo. "Peor 5%" es la pérdida promedio en el 5% de los escenarios más malos.

- Costos de compra y venta sin fuente propia: se descuenta 1,2% ida y vuelta (el del perfil, dos veces).
- Algunos cronogramas de bonos no están verificados contra el prospecto.
- Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 30 puntos.
- El planificador todavía no pasó la prueba histórica.
- No se calculan impuestos.
- Plan sensible a los supuestos: si refugio rinde más de lo esperado, algún peso cambia 20 puntos.
- La parte argentina tiene poca historia y cambios de reglas: evidencia débil.
- Plan sensible a los supuestos: si liquidez en pesos rinde más de lo esperado, algún peso cambia 65 puntos.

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
| `raiz.paquete.avisos.len` | `3` | `2` | `largo 3 != 2` |
| `raiz.paquete.avisos[1]` | `Falta la prima de las acciones con fuente: se las toma rindiendo solo la tasa del Tesoro, así que los planes las eligen menos de lo que podrían.` | `Algunos cronogramas de bonos no están verificados contra el prospecto.` | `valor distinto` |
| `raiz.paquete.escenarios.12.R[0][0]` | `-0.097923` | `-0.059994` | `0.037929` |
| `raiz.paquete.escenarios.12.R[0][1]` | `0.053187` | `0.103197` | `0.05001` |
| `raiz.paquete.escenarios.12.R[0][2]` | `0.31457` | `0.361075` | `0.04650499999999996` |
| `raiz.paquete.escenarios.12.R[0][6]` | `0.106612` | `0.106454` | `-0.00015800000000000536` |
| `raiz.paquete.escenarios.12.R[1][0]` | `-0.06081` | `-0.021321` | `0.039489` |
| `raiz.paquete.escenarios.12.R[1][1]` | `0.109757` | `0.162453` | `0.05269599999999999` |
| `raiz.paquete.escenarios.12.R[1][2]` | `0.156248` | `0.197152` | `0.040903999999999996` |
| `raiz.paquete.escenarios.12.R[1][6]` | `0.108972` | `0.108813` | `-0.00015900000000000636` |
| `raiz.paquete.escenarios.12.R[2][0]` | `-0.047137` | `-0.007072` | `0.040064999999999996` |
| `raiz.paquete.escenarios.12.R[2][1]` | `0.169266` | `0.224788` | `0.05552199999999999` |
| `raiz.paquete.escenarios.12.R[2][2]` | `0.263506` | `0.308204` | `0.04469799999999996` |
| `raiz.paquete.escenarios.12.R[2][6]` | `0.10494` | `0.104782` | `-0.00015800000000000536` |
| `raiz.paquete.escenarios.12.R[3][0]` | `-0.031138` | `0.009599` | `0.040736999999999995` |
| `raiz.paquete.escenarios.12.R[3][1]` | `0.033306` | `0.082372` | `0.049066` |
| `raiz.paquete.escenarios.12.R[3][2]` | `0.252843` | `0.297164` | `0.044321` |
| `raiz.paquete.escenarios.12.R[3][6]` | `0.101905` | `0.101747` | `-0.00015799999999999148` |
| `raiz.paquete.escenarios.12.R[4][0]` | `-0.079538` | `-0.040836` | `0.038702` |
| `raiz.paquete.escenarios.12.R[4][1]` | `-0.080056` | `-0.036373` | `0.043683` |
| `raiz.paquete.escenarios.12.R[4][2]` | `0.048678` | `0.085776` | `0.037098000000000006` |
| `raiz.paquete.escenarios.12.R[4][6]` | `0.101068` | `0.100911` | `-0.00015700000000000436` |
| `raiz.paquete.escenarios.12.R[5][0]` | `-0.122753` | `-0.085868` | `0.036885` |
| `raiz.paquete.escenarios.12.R[5][1]` | `-0.083661` | `-0.04015` | `0.043511` |
| `raiz.paquete.escenarios.12.R[5][2]` | `0.00342` | `0.038917` | `0.035497` |
| `raiz.paquete.escenarios.12.R[5][6]` | `0.104001` | `0.103843` | `-0.00015799999999999148` |
| `raiz.paquete.escenarios.12.R[6][0]` | `-0.17924` | `-0.14473` | `0.03451000000000001` |
| `raiz.paquete.escenarios.12.R[6][1]` | `-0.193388` | `-0.155087` | `0.038301` |
| `raiz.paquete.escenarios.12.R[6][2]` | `-0.195223` | `-0.166754` | `0.028468999999999994` |
| `raiz.paquete.escenarios.12.R[6][6]` | `0.103316` | `0.103158` | `-0.00015800000000000536` |
| `raiz.paquete.escenarios.12.R[7][0]` | `-0.162607` | `-0.127397` | `0.03520999999999999` |
| `raiz.paquete.escenarios.12.R[7][1]` | `-0.12964` | `-0.088312` | `0.041328000000000004` |
| `raiz.paquete.escenarios.12.R[7][2]` | `-0.241579` | `-0.214749` | `0.026829999999999993` |
| `raiz.paquete.escenarios.12.R[7][6]` | `0.105503` | `0.105345` | `-0.00015800000000000536` |
| `raiz.paquete.escenarios.12.R[8][0]` | `-0.117046` | `-0.07992` | `0.03712599999999999` |
| `raiz.paquete.escenarios.12.R[8][1]` | `-0.122517` | `-0.08085` | `0.041666999999999996` |
| `raiz.paquete.escenarios.12.R[8][2]` | `-0.273565` | `-0.247866` | `0.025699` |
| `raiz.paquete.escenarios.12.R[8][6]` | `0.104104` | `0.103946` | `-0.00015800000000000536` |
| `raiz.paquete.escenarios.12.R[9][0]` | `-0.108412` | `-0.070923` | `0.037488999999999995` |
| `raiz.paquete.escenarios.12.R[9][1]` | `-0.186241` | `-0.1476` | `0.03864099999999998` |
| `raiz.paquete.escenarios.12.R[9][2]` | `-0.264418` | `-0.238396` | `0.02602199999999999` |
| `raiz.paquete.escenarios.12.R[9][6]` | `0.106168` | `0.10601` | `-0.00015800000000000536` |
| `raiz.paquete.escenarios.12.R[10][0]` | `-0.061383` | `-0.021917` | `0.039466` |
| `raiz.paquete.escenarios.12.R[10][1]` | `-0.095075` | `-0.052105` | `0.04297000000000001` |
| `raiz.paquete.escenarios.12.R[10][2]` | `-0.074436` | `-0.041693` | `0.032743` |
| `raiz.paquete.escenarios.12.R[10][6]` | `0.108045` | `0.107886` | `-0.00015900000000000636` |
| `raiz.paquete.escenarios.12.R[11][0]` | `-0.002554` | `0.039385` | `0.041939000000000004` |
| `raiz.paquete.escenarios.12.R[11][1]` | `0.020853` | `0.069327` | `0.048474` |
| `raiz.paquete.escenarios.12.R[11][2]` | `-0.140546` | `-0.110141` | `0.030405` |
| `raiz.paquete.escenarios.12.R[11][6]` | `0.107046` | `0.106888` | `-0.00015800000000000536` |
| … | (+4575 más) | | |

## 08_corrida_ia_simulada.json

| Ruta | Viejo | Nuevo | Diferencia |
|---|---|---|---|
| `raiz.analisis_ia.huella_foto` | `0c118c6e15a19544987ffad6b5fd195bae30fc4ba95df5d5d3bf44fda4d63f97` | `84a2315ba750b9cf38b829068e877eb56962dbe5d68cb5e5296d76523d15b049` | `valor distinto` |
| `raiz.planes.avisos.len` | `9` | `8` | `largo 9 != 8` |
| `raiz.planes.avisos[1]` | `Falta la prima de las acciones con fuente: se las toma rindiendo solo la tasa del Tesoro, así que los planes las eligen menos de lo que podrían.` | `Algunos cronogramas de bonos no están verificados contra el prospecto.` | `valor distinto` |
| `raiz.planes.avisos[2]` | `Algunos cronogramas de bonos no están verificados contra el prospecto.` | `Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 30 puntos.` | `valor distinto` |
| `raiz.planes.avisos[5]` | `Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 35 puntos.` | `Plan sensible a los supuestos: si refugio rinde más de lo esperado, algún peso cambia 20 puntos.` | `valor distinto` |
| `raiz.planes.avisos[7]` | `Plan sensible a los supuestos: si mercado amplio rinde menos de lo esperado, algún peso cambia 20 puntos.` | `Plan sensible a los supuestos: si liquidez en pesos rinde más de lo esperado, algún peso cambia 65 puntos.` | `valor distinto` |
| `raiz.planes.huella` | `917545bb7fbce9ca` | `4a8c797939202fc3` | `valor distinto` |
| `raiz.planes.planes[0].clases.energia` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[0].clases.refugio` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[0].clases.dolares` | `70` | `65` | `-5` |
| `raiz.planes.planes[0].clases.mercado_amplio` | `15` | `30` | `15` |
| `raiz.planes.planes[0].cvar` | `0.04797410552542372` | `0.052846263457627114` | `0.004872157932203393` |
| `raiz.planes.planes[0].esperado` | `-0.011793874047457624` | `-0.005563262549152544` | `0.00623061149830508` |
| `raiz.planes.planes[0].p10` | `-0.0323147` | `-0.03671225` | `-0.00439755` |
| `raiz.planes.planes[0].p90` | `0.010753799999999999` | `0.023789699999999997` | `0.013035899999999998` |
| `raiz.planes.planes[0].posiciones.len` | `6` | `4` | `largo 6 != 4` |
| `raiz.planes.planes[0].posiciones[0].peso` | `8.571428571428571` | `17.142857142857142` | `8.571428571428571` |
| `raiz.planes.planes[0].posiciones[1].peso` | `6.428571428571428` | `12.857142857142856` | `6.428571428571428` |
| `raiz.planes.planes[0].posiciones[2].peso` | `5.0` | `65.0` | `60.0` |
| `raiz.planes.planes[0].posiciones[2].ticker` | `XLE` | `DOLARES` | `valor distinto` |
| `raiz.planes.planes[0].posiciones[3].ticker` | `GLD` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[0].prob_perdida` | `0.7396610169491524` | `0.6257627118644067` | `-0.11389830508474574` |
| `raiz.planes.planes[0].tope` | `0.0731628251773628` | `0.06826562606986047` | `-0.004897199107502331` |
| `raiz.planes.planes[1].clases.bonos_usd` | `15` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[1].clases.refugio` | `20` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[1].clases.tecnologia_ia` | `<ausente>` | `10` | `clave nueva` |
| `raiz.planes.planes[1].clases.dolares` | `15` | `10` | `-5` |
| `raiz.planes.planes[1].clases.energia` | `5` | `15` | `10` |
| `raiz.planes.planes[1].clases.liquidez` | `5` | `25` | `20` |
| `raiz.planes.planes[1].cvar` | `0.12468449945762707` | `0.11609441908474576` | `-0.008590080372881309` |
| `raiz.planes.planes[1].esperado` | `-0.004669509891525424` | `0.0032556721559322014` | `0.007925182047457626` |
| `raiz.planes.planes[1].p10` | `-0.0538458` | `-0.06640555000000001` | `-0.012559750000000008` |
| `raiz.planes.planes[1].p90` | `0.0437643` | `0.07923914999999998` | `0.03547484999999998` |
| `raiz.planes.planes[1].posiciones.len` | `12` | `10` | `largo 12 != 10` |
| `raiz.planes.planes[1].posiciones[2].peso` | `5.0` | `10.0` | `5.0` |
| `raiz.planes.planes[1].posiciones[2].ticker` | `XLE` | `QQQ` | `valor distinto` |
| `raiz.planes.planes[1].posiciones[3].peso` | `20.0` | `15.0` | `-5.0` |
| `raiz.planes.planes[1].posiciones[3].ticker` | `GLD` | `XLE` | `valor distinto` |
| `raiz.planes.planes[1].posiciones[8].peso` | `7.5` | `10.0` | `2.5` |
| `raiz.planes.planes[1].posiciones[8].ticker` | `GD29` | `DOLARES` | `valor distinto` |
| `raiz.planes.planes[1].posiciones[9].peso` | `7.5` | `25.0` | `17.5` |
| `raiz.planes.planes[1].posiciones[9].ticker` | `AL30` | `LIQUIDEZ` | `valor distinto` |
| `raiz.planes.planes[1].prob_perdida` | `0.5444067796610168` | `0.4901694915254236` | `-0.0542372881355932` |
| `raiz.planes.planes[1].tope` | `0.1549027627255756` | `0.14510836451057094` | `-0.009794398215004663` |
| `raiz.planes.planes[2].clases.bonos_usd` | `5` | `<falta>` | `clave faltante` |
| `raiz.planes.planes[2].clases.pesos` | `<ausente>` | `5` | `clave nueva` |
| `raiz.planes.planes[2].clases.mercado_amplio` | `15` | `25` | `10` |
| `raiz.planes.planes[2].clases.refugio` | `15` | `5` | `-10` |
| `raiz.planes.planes[2].cvar` | `0.06897959875862067` | `0.06568455606896549` | `-0.003295042689655178` |
| `raiz.planes.planes[2].esperado` | `-0.005381754937931033` | `0.000705273489655173` | `0.006087028427586206` |
| … | (+35 más) | | |
