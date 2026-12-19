# G24 · Ganancia esperada, brokers y progreso · Especificación de UX/UI

Autora: UX/UI. Base: `inversor7_fuentes_brokers_decidir_y_diseno.md` (H6, H8, H10, B6, D, F, E5, E6, E9) y el código de
`interfaz/src` al 19/12/2026 (`DecidirHoy.tsx`, `dominio/FilaKpiDecision.tsx`, `dominio/KpiCard.tsx`, `dominio/Cifra.tsx`,
`dominio/TarjetaProgreso.tsx`, `funciones/trabajos.tsx`, `rutas/__raiz.tsx`, `ui/*`, `estilos/tokens.css`).
Alcance: tres piezas de la etapa G24. No cambia reglas del producto ni el contrato de datos (eso lo define G23 y el
motor). Donde hace falta un dato que hoy no existe, lo pido en la sección 6.

Cómo leer esto: cada decisión dice qué es, por qué y cómo se revisa. Los textos están en la sección 4, listos para copiar.
Los criterios de revisión (capturas, contraste, foco, nombres, axe) están en la sección 5, con id para citarlos.

---

## 0. Qué hay hoy y qué cambia

| Pieza | Hoy | Después |
|---|---|---|
| Fila de resultados | 4 `KpiCard` iguales (24 px, sin ganancia en pesos). «−$ 1.124.444» se parte en dos renglones. El contexto se corta con puntos suspensivos | 6 tarjetas en este orden: Ganancia esperada · Rendimiento real esperado · Chance de perderle a la inflación · Escenario muy malo · Costo con <broker> · Queda en liquidez. Cifra que no se parte (modo compacto), contexto completo, procedencia visible debajo |
| Detalle de una cifra | Un globo de una sola cadena (`Globo`) o texto cortado | Un botón «Ver detalle» que abre un popover con rango, equivalente nominal y fuente |
| Broker | `Selector` de uno solo, arranca vacío, al final del paso 1 | `MultiSelector` primero en el paso 1, con valor inicial del perfil. Frase «Conviene operar en…» y tabla «Comparar brokers» |
| Tarjeta de progreso | Solo «Minimizar» y «Cancelar». Un trabajo terminado queda para siempre. Un trabajo fallido se muestra con ✓ verde y «Finalizado» (falla comprobada: `TarjetaProgreso` pone `CircleCheck` a todo lo que no está en curso) | Botón de cierre en las dos versiones, cierre solo a los 8 s si salió bien, estados finales ✓ / ✕ / —, indicador en la barra superior si se cierra con el trabajo en curso |

Valores de contraste que cito: los calculé con los tokens actuales de `tokens.css` (WCAG 2.x). Si G26 cambia los tokens, el
umbral de cada criterio sigue siendo el de la columna «Mínimo».

---
---

# PARTE 1 · Tarjeta «Ganancia esperada» y fila de resultados

## 1. Estructura

### 1.1 Fila y grilla

Componente nuevo `pantallas/decidir/FilaMetricas.tsx` (reemplaza a `FilaKpiDecision` en `DecidirHoy`; el archivo viejo
queda hasta que nadie lo use). Una `section` con un `h3` solo para lectores de pantalla («Resultados esperados») y una
lista de definiciones: `dl` con seis `div`, uno por tarjeta (`dt` = etiqueta, `dd` = cifra, contexto y procedencia).

Orden fijo, el mismo en todos los estados y en todos los planes: 1 Ganancia esperada, 2 Rendimiento real esperado, 3 Chance
de perderle a la inflación, 4 Escenario muy malo, 5 Costo con <broker>, 6 Queda en liquidez.

Grilla por **ancho del contenedor** (consulta de contenedor sobre la fila, no de pantalla):

| Ancho de la fila | Columnas | Dónde pasa |
|---|---|---|
| ≥ 600 px | 3 × 2 | 1024×680 con menú abierto: la fila mide unos 744 px. 1280×820: Paso 3 mide unos 649 px (`xl:col-span-8`) |
| 400 a 599 px | 2 × 3 | Zoom de 200 % en 1280 (unos 640 px de ventana) |
| < 400 px | 1 × 6 | Ventana angosta |

Separación entre tarjetas: 12 px (`gap-3`). Las seis tarjetas de una fila tienen el mismo alto (la grilla las estira) y la
procedencia queda pegada al borde de abajo (`mt-auto`), para que las líneas de procedencia alineen.

No hay tarjeta dentro de tarjeta (E2): la fila no tiene caja propia y cada tarjeta es una sola superficie (`--superficie`,
borde `--borde`, radio `--radio-lg`).

### 1.2 Anatomía de una tarjeta

Padding de 16 px (`Tarjeta compacta`; en densidad compacta, 12 px). De arriba hacia abajo:

1. **Fila de etiqueta.** Etiqueta a la izquierda (`dt`, 12 px, peso 500, `--texto-2`). A la derecha, el botón «Ver detalle»
   (`BotonIcono`, ícono `Info`, 14 px, cuadrado de 28 px, nombre accesible `Ver detalle de <etiqueta>`).
2. **Cifra.** Una sola línea, `white-space: nowrap`, dígitos tabulares. La de Ganancia esperada mide 28 px (peso 600,
   interlineado 36 px): es lo primero que se mira. Las otras cinco miden 24 px (peso 600, interlineado 32 px). Color
   `--texto`, nunca verde ni rojo (1.6). A su izquierda, si corresponde, el ícono de signo (1.6).
3. **Contexto.** 12 px, `--texto-2`, hasta 3 renglones (`line-clamp-3`, interlineado 16 px). El texto completo está siempre
   en el popover de detalle. Ninguno de los textos de la sección 4 pasa de 3 renglones a 168 px de ancho útil (la medida
   más angosta que se da).
4. **Procedencia.** 12 px, `--texto-3`, un renglón (1.8). Pegada abajo.

Alto mínimo de la tarjeta: 148 px. Sin sombra, sin animación al pasar el mouse (las tarjetas de métrica no se pulsan).

### 1.3 Cifra compacta (E5)

`Cifra` gana la prop `compacta?: "auto" | "no" | "si"` (por defecto `"auto"`), y una función `pesosCompacto` en `formato/`.

**Cuándo.** Con `"auto"`, la cifra se muestra completa si entra en el ancho útil de su tarjeta y compacta si no. Se decide
midiendo, no con umbrales fijos: un `ResizeObserver` sobre el contenedor de la cifra, comparando el ancho del texto completo
(un `span` oculto con `visibility: hidden` y `position: absolute`) con el ancho disponible. Se decide en `useLayoutEffect`
para que no haya un parpadeo con la cifra partida. Si el entorno no puede medir (jsdom, ancho 0), se muestra completa. Cada
tarjeta decide por sí sola: puede haber una compacta y otra completa en la misma fila.

**Formato compacto** (el signo va siempre antes del `$`, con el menos tipográfico `−` U+2212 como `pesos()`):

| Valor | Completo | Compacto |
|---|---|---|
| 1.124.444 | `$ 1.124.444` | `$ 1,12 M` |
| −1.124.444 | `−$ 1.124.444` | `−$ 1,12 M` |
| 1.250.000 (con signo «+») | `+$ 1.250.000` | `+$ 1,25 M` |
| 845.300 | `$ 845.300` | `$ 845 mil` |
| 25.500 | `$ 25.500` | `$ 25,5 mil` |
| 25.000 | `$ 25.000` | `$ 25 mil` |
| 999.600 | `$ 999.600` | `$ 1,00 M` (el redondeo no puede dar «1.000 mil») |
| 1.250.000.000 | `$ 1.250.000.000` | `$ 1.250 M` |
| menos de 1.000 | completo | completo (nunca se compacta) |

Reglas: «M» lleva siempre 2 decimales. «mil» lleva 0 decimales desde 100 mil y hasta 1 decimal por debajo, sin ceros finales.
De 1.000 millones para arriba, «M» sin decimales y con separador de miles.

**Valor completo, siempre accesible.** Cuando la cifra está compacta:

- el texto visible lleva `aria-hidden="true"` y, al lado, un `span` `sr-only` dice el valor completo en palabras (1.4);
- un `Globo` sobre la cifra muestra el valor completo («$ 1.124.444») para quien usa el mouse;
- el popover de detalle (1.5) repite el valor completo como primer renglón. Es la vía de teclado y de pantalla táctil.

La cifra no se vuelve enfocable: no se agrega una parada de Tab por cifra compacta.

**No se compactan** los porcentajes ni «s/d».

---

## 1.4 Las seis tarjetas

Todas las fórmulas salen de `ResultadoReal` (`contraInflacion`), `ResultadoRiesgo` (`riesgo`) y del resultado de compras que
ya calcula el motor. `aporte` = `montoEfectivo` de `DecidirHoy`. `N` = `plazoMeses` (3, 6 o 12). `fecha` = fecha del
informe, formateada «18 dic» (con año solo si es de otro año).

### Tarjeta 1 · Ganancia esperada

| Parte | Contenido |
|---|---|
| Etiqueta | «Ganancia esperada» |
| Cifra | `aporte × contraInflacion.esperado`, en pesos, redondeada al peso, **con signo siempre** («+$ 25.000», «−$ 12.000»; cero es «$ 0», sin signo). 28 px |
| Ícono de signo | `ArrowUpRight` si es positiva, `ArrowDownRight` si es negativa, `Minus` si es cero. 20 px, `--texto-2`, `aria-hidden` |
| Contexto | Positiva: «en N meses, por encima de la inflación · promedio de los escenarios». Negativa: «en N meses, por debajo de la inflación · promedio de los escenarios». Cero: «en N meses, igual que la inflación · promedio de los escenarios» |
| Procedencia | «Cálculo propio · <fecha>» |
| Texto para lector de pantalla | «Ganancia esperada: 25.000 pesos por encima de la inflación, en 6 meses.» (o «pérdida esperada: 12.000 pesos por debajo de la inflación…») |

### Tarjeta 2 · Rendimiento real esperado

| Parte | Contenido |
|---|---|
| Etiqueta | «Rendimiento real esperado» (antes «Rinde esperado sobre la inflación») |
| Cifra | `contraInflacion.esperado`, 1 decimal, con signo (`variacion(…, 1)`: «+2,5%», «−0,8%») |
| Contexto | «a N meses, descontada la inflación de <inflación %>» (la inflación sale de `contraInflacion.inflacion`) |
| Procedencia | «Cálculo propio · <fecha>» |
| Alternativa sin `contraInflacion` | Etiqueta «Rendimiento esperado en dólares», cifra `riesgo.esperado`, contexto «a N meses, en dólares». Es lo que hace hoy la tarjeta. La Ganancia esperada queda en «s/d» (1.7) |

