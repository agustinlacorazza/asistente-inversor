# G26 · Revisión de UX/UI contra `g26_spec_ux.md`

Autora: UX/UI (dueña del design system v6). Fecha: 20/12/2026. Rama `v5/g26-tokens`, commits `95f5c2e` (parte A) y `08c6d7c` (parte B).
Qué miré: las 30 capturas de `interfaz/e2e/visual.spec.ts-snapshots/` (las 24 regeneradas del árbol de trabajo y las 6 que no se
regeneraron), cada una con Read; las de `este-mes-*` y `sistema-ia-*` además recortadas a tamaño real para ver detalle; las versiones
anteriores (HEAD) lado a lado para distinguir regresión de deuda previa; y píxeles medidos en `este-mes`, `sistema-perfil` y
`sistema-ia`. No toqué código ni git. Las objeciones se numeran por orden de gravedad.

## Veredicto

**Aprobada con condiciones: no unir hasta cerrar B1 a B4.** El cambio de fondo está bien hecho y se nota: en oscuro los tres
niveles se distinguen sin bordes, los campos tienen borde visible, los estados llevan ícono y el «Sin dato» de las tarjetas ya es uno solo. Lo que
bloquea son una cifra partida, una barra que perdió la pista, un texto cortado y capturas de base que no representan G26. Todo se
arregla con cambios chicos. Lo demás es limpieza que puede esperar a G27.

## Lo que verifiqué y está bien

| Criterio | Dónde lo vi | Resultado |
|---|---|---|
| Z5 / S2: tres niveles en oscuro sin borde | `este-mes-1280x820-oscuro`, `planes-*-oscuro`, `bonos-*-oscuro` | Medido sobre píxeles: plano `#0b0d11`, tarjeta `#1a1e22`, borde de tarjeta ausente. Se distinguen a simple vista. En claro la tarjeta lleva borde, como dice la spec |
| Z6: borde de campo ≥ 3:1 | `sistema-perfil-1280x820-*`: campo «Mercado amplio» | Medido: oscuro `#6e7682` = 3,65:1 contra la tarjeta; claro `#80868f` = 3,60:1. Se ven en los dos temas, también en los selectores y en «Pegar clave» |
| Contraste de cifras y texto | Tarjetas de métricas, tablas, `sistema-ia` | Cifras grandes casi blancas / casi negras, cuerpo y secundarios legibles. Ninguna cifra principal en verde ni en rojo (N4). No vi texto que flote bajo 4,5:1 |
| C1 / C2: tres tonos con ícono | `Lista` ✓, `No legible` ✕, `Aprobada` ✓, `mejora` ✓ en `este-mes`, `sistema-perfil`, `observatorio-vision` | Ícono presente en todos. El ✕ se distingue por forma del ✓ |
| C4: «Sin dato» uniforme en tarjetas | `Costo estimado`, `Comparar brokers`, `Proyecciones` | Mismo gris y peso 400 (con la salvedad de N6 abajo) |
| Botones deshabilitados | `Pasar a órdenes`, `Preguntar` (borde punteado, sin azul); `Probar generación` (solo texto) | No parecen primarios. Bien |
| N1: cifras de la fila alineadas | `este-mes-1280x820-*`, `este-mes-1024x680-*` | Las dos filas de tarjetas alinean arriba, aunque «Chance de perderle a la inflación» ocupe 2 renglones |
| N2 / N3 | `este-mes-*`: «Comparar brokers» | «Todavía no tenemos la comisión de CEDEARs. Podés cargarla en Configuración → Perfil y brokers.» y «Comparamos los que tengan tarifa cargada.» Sin «catálogo» ni «cedear» |
| N6: franja de «Qué comprar ahora» | `este-mes-1280x820-oscuro`, `-claro` | La franja en blanco y los puntos sueltos desaparecieron; el encabezado de columnas arranca justo bajo el título. Mejora clara contra la captura anterior |
| N7 / N8: avatar y plan | `sistema-perfil-1280x820-*` | Un solo control («Brokers que usás»), tarjetas tituladas «Tus brokers» sin casilla, avatar «IEB», «Estándar» con tilde |
| Cifras a 1024 | `este-mes-1024x680-*` | Ninguna cifra partida a 1024 (ver B1: el problema aparece a 1280) |
| Densidad | Tablas de `este-mes`, `bonos`, `estrategias` | Filas de 40 px, aire parejo. Sin cambios raros de altura |

