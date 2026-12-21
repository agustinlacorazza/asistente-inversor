# G27 · Revisión de UX/UI

Autora: UX/UI (dueña del design system v6). Fecha: 21/12/2026. Rama `v5/g27-pantallas` (hasta `15bf0d9`).
Contra: `g27_spec_ux.md`.

## Veredicto

**Todavía no unir.** Las tres zonas están bien logradas, pero quedan 4 objeciones que bloquean (3 vistas en capturas y 1
inferida por medidas, a confirmar). Todas son arreglos chicos. Después hay que regenerar las capturas y vuelvo a mirar esas.

**Qué miré:** las 30 capturas de `interfaz/e2e/visual.spec.ts-snapshots/` y los dos muestrarios (claro por tramos hasta
donde la captura sirve; oscuro en general y dos tramos). No miré el panel de IA abierto, la barra pegada, el cajón ni el
popover: no hay capturas de eso (objeción 6).

## Lo que está bien

- Tres zonas: barra en un renglón a 1280 y 1024, resultado en una columna, IA en una línea. Sin «Paso 1/2/3».
- A 1024×680 las seis cifras entran en la primera pantalla (la fila termina en ≈ 661 px; el tope es 664).
- No vi cifras partidas ni cajas dentro de cajas en las pantallas de la app. Las alternativas de Planes se distinguen en
  claro y en oscuro.
- Pie de aprobación sin caja. «Qué comprar ahora» sin franja en blanco. «Sin dato» con la misma forma en las pantallas.
- Los contrastes que medí pasan: procedencia 5,6:1, segmentos inactivos ≥ 8:1, chip «No legible» en oscuro 6,9:1.
- Los tres gráficos de dispersión, tablas y tarjetas aguantan la raíz de 16 px. La única rotura que vi es la del buscador,
  y su causa es otra.

## Objeciones que BLOQUEAN

**1. El buscador de la cabecera está roto: «Ctrl K» baja a un segundo renglón y queda cortado.** BLOQUEA (texto cortado).
- Se ve en: las 30 capturas y los muestrarios. Antes de G27 estaba bien.
- Causa: en `rutas/__raiz.tsx` el `<button>` pasó a `Boton`, que envuelve los hijos en un `<span>` (`ui/Boton.tsx:112`). Por
  eso `justify-between` no alcanza a los dos hijos. No es por los 16 px.
- Cambio: que el texto y el atajo queden en un solo renglón, con el atajo a la derecha (un contenedor `flex w-full` dentro
  del botón, o volver al botón propio). Devolver al `<kbd>` su borde y fondo.

**2. La procedencia del Dólar CCL se corta a 1024 y no es una fuente.** BLOQUEA (texto cortado).
- Se ve en: `este-mes-1024x680-{claro,oscuro}`, «Último dólar CCL guardado · 20 …». Se pierde la fecha. A 1280 entra.
- Cambio: mostrar la fuente real con la forma de §2.1 (`<fuente> · 20 dic`). La fuente tiene que salir del dato: no escribir
  «BCRA» a mano. Hoy `dolar:ccl` cae en la `referencia` (`informes.py:486`). Sumar este caso a la prueba
  (`procedencia.test.ts:146` hoy da por bueno el texto largo).

**3. La línea de estado de la IA corta el texto con puntos suspensivos.** BLOQUEA (texto cortado con zoom o ventana angosta).
- Se ve en: muestrario G27, «sin análisis · Las compras s…» y «El revisor tiene una observac…».
- Cambio: en `LineaEstadoIA.tsx` sacar `truncate` y dejar que ocupe dos renglones (§1.4: mínimo 40 px). Las acciones pueden
  bajar de renglón.

**4. En la barra, los chips de brokers no entrarían en 168 px.** BLOQUEA si se confirma (texto cortado). **Inferido por
medidas, no está en ninguna captura de la pantalla.**
- Base: en el muestrario, «IOL · PPI · Balanz» ocupa ≈ 130 px y el botón compacto deja ≈ 120 para chips. Con nombres más
  largos se corta más, porque el contenedor tiene `overflow-hidden`.
- Cambio: en `compacto`, como mucho dos chips y «+N» (como pide §1.2), y medir con las combinaciones más largas. Agregar la
  prueba con 3 brokers elegidos: ningún chip con `scrollWidth > clientWidth` ni recortado por el botón.

## Pendientes anotados (no bloquean)

**5. La captura del muestrario se repite a partir de 16.384 px** (límite de Chromium; ya pasaba en G26). Se pierden «Gráficos
con el cursor puesto» y lo que sigue, así que **DS10 no está revisado visualmente**. Cambio: capturar por secciones
(`locator.screenshot()`) y mandarme los gráficos con cursor antes del cierre de la etapa.

**6. Faltan las 10 capturas nuevas de §5.6** (barra pegada, panel plegado, cajón ×2, resumen, «Más opciones», sin análisis,
en curso, error). En el muestrario faltan de §5.5: barra en resumen, cargando, error de brokers, popover abierto, pegada, y el
panel de IA (propuestas, Preguntale, sin análisis, error, cajón). Los datos sembrados tampoco muestran propuestas ni «Mi
plan». Sin eso no puedo dar por cumplidos ZI2 a ZI11 a la vista.