### Tarjeta 3 · Chance de perderle a la inflación

| Parte | Contenido |
|---|---|
| Etiqueta | «Chance de perderle a la inflación» (32 caracteres: en 168 px de ancho útil la etiqueta ocupa 2 renglones, y se permite) |
| Cifra | `contraInflacion.probPerder`, 0 decimales, sin signo («32%»). Si es mayor que 0 y menor que 0,5%: «menos de 1%». Si es 0: «0%» |
| Contexto | «En 32 de cada 100 escenarios terminás por debajo de la inflación.» Con «menos de 1%»: «En menos de 1 de cada 100 escenarios terminás por debajo de la inflación.» |
| Procedencia | «Cálculo propio · <fecha>» |
| Lector de pantalla | «Chance de perderle a la inflación: 32 por ciento.» |

### Tarjeta 4 · Escenario muy malo

| Parte | Contenido |
|---|---|
| Etiqueta | «Escenario muy malo» (antes «En un escenario muy malo») |
| Cifra | `riesgo.cvar × aporte`, en pesos, redondeada, con signo (normalmente «−$ 480.000»). Ver la objeción O2: hoy el código fuerza el signo negativo con `-Math.abs`; acá el signo sale del dato |
| Ícono de signo | `ArrowDownRight` si es negativa, `ArrowUpRight` si es positiva (caso raro), igual que la tarjeta 1 |
| Contexto | Con pesos reales: «Pérdida promedio en el 5% de los peores escenarios, en poder de compra.» En dólares: «Pérdida promedio en el 5% de los peores escenarios.» Si el promedio de ese 5% fuera una ganancia: «Ganancia promedio en el 5% de los peores escenarios.» |
| Procedencia | «Cálculo propio · <fecha>» |
| Lector de pantalla | «Escenario muy malo: pérdida promedio de 480.000 pesos.» |

### Tarjeta 5 · Costo con <broker>

| Parte | Contenido |
|---|---|
| Etiqueta | «Costo con IOL» (nombre corto del broker elegido por el motor: `brokerElegido`). Si no hay broker elegido (ninguno tiene tarifa): «Costo estimado» |
| Cifra | `costosPorBroker[brokerElegido].total`, en pesos, redondeada, sin signo («$ 4.200») |
| Contexto | «0,42% del aporte · comisión, derechos e IVA». Si el broker que se usa es el más barato de varios: agrega al final «Es el más barato.» (hasta 3 renglones) |
| Procedencia | Según B5: «Tarifario de IOL · 19 dic», «Cargada por vos», o «Sin tarifa» |
| Lector de pantalla | «Costo con IOL: 4.200 pesos, 0,42 por ciento del aporte.» |
| Sin tarifa | 1.7 |

### Tarjeta 6 · Queda en liquidez

| Parte | Contenido |
|---|---|
| Etiqueta | «Queda en liquidez» |
| Cifra | `liquidezArs`, en pesos, sin signo |
| Contexto | «15% del aporte · reserva del perfil» (`liquidezPct`) |
| Procedencia | «Cálculo propio · perfil» |
| Lector de pantalla | «Queda en liquidez: 150.000 pesos, 15 por ciento del aporte.» |

## 1.5 Detalle («globo» con rango y equivalente nominal)

**Por qué un popover y no un globo.** El `Globo` actual (`Tooltip` de Radix) solo muestra una cadena, se abre con el mouse o
el foco y no se puede recorrer. El detalle de la ganancia tiene tres datos con su fuente. Un tooltip además desaparece al
mover el mouse y no sirve en una pantalla táctil. Por eso el botón «Ver detalle» abre un `Popover` de Radix (no modal).

**Comportamiento.** Enter, Espacio o clic abren. Al abrir, el foco pasa al contenido (el contenedor lleva `tabIndex={-1}`). Se
cierra con `Esc`, con el botón «Cerrar detalle» o con un clic afuera, y el foco vuelve al botón «Ver detalle». Ancho 304 px
(`min(304px, 100vw − 16px)`), `side="bottom"`, `collisionPadding` 8 px, `role="dialog"` con `aria-labelledby` apuntando al
título. Fondo `--elevado`, borde `--borde-fuerte`, `--sombra-flotante`, `z-[var(--z-globo)]`.

**Contenido de Ganancia esperada** (una lista de definiciones, 13 px):

| Renglón | Texto (con datos de ejemplo) |
|---|---|
| Título | «Ganancia esperada» |
| Valor exacto | «+$ 25.000» (el valor completo, aunque la tarjeta lo muestre compacto) |
| Qué es | «Lo que esperás ganar por encima de la inflación al final del plazo, promediando todos los escenarios.» |
| Rango del 80% | «En 8 de cada 10 escenarios, el resultado queda entre −$ 90.000 y +$ 410.000.» (p10 y p90 del aporte) |
| En pesos de ese día | «Equivale a unos +$ 154.150 en pesos de ese día, con una inflación esperada de 12,6% en 6 meses.» (`aporte × ((1 + esperado) × (1 + inflación) − 1)`) |
| Fuente de la inflación | «Fuente de la inflación: <contraInflacion.supuesto>.» Si no hay: «Fuente de la inflación: s/d.» |
| Procedencia | «Cálculo propio con los escenarios del plan de 6 meses · datos del 18 dic 2026.» |
| Aviso | «Es una estimación, no una promesa.» |

Si el rango no se puede calcular (O3): «Rango del 80%: s/d. Todavía no lo calculamos para este plan.» y los demás renglones
siguen.

**Contenido de las otras cinco tarjetas.** El mismo popover con: título, valor exacto (cuando está compacto o redondeado),
«Qué es» (una oración, sección 4), la línea de procedencia completa (`textoProcedencia`: fuente, referencia, fecha del
dato y método) y el aviso. La tarjeta 5 suma una línea «Cómo se calcula: comisión + derechos de mercado + IVA, sobre el
aporte completo.» La tarjeta 3 suma la inflación usada.

Las tarjetas de la fila **no** muestran el botón `Info` de `Cifra` (el que abría un globo con la procedencia): la
procedencia ahora está a la vista. `Cifra` conserva el atributo `data-procedencia`.

## 1.6 Signo y color

- La cifra y su ícono no usan `--positivo` ni `--negativo` (DS15). Van en `--texto`. El signo (`+`, `−`) y el ícono
  (flecha arriba / abajo / guion) dicen si es ganancia o pérdida; el contexto lo dice con palabras («por encima / por debajo
  de la inflación»).
- Se prueba con visión sin color (C9): se leen el signo, la flecha y la palabra.
- El signo `+` se agrega solo en las tarjetas 1, 2 y 4. Las cifras que no pueden ser negativas (3, 5, 6) no lo llevan.

## 1.7 Estados

| Estado | Cuándo | Qué se ve |
|---|---|---|
| **Cargando** | `ctxQuery` o el informe todavía cargan, o el resultado no está calculado | Las seis tarjetas con la etiqueta real (texto), y en lugar de cifra, contexto y procedencia, esqueletos: cifra 120×28 px, dos renglones de 160 y 100 px, y uno de 90 px. La fila lleva `aria-busy="true"` y no hay botones «Ver detalle» (no hay nada que detallar). Sin animación con `prefers-reduced-motion` |
| **Vacío** | Hay informe pero el aporte es 0 o menor | En cada tarjeta, en lugar de la cifra, el texto de 13 px `--texto-2`: «Cargá un aporte para ver este dato.» Sin contexto ni procedencia. Hay botón de detalle |
| **Sin dato («s/d»)** | Falta la fuente de esa tarjeta (ver abajo) | La cifra se reemplaza por el texto «s/d» (mismo tamaño que la cifra, peso 600, `--texto-2`, con un `sr-only` «Sin dato»). Debajo, el **motivo a la vista** (12 px, `--texto-2`), no solo en un globo. La procedencia dice «Procedencia: s/d» |
| **Normal** | Hay dato | Lo descrito en 1.4 |

Motivos de «s/d» (visibles, y con el mismo texto en el detalle):

| Tarjeta | Cuándo es «s/d» | Motivo |
|---|---|---|
| 1 Ganancia esperada | `contraInflacion` es nulo | «No hay escenarios en pesos reales para este plazo.» |
| 2 Rendimiento real | `contraInflacion` y `riesgo` nulos | «No hay escenarios para este plazo.» |
| 3 Chance | `contraInflacion` es nulo | «Sin inflación esperada para comparar.» |
| 4 Escenario muy malo | `riesgo` es nulo | «No hay escenarios para este plazo.» |
| 5 Costo | Ningún broker elegido tiene tarifa | «Ninguno de los brokers elegidos tiene tarifa.» Con uno solo elegido: «No tenemos la tarifa de IOL.» |
| 6 Liquidez | Sin resultado de compras | «Todavía no hay una compra calculada.» |

Cuando el cálculo se rehace (el usuario cambia aporte, plazo o broker), las cifras cambian en el lugar, sin animación ni
parpadeo, y la región viva existente («Resultado recalculado») avisa una sola vez. Con el plan G23, cambiar de plazo cambia
las seis tarjetas a la vez.

## 1.8 Procedencia (E9)

- Un renglón al pie de cada tarjeta: 12 px, `--texto-3`, `white-space: nowrap`, con puntos suspensivos solo si no entra
  (nunca se corta con los textos de la sección 4: el más largo, «Tarifario de Cocos · 19 dic», mide unos 160 px a 12 px).
- Formato: `<fuente> · <fecha corta>`. Fecha corta: «18 dic»; con año si es de otro año: «18 dic 2025».
- Fuentes posibles: «Cálculo propio» (motor local), «Tarifario de <broker>» (tarifa bajada), «Cargada por vos»
  (`comisiones_propias`), «Sin tarifa».
- La procedencia completa (fuente, referencia, método) está en el popover de detalle.

---
---

# PARTE 2 · MultiSelector de brokers

## 2. Dónde va

### 2.1 Paso 1

El título del paso pasa a «1. Brokers, aporte y objetivo». Orden de izquierda a derecha, arriba hacia abajo:
**Brokers** → **Aporte** → (interruptor «Tener en cuenta lo que ya tengo») → **Objetivo de plazo** → **Nivel de riesgo**.
Con 1024 px de ancho, el MultiSelector (240 px) y el aporte (200 px) comparten renglón y el resto baja. La fila usa
`items-start` (no `items-end`): bajo el MultiSelector hay un texto de ayuda de altura variable y alinear abajo
desalinearía las cajas.