## Objeciones que bloquean la unión

**B1. Cifra partida: «$ 105.000» en dos renglones.**
Captura: `este-mes-1280x820-oscuro` y `-claro`, «Qué comprar ahora», fila SPY, columna Monto. Se lee «$» arriba y «105.000» abajo,
y la fila crece. A 1024 entra porque la tabla es más ancha (la pantalla pasa a una columna); a 1280, con barra lateral y columna
derecha, no. Un número partido es un número equivocado (misma regla que N5).
**Pedido:** `whitespace-nowrap` en toda celda numérica de `Tabla` / `TablaFinanciera` (las de `alineacion: "derecha"` y `mono`), y que el
ancho que falte lo ceda la columna de texto («Clase», que ya envuelve «Bonos en dólares»). Agregar una prueba e2e a 1280×820 con
SPY a 105.000: `getClientRects().length === 1` en las celdas de Monto, Precio y Cantidad.

**B2. La barra «Uso contra tope mensual» perdió la pista de fondo: no se ve nada.**
Captura: `sistema-ia-1280x820-*` y `sistema-ia-1024x680-*`, tarjeta «Presupuesto del mes y calidad». Medí los píxeles de la franja
donde va la barra: son idénticos al fondo de la tarjeta, en claro y en oscuro. Causa: `dominio/PresupuestoIA.tsx:188` pinta la pista con
`bg-superficie` dentro de una tarjeta que ya es `--superficie`. Antes se veía tenue; es regresión, y deja a la tarjeta sin su elemento de estado.
Por eso «Uso contra tope mensual» y «Proyección a fin de mes» quedan flotando con un vacío en el medio.
**Pedido:** pista con `bg-hover` (gris 4: 1,21 en claro, 1,32 en oscuro; es el token pensado para esto), alto 8, radio `--radio-pill`.
Revisar las otras barras de progreso (`Pesos.tsx`, `Ordenes.tsx`, `BarraLimites`) con la misma regla: la pista nunca puede ser el mismo
token que el fondo donde está.

**B3. Placeholder cortado: «Ej.: Si subo 5 % cobertur…» y contador «0/280» pegados.**
Captura: `este-mes-1280x820-oscuro` y `-claro`, tarjeta «Pregúntale a la IA» (columna izquierda de ~190 px). Ya estaba así antes de G26 (lo
comparé con HEAD), pero el criterio de texto cortado bloquea y es de arreglo corto.
**Pedido:** poner el campo en su propio renglón a todo el ancho y «Preguntar» debajo, o acortar el ejemplo a algo que entre
(«Ej.: subí 5 % cobertura»). El contador no puede tapar texto: que viva fuera del campo o debajo.

**B4. Seis capturas de base no se regeneraron y no representan G26.**
Archivos: `observatorio-1280x820-claro`, `observatorio-1280x820-oscuro`, `observatorio-hoy-1280x820-claro`, `observatorio-hoy-1024x680-claro`,
`observatorio-escenarios-1280x820-claro`, `observatorio-vision-1280x820-claro`. Son del 18/12, muestran «v3.1.0», bordes de tarjeta viejos en
oscuro y «Datos al 17 dic». Pasan la comparación solo porque la página casi vacía queda bajo el 1 % de `maxDiffPixelRatio`. La spec (10.3)
pide las 30 regeneradas a propósito.
**Pedido:** regenerar con `--update-snapshots=all` (o forzar por nombre) y revisarlas conmigo. Antes de regenerar, que el
test saque el foco de las pestañas: en las capturas claras de Observatorio la pestaña activa sale con el anillo de foco
(`observatorio-vision-1024x680-claro`, `-escenarios-1024x680-claro`, `-historial-*-claro`) y en las oscuras no; la base no debería depender del foco.

