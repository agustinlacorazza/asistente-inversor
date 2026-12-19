# G24 · Revisión de UX/UI de lo construido

Autora: UX/UI (design system v6). Contra: `g24_spec_ux.md` §5. Fecha: 19/12/2026, rama `v5/g24-ganancia-brokers-progreso`.

Qué miré: las seis capturas `este-mes-*` (1280×820 y 1024×680, claro y oscuro) y `sistema-perfil-1280x820-*` (claro y oscuro) de
`interfaz/e2e/visual.spec.ts-snapshots/`, con recortes ampliados de la fila de resultados, el paso 1 y «Comparar brokers». Textos:
`interfaz/src/textos/decidirMetricas.ts`, `decidirAvisos.ts` y `decidir.brokers` / `multiselector` de `textos/index.ts`. Colores:
`estilos/tokens.css`.

Qué NO pude ver (no hay captura): popover de detalle, MultiSelector abierto / con búsqueda / deshabilitado / error, tabla con
tarifas (chips «Más barato» y «Principal», empate), tarjeta de progreso en cualquiera de sus estados, fila en cargando / vacío /
aporte de 999.999.999. Las capturas de `capturas_e9/muestrario_*.png` son de la v3.1.0 y no tienen ninguna sección de G24 (spec
§5.8): no sirven para esta revisión.

## Veredicto

**Aprobado para unir, sin bloqueantes, en lo que las capturas permiten verificar.** La fila de resultados, el paso 1, «Conviene
operar en…» (versión sin tarifas) y la tabla «Comparar brokers» cumplen la spec en los dos temas y los dos tamaños. Las 3
condiciones de cobertura de abajo (C1 a C3) las tiene que confirmar quien desarrolla con la evidencia de las pruebas (no con
captura); si alguna falla, pasa a bloqueante.

## Lo que cumple

| Criterio | Resultado | Dónde |
|---|---|---|
| M1 orden de las seis tarjetas | Cumple: Ganancia esperada, Rendimiento real esperado, Chance de perderle a la inflación, Escenario muy malo, Costo estimado, Queda en liquidez | `este-mes-1280x820-claro` y `-1024x680-claro` |
| M2 cifra partida | Cumple en las cuatro capturas: ninguna cifra en dos renglones (`+$ 26.161`, `−$ 80.555`, `$ 54.899`, «Sin dato») a 1280 y a 1024. Ver C1 para el aporte de 999.999.999 | recorte de la fila, 1280 y 1024 |
| M4 jerarquía de cifras | Ganancia esperada claramente más grande que las otras cinco; resto parejo | idem |
| M5, M6, M7 contraste | Cumple por tokens: `--texto` ≥ 15,9; `--texto-2` 7,6 / 8,0; `--texto-3` (procedencia, ícono ⓘ) 5,0 / 5,1. En captura la procedencia se lee bien en claro y oscuro | `tokens.css` |
| M9 / M10 sin verde ni rojo | Cumple: cifras en color de texto; ganancia lleva flecha ↗ + «+» + «por encima de la inflación»; escenario malo lleva flecha ↘ + «−» + «Pérdida promedio…» | recorte de la fila |
| M11 / M12 grilla y alineación | 3 × 2 en los dos anchos; mismo alto; procedencias alineadas por fila | idem |
| M14 «Sin dato» con motivo a la vista | Cumple: «Sin dato» grande en gris + «Ninguno de los brokers elegidos tiene tarifa.» + «Procedencia: sin dato» | tarjeta 5, todas las capturas |
| M15 sin caja dentro de caja | La fila no tiene caja propia; cada tarjeta es una sola superficie | idem |
| B1 / B14 MultiSelector cerrado | «Todos los brokers» con chevron, 32 px, ayuda de un renglón a 1280 y a 1024; sin desalineación con Aporte | `este-mes-*`, paso 1 |
| T2 orden del paso 1 | Brokers → Aporte → interruptor → Objetivo | idem |
| §2.10 con 0 tarifas | Cumple: línea con ⓘ «Todavía no hay tarifas de ningún broker: no podemos decir cuál conviene.» + enlace «Cargar comisiones»; tabla visible con todos «Sin dato» y el motivo a la vista; no hay chip «Más barato»; no se rellena nada con 0 | `este-mes-*` |
| B17 / A6 tabla | Orden del catálogo, cifras a la derecha con dígitos tabulares, sin scroll horizontal a 1024, sin caja propia | `este-mes-1024x680-*` |
| Botón deshabilitado | «Pasar a órdenes»: borde punteado y texto gris, plano; no se confunde con «Aprobar esta compra» (primario azul) | `este-mes-1280x820-claro` |
| Voseo y jerga | «Sin dato» en lugar de «s/d» en toda la pantalla; voseo correcto («terminás», «Cargá», «Podés»); sin «CVaR» en Decidir hoy | `decidirMetricas.ts` |
| Claro / oscuro | Mismo resultado en los dos temas; los estados siguen legibles sin color | pares `-claro` / `-oscuro` |