Archivos: `ui/MultiSelector.tsx` (componente genérico, sin saber de brokers) y `pantallas/decidir/PasoBrokers.tsx` (arma
las opciones a partir del catálogo y de las tarifas, y escribe la ayuda). El resultado («Conviene operar en…» y la tabla)
va en `pantallas/decidir/CompararBrokers.tsx`.

### 2.2 MultiSelector cerrado

Es un botón de 32 px de alto (`h-8`, igual que `Selector`), ancho 240 px (`w-full sm:w-60`), borde `--borde-fuerte`, fondo
`--hundido`, radio `--radio-md`, con una etiqueta de 12 px arriba («Brokers») y un chevron a la derecha (`ChevronDown`; con
el popover abierto, `ChevronUp`).

| Selección | Qué muestra el botón |
|---|---|
| Todos (valor `"todos"`, o lista vacía que equivale a todos) | Texto «Todos los brokers» (13 px, `--texto`) |
| 1 broker | Un chip: «IOL» |
| 2 brokers | Dos chips: «IOL» «PPI» |
| 3 o más | Dos chips y un tercero «+N»: «IOL» «PPI» «+2» |
| Catálogo sin brokers | Texto «No hay brokers para elegir» y el botón deshabilitado (2.7) |

- Los chips son `Chip` neutrales sin ícono (son etiquetas, no estados). Los dos primeros son **los dos primeros del
  catálogo entre los elegidos**, no los dos últimos que se tocaron: el orden no depende del orden de los clics.
- «+N» cuenta los que no se ven. Nunca aparece «+1» (con 3 elegidos se muestran los 3 chips: IOL, PPI, Bull). Con 4 o más:
  dos chips y «+N».
- Los chips no se cortan ni saltan de renglón (`whitespace-nowrap`). Con 2 chips + «+N» miden unos 150 px, caben en 240 px.
  Los nombres cortos salen de un mapa por id: `balanz` «Balanz», `cocos` «Cocos», `iol` «IOL», `bull` «Bull», `ppi` «PPI»,
  `ieb` «IEB». Un id que no esté en el mapa usa la primera palabra de su nombre.
- Debajo del botón, una línea de ayuda (12 px, `--texto-3`, un renglón):
  - Todos: «Comparamos todos y te mostramos el más barato.»
  - Uno: «Calculamos el costo en este broker.»
  - Varios: «Comparamos estos y te mostramos el más barato.»

**Estados del botón cerrado:**

| Estado | Aspecto |
|---|---|
| Reposo | Como se dijo |
| Hover | Borde `--texto-3` |
| Foco (teclado) | Anillo global `:focus-visible` (2 px `--acento`, separación 2 px). Visible en claro y oscuro, sin recortarse |
| Abierto | Borde `--acento`, chevron arriba |
| Deshabilitado | Sin relleno, borde punteado `--borde-fuerte`, texto `--texto-3`, **sin opacidad**; enfocable con `aria-disabled` y globo con el motivo (como `Boton.motivoDeshabilitado`) |
| Cargando catálogo | El botón se reemplaza por un esqueleto de 240×32 px y la etiqueta sigue visible. `aria-busy="true"` en el contenedor |
| Error al cargar el catálogo | En lugar del botón: texto «No pudimos cargar los brokers.» (13 px, `--texto-2`, ícono `CircleAlert`) y un `Boton` secundario `sm` «Reintentar» |

### 2.3 Popover abierto

`Popover` de Radix (no modal), anclado al botón, `side="bottom"`, `align="start"`, ancho `max(ancho del botón, 320 px)` sin
pasar de `100vw − 16 px`, alto máximo `min(360 px, espacio disponible)` con **scroll solo en la lista**. Fondo
`--elevado`, borde `--borde-fuerte`, `--sombra-flotante`, `z-[var(--z-dialogo)]`. `role="dialog"`, nombre «Elegir brokers».
De arriba hacia abajo:

```
┌ Elegir brokers ───────────────────────┐
│ ⌕ [ Buscar broker                   ] │  buscador (h-8)
│ ───────────────────────────────────── │
│ [✓] Todos los brokers        6 de 6   │  fila «Todos»
│ ───────────────────────────────────── │
│ [✓] InvertirOnline (IOL)  [Principal] │
│     Tarifa del 19 dic 2026            │
│ [✓] Portfolio Personal Inversiones    │
│     Comisiones cargadas por vos       │
│ [ ] Balanz                            │
│     Sin tarifa cargada                │
│ …                                     │
│ ───────────────────────────────────── │
│ Elegidos: 2 de 6              [Listo] │
└───────────────────────────────────────┘
```

- **Buscador.** `input type="search"`, 13 px, placeholder «Buscar broker», ícono `Search` a la izquierda. Filtra mientras se
  escribe, sin distinguir mayúsculas ni tildes, por nombre completo, nombre corto e id («ppi» encuentra «Portfolio
  Personal Inversiones»; «iol» encuentra «InvertirOnline»). Mientras hay texto, **la fila «Todos» se oculta** (marcaría algo
  distinto de lo que se ve). Si no hay resultados: el texto «Ningún broker coincide con «<texto>».» y un botón enlace
  «Limpiar búsqueda».
- **Fila «Todos los brokers».** Casilla de tres estados: tildada (todos), mixta (algunos, ícono `Minus`), destildada (no
  ocurre: ver 2.4). A la derecha, el conteo «6 de 6» (12 px, `--texto-2`).
- **Fila de broker.** Casilla + nombre completo (13 px, `--texto`; si no entra, pasa a otro renglón, no se corta) y, debajo, la
  línea de tarifa (12 px, `--texto-2`): «Tarifa del 19 dic 2026» · «Comisiones cargadas por vos» · «Sin tarifa cargada».
  Si es el broker principal del perfil, un chip `info` «Principal» a la derecha del nombre. Alto mínimo de fila: 44 px
  (objetivo cómodo; el mínimo exigido es 24 px). Toda la fila es el objetivo de clic (es un `label` de la casilla).
- **Casilla.** `Checkbox` de Radix, 16 px, mismos colores que `Casilla`: borde `--borde-fuerte`, tildada con
  `--primario-fondo` y ícono `Check` blanco. La marca (✓) es una forma, no solo color.
- **Pie.** A la izquierda «Elegidos: 2 de 6» (12 px, `--texto-2`). A la derecha, `Boton` secundario `sm` «Listo» (solo
  cierra: los cambios ya se aplicaron).
- Los cambios **se aplican al instante** (el resultado es en vivo). No hay «Aplicar» ni «Cancelar».
- Con una pantalla de 680 px de alto el popover no tapa el botón: si no hay lugar abajo, Radix lo abre arriba
  (`avoidCollisions`).

### 2.4 Reglas de selección

El valor es `"todos"` o una lista de ids, nunca una lista vacía en la pantalla (la lista vacía existe solo en el contrato
y significa «todos»).

| Acción | Resultado |
|---|---|
| Abrir con valor `"todos"` | «Todos los brokers» tildada y los seis brokers tildados |
| Destildar un broker con «Todos» activo | Valor = los otros cinco. «Todos» pasa a mixta |
| Tildar un broker | Se suma a la lista. Si quedan los seis tildados, el valor pasa a `"todos"` |
| Tocar «Todos» estando mixta | Valor `"todos"` |
| Tocar «Todos» con todos elegidos | **No hace nada** (no puede quedar vacío). Anuncia: «Ya están todos elegidos. Para elegir solo algunos, destildá los que no quieras.» |
| Destildar el último broker elegido | Valor `"todos"`. Anuncia: «No puede quedar ninguno sin elegir: se consideran todos los brokers.» |
| Valor inicial | `perfil.brokers.seleccionados`; si está vacío, `"todos"`. Si la preferencia `decidir_brokers` existe, manda sobre el perfil |
| Id guardado que ya no está en el catálogo | Se ignora sin avisar. Si no queda ninguno, `"todos"` |
| Cambia la selección | `marcarRecalculo()`. La región viva existente anuncia «Resultado recalculado» (con `debounce` de 600 ms para no repetirlo en cada clic) |

El orden de los elegidos es siempre el del catálogo.

### 2.5 Teclado y foco

| Dónde | Tecla | Efecto |
|---|---|---|
| Botón cerrado | Enter, Espacio o ↓ | Abre y manda el foco al buscador |
| Buscador | Escribir | Filtra |
| Buscador | ↓ | Foco a la primera fila visible |
| Buscador | Esc | Si hay texto, lo borra. Si no, cierra y vuelve el foco al botón |
| Buscador | Enter | No envía nada ni cierra |
| Fila | ↓ / ↑ | Siguiente / anterior fila visible. ↑ desde la primera vuelve al buscador. Sin dar la vuelta |
| Fila | Inicio / Fin | Primera / última fila visible |
| Fila | Espacio o Enter | Tilda o destilda |
| Fila | Esc | Cierra y vuelve el foco al botón |
| Fila | Un carácter imprimible | El foco pasa al buscador y el carácter se escribe ahí |
| Cualquiera | Tab | Orden: buscador → fila activa (una sola parada de Tab para toda la lista) → «Listo». De «Listo», Tab sale del popover y lo **cierra** |
| Cualquiera | Shift+Tab | Al revés. Desde el buscador, sale y cierra |
| Fuera | Clic afuera | Cierra, sin cambiar el foco si se hizo clic sobre otro control |

- **Foco en la lista.** Es una lista de paradas móviles (*roving tabindex*): solo una fila tiene `tabIndex=0` (la primera
  tildada, o «Todos»); las demás, `-1`. Así Tab no recorre las siete filas.
- **Al cerrar** (Esc, «Listo», Tab que sale) el foco vuelve al botón. Verificable con `document.activeElement`.
- El anillo de foco de las filas es el global (2 px `--acento`); la fila enfocada también lleva fondo `--superficie` para que se
  vea en el scroll.

### 2.6 Nombres accesibles y anuncios