## No bloquean, pero se corrigen antes de cerrar G26 (cambios de una línea o dos)

**N1. «Sin dato» en las tablas usa otra letra y otro tamaño.**
Captura: `este-mes-1280x820-oscuro`, fila «Liquidez» («— Sin dato» en monoespaciada, 13 px) contra «Comparar brokers» y la tarjeta
«Costo estimado» (Inter, 12 px o 24 px). C4 pide mismo peso y color; falta la misma familia. **Pedido:** `SinDato` fija `font-sans font-normal`
sin heredar `mono` de la columna.

**N2. «s/d» crudo en Bonos.**
Captura: `bonos-1280x820-claro` y `-oscuro`, columna «Precio (US$)», 11 filas de «s/d». La spec 5.2 dice que la pantalla nunca lo muestra.
**Pedido:** `SinDato` en esa celda (y revisar `Acciones`, `Fondos` y `Pesos` con la misma búsqueda de `"s/d"` en pantalla).

**N3. Cajas dentro de cajas que la spec asignó a G26 y siguen.**
Capturas (claro, donde se ven con borde): `este-mes-1280x820-claro`, «Análisis con IA»: cada sección de informe (`SeccionInforme`) sigue siendo una
caja con borde completo y acento azul a la izquierda; `sistema-ia-1280x820-claro`, «Presupuesto del mes y calidad»: «Gastado en el mes»
es una caja dentro de la tarjeta (`PresupuestoIA`). En oscuro la caja no se ve, pero queda su padding (ver N4).
**Pedido:** `SeccionInforme` con divisor (`border-t border-borde pt-4`) y sin marco; `PresupuestoIA` con la métrica y la barra en dos columnas sin
caja. Subir `scripts/baseline_cajas.json` solo después de esto.

**N4. En oscuro, las cajas anidadas invisibles conservan su padding y desalinean el contenido.**
Capturas: `sistema-ia-1280x820-oscuro` («Gastado en el mes» sangrado unos 19 px respecto del título; tablas de «Calidad documental» y «Uso y costos» con
encabezados metidos hacia adentro; «Uso, costos y esquema» con un hueco de ~200 px alrededor del estado vacío); `bonos-1280x820-oscuro`
y `estrategias-1280x820-oscuro` (las columnas de la tabla arrancan 21 px a la derecha del título mientras el divisor sigue de borde a borde);
`proyecciones-1280x820-oscuro`. Es el efecto secundario esperable de poner `--borde-tarjeta` transparente: el marco desaparece pero el
relleno queda.
**Pedido:** pasar `incrustada` (sin borde, sin fondo, sin radio **y sin padding extra**) a las `Tabla`, `EstadoVacio` y `EstadoError` que están
dentro de una `Tarjeta` (unos 10 sitios en `pantallas/`). Es de 1 prop por sitio y arregla oscuro y claro a la vez. Si prefieren
hacerlo en G27 junto con el resto de las cajas, que quede escrito y con fecha, porque hoy el oscuro se ve más vacío que antes.

**N5. «Comparar brokers»: el chip «Sin tarifa» cae de dos maneras.**
Captura: `este-mes-1280x820-oscuro` y `-claro`. En «Balanz» el chip va al lado del nombre; en los otros cinco, debajo, y la altura de las filas
cambia. **Pedido:** siempre debajo del nombre (o en su propia columna) con `whitespace-nowrap` en el chip.

## Para G27

**G27-1. Planes: las cuatro alternativas pierden el marco en oscuro.** (`planes-1280x820-oscuro` y `-1024x680-oscuro`.) Son opciones entre las que la persona
elige y hoy se leen solo por cercanía, con huecos grandes. En claro son cajas dentro de la caja grande. Propuesta: cada alternativa sobre `--elevado`
(tercer nivel, 1,16:1, sin borde) en los dos temas, sin marco en claro.