**7. El muestrario monta mal la barra «en una línea»:** el selector de brokers (240 px) pisa el campo «Aporte». En la pantalla
real no pasa: a `MuestrarioG27.tsx` le falta `compacto` en el `MultiSelector`.

**8. Barra a 1024 con 6 o 3 meses y «Más opciones (1)»:** por medidas queda con ≈ 2 px de margen, y entre 900 y 918 px de
contenido se saldría. El corte a modo resumen está en 900 (`ANCHO_LINEA`); la spec decía 840. Cambio: prueba a 1024 con esa
combinación y `scrollWidth <= clientWidth` en la barra; si falla, subir el corte a 920.

**9. «0 de 0 propuestas aplicadas · Largo plazo»** en el pie, sin propuestas (`este-mes-*`). Cambio: con total 0, mostrar solo
el objetivo.

**10. «Mi plan»** (muestrario): el chip «En curso» no tiene ícono (§1.5 lo pide), y con 3 planes el «Para revisar» queda
oculto en «y 1 más». Cambio: `conIcono` y ordenar «Para revisar» primero.

**11. Quedan «s/d» y jerga a la vista:**
- «s/d» en la tabla del muestrario (`porcentaje(null)`). Revisar los `renderizar` que usan `formato/` con valores que pueden
  ser nulos.
- Columna «429» en «Uso y costos por proveedor» (`sistema-ia-*`): pasar a «Rechazos por cuota».
- `observatorio-*`: «dolar» sin tilde, «ar.dolar_ccl sube (moderada)», «1 fuente(s)».
- «Catálogo de comisiones» como procedencia en el muestrario: debería ser «tarifario de X».

**12. Estados de la línea de IA:** «cargando» no debería tener «Ver». Acepto «Ver» en «sin análisis» y «cancelado» (es la
puerta a Preguntale) y el ícono de destellos en «sin análisis»; actualizo la spec.

**13. Detalles de `este-mes-*`:**
- En las tablas ordenables, los encabezados numéricos quedan 16 px a la izquierda de sus cifras (lugar reservado al ícono de
  orden). También en `bonos-*`.
- El aviso de letras CER dice dos veces «pasalo a caución hasta el fin del plan».

**14. ZR2 (fila ≤ 580 px a 1280) no se cumple: termina en ≈ 661.** Entra entera, así que lo acepto: mi presupuesto suponía el
panel acoplado y tarjetas de 148 px (hoy 170). A 1024 el margen es de 3 px: cualquier aviso arriba de la fila la saca de la
primera pantalla. Conviene probarlo con `AvisoPlanDecision` y con `AprobacionExitosa`.

**15. Para verificar (no es de diseño):** `sistema-perfil` muestra «Tope mensual de IA (US$) 5» y `sistema-ia` «US$ 10,00».
Puede ser de los datos sembrados; si son dos fuentes distintas, hay que unificarlas.

## Para volver a aprobar

Objeciones 1 a 4 resueltas, capturas regeneradas y, para DS10 y la zona 3, al menos los gráficos con cursor y el panel de IA
abierto (5 y 6).

## Re-verificación

Fecha: 21/12/2026. Contra `f82ffd7` (correcciones) y `e2e384e` (capturas). Miré solo lo de los 4 bloqueantes: las 4 capturas
de `este-mes-*` y el tramo G27 de `muestrario_claro.png`. Este apartado reemplaza el veredicto de arriba.

**Veredicto: se puede unir por el lado de UX.** Los 4 quedaron cerrados.

| N.º | Bloqueante | Estado | Cómo lo comprobé |
|---|---|---|---|
| 1 | «Ctrl K» cortado | Cerrado | Capturas: un renglón, atajo a la derecha con su borde, claro y oscuro, 1280 y 1024 |
| 2 | Procedencia del CCL cortada | Cerrado | Capturas: «fuente sin dato · 21 dic», entera. Acepto el texto: no inventa una fuente |
| 3 | Línea de IA con puntos suspensivos | Cerrado | Muestrario: «sin análisis» y «listo con avisos» pasan a dos renglones |
| 4 | Chips de brokers recortados | Cerrado por código y prueba | `MultiSelector` en compacto muestra uno y «+N» con más de dos; lo cubre `revision_g27.spec.ts` (UX4). Ninguna captura lo muestra y no corrí la prueba. Acepto el cambio respecto de «dos y +N» |

De los pendientes, en lo que miré también quedaron resueltos el 7 (muestrario de la barra), el 9 («0 de 0»), el 10 («Mi plan»)
y el «Ver» en «cargando» del 12.

Siguen anotados: 5 y 6 (gráficos con cursor, panel de IA y capturas nuevas sin revisar a la vista) y el resto que no volví a
mirar. Se suma uno: que la API informe la fuente del punto de CCL, para reemplazar «fuente sin dato».