| Elemento | Nombre / rol |
|---|---|
| Botón cerrado | `aria-haspopup="dialog"`, `aria-expanded`. Nombre por `aria-labelledby` = etiqueta + resumen: «Brokers: Todos los brokers», «Brokers: IOL», «Brokers: IOL y PPI», «Brokers: IOL, PPI y 2 más». Contiene todo el texto visible (WCAG 2.5.3). Descripción (`aria-describedby`) con la lista completa: «Elegidos: IOL, PPI, Balanz y Bull.» |
| Chips del botón | `aria-hidden`: no se leen dos veces |
| Popover | `role="dialog"`, `aria-label` «Elegir brokers» |
| Buscador | `<label>` oculto «Buscar broker» (no solo placeholder) |
| Lista | `role="group"` con `aria-label` «Brokers» |
| Fila «Todos» | Casilla con nombre «Todos los brokers». `aria-checked="mixed"` cuando es parcial |
| Fila de broker | Casilla con nombre = nombre completo, y `aria-describedby` = línea de tarifa. Con «Principal»: «InvertirOnline, principal» |
| Región viva del popover | Un `role="status"` único. Mensajes: conteo tras cada cambio («Elegidos: 2 de 6.»), los de 2.4 y la cantidad de resultados del buscador («3 resultados.», «Ningún resultado.»). La casilla ya anuncia su propio estado: no se repite |

### 2.7 Estados del componente (resumen)

Cerrado, abierto, con foco, deshabilitado (con motivo), cargando catálogo, error de catálogo, catálogo vacío, un elegido,
varios, todos, búsqueda con resultados, búsqueda sin resultados. Todos se ven en el Muestrario UI (5.8).

## 2.8 «Conviene operar en <broker>»

Va **arriba del título de «Qué comprar ahora»**, en una línea propia (13 px a 14 px, peso 500, `--texto`, ícono `Landmark`
de 16 px en `--texto-2`). Es el texto de decisión: el broker va en negrita (peso 600).

| Situación | Texto |
|---|---|
| Hay uno o más brokers con tarifa | «Conviene operar en **IOL**: $ 4.200 (0,42% del aporte).» (porcentaje con el formato de la app: `porcentaje(…, 2)`) |
| Había brokers sin tarifa entre los elegidos | Segundo renglón, 12 px, `--texto-2`: «Pudimos comparar 2 de 3 brokers. El resto no tiene tarifa.» |
| El principal del perfil está entre los elegidos, tiene tarifa y no es el más barato | Segundo renglón: «Tu broker principal, PPI, cuesta $ 1.800 más.» |
| El principal está entre los elegidos y no tiene tarifa | Segundo renglón: «No tenemos la tarifa de tu broker principal, PPI: no lo pudimos comparar.» |
| Un solo broker elegido, con tarifa | «Costo con **IOL**: $ 4.200 (0,42% del aporte).» (no «conviene»: no hay nada que comparar) |

Empates: gana el principal si está entre los empatados; si no, el primero del catálogo. La regla es la misma en Python y en
TypeScript. La frase nunca usa verde ni rojo.

## 2.9 Tabla «Comparar brokers»

**Cuándo aparece:** solo con **2 o más brokers elegidos** (o «Todos» con 2 o más en el catálogo). Con uno solo, no se
renderiza (ni el título). Va debajo de la tabla «Qué comprar ahora» y arriba del pie con «Aprobar esta compra».

Es una tabla de HTML real (`table`) con `caption` visible como `h3` («Comparar brokers») y un subtítulo (12 px, `--texto-2`):
«Costo del aporte completo (comisión, derechos e IVA) en cada broker elegido.» No tiene caja propia: está dentro de la
sección, separada por un divisor.

| Columna | Contenido | Alineación |
|---|---|---|
| Broker | Nombre completo. Chip «Principal» (`info`) si corresponde. En la primera fila con tarifa, chip `positivo` con ícono «Más barato» | Izquierda |
| Costo total | Pesos, sin decimales («$ 4.200»). «s/d» si no hay tarifa | Derecha, dígitos tabulares |
| % del aporte | «0,42%». «s/d» si no hay tarifa | Derecha, dígitos tabulares |
| Tarifa | Renglón 1 (13 px, `--texto`): procedencia («Tarifario de IOL», «Cargada por vos»). Renglón 2 (12 px, `--texto-2`): fecha («19 dic 2026»). Sin tarifa: el **motivo** en el renglón 1 | Izquierda |

- **Orden:** de menor a mayor costo. Empate: principal primero, después el orden del catálogo. Los brokers con costo «s/d» van
  **al final**, en el orden del catálogo, cada uno con su motivo en la columna Tarifa (visible, no en un globo). Los motivos
  vienen del servidor; si no hay, «Sin tarifa cargada. Podés cargarla en Configuración → Perfil y brokers.»
- La cabecera usa `scope="col"`; el nombre del broker, `scope="row"`. `aria-sort` no se usa (el orden es fijo).
- Alto de fila: 52 px (dos renglones). Densidad compacta: 44 px.
- Debajo del ancho de 520 px (consulta de contenedor): las columnas «% del aporte» y «Tarifa» pasan a un segundo renglón dentro de
  la celda del broker. La tabla nunca da scroll horizontal.
- **Estados:** cargando = tres filas esqueleto de 52 px; sin datos (ninguna fila) = no se muestra.

## 2.10 Con 0 tarifas

Ninguno de los elegidos tiene tarifa (hoy es lo normal hasta G25):

- La tarjeta 5 muestra «s/d» con su motivo (1.7) y la etiqueta «Costo estimado» (con 2 o más elegidos) o «Costo con IOL»
  (con uno).
- En el lugar de «Conviene operar en…» va una línea con ícono `Info` (neutral): 
  - uno elegido: «Todavía no hay tarifa de IOL: no podemos estimar el costo.»
  - varios: «Todavía no hay tarifas de IOL y PPI: no podemos decir cuál conviene.»
  - todos: «Todavía no hay tarifas de ningún broker: no podemos decir cuál conviene.»

  Al lado, un enlace «Cargar comisiones» que lleva a Configuración → Perfil y brokers.
- La tabla «Comparar brokers» **sí** se muestra con 2 o más elegidos: todas las filas con «s/d» y su motivo, en el orden del
  catálogo. Es el lugar donde se ve por qué no hay dato (JavaScript, bloqueo, PDF, o «no la cargaste»). No tiene chip «Más
  barato».
- «Qué comprar ahora» y «Aprobar» siguen funcionando: la compra se calcula; solo el costo es «s/d». El diálogo de
  confirmación dice «Costo s/d».
- Nada se inventa ni se rellena con 0.

## 2.11 Configuración → Perfil y brokers

Usa el mismo `MultiSelector` con la etiqueta «Brokers que usás» y la misma regla: lista vacía = todos. No cambia el resto de
esa pantalla (planes por broker, principal). Lo que se elige acá cambia `perfil.brokers.seleccionados`; lo que se elige en
«Decidir hoy» no cambia el perfil (B6).

---
---

# PARTE 3 · TarjetaProgreso

## 3. Modelo y comportamiento

### 3.1 Estado que hace falta (lo confirma quien desarrolla)

`EstadoProgresoTrabajo` suma:

| Campo | Valores | Para qué |
|---|---|---|
| `resultado` | `"ok"`, `"fallido"`, `"cancelado"` o ausente (en curso) | Elegir ícono y texto del estado final. Hoy `fin` pone `enCurso: false` y nada más, así que un trabajo fallido se ve como «Finalizado» con ✓ |
| `motivo` | Texto corto en español, hasta 120 caracteres, o ausente | Se muestra en el estado de error. Sale de `d.error ?? d.resumen` del evento `fin`; si no hay, el texto de 4 «sinMotivo» |

El contexto de `funciones/trabajos.tsx` suma:

| Función / valor | Qué hace |
|---|---|
| `descartar()` | Pone `estado` en `null` y borra la marca de oculta |
| `tarjetaOculta: boolean` | `true` cuando la persona cerró la tarjeta con el trabajo en curso |
| `ocultarTarjeta()` / `mostrarTarjeta()` | Cambian `tarjetaOculta` |

Reglas del contexto:

- Un trabajo nuevo (`lanzarTrabajo`, `lanzarAnalisisIA`, `seguirTrabajo`, o el reenganche del análisis de IA pendiente) pone
  `tarjetaOculta = false` y la tarjeta vuelve a expandida (`minimizada = false`). La persona lo lanzó: tiene que verlo.
- Si el trabajo termina **bien** y la tarjeta está oculta, el contexto llama a `descartar()` solo. El aviso flotante
  existente («El proceso terminó. Los datos ya están actualizados.») ya informó.
- Si termina **cancelado** y está oculta, también `descartar()`.
- Si termina **con error** y está oculta, no se descarta: la tarjeta sigue oculta y el indicador de la barra superior cambia
  a «Una tarea no se completó» (3.9) hasta que la persona lo abra y cierre la tarjeta.

### 3.2 Anatomía de la versión expandida

Misma caja de hoy: `aside` fija abajo a la derecha (`bottom-4 right-4`), ancho `min(100vw − 32px, 320px)`, fondo
`--elevado`, borde `--borde-fuerte`, `--sombra-flotante`, `z-[var(--z-panel)]`. Alto máximo `calc(100vh − 32px)`; la zona de
la línea de tiempo tiene `overflow-y: auto` **y `tabIndex={0}`** (para que se pueda desplazar con teclado).

**Cabecera** (una fila, `gap-2`): `[ícono de estado]` `[título]` … `[chip de porcentaje]` `[Minimizar]` `[Cerrar]`.

- Ícono de estado (16 px): en curso `LoaderCircle` girando (`--acento`); ok `CircleCheck` (`--positivo`); error `CircleX`
  (`--negativo`); cancelado `CircleMinus` (`--texto-2`). Es decorativo (`aria-hidden`); el estado está en texto (3.7).
- Título: 13 px, peso 600, `--texto`, una línea con puntos suspensivos. Con título largo («Actualizando noticias», 140 px)
  entran los dos botones y el chip.
- Chip de porcentaje: solo **mientras corre**. Al terminar se saca (el estado va en el cuerpo).
- `Minimizar` y `Cerrar`: `BotonIcono` de 28 px, separados 4 px. **Cerrar** es el último de la cabecera, arriba a la
  derecha, con ícono `X` de 14 px.

**Cuerpo**, según el estado:

| Estado | Cuerpo |
|---|---|
| En curso | Barra de avance (4 px de alto), línea de última acción (12 px, `--texto-2`, un renglón con puntos), línea de ETA o «Último movimiento: hace N s» + «IA: n/7 secciones», línea de tiempo compacta (si hay etapas), enlace «Ver detalle» y botón «Cancelar» |
| Listo | Renglón de estado «Listo» (3.7), y abajo «Ver detalle». Sin barra ni línea de tiempo |
| Error | Renglón «No se pudo completar», el motivo (hasta 3 renglones), la línea de tiempo (para ver en qué paso falló) y «Ver detalle». Sin barra |
| Cancelado | Renglón «Cancelado» y «Ver detalle». Sin barra |