**G27-2. «Decidir hoy» a 1024: el estado vacío de «Propuestas de la IA» ocupa ~260 px** antes de las seis métricas, que arrancan casi dos pantallas más abajo
(`este-mes-1024x680-*`). Es la objeción 5 de mi revisión de G24 (E7). Sigue pidiendo que los resultados entren en la primera pantalla.
A 1280, la columna izquierda queda vacía debajo de «Pregúntale a la IA» mientras la derecha sigue.

**G27-3. «Comparar brokers» repite seis veces el mismo motivo** («Todavía no tenemos la comisión de CEDEARs…») y seis veces «Sin dato» / «Sin dato».
Cuando todos los brokers tienen el mismo motivo: una sola línea («Ningún broker elegido tiene la comisión de CEDEARs») y la tabla solo con los que se pueden comparar.

**G27-4. Chips neutrales de estado sin ícono.** «Sin clave», «Desactivado», «Pendiente», «Sin lectura», «Informativa (no aprobó)» (`sistema-ia`, `observatorio-escenarios`,
`sistema-perfil`, `estrategias`) frente a «Sin tarifa» y «Sin leer todavía» (con ícono) en la misma familia de significado. Regla: si el chip dice que
algo falta o está apagado, lleva `conIcono`. «Informativa (no aprobó)» merece decisión de producto: ¿es neutral o cautela?

**G27-5. «Suma actual: 100%»** (`sistema-perfil`) solo en verde y chico: sumar ✓ (y ⚠ si no da 100), para que el estado no dependa del color.

**G27-6. Configuración → Perfil, ritmo vertical.** El texto «Elegí los brokers arriba…» queda pegado a la primera fila (a ~16 px) y cada broker ocupa ~110 px
(nombre, etiqueta, selector y botón en tres capas). Una fila: avatar y nombre, plan, botón. Duplica la densidad sin tocar ningún control.

**G27-7. Textos con jerga** en «Tarifas de brokers» (`sistema-perfil`): «HTML simple», «JavaScript», «HTTP 403», «hace falta un ADR», «dependencia». En «Rutas de respaldo»
(`sistema-ia`): ids crudos en minúscula y sin tilde («economista modulo», «comite estudio»). «Fuentes» (`observatorio-historial-*`) repite «Sin leer todavía» en las 16 filas:
mostrarlo una vez arriba.

**G27-8. Proyecciones**: el título «Abanico de proyección (P10–P90)» sale dos veces (cabecera y estado vacío) en `proyecciones-1280x820-*`.

**G27-9. Detalle de formulario**: `PreguntaleIA.tsx:256` usa `disabled:opacity-50` en el campo; la regla de la spec (nunca opacidad en deshabilitado) hoy se prueba solo en botones. Unificar.

## Muestrario

`instrucciones/planes/capturas_e9/muestrario_claro.png` y `muestrario_oscuro.png` (1280×940): **son viejas** (dicen «v3.1.0», son de la etapa E9 y no tienen ninguna
de las secciones de 5.7: escalas, superficies, tipografía, chips por superficie, `SinDato`, matriz de botones, `Cifra`, `Tarjeta`, densidad). No puedo dar por verificado el muestrario
de G26 con estas imágenes: el criterio 8.6 pide el muestrario completo a `fullPage` en cuatro tamaños por tema. **Pedido (antes de cerrar G26, no bloquea la unión del
código):** regenerarlo y avisarme. Por el código, `MuestrarioG26*.tsx` y `contrasteVivo.ts` existen y tienen pruebas; falta la evidencia visual.

## Resumen para quien decide

- **Bloquean:** B1 (cifra partida a 1280), B2 (barra sin pista en Presupuesto), B3 (placeholder cortado), B4 (6 capturas de base viejas).
- **Antes de cerrar G26, cambios chicos:** N1 a N5 y el muestrario regenerado.
- **G27:** G27-1 a G27-9.
- Nada de lo visto rompe una pantalla entera ni deja estados solo por color; el contraste de lo que medí cumple los mínimos de la spec.