## Condiciones de cobertura (las confirma quien desarrolla; no se ven en capturas)

- **C1. M2 con aporte de 999.999.999 y modo compacto.** Pido la prueba (unidad o e2e) que muestre `getClientRects().length === 1` y
  `scrollWidth <= clientWidth` de las seis cifras a 1024×680 con ese aporte, y el texto `$ 1.000 M` / `$ 1,12 M` según la tabla
  de 1.3. Hoy las capturas usan 500.000: no prueban nada sobre la cifra partida.
- **C2. Estado sin color de los chips.** «Más barato», «Principal» y «Sin tarifa» tienen que tener texto e ícono
  (B20); en las capturas no hay tarifas, así que no los vi. Evidencia: prueba de la tabla con tarifas.
- **C3. Tarjeta de progreso.** El bug original (fallido con ✓ y «Finalizado») tiene que tener su prueba de regresión (P10) y el
  botón «Cerrar» en las dos versiones (P1). No hay captura. Si hay un estado de progreso en el muestrario, mejor.

## Objeciones numeradas

Ninguna bloquea. «Para» dice dónde se resuelve.

| N.º | Objeción | Dónde se ve | Cambio concreto que pido | Para |
|---|---|---|---|---|
| 1 | Las cifras de la fila quedan desalineadas verticalmente: «Chance de perderle a la inflación» ocupa 2 renglones a 1280, y su «7%» queda unos 20 px más abajo que «+5,2%» y «+$ 26.161». Se lee como un error de maqueta. | recorte de la fila, `este-mes-1280x820-*`, tarjeta 3 | Reservar siempre 2 renglones para la etiqueta en las 3 tarjetas de cada fila (altura mínima de la fila de etiqueta), o dejar la cifra anclada a una altura fija debajo de la etiqueta. No acortar el nombre (la spec lo pide así). | G26 |
| 2 | «Comparar brokers»: el motivo repite el nombre y usa jerga del motor: «Balanz: falta comisión de cedear en el catálogo.» «Cedear» y «catálogo» no dicen qué hacer, y el nombre ya está en la columna Broker. | tabla `Comparar brokers`, columna Tarifa | En la pantalla, mostrar el motivo sin el prefijo del broker y con acción: «Todavía no tenemos la comisión de CEDEARs. Podés cargarla en Configuración → Perfil y brokers.» (el texto del servidor puede seguir siendo el mismo para las pruebas; el cambio es de presentación en `CompararBrokers.tsx`). | G26 |
| 3 | La ayuda del MultiSelector promete lo que hoy no se puede cumplir: «Comparamos todos y te mostramos el más barato.», y justo abajo la pantalla dice «no podemos decir cuál conviene». No es una contradicción de reglas, pero se lee mal. | paso 1 vs línea de §2.10 | Con 0 tarifas, la ayuda pasa a «Comparamos los que tengan tarifa cargada.» (o la actual solo cuando hay al menos una tarifa). | G26 |
| 4 | En la tabla, «Sin dato» va en negrita en «Costo total» y en peso normal en «% del aporte». Lo secundario no debería destacar. | tabla `Comparar brokers` | «Sin dato» siempre en `--texto-2`, peso normal, en las dos columnas. La negrita queda para los pesos. | G26 |
| 5 | Aviso azul («Letras y bonos CER…») y línea de 0 tarifas, tabla de compra y tabla de brokers se apilan sin jerarquía: hoy hay seis bloques de ancho completo, tres de ellos con caja. En la captura 1280 la fila de resultados queda a la derecha de «Propuestas de la IA» y deja un hueco de unos 400 px bajo «Preguntale a la IA»; a 1024, la fila de resultados está a ~970 px de alto, fuera de la primera pantalla. | `este-mes-1280x820-*` y `-1024x680-*` | Es el problema de las tres zonas de E7 (Decidir / Entender / Seguir) y el O8 de mi spec. **No lo objeto en G24**: lo anoto como pendiente de G27. Pedido para G27: que la fila de resultados esté en la primera pantalla a 1024×680 y que el hueco de la columna izquierda desaparezca. | G27 |
| 6 | La tabla «Qué comprar ahora» tiene una franja en blanco de ~30 px entre el título y los encabezados, y dos puntos sueltos sobre «Precio límite sugerido» y «Monto». Parece un espaciador de virtualización o un artefacto. No es de G24. | recorte «Qué comprar ahora», `este-mes-1280x820-claro` | Revisar el espaciador de la tabla (y el artefacto de puntos); mientras tanto no cambia el veredicto. | G26 |
| 7 | Configuración → Perfil y brokers: el MultiSelector «Brokers que usás» convive con una casilla por broker en las tarjetas de abajo («Tus brokers elegidos»). Son dos controles para el mismo dato. | `sistema-perfil-1280x820-*` | Dejar un solo control de selección (el MultiSelector) y que las tarjetas de abajo muestren solo plan de comisiones y «Marcar como principal» de los elegidos; o aclarar con un texto cuál manda. | G26 (decisión de diseño) |
| 8 | Detalles de la misma pantalla: el avatar de IEB dice «I(» (toma el paréntesis del nombre) y el plan se ve como «estandar» sin tilde (valor crudo). | tarjeta IEB y selectores de plan, `sistema-perfil-*` | Iniciales a partir de la sigla («IEB»), y mostrar «estándar» con una etiqueta legible en lugar del id. | G26 |
| 9 | El muestrario no tiene las secciones de la spec §5.8 (fila de resultados, MultiSelector, Comparar brokers, TarjetaProgreso). Sin eso no puedo revisar estados (abierto, error, deshabilitado, cargando, tarjeta de progreso). | `capturas_e9/muestrario_*.png` | Agregar las secciones de §5.8 y regenerar las capturas del muestrario. | G26 |

## Textos

- `decidirMetricas.ts`: voseo y lenguaje claro en todas las tarjetas. «Sin dato» donde la spec decía «s/d» (cambio mejor que la
  spec; lo adopto). El texto «Es una estimación, no una promesa.» y «No es el peor caso posible.» están. Los motivos de
  `ganancia.motivos` son comprensibles. Las frases largas del detalle (`costosDelModelo`, `caucion`) son largas pero van en el
  popover, no en la tarjeta; no objeto.
- `decidirAvisos.ts`: claro y accionable; «Estimado, sin inflación histórica» podría ser «Estimación con inflación esperada» (el
  término «histórica» le dice poco a quien no conoce el origen). Sugerencia, no objeción.
- `decidir.brokers`: la regla WCAG 2.5.3 (nombre accesible igual al texto visible, sin «y») está bien resuelta y mejora la spec.
  Con 3 brokers elegidos se muestran los 3 chips (sin «+1»), como pedí.
- Sin «s/d» visible en Decidir hoy; el «s/d» que queda en `textos.estados.sinDato` (`index.ts:594`) es de otras pantallas: pasarlo
  a «Sin dato» sería coherente, queda para G26.

## Pendientes que no son objeción

- G27: tres zonas de «Decidir hoy», altura de la fila (O8 de mi spec), hueco en la columna izquierda a 1280.
- G26: puntos 1, 2, 3, 4, 6, 7, 8 y 9 de arriba.