El texto de ayuda de la tarjeta usa `--texto-2` y no `--texto-3`: sobre `--elevado` el `--texto-3` mide 4,55:1 en claro (pasa
por 0,05) y deja sin margen a cualquier retoque del tema.

### 3.3 Anatomía de la versión minimizada

Píldora de 32 px de alto (`h-8`, `rounded-pill`), fondo `--elevado`, borde `--borde-fuerte`, `--sombra-flotante`, ancho
máximo `calc(100vw − 32px)`. De izquierda a derecha: `[ícono de estado de 14 px]` `[título (se corta con puntos)]`
`[· estado o porcentaje]` `[Expandir]` `[Cerrar]`. El punto de color que usa hoy se reemplaza por el ícono de estado: un
punto verde o azul no dice nada sin color.

- En curso: «Análisis con IA · 40% (3 min)». Se conserva el texto de hoy.
- Listo: «Análisis con IA · Listo». Error: «Análisis con IA · No se pudo completar». Cancelado: «Análisis con IA · Cancelado».
- El título es lo que se corta primero (`min-w-0 truncate`); el estado no se corta (`shrink-0`).
- `Cerrar`: `BotonIcono` de 28 px, a la derecha de «Expandir».

### 3.4 Botón de cierre

| Con el trabajo… | Nombre accesible y `title` | Qué hace |
|---|---|---|
| Terminado (ok, error o cancelado) | «Cerrar» | `descartar()`: la tarjeta sale del DOM |
| En curso | «Cerrar sin cancelar la tarea» | `ocultarTarjeta()`: la tarjeta sale del DOM, **el trabajo sigue** y aparece el indicador en la barra superior (3.9). No llama a cancelar |

- «Cancelar» sigue siendo un botón aparte, en el pie de la versión expandida, con texto. El ícono `X` nunca cancela.
- El botón de cierre se ve igual en los dos tamaños y en los dos temas: ícono `X`, `--texto-2`, hover `--elevado` y `--texto`,
  foco global.
- **Foco al cerrar.** Si el foco estaba dentro de la tarjeta, se mueve así: con el trabajo en curso, al indicador de la barra
  superior (existe en ese momento); con el trabajo terminado, al elemento que tenía el foco antes de entrar a la tarjeta (se
  guarda al recibir `focusin`), y si ya no está en el DOM, al contenedor `main` (`tabIndex={-1}`). Nunca queda en `body`.
- No hay diálogo de confirmación: cerrar es reversible (el indicador reabre, y el detalle sigue en Actividad).

### 3.5 Escape

`Escape` con el foco dentro de la tarjeta hace lo mismo que el botón de cierre (en curso: oculta; terminado: descarta).

- El manejador está en el `aside` (`onKeyDown`) y llama a `preventDefault` y `stopPropagation`.
- Si hay un globo o un popover abierto dentro de la tarjeta, el primer `Esc` cierra ese globo (los componentes de Radix marcan
  el evento; el manejador de la tarjeta ignora los eventos con `defaultPrevented`).
- Con el foco fuera de la tarjeta, `Esc` no la afecta.
- No se agrega un atajo global: la tarjeta no roba `Esc` a los diálogos de la pantalla.

### 3.6 Cierre solo (F2)

Cuando un trabajo termina **bien** (`resultado = "ok"`) y la tarjeta está visible, se cierra sola a los **8 segundos**.

- Cuenta desde que el estado pasa a «Listo». Sirve igual en la versión expandida y en la minimizada.
- **Se pausa** mientras el mouse esté encima de la tarjeta (`pointerenter` / `pointerleave`) o mientras haya foco dentro
  (`focusin` / `focusout` con control de `relatedTarget`). Al soltar el mouse o salir el foco, la cuenta **reinicia** en 8 s
  completos.
- **No** corre con error ni con cancelado: esos se quedan hasta que la persona los cierre o abra el detalle.
- Si llega un trabajo nuevo, la cuenta se cancela.
- Al cerrarse sola con el foco fuera, no se mueve el foco.
- No hay barra de cuenta regresiva (no agrega nada y complica `prefers-reduced-motion`).
- Qué compensa el cierre automático (WCAG 2.2.1): se pausa con mouse y con foco; el resultado queda en Actividad («Ver
  detalle» llega ahí); y el aviso flotante del fin ya dio la noticia. Ver la objeción O5.

### 3.7 Estados finales

| Estado | Ícono | Texto del renglón de estado | Detalle | Cierre solo |
|---|---|---|---|---|
| Listo | ✓ `CircleCheck`, `--positivo` | «Listo» (13 px, peso 600, `--texto`) | Enlace «Ver detalle» | A los 8 s |
| No se pudo completar | ✕ `CircleX`, `--negativo` | «No se pudo completar» (13 px, peso 600, `--texto`) | El motivo en 12 px, `--texto-2`, hasta 3 renglones (el texto completo en `title`); enlace «Ver detalle». Sin motivo: «No tenemos más detalle. Revisá Actividad.» | Nunca |
| Cancelado | — `CircleMinus`, `--texto-2` | «Cancelado» (13 px, peso 600, `--texto`) | Enlace «Ver detalle» | Nunca |

- El ícono acompaña, no informa solo: el texto es el que dice el estado. Se prueba con visión sin color.
- El texto del estado va en `--texto` (≥ 7:1) y el motivo en `--texto-2`.
- La tarjeta **no** tiene `aria-live`: el aviso flotante que ya dispara `trabajos.tsx` al terminar anuncia el hecho una vez
  (no se duplica). Se saca el `aria-live="polite"` que hoy tiene la línea de última acción, porque anunciaba cada paso.

### 3.8 Estados de la tarjeta (resumen)

Expandida en curso · expandida lista · expandida con error (con y sin motivo) · expandida cancelada · minimizada en cada uno de
esos cuatro · oculta con el trabajo en curso (solo se ve el indicador) · oculta con error (indicador de error) · sin
estado (no se renderiza).

### 3.9 Indicador en la barra superior

Hoy la barra superior ya tiene un enlace con el título y «N de M» mientras corre un trabajo (`rutas/__raiz.tsx`). Cambia así:

| Situación | Qué se ve en la barra |
|---|---|
| Tarjeta visible | Se mantiene el enlace de hoy, sin cambios |
| Tarjeta oculta, trabajo en curso | Un **botón** (no un enlace) con el mismo estilo: punto pulsante + «1 tarea en curso». Al activarlo: `mostrarTarjeta()` y el foco pasa a la tarjeta (el `aside` lleva `tabIndex={-1}`) |
| Tarjeta oculta, el trabajo terminó con error | Un botón con ícono `CircleX` y «Una tarea no se completó». Al activarlo: `mostrarTarjeta()` |
| Tarjeta oculta, el trabajo terminó bien o cancelado | Nada (se descartó solo, 3.1) |

- Nombre accesible del botón: «1 tarea en curso: mostrar el progreso de Análisis con IA» (contiene el texto visible).
  Con error: «Una tarea no se completó: mostrar el progreso de Análisis con IA».
- Altura 24 px, `px-2`, el mismo tamaño que el chip actual. El punto pulsante respeta `prefers-reduced-motion`.
- Si en el futuro hubiera más de un trabajo, el texto es «N tareas en curso» (función `tareasEnCurso(n)`).
- El indicador del error usa ícono y texto, no solo color.

### 3.10 Foco, teclado y nombres

| Elemento | Nombre / rol |
|---|---|
| Tarjeta | `aside` con `aria-label` «Progreso de tareas» (fijo: hoy dice «tarea en curso» aun cuando terminó) |
| Barra de avance | `role="progressbar"` con `aria-valuemin=0`, `aria-valuemax=100`, `aria-valuenow=<pct>` y `aria-label` «Avance del <título>» |
| Cerrar, Minimizar, Expandir | `BotonIcono` con `aria-label` y `title` |
| Cancelar | `Boton` fantasma `sm`, texto «Cancelar» |
| Ver detalle | Enlace, texto «Ver detalle» |

- **Orden de Tab dentro de la tarjeta:** Minimizar → Cerrar → (zona de la línea de tiempo, si desplaza) → Ver detalle →
  Cancelar. En la versión minimizada: Expandir → Cerrar.
- La tarjeta nunca roba el foco al aparecer.

---
---

## 4. Textos literales (listos para copiar a `interfaz/src/textos/index.ts`)

Se **reemplazan** `decidir.kpiRinde`, `kpiRindeReal`, `kpiPeorCaso`, `kpiCosto` y `paso1Titulo`, `brokerLabel`, `sinBroker`
(que dejan de usarse), y se suman `decidir.metricas`, `decidir.brokers`, `multiselector`, y se amplía `progreso`.
Convenciones: voseo, frases cortas. Los porcentajes y pesos se formatean con `formato/` (no se arman a mano).

```ts
  decidir: {
    // …se mantienen las claves actuales que no se nombran acá…
    paso1Titulo: "1. Brokers, aporte y objetivo",

    metricas: {
      region: "Resultados esperados",
      verDetalle: (etiqueta: string) => `Ver detalle de ${etiqueta}`,
      cerrarDetalle: "Cerrar detalle",
      valorExacto: "Valor exacto",
      queEs: "Qué es",
      avisoEstimacion: "Es una estimación, no una promesa.",
      aporteVacio: "Cargá un aporte para ver este dato.",
      sinDato: "s/d",
      sinDatoAccesible: "Sin dato",
      procedenciaSinDato: "Procedencia: s/d",
      procedenciaCalculo: (fecha: string) => `Cálculo propio · ${fecha}`,
      procedenciaCalculoPerfil: "Cálculo propio · perfil",
      procedenciaTarifario: (broker: string, fecha: string) => `Tarifario de ${broker} · ${fecha}`,
      procedenciaPropia: "Cargada por vos",
      procedenciaSinTarifa: "Sin tarifa",
      meses: (n: number) => (n === 1 ? "1 mes" : `${n} meses`),

      ganancia: {
        etiqueta: "Ganancia esperada",
        contextoSobre: (meses: string) =>
          `en ${meses}, por encima de la inflación · promedio de los escenarios`,
        contextoBajo: (meses: string) =>
          `en ${meses}, por debajo de la inflación · promedio de los escenarios`,
        contextoIgual: (meses: string) =>
          `en ${meses}, igual que la inflación · promedio de los escenarios`,
        lectorGanancia: (monto: string, meses: string) =>
          `Ganancia esperada: ${monto} pesos por encima de la inflación, en ${meses}.`,
        lectorPerdida: (monto: string, meses: string) =>
          `Pérdida esperada: ${monto} pesos por debajo de la inflación, en ${meses}.`,
        lectorCero: (meses: string) =>
          `Ganancia esperada: igual que la inflación, en ${meses}.`,
        queEs:
          "Lo que esperás ganar por encima de la inflación al final del plazo, promediando todos los escenarios.",
        rango: (desde: string, hasta: string) =>
          `En 8 de cada 10 escenarios, el resultado queda entre ${desde} y ${hasta}.`,
        rangoSinDato: "Rango del 80%: s/d. Todavía no lo calculamos para este plan.",
        nominal: (monto: string, inflacion: string, meses: string) =>
          `Equivale a unos ${monto} en pesos de ese día, con una inflación esperada de ${inflacion} en ${meses}.`,
        fuenteInflacion: (fuente: string) => `Fuente de la inflación: ${fuente}.`,
        fuenteInflacionSinDato: "Fuente de la inflación: s/d.",
        procedenciaDetalle: (meses: string, fecha: string) =>
          `Cálculo propio con los escenarios del plan de ${meses} · datos del ${fecha}.`,
        sinDatoMotivo: "No hay escenarios en pesos reales para este plazo.",
      },

      rendimientoReal: {
        etiqueta: "Rendimiento real esperado",
        etiquetaDolares: "Rendimiento esperado en dólares",
        contexto: (meses: string, inflacion: string) =>
          `a ${meses}, descontada la inflación de ${inflacion}`,
        contextoDolares: (meses: string) => `a ${meses}, en dólares`,
        queEs:
          "Cuánto esperás ganar o perder por encima de la inflación, en porcentaje, promediando los escenarios.",
        sinDatoMotivo: "No hay escenarios para este plazo.",
      },

      chance: {
        etiqueta: "Chance de perderle a la inflación",
        valorMenosDeUno: "menos de 1%",
        contexto: (n: number) =>
          `En ${n} de cada 100 escenarios terminás por debajo de la inflación.`,
        contextoMenosDeUno:
          "En menos de 1 de cada 100 escenarios terminás por debajo de la inflación.",
        lector: (valor: string) => `Chance de perderle a la inflación: ${valor}.`,
        queEs:
          "En cuántos de cada 100 escenarios el resultado queda por debajo de la inflación del plazo.",
        sinDatoMotivo: "Sin inflación esperada para comparar.",
      },

      escenarioMalo: {
        etiqueta: "Escenario muy malo",
        contextoReal: "Pérdida promedio en el 5% de los peores escenarios, en poder de compra.",
        contextoDolares: "Pérdida promedio en el 5% de los peores escenarios.",
        contextoGanancia: "Ganancia promedio en el 5% de los peores escenarios.",
        lectorPerdida: (monto: string) =>
          `Escenario muy malo: pérdida promedio de ${monto} pesos.`,
        lectorGanancia: (monto: string) =>
          `Escenario muy malo: ganancia promedio de ${monto} pesos.`,
        queEs:
          "El promedio de lo que pasaría en el 5% de los escenarios más malos (1 de cada 20). No es el peor caso posible.",
        sinDatoMotivo: "No hay escenarios para este plazo.",
      },

      costo: {
        etiqueta: (broker: string) => `Costo con ${broker}`,
        etiquetaSinBroker: "Costo estimado",
        contexto: (porcentaje: string) => `${porcentaje} del aporte · comisión, derechos e IVA`,
        esElMasBarato: "Es el más barato.",
        lector: (broker: string, monto: string, porcentaje: string) =>
          `Costo con ${broker}: ${monto} pesos, ${porcentaje} del aporte.`,
        queEs: "Lo que te cuesta operar el aporte completo en el broker que conviene.",
        comoSeCalcula: "Cómo se calcula: comisión + derechos de mercado + IVA, sobre el aporte completo.",
        sinDatoUno: (broker: string) => `No tenemos la tarifa de ${broker}.`,
        sinDatoVarios: "Ninguno de los brokers elegidos tiene tarifa.",
      },

      liquidez: {
        etiqueta: "Queda en liquidez",
        contexto: (porcentaje: string) => `${porcentaje} del aporte · reserva del perfil`,
        lector: (monto: string, porcentaje: string) =>
          `Queda en liquidez: ${monto} pesos, ${porcentaje} del aporte.`,
        queEs: "La parte del aporte que no se invierte y queda como reserva.",
        sinDatoMotivo: "Todavía no hay una compra calculada.",
      },
    },

    brokers: {
      etiqueta: "Brokers",
      todos: "Todos los brokers",
      sinBrokers: "No hay brokers para elegir",
      errorCarga: "No pudimos cargar los brokers.",
      reintentar: "Reintentar",
      ayudaTodos: "Comparamos todos y te mostramos el más barato.",
      ayudaUno: "Calculamos el costo en este broker.",
      ayudaVarios: "Comparamos estos y te mostramos el más barato.",
      principal: "Principal",
      principalNombre: (nombre: string) => `${nombre}, principal`,
      buscar: "Buscar broker",
      popoverNombre: "Elegir brokers",
      grupoNombre: "Brokers",
      tarifaDel: (fecha: string) => `Tarifa del ${fecha}`,
      tarifaPropia: "Comisiones cargadas por vos",
      tarifaSinDato: "Sin tarifa cargada",
      disparadorNombre: (resumen: string) => `Brokers: ${resumen}`,
      resumenTodos: "Todos los brokers",
      resumenUno: (a: string) => a,
      resumenDos: (a: string, b: string) => `${a} y ${b}`,
      resumenVarios: (a: string, b: string, resto: number) => `${a}, ${b} y ${resto} más`,
      elegidosLista: (nombres: string) => `Elegidos: ${nombres}.`,
      motivoDeshabilitado: "No hay brokers para elegir.",

      conviene: (broker: string, monto: string, porcentaje: string) =>
        `Conviene operar en ${broker}: ${monto} (${porcentaje} del aporte).`,
      costoCon: (broker: string, monto: string, porcentaje: string) =>
        `Costo con ${broker}: ${monto} (${porcentaje} del aporte).`,
      comparados: (comparados: number, total: number) =>
        `Pudimos comparar ${comparados} de ${total} brokers. El resto no tiene tarifa.`,
      principalCuesta: (broker: string, diferencia: string) =>
        `Tu broker principal, ${broker}, cuesta ${diferencia} más.`,
      principalSinTarifa: (broker: string) =>
        `No tenemos la tarifa de tu broker principal, ${broker}: no lo pudimos comparar.`,
      sinTarifaUno: (broker: string) =>
        `Todavía no hay tarifa de ${broker}: no podemos estimar el costo.`,
      sinTarifasVarios: (nombres: string) =>
        `Todavía no hay tarifas de ${nombres}: no podemos decir cuál conviene.`,
      sinTarifasTodos: "Todavía no hay tarifas de ningún broker: no podemos decir cuál conviene.",
      cargarComisiones: "Cargar comisiones",

      tabla: {
        titulo: "Comparar brokers",
        subtitulo:
          "Costo del aporte completo (comisión, derechos e IVA) en cada broker elegido.",
        colBroker: "Broker",
        colCosto: "Costo total",
        colPorcentaje: "% del aporte",
        colTarifa: "Tarifa",
        masBarato: "Más barato",
        sinDato: "s/d",
        tarifario: (broker: string) => `Tarifario de ${broker}`,
        propia: "Cargada por vos",
        motivoGenerico:
          "Sin tarifa cargada. Podés cargarla en Configuración → Perfil y brokers.",
      },

      configuracion: {
        etiqueta: "Brokers que usás",
      },
    },
  },

  multiselector: {
    listo: "Listo",
    elegidos: (n: number, total: number) => `Elegidos: ${n} de ${total}`,
    conteoFila: (n: number, total: number) => `${n} de ${total}`,
    sinResultados: (texto: string) => `Ningún broker coincide con «${texto}».`,
    limpiarBusqueda: "Limpiar búsqueda",
    resultados: (n: number) =>
      n === 0 ? "Ningún resultado." : n === 1 ? "1 resultado." : `${n} resultados.`,
    anuncioCuenta: (n: number, total: number) => `Elegidos: ${n} de ${total}.`,
    anuncioYaTodos:
      "Ya están todos elegidos. Para elegir solo algunos, destildá los que no quieras.",
    anuncioNingunoVacio:
      "No puede quedar ninguno sin elegir: se consideran todos los brokers.",
  },

  progreso: {
    verDetalle: "Ver detalle",
    cancelar: "Cancelar",
    minimizar: "Minimizar progreso",
    expandir: "Expandir progreso",
    cerrar: "Cerrar",
    cerrarSinCancelar: "Cerrar sin cancelar la tarea",
    regionNombre: "Progreso de tareas",
    barraNombre: (titulo: string) => `Avance de ${titulo}`,
    listo: "Listo",
    noSePudo: "No se pudo completar",
    cancelado: "Cancelado",
    sinMotivo: "No tenemos más detalle. Revisá Actividad.",
    ultimoMovimiento: (segundos: number) => `Último movimiento: hace ${segundos} s`,
    tareasEnCurso: (n: number) => (n === 1 ? "1 tarea en curso" : `${n} tareas en curso`),
    tareaConError: "Una tarea no se completó",
    mostrarProgreso: (estadoVisible: string, titulo: string) =>
      `${estadoVisible}: mostrar el progreso de ${titulo}`,
  },
```

Notas de uso:

- «Más barato» y «Principal» son etiquetas; «Más barato» lleva el ícono `CircleCheck` (`Chip conIcono`).
- La etiqueta de la tarjeta 5 y la ayuda del paso 1 usan el nombre corto del broker; el nombre completo va en las filas del
  popover y en la tabla.
- `procedenciaCalculo` recibe la fecha en formato «18 dic» (con año si es de otro año); `procedenciaDetalle` y `tarifaDel`, en
  `fechaCorta` de la app («18 dic 2026»).
- Porcentajes con `porcentaje(valor, n)` de la app: «0,42%», sin espacio antes del símbolo. El documento de diseño escribe
  «Y %»; se respeta el formato de toda la app.

---

## 5. Criterios visuales y de accesibilidad verificables

Se revisan con capturas de Playwright en **claro y oscuro**, a **1280×820 y 1024×680** (más 640×800 para el zoom de 200 %), y
con axe. Los contrastes de abajo salen de los tokens actuales; si G26 los cambia, el mínimo es el que vale.

### 5.1 Fixtures

- **Fila de resultados.** Aportes de 100.000, 1.000.000, 25.000.000 y 999.999.999 (el peor caso para el ancho), con: plan con
  ganancia positiva, plan con ganancia negativa, cero, `contraInflacion` nulo, aporte 0, y cargando. Costos: con tarifa, sin
  tarifa, sin broker.
- **Brokers.** Catálogo de 6 con nombres reales; selecciones: «Todos», 1, 2, 3, 4; con y sin tarifa; con principal entre
  los elegidos y fuera; con empate; con 0 tarifas; con 1 sola tarifa.
- **Progreso.** Trabajo en curso (IA con etapas), terminado bien, con error (con y sin motivo, motivo de 120 caracteres),
  cancelado, y las versiones minimizadas. Temporizadores falsos para los 8 s.

### 5.2 Fila de resultados

| Id | Criterio | Cómo se revisa |
|---|---|---|
| M1 | Las seis tarjetas aparecen en el orden: Ganancia esperada, Rendimiento real esperado, Chance de perderle a la inflación, Escenario muy malo, Costo con <broker>, Queda en liquidez | `dt` en orden DOM |
| M2 | Ninguna cifra se parte ni se sale de su tarjeta, en ningún aporte del fixture, en las cuatro combinaciones de captura | Por cada cifra: `getClientRects().length === 1` y `scrollWidth <= clientWidth`. Captura 1280×820 con aporte de 999.999.999 |
| M3 | La cifra compacta usa el formato de 1.3 y el valor completo está en el `sr-only`, en el `Globo` y en el popover | Comparar el DOM con la tabla de 1.3 |
| M4 | La Ganancia esperada mide 28 px y las otras cifras 24 px; todas con dígitos tabulares y `nowrap` | `getComputedStyle` (`font-size`, `font-variant-numeric`, `white-space`) |
| M5 | Contraste de las cifras principales ≥ 7:1 | `--texto` sobre `--superficie` mide 18,9 (claro) y 15,9 (oscuro) |
| M6 | Contraste del contexto y de «s/d» ≥ 4,5:1 | `--texto-2` sobre `--superficie` mide 7,6 y 8,0 |
| M7 | Contraste de la procedencia ≥ 4,5:1 | `--texto-3` sobre `--superficie` mide 5,0 y 5,1 |
| M8 | Contraste del texto del popover ≥ 4,5:1 sobre `--elevado` | `--texto` 17,2 y 14,9; `--texto-2` 6,9 y 7,5; `--texto-3` 4,55 y 4,74 (sin margen: el popover usa `--texto-2` para lo secundario) |
| M9 | La cifra y su flecha no usan verde ni rojo | `color` computado igual a `--texto` |
| M10 | Con visión sin color (`achromatopsia`, `deuteranopia`) se distingue ganancia de pérdida | Captura con `Emulation.setEmulatedVisionDeficiency`: se lee el signo, la flecha y la frase del contexto |
| M11 | Las seis tarjetas tienen el mismo alto y las líneas de procedencia están alineadas | Comparar `getBoundingClientRect().bottom` de las procedencias |
| M12 | Grilla: 3 columnas con la fila ≥ 600 px, 2 entre 400 y 599, 1 por debajo. Sin scroll horizontal | Capturas a 1280, 1024 y 640; `documentElement.scrollWidth <= clientWidth` |
| M13 | Estado cargando: etiquetas reales, esqueletos, sin cifras ni botones de detalle, `aria-busy` | Captura |
| M14 | Estado vacío (aporte 0) y estado sin dato muestran el texto de 1.7. El «s/d» y su motivo están a la vista | Captura y texto del DOM |
| M15 | Sin tarjeta dentro de tarjeta: la fila no tiene caja propia y las tarjetas no llevan bordes anidados | Inspección de captura |
| M16 | El popover de detalle tiene el valor exacto, el rango del 80%, el equivalente nominal y la fuente de la inflación, con los textos de 1.5 | Texto del DOM con el fixture de ejemplo (aporte 1.000.000; esperado 2,5%; inflación 12,6%: nominal $ 154.150) |

### 5.3 Brokers

| Id | Criterio | Cómo se revisa |
|---|---|---|
| B1 | Cerrado muestra «Todos los brokers», 1, 2 o «IOL» «PPI» «+2» según 2.2. Nunca «+1» | Texto del DOM por selección |
| B2 | El orden de los chips es el del catálogo, no el de los clics | Elegir en orden inverso y comparar |
| B3 | El valor inicial es el del perfil; vacío da «Todos»; la preferencia `decidir_brokers` manda sobre el perfil | Prueba de componente |
| B4 | Las reglas de 2.4 se cumplen: no queda vacío, seis tildados pasan a «Todos», «Todos» tocado con todos no hace nada y lo anuncia | Prueba de componente + región viva |
| B5 | El buscador filtra por nombre completo, corto e id sin distinguir tildes ni mayúsculas; oculta «Todos» y muestra «Ningún broker coincide…» | Prueba de componente |
| B6 | Teclado completo según 2.5. Una sola parada de Tab para la lista. Tab desde «Listo» cierra | Prueba con `userEvent.keyboard` y `document.activeElement` |
| B7 | Esc: con texto, borra; sin texto, cierra; el foco vuelve al botón | `document.activeElement` |
| B8 | Foco visible en el botón, el buscador, cada fila y «Listo», en claro y oscuro, sin recortarse | Capturas; anillo 2 px `--acento` (5,9 / 7,3 sobre `--superficie`; 5,4 / 6,9 sobre `--elevado`; mínimo 3:1) |
| B9 | Nombre accesible del botón: «Brokers: IOL, PPI y 2 más»; contiene todo el texto visible; descripción con la lista completa | `getByRole('button', { name })` y `aria-describedby` |
| B10 | Cada fila tiene nombre y descripción (tarifa); «Todos» expone `aria-checked="mixed"` cuando es parcial | `getByRole('checkbox')` |
| B11 | Objetivo táctil: el botón, cada fila (44 px) y «Listo» (28 px) miden al menos 24×24 px | `getBoundingClientRect()` |
| B12 | El botón deshabilitado es plano, de borde punteado y texto gris, sin opacidad, enfocable y con motivo | `getComputedStyle` (`border-style: dashed`, `opacity: 1`) |
| B13 | El popover cabe en 1024×680 y no tapa el botón; con poco lugar abajo se abre arriba. Solo la lista tiene scroll, y es enfocable | Captura con el paso 1 cerca del borde; `scrollable-region-focusable` de axe |
| B14 | La ayuda debajo del botón cabe en un renglón a 1024 y a 1280 | `getClientRects().length === 1` |
| B15 | Con selección «Todos» + tarifas de dos brokers y una `s/d`: gana el más barato con tarifa y la frase de 2.8 dice «Pudimos comparar 2 de 3…» | Prueba de pantalla |
| B16 | Con 0 tarifas: la tarjeta 5 dice «s/d» con motivo, no hay «Conviene…», sí la línea de 2.10 y la tabla con motivos | Prueba de pantalla |
| B17 | Tabla «Comparar brokers»: aparece solo con 2 o más elegidos; orden por costo; empate con principal primero; los «s/d» al final con su motivo a la vista; `th scope` correctos | Prueba de pantalla y captura |
| B18 | Las cifras de la tabla están alineadas a la derecha con dígitos tabulares; sin scroll horizontal a 1024 ni a 640 | Captura y `scrollWidth` |
| B19 | Contraste de las filas: nombre `--texto` ≥ 7:1; tarifa `--texto-2` ≥ 4,5:1; chip «Más barato» (`--positivo` sobre `--positivo-fondo`) ≥ 4,5:1 | 4,56 (claro, pasa justo: no empeorar) y 7,5 (oscuro) |
| B20 | Estado sin color: «Más barato», «Principal» y «Sin tarifa» se distinguen por texto e ícono | Captura con visión sin color |

### 5.4 Tarjeta de progreso

| Id | Criterio | Cómo se revisa |
|---|---|---|
| P1 | El botón «Cerrar» existe en la versión expandida y en la minimizada | `getByRole('button', { name: /cerrar/i })` en las dos |
| P2 | Cerrar un trabajo **terminado** deja la tarjeta fuera del DOM | `queryByRole('complementary')` es nulo |
| P3 | Cerrar un trabajo **en curso** no llama a cancelar, deja el trabajo vivo y muestra «1 tarea en curso» en la barra superior | Espía en `cancelarTrabajo`; texto del indicador |
| P4 | El indicador reabre la tarjeta y le pasa el foco | `document.activeElement` |
| P5 | `Esc` con el foco dentro hace lo mismo que el botón; con foco fuera, no hace nada; con un globo abierto, cierra primero el globo | Prueba con `userEvent` |
| P6 | Un trabajo que termina bien se cierra solo a los 8 s, y no antes | Temporizadores falsos: en 7.999 ms sigue, en 8.000 ms no |
| P7 | La cuenta se pausa con el mouse encima y con foco dentro, y reinicia en 8 s al soltar | Temporizadores falsos + `pointerenter` / `focusin` |
| P8 | Con error y con cancelado **no** se cierra solo | Temporizadores falsos a 60 s |
| P9 | Estados finales: ✓ «Listo», ✕ «No se pudo completar» + motivo, — «Cancelado». El texto visible es distinto en cada uno y el ícono también | Texto del DOM y nombre del ícono (`lucide-circle-check`, `lucide-circle-x`, `lucide-circle-minus`) |
| P10 | Un trabajo fallido ya **no** muestra ✓ ni «Finalizado» | Prueba de regresión |
| P11 | Un trabajo nuevo con la tarjeta oculta o minimizada la vuelve a mostrar expandida | Prueba de contexto |
| P12 | Con la tarjeta oculta, un trabajo que termina bien se descarta; uno con error deja el indicador «Una tarea no se completó» | Prueba de contexto |
| P13 | Al cerrar con foco dentro, el foco va al indicador (en curso) o al elemento anterior / `main` (terminado). Nunca a `body` | `document.activeElement` |
| P14 | Contraste ≥ 7:1 en el título y el estado; ≥ 4,5:1 en el motivo, la línea de acción y «Ver detalle» | `--texto` sobre `--elevado`: 17,2 / 14,9. `--texto-2`: 6,9 / 7,5. `--acento` (enlace): 5,4 / 6,9. ✕ `--negativo` sobre `--elevado`: 4,9 / 6,0. ✓ `--positivo`: 4,6 / 7,8. Todo ≥ 3:1 para los íconos |
| P15 | Tamaño de los botones de la tarjeta ≥ 24×24 px (son de 28) | `getBoundingClientRect()` |
| P16 | La versión expandida cabe en 1024×680 sin tapar el pie de la página más de lo que ya tapa: alto máximo `100vh − 32px`; la zona de línea de tiempo desplaza y es enfocable | Captura 1024×680 con etapas; axe `scrollable-region-focusable` |
| P17 | La píldora minimizada no se sale de la pantalla con título largo: el título se corta, el estado no | Captura con título de 60 caracteres y estado «No se pudo completar» |
| P18 | Sin `aria-live` propio en la tarjeta; el aviso flotante del fin anuncia una sola vez | Prueba: un solo anuncio por trabajo terminado |
| P19 | `prefers-reduced-motion`: el ícono de carga y el punto pulsante quedan fijos | CSS global ya existente; verificar con captura |

### 5.5 Foco y teclado (resumen)

| Id | Criterio |
|---|---|
| T1 | Todo se usa solo con teclado: popover de brokers, popover de detalle, tarjeta de progreso e indicador de la barra |
| T2 | Orden de Tab del paso 1: Brokers → Aporte → interruptor → Objetivo → Riesgo |
| T3 | Orden de Tab de la fila de resultados: un botón «Ver detalle» por tarjeta, de la 1 a la 6 |
| T4 | Ningún elemento enfocable queda oculto o fuera de pantalla. Sin trampas de foco: los popovers no son modales y se salen con Tab o Esc |
| T5 | Al cerrar cualquier popover, el foco vuelve a su disparador |

### 5.6 Nombres y estructura

| Id | Criterio |
|---|---|
| A1 | La fila de resultados es un `dl`; cada tarjeta es un `div` con un `dt` y un `dd`; un `h3` oculto («Resultados esperados») la encabeza. Sin saltos de nivel |
| A2 | Los botones «Ver detalle de <etiqueta>» tienen nombres únicos |
| A3 | Los íconos de signo y de estado son decorativos (`aria-hidden`); el texto accesible los reemplaza |
| A4 | Los textos `sr-only` de cada cifra dicen «pesos» y «por ciento» (no «$» ni «%»), y «menos» en lugar de «−» |
| A5 | El popover de detalle es `role="dialog"` con título asociado; el de brokers, con nombre «Elegir brokers» |
| A6 | La tabla «Comparar brokers» tiene `caption`, `th scope="col"` y `th scope="row"` |
| A7 | Regiones vivas: «Resultado recalculado» (una), la del popover de brokers (una) y el aviso flotante de fin de trabajo. Nunca dos anuncios para el mismo hecho |

### 5.7 axe

- Etiquetas: `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`, `best-practice`.
- **Cero violaciones** en claro y oscuro, a 1280×820 y 1024×680, en cada estado: fila de resultados (normal, cargando, vacío,
  sin dato), paso 1 con el popover de brokers abierto (con y sin búsqueda), «Comparar brokers» (normal y con 0 tarifas) y la
  tarjeta de progreso (los cuatro estados, expandida y minimizada).
- Reglas a mirar con atención: `color-contrast`, `button-name`, `label`, `aria-allowed-attr`, `aria-valid-attr-value`,
  `scrollable-region-focusable`, `nested-interactive` (el botón de brokers contiene chips: son `span`, no controles),
  `list`, `definition-list`, `dlitem`, `table-fake-caption`, `th-has-data-cells`, `heading-order`.

### 5.8 Muestrario UI (E11)

«Muestrario UI» suma las secciones:

- **Fila de resultados:** las seis tarjetas en normal, compacta, cargando, vacía y sin dato; una tarjeta de ganancia con el
  popover abierto.
- **MultiSelector:** cerrado en cada selección, abierto, con búsqueda, sin resultados, deshabilitado, cargando y con error.
- **Comparar brokers:** con tarifas, con empate, con un «s/d» y con 0 tarifas.
- **TarjetaProgreso:** los estados de 3.8, expandida y minimizada, y el indicador de la barra.

---

## 6. Decisiones, objeciones y dependencias

### Decisiones que tomé (no contradicen el documento de diseño)

1. **El «globo» de la ganancia es un `Popover`, no un `Tooltip`.** El `Globo` actual solo muestra una cadena y no sirve con
   teclado ni con una pantalla táctil. El botón «Ver detalle» (`Info`) lo abre. Es el mismo patrón para las seis tarjetas.
2. **Compacto por medición, no por umbral.** Las dos columnas de la fila cambian de ancho según la pantalla (649 px de fila a
   1280 de ancho de ventana, 744 a 1024) y según el aporte. Un umbral fijo fallaría en un lado.
3. **El ancho de la fila es de contenedor.** G27 va a cambiar la distribución de «Decidir hoy»: la fila se adapta sola.
4. **Cierre en curso = ocultar; error oculto = indicador propio.** Extiendo F1 para que un error que ocurre con la tarjeta
   oculta no se pierda: aparece «Una tarea no se completó» en la barra superior. Un trabajo bueno o cancelado con la tarjeta
   oculta se descarta solo.
5. **«Todos» no puede quedar vacío**; tocarlo cuando ya están todos no hace nada y lo explica. Es lo que mantiene coherente
   «lista vacía = todos» del contrato.
6. **Sin barra de cuenta regresiva** en el cierre a los 8 s; sí pausa con mouse y con foco.
7. **El aviso flotante anuncia el fin del trabajo**; la tarjeta no tiene `aria-live` (hoy anuncia cada paso).
8. **Ancho útil del popover de brokers de 320 px** para que «Portfolio Personal Inversiones» entre en un renglón con su chip
   en la mayoría de los casos; si no entra, pasa a dos renglones y nunca se corta.

### Objeciones al diseño (para quien decide)

- **O1. El nombre «Escenario muy malo».** El documento lo pide así y lo respeto. Pero el cálculo detrás (CVaR 95) es el
  **promedio** del 5 % peor, no el peor caso: «muy malo» puede leerse como «lo máximo que puedo perder». Por eso el
  contexto dice «perdés en promedio» y el detalle aclara «No es el peor caso posible». Si no te cierra, propongo «Promedio
  de los peores escenarios».
- **O2. El signo de la tarjeta 4.** Hoy `DecidirHoy` calcula `-Math.abs(riesgo.cvar) × aporte`: siempre muestra una pérdida,
  aunque el promedio del 5 % peor fuera una ganancia. Pido que el signo salga del dato (y confirmar con quien conoce
  `riesgo.cvar` si es un rendimiento o una pérdida positiva). La spec cubre los dos casos.
- **O3. El rango del 80 % de la ganancia no existe en pesos reales cuando los escenarios no están en pesos reales.** Hoy
  `ResultadoReal` no trae p10 ni p90; `FilaKpiDecision` usa los de `riesgo`, que son en dólares en ese caso. Pido sumar
  `p10` y `p90` a `ResultadoReal` con el mismo desplazamiento que ya usa `probPerder` (`r_i − esperadoUsd + esperadoReal`),
  en Python y en TypeScript (paridad). Con los planes de G23 (`en_pesos_reales: true`) son los de `riesgo`. Si no llegan, la
  spec muestra «Rango del 80%: s/d» y no se inventa nada.
- **O4. Nombre de la inflación usada.** El detalle cita `contraInflacion.supuesto` como fuente de la inflación. Si ese texto
  es técnico («pesos_reales», identificadores), hay que darle una redacción para personas. Lo confirma quien desarrolla el
  contexto.
- **O5. El cierre solo a los 8 s y WCAG 2.2.1.** Un contenido que desaparece solo exige poder pausarlo o ajustarlo. Lo
  mitigo (pausa con mouse y foco, el detalle queda en Actividad, aviso aparte) pero no lo elimino. Si en una revisión con
  lector de pantalla molesta, el siguiente paso es una preferencia «Cerrar solo la ventana de progreso» en Apariencia.
- **O6. Porcentaje con y sin espacio.** El documento escribe «(Y % del aporte)». La app formatea todos los porcentajes sin
  espacio («0,42%», `formato/`). Sigo a la app. Cambiar uno solo sería una incoherencia.
- **O7. `Rendimiento real esperado` duplica parte de la Ganancia.** Son la misma información en pesos y en porcentaje. Se
  entiende que la persona piensa en pesos (H8) y que el porcentaje sirve para comparar planes, por eso los dejo uno al lado
  del otro. Si en el uso pesa, la candidata a salir de la fila es la 2.
- **O8. La fila de seis cuesta una fila más de altura.** Con 3 columnas son dos filas de 148 px más el espacio. A 1280×820 la
  tabla «Qué comprar ahora» baja unos 160 px. G27 (zonas de «Decidir hoy») lo resuelve; mientras tanto la página scrollea.

### Dependencias (que las confirme quien desarrolla)

1. `EstadoProgresoTrabajo.resultado` y `.motivo`, y `descartar()`, `tarjetaOculta`, `ocultarTarjeta()`, `mostrarTarjeta()`
   en `funciones/trabajos.tsx` (3.1).
2. `ResultadoReal.p10` y `.p90` (O3).
3. `costosPorBroker` y `brokerElegido` del resultado del motor (B6), con por broker: `total`, `porcentajeAporte`,
   `procedencia` («tarifario» / «propia» / `null`), `fechaTarifa` y `motivoSinTarifa` (texto en español).
4. Mapa de nombres cortos por id de broker (2.2): puede vivir en `textos/` o venir del endpoint `/api/v1/brokers` como
   `nombre_corto`.
5. Íconos nuevos en el registro de `Icono`: `CircleX` (✕ de error) y `Minus` (signo cero y casilla mixta). `ArrowUpRight`,
   `ArrowDownRight`, `Landmark`, `ChevronUp`, `Search`, `Info`, `Check`, `OctagonAlert`, `CircleCheck` y `CircleMinus` ya
   están.
6. Las funciones de formato nuevas: `pesosCompacto(valor, { signo?: boolean })` y `fechaDiaMes(valor)` («18 dic», con año
   si es de otro año), con prueba de unidad contra la tabla de 1.3.
7. `Popover` de Radix: el paquete `radix-ui` ya está en la lista cerrada (`Checkbox`, `Tooltip` y `Select` ya salen de ahí).
   Hace falta exportar un `ui/Popover.tsx` fino con los estilos de 1.5 y 2.3, que usan el detalle de las tarjetas y el
   MultiSelector.
8. Mientras G25 no entregue tarifarios, casi todos los brokers van a estar «s/d». La pantalla tiene que verse bien así
   (2.10): es el estado más probable al cerrar G24.
