# G22 · Pantalla de fuentes (A5) · Especificación de UX/UI

Autora: UX/UI. Base: `inversor7_fuentes_brokers_decidir_y_diseno.md` (H2, H3, H9, A2, A3, A5, E1 a E6, E11).
Alcance: solo la pestaña «Fuentes» del Observatorio (hoy `TabFuentes` en `Observatorio.tsx`; el diseño pide
extraerla a `pantallas/observatorio/Fuentes.tsx`). No cambia reglas del producto ni el contrato de las demás etapas.

Cómo leer esto: cada decisión dice qué es, por qué y cómo se revisa. Los textos están en la sección 7, listos para
copiar. Los criterios de revisión están en la sección 8.

---

## 0. Qué hay hoy y qué cambia

Hoy: una tarjeta con 17 filas iguales. Cada fila tiene nombre, chips «Oficial» / «propia», el ámbito en minúscula, un
chip «OK <fecha>» o «Error <fecha>» (solo color) y un botón «Activar» azul que, deshabilitado, sigue pareciendo primario.
Abajo, un formulario de una fila con «Dirección (https, RSS)».

Cambia:

| Hoy | Después |
|---|---|
| Lista plana | Tres grupos: Nacional, Internacional, Propias. Activas primero |
| Chip «OK» / «Error» sin ícono | Ícono + texto: ✓ «Leída hoy», ⚠ «Error: motivo», — «Sin leer todavía» |
| «Activar» primario azul en cada fila inactiva | «Activar» secundario. El azul queda para «Agregar» |
| Deshabilitado = azul apagado, sin explicación | Deshabilitado = borde punteado gris, texto gris, globo con el motivo |
| Fuente sin URL: botón apagado mudo | Texto «Sin dirección verificada», sin botón |
| Sin forma de probar una fuente | Botón «Probar ahora» por fuente |
| «Dirección (https, RSS)» | «Dirección del feed» con una línea de ayuda, error y candidatos «Usar este» |

---

## 1. Estructura de la pantalla

Una sola `Tarjeta` («Fuentes de noticias») con los tres grupos adentro, y debajo una segunda `Tarjeta` («Agregar una fuente
propia»). No hay tarjeta dentro de tarjeta (E2): los grupos se separan con espacio y un divisor, las filas con una línea de
1 px (`--borde`).

```
┌ Fuentes de noticias ──────────────────────────────────────────────┐
│ El Observatorio lee solo las fuentes activas. Hoy hay 9 activas de 12. │
│                                                                    │
│ Nacional                      7 fuentes · 6 activas                │  h3 + resumen
│ ───────────────────────────────────────────────────────────────── │
│ Ámbito · Economía  [Oficial]        [↻ Probar ahora] [Desactivar]  │
│ ✓ Leída hoy   Activa · www.ambito.com                              │
│ ─────────────────────────────────────────────────────────────────  │
│ … (activas primero, después inactivas)                             │
│                                                                    │
│ Internacional                 4 fuentes · 3 activas                │
│ …                                                                  │
│ Propias                       1 fuente · 0 activas                 │
│ …                                                                  │
└────────────────────────────────────────────────────────────────────┘
┌ Agregar una fuente propia ────────────────────────────────────────┐
│ …formulario (sección 5)                                            │
└────────────────────────────────────────────────────────────────────┘
```

### 1.1 Grupos y orden

- Orden de grupos fijo: **Nacional, Internacional, Propias**.
- «Propias» junta todas las fuentes con `propia: true`, sea cual sea su ámbito. En esas filas, el ámbito se escribe en la
  línea de datos («Activa · Nacional · www.ejemplo.com»). En los otros grupos no se repite.
- Un grupo sin fuentes no se muestra (ni su título). Si no hay propias, la tarjeta del formulario ya explica cómo agregar.
- Dentro de cada grupo: **primero las activas, después las inactivas**. Dentro de cada bloque, orden alfabético por nombre
  (`localeCompare("es-AR")`). El orden es estable: mismas fuentes, mismo orden.
- La activación nunca se comunica solo con la posición: cada fila dice «Activa» o «Inactiva» en texto (1.3).

### 1.2 Cabecera de grupo

- `h3` con el nombre del grupo (13 px, peso 600, `--texto`) y a la derecha el resumen (12 px, `--texto-2`):
  «7 fuentes · 6 activas».
- Cada grupo es un `ul` con `aria-labelledby` apuntando al `h3`. Las filas son `li`.
- Jerarquía de títulos de la pestaña: `h2` de la tarjeta, `h3` de cada grupo. Sin saltos.

### 1.3 Fila de fuente

Cuadrícula de dos columnas: datos a la izquierda (`1fr`), acciones a la derecha (`auto`). Alto mínimo 56 px en densidad
cómoda y 48 px en compacta (usa `--esp-celda-y`). Tres renglones a la izquierda:

1. **Nombre** (14 px, peso 500, `--texto`) y, pegados, los chips de etiqueta «Oficial» (`info`) y/o «Propia» (`neutral`).
   Estos dos son etiquetas, no estados: van sin ícono. El nombre **no se corta**: si no entra, pasa a una segunda línea.
2. **Estado de lectura** (`EstadoFuente`, 3.1) seguido de un texto de datos (12 px, `--texto-2`):
   «Activa · www.ambito.com» / «Inactiva · www.ambito.com». El host sale de la `url`; si es largo se corta con puntos
   suspensivos al final y el valor completo va en `title`. Si no hay `url`, el texto es solo «Inactiva».
3. **Resultado de la última prueba** (solo si la persona apretó «Probar ahora» en esta sesión; 4.2).

Acciones a la derecha, alineadas al centro vertical de la fila, 8 px entre ellas, en este orden fijo: **Probar ahora**,
**Activar / Desactivar**. El orden no cambia entre filas ni entre estados.

Contenedor chico: cuando la tarjeta mide menos de 576 px de ancho (consulta de contenedor, no de pantalla), las acciones
pasan a su propio renglón debajo de los datos, alineadas a la izquierda. A 1024×680 con el menú lateral abierto la tarjeta
queda por encima de ese ancho, así que las acciones van a la derecha.

### 1.4 Estados de la lista completa

| Estado | Qué se ve |
|---|---|
| Cargando | Tres encabezados esqueleto y tres filas esqueleto de 56 px cada uno (`Esqueleto`). Sin textos |
| Error al cargar | `EstadoError` existente con «No pudimos cargar las fuentes.» y el botón «Reintentar» |
| Vacía (no debería pasar: viene de fábrica) | `EstadoVacio` con ícono `Newspaper`, «No hay fuentes cargadas» y «Agregá una abajo.» |
| Normal | Lo descrito arriba |

---

## 2. Cambios chicos a componentes existentes

Se hacen en G22 porque esta pantalla los necesita. G26 los toma como base (E6) y no los rehace.

### 2.1 `Boton`

- Prop nueva `motivoDeshabilitado?: string`. Si viene, el botón queda **deshabilitado con motivo**: se renderiza con
  `aria-disabled="true"` (no con `disabled`), sigue siendo enfocable con Tab, el clic no hace nada y un `Globo` muestra el
  motivo al pasar el mouse o al enfocar. El motivo también va en `aria-describedby` (texto oculto), para que lo lea el
  lector de pantalla sin esperar el globo.
- Estilo deshabilitado (con motivo o con `disabled` común), **para todas las variantes, incluida la primaria**:
  - fondo transparente,
  - borde `1px dashed var(--borde-fuerte)`,
  - texto `var(--texto-3)`,
  - **sin `opacity`** (hoy `disabled:opacity-50` lo vuelve un azul apagado: se saca),
  - cursor `not-allowed`, sin cambio al pasar el mouse, sin desplazamiento al apretar.
- Esto cumple H9 y E6: un botón deshabilitado nunca se parece a uno primario.
- Estado «cargando» (`cargando`): ya existe (ícono `LoaderCircle` girando, `aria-busy`). Se ve como deshabilitado común
  pero con el ícono girando y el texto en `--texto-2`.

### 2.2 `Chip`

- El texto interno gana `truncate` y el chip `min-w-0 max-w-full`, para poder limitarlo con `className="max-w-[16rem]"`.
  Sin esto, «Error: <motivo>» largo rompe la fila.
- Los íconos por tono ya sirven: positivo = `CircleCheck` (✓), cautela = `TriangleAlert` (⚠),
  neutral = `CircleMinus` (—). En esta pantalla `conIcono` va **siempre** en los chips de estado.

### 2.3 Componentes nuevos (todos en `pantallas/observatorio/fuentes/`)

| Componente | Qué hace |
|---|---|
| `GrupoFuentes` | `h3`, resumen y `ul` de un grupo |
| `FilaFuente` | La fila de 1.3. Recibe la fuente, el estado de prueba y los manejadores |
| `EstadoFuente` | Chip de estado de lectura con su globo (3.1) |
| `FormularioFuente` | El formulario de alta con todos sus estados (sección 5) |
| `CandidatosFeed` | La lista «Usar este» (5.4) |
| `fechasFuentes.ts` | Funciones puras: «hoy», «ayer», «17 dic», «19 dic, 14:32» en hora de Buenos Aires |

No hace falta `MultiSelector` ni nada de G24.

---

## 3. Estado de la fuente

### 3.1 `EstadoFuente`

Se decide con el último dato de salud (`salud.ultimo_ok` / `salud.ultimo_error`; si hay los dos, manda el más reciente).

| Estado | Tono | Ícono | Texto visible | Globo |
|---|---|---|---|---|
| Leída hoy | positivo | ✓ `CircleCheck` | «Leída hoy» | No |
| Leída ayer | positivo | ✓ | «Leída ayer» | No |
| Leída antes | positivo | ✓ | «Leída el 17 dic» (con año si es otro año: «17 dic 2025») | No |
| Error | cautela | ⚠ `TriangleAlert` | «Error: <motivo corto>» | Sí (3.2) |
| Error sin motivo | cautela | ⚠ | «Error al leer» | Sí, con la fecha del intento |
| Sin leer todavía | neutral | — `CircleMinus` | «Sin leer todavía» | No |

Reglas:

- «Hoy» y «ayer» se calculan en `America/Argentina/Buenos_Aires` (regla del proyecto), nunca con la hora del navegador.
- Se eligió tono **cautela** (ámbar) para el error y no negativo (rojo): el documento pide ⚠, un fallo de una fuente no
  detiene la corrida (regla del sistema) y el rojo se reserva para lo que bloquea. Si la persona o el dev prefieren
  rojo, es cambiar el tono y el ícono a ✕ `OctagonAlert`; el resto de la spec no cambia.
- El texto del chip nunca es solo «OK» ni «Error». Un motivo corto tiene como máximo 40 caracteres y viene ya escrito en
  español desde el servidor (3.3). El frontend no inventa motivos.
- El chip de error limita su ancho a 16 rem y corta con puntos suspensivos. El motivo completo está en el globo y en el
  texto oculto para lectores de pantalla.

### 3.2 Globo del error

- El chip de error se envuelve en un `span` con `tabIndex={0}` y `data-testid="estado-fuente-error"`. Así el teclado llega
  al globo con Tab y el globo se abre al enfocar (Radix lo hace) además de al pasar el mouse. `Esc` lo cierra.
- Contenido del globo (una sola cadena, el `Globo` actual no admite elementos): el detalle, el último intento y, si se
  conoce, la última lectura buena. Ejemplo:
  «El sitio no respondió en 10 segundos. Último intento: 19 dic, 14:32. Última lectura buena: 17 dic.»
- Dentro del `span` va un texto `sr-only` con el mismo detalle. Así el lector de pantalla lo anuncia sin depender del
  globo. El globo es un refuerzo visual.
- Los estados ✓ y — no son enfocables ni tienen globo.

### 3.3 Dependencia con la API (la confirma quien desarrolla)

`SaludFuenteAPI` hoy devuelve solo `ultimo_ok`, `ultimo_error` y `feeds_vacios_consecutivos`. Para esta pantalla hace falta:

- `motivo_corto: string | null`, hasta 40 caracteres, en español (ver tabla de ejemplo abajo);
- `detalle: string | null`, una o dos oraciones, sin URLs con credenciales ni datos personales;
- `ultimo_ok` y `ultimo_error` como fechas con hora, para mostrar «14:32» y «hoy»/«ayer».

Motivos cortos sugeridos (el dev ajusta a los códigos reales; si falta un código, se usa «Error al leer»):

| Causa | Motivo corto |
|---|---|
| Timeout | «no respondió» |
| Error de red / DNS | «sin conexión con el sitio» |
| HTTP 403/401 | «el sitio lo rechazó» |
| HTTP 404/410 | «la dirección no existe» |
| HTTP 5xx | «falla del sitio» |
| `robots.txt` | «el sitio no lo permite» |
| Respuesta que no es RSS/Atom | «no es un feed válido» |
| Feed válido sin notas | «sin notas» |
| Dirección bloqueada por seguridad | «dirección no permitida» |

---

## 4. Botones de la fila

### 4.1 «Probar ahora»

Variante `fantasma`, tamaño `sm`, ícono `RefreshCw`. Corre el sondeo de A2 sobre esa fuente y actualiza su salud.
Nombre accesible: `Probar ahora <nombre de la fuente>` (contiene el texto visible).

| Estado | Aspecto | Comportamiento |
|---|---|---|
| Reposo | Texto `--texto-2`, ícono `RefreshCw`, fondo transparente | Habilitado |
| Hover | Fondo `--elevado`, texto `--texto` | — |
| Foco (teclado) | Anillo global `:focus-visible` (2 px `--acento`, separación 2 px) | — |
| Probando | `cargando`: ícono girando, texto «Probando…», `aria-busy`, `disabled`. Nombre accesible: `Probando <nombre>` | No hace nada. «Activar/Desactivar» de esa fila queda deshabilitado con motivo (4.3). Las otras filas siguen libres |
| Resultado ok | Vuelve a reposo. Debajo de los datos aparece el resultado (4.2) y el chip de estado se actualiza a ✓ «Leída hoy» | Se puede volver a probar |
| Resultado con error | Vuelve a reposo. Aparece el resultado de error y el chip pasa a ⚠ «Error: …» | Se puede volver a probar |
| Sin dirección | **No se muestra** (no hay nada que probar). En su lugar va el texto de 4.4 | — |
| Falla la app (no el sitio) | Vuelve a reposo y aparece el resultado «No pudimos hacer la prueba. Probá de nuevo.» | — |

Se puede probar una fuente activa o inactiva. Probar no la activa ni la desactiva.

### 4.2 Resultado de la prueba

Un `p` con `role="status"` (anuncia solo, sin robar el foco) en el tercer renglón de datos de la fila, 12 px, con ícono de
12 px y texto. Dura hasta la próxima prueba o hasta que se cambia de pestaña. No usa aviso flotante.

| Resultado | Ícono | Texto |
|---|---|---|
| Leyó notas | ✓ | «Probada ahora: leímos 20 notas.» (1 nota: «leímos 1 nota.») |
| Feed válido, vacío | ⚠ | «Probada ahora: responde, pero no trajo notas.» |
| Falló | ⚠ | «Probada ahora: no se pudo leer. <motivo corto>.» |
| Falla de la app | ⚠ | «No pudimos hacer la prueba. Probá de nuevo.» |

### 4.3 «Activar» y «Desactivar»

Un solo botón cuyo texto depende de `activa`. Variante `secundario`, tamaño `sm`, ancho mínimo 6,5 rem (el de
«Desactivar»), así no se corre la columna cuando cambia el texto. Nombre accesible: `Activar <nombre>` o
`Desactivar <nombre>`.

Decisión: «Activar» deja de ser primario. Con 5 o 6 filas inactivas, el azul lleno de cada una gana atención a lo que
importa (H9, «todo pesa lo mismo»). El primario queda para «Agregar» del formulario.

| Estado | Aspecto | Comportamiento |
|---|---|---|
| Reposo | Borde `--borde-fuerte`, fondo `--superficie`, texto `--texto` | Alterna la activación |
| Hover | Fondo `--elevado` | — |
| Foco | Anillo global | — |
| Cambiando | `cargando`, texto «Activando…» / «Desactivando…», `aria-busy` | Solo esta fila. Las demás siguen libres |
| **Deshabilitado con motivo** | Sin relleno, borde punteado gris, texto `--texto-3`, sin opacidad. Enfocable. Globo con el motivo | El clic no hace nada |
| Error al cambiar | Vuelve a reposo con el valor anterior. Aviso de error (abajo) | — |

Motivos de deshabilitado (siempre con globo):

| Situación | Motivo (globo y texto oculto) |
|---|---|
| Se está probando esa fuente | «Esperá a que termine la prueba.» |

Mientras se aplica el cambio en otra fila, esta no se bloquea: cada fila tiene su propio estado de «cambiando».

Después de activar o desactivar:

- La fila se reubica (activas primero). Hay que **devolver el foco al mismo botón** de esa fila (React puede perderlo al mover
  el nodo) y **anunciar el cambio** en un `div role="status"` único de la tarjeta (`sr-only`):
  «Ámbito · Economía quedó activa.» / «… quedó inactiva.»
- No hay animación de movimiento. Con `prefers-reduced-motion` no cambia nada, porque no hay.
- Error: aviso `avisar.error`. Si el servidor responde `observatorio_fuente_sin_url`, el texto es «Esta fuente no tiene
  dirección verificada.» Para cualquier otro error, «No pudimos cambiar la fuente. Probá de nuevo.» (no se muestra el
  mensaje técnico).

### 4.4 «Sin dirección verificada»

- Cuando `url === null`, en el lugar de las acciones va el texto «Sin dirección verificada» (12 px, `--texto-2`, ícono
  `CircleDashed` de 12 px). No hay «Probar ahora» ni «Activar». Con A3 esto se vuelve raro: queda para fuentes propias rotas.
- Si la fuente ya está activa y no tiene dirección (caso heredado), se muestra el texto **y** «Desactivar», para que la
  persona pueda apagarla.
- El texto no es un botón ni tiene globo. No se lee como un control: es parte de la fila.
- En ese caso el renglón de datos dice solo «Inactiva», sin host.

---

## 5. Formulario de alta («Agregar una fuente propia»)

Una `Tarjeta` aparte. El formulario usa `noValidate`: la validación del navegador (burbujas sin estilo) se reemplaza por
mensajes propios con ícono y texto.

### 5.1 Campos

Cuatro controles en una fila que se parte en renglones (`flex-wrap`, `gap-3`, `items-start`):

| Control | Etiqueta | Detalle |
|---|---|---|
| `Campo` | «Nombre» | Máximo 80 caracteres. Ancho base 12 rem |
| `Campo` | «Dirección del feed» | Ancho base 22 rem, crece. `placeholder` «https://ejemplo.com/feed». `inputMode="url"`, `autoComplete="off"`, `spellCheck={false}` |
| `Selector` | «Ámbito» | Nacional / Internacional. Ancho base 10 rem |
| `Boton` primario | «Agregar» | Alineado con la caja del campo, no con el texto de ayuda: compensar con margen superior igual al alto de la etiqueta más el gap (24 px) |

**Línea de ayuda** (una línea, debajo de la dirección, vía `ayuda` de `Campo`): «Pegá la dirección del feed, no la de la
página.» Mide unos 285 px a 12 px, así que entra en una línea dentro de los 22 rem (352 px) del campo. Se revisa con
captura a 1024 px.

### 5.2 Validación en el cliente (al enviar)

El foco va al primer campo con error. Cada error usa `Campo.error` (ícono `CircleAlert` + texto, `role="alert"`).

| Caso | Mensaje |
|---|---|
| Nombre vacío | «Escribí un nombre para la fuente.» |
| Dirección vacía | «Pegá la dirección del feed.» |
| No empieza con `https://` | «La dirección tiene que empezar con https://.» |

Mientras hay error, `Campo` reemplaza la ayuda por el error (así es hoy). Al editar el campo, su error se borra.

### 5.3 Estados del envío

| Estado | Qué se ve | Accesibilidad |
|---|---|---|
| Reposo | Campos vacíos o con lo escrito. «Agregar» habilitado | — |
| **Cargando** (se está sondeando) | «Agregar» en `cargando` con texto «Revisando…». A su derecha, 12 px `--texto-2`: «Revisando que sea un feed. Puede tardar unos segundos.» Los campos pasan a `readOnly` (no `disabled`, para no perder el foco) | `form aria-busy="true"`. El texto de al lado es `role="status"` |
| **Éxito** | Se vacían nombre y dirección. En el lugar del texto de carga: ícono ✓ y «Fuente agregada: {nombre}. Leímos {n} notas. Queda inactiva hasta que la actives.» La fuente aparece en el grupo «Propias» | `role="status"`. Se borra al empezar a escribir otra vez. Sin aviso flotante (no se duplica) |
| **No es un feed** (A2, 422 `observatorio_fuente_no_es_feed`) | Error en el campo dirección: «Esa dirección es una página, no un feed.» y debajo la lista de candidatos (5.4) | El error del campo se anuncia solo. El foco no se mueve |
| **El sitio no se pudo leer** (422 con motivo) | `Alerta` peligro dentro de la tarjeta, debajo de los campos: título «No pudimos leer esa dirección», cuerpo «{motivo del servidor} No se guardó nada.» Sin botón: «Agregar» ya reintenta | `role="alert"` (lo pone `Alerta`) |
| **Falla de red / la app no responde** | `Alerta` peligro: título «No pudimos comunicarnos con Inversor», cuerpo «Revisá que la aplicación siga abierta y probá de nuevo. No se guardó nada.» Acción: botón secundario «Reintentar» que reenvía | `role="alert"` |
| Otro error del servidor (SSRF, https, duplicada) | La misma `Alerta` de «No pudimos leer esa dirección», con el mensaje del servidor si está en español; si no, «La dirección no es válida o ya está cargada.» | `role="alert"` |

Si el servidor no manda motivo: «No sabemos por qué falló.» Nunca se muestra un mensaje técnico en inglés ni una traza.

### 5.4 Candidatos «Usar este» (`CandidatosFeed`)

Aparece debajo de la fila de campos, separado por una línea superior de 1 px (`--borde`) y 12 px de margen. **No es una
caja con borde propio** (E2): es una sección dentro de la misma tarjeta.

- Título (`h3`, 13 px, peso 600): «Direcciones que parecen feeds».
- Subtítulo (12 px, `--texto-2`): «Elegí una y revisala antes de agregar.»
- Lista `ul` con hasta **10** candidatos (el cliente corta en 10 aunque el servidor mande más). Cada `li`:
  - a la izquierda, el título del candidato en 13 px `--texto` (si no hay título, se usa el último tramo de la ruta, por
    ejemplo «economia.xml») y debajo la dirección completa en 12 px `--texto-2` con `break-all` (no se corta con puntos:
    la persona tiene que poder verla entera para decidir);
  - a la derecha, `Boton` secundario `sm` «Usar este», con nombre accesible `Usar este: <título o dirección>`.
- Alto de cada fila: el de su contenido, mínimo 44 px. Con 10 candidatos la lista llega a unos 480 px y la página
  scrollea; no se agrega un scroll interno.
- **Al apretar «Usar este»:** se escribe esa dirección en el campo, se borran el error y la lista, el foco pasa a «Agregar» y
  un `role="status"` anuncia «Dirección cargada. Tocá Agregar para revisarla.» **No se envía solo**: el sondeo de la
  dirección elegida puede fallar de nuevo y la persona tiene que ver qué se manda.
- **Si la persona edita la dirección** después del error, la lista se borra (ya no corresponde).
- **Cero candidatos:** en lugar de la lista, ícono `Info` y el texto «No encontramos ninguna dirección de feed en esa página.
  Buscá en el sitio un enlace que diga “RSS” o “Feed”.»

Forma esperada de la respuesta (propuesta; la confirma el dev): `candidatos: { url: string; titulo: string | null }[]`.

---

## 6. Resumen de estados y qué se revisa en cada uno

| Id | Estado | Dónde |
|---|---|---|
| S1 | Lista completa con las tres clases de estado y los tres grupos | 1 |
| S2 | Cargando la lista | 1.4 |
| S3 | Error al cargar la lista | 1.4 |
| S4 | Fila con error y globo abierto (por foco) | 3.2 |
| S5 | Fila «Probando…» (con «Activar» deshabilitado con motivo y su globo) | 4.1, 4.3 |
| S6 | Resultado de prueba ok / vacío / error | 4.2 |
| S7 | Fila «Activando…» | 4.3 |
| S8 | Fuente sin dirección (inactiva y activa) | 4.4 |
| S9 | Formulario vacío | 5.1 |
| S10 | Formulario con errores de cliente | 5.2 |
| S11 | Formulario cargando | 5.3 |
| S12 | No es un feed con 10 candidatos / con 0 | 5.4 |
| S13 | Error de lectura / de red | 5.3 |
| S14 | Éxito | 5.3 |

---

## 7. Textos literales (listos para copiar a `interfaz/src/textos/index.ts`)

Se agrega la clave `fuentes` a `TEXTOS`. Convenciones: voseo, frases cortas, sin signos de más. Los motivos cortos y los
detalles de error vienen del servidor (3.3), no están acá.

```ts
  fuentes: {
    titulo: "Fuentes de noticias",
    resumenGeneral: (activas: number, total: number) =>
      `El Observatorio lee solo las fuentes activas. Hoy hay ${activas} ${activas === 1 ? "activa" : "activas"} de ${total}.`,
    grupos: {
      nacional: "Nacional",
      internacional: "Internacional",
      propias: "Propias",
    },
    resumenGrupo: (total: number, activas: number) =>
      `${total} ${total === 1 ? "fuente" : "fuentes"} · ${activas} ${activas === 1 ? "activa" : "activas"}`,
    etiquetaOficial: "Oficial",
    etiquetaPropia: "Propia",
    activa: "Activa",
    inactiva: "Inactiva",
    estado: {
      leidaHoy: "Leída hoy",
      leidaAyer: "Leída ayer",
      leidaEl: (fecha: string) => `Leída el ${fecha}`,
      error: (motivo: string) => `Error: ${motivo}`,
      errorSinMotivo: "Error al leer",
      sinLeer: "Sin leer todavía",
      globoUltimoIntento: (fecha: string) => `Último intento: ${fecha}.`,
      globoUltimaBuena: (fecha: string) => `Última lectura buena: ${fecha}.`,
      globoSinDetalle: "No tenemos más detalle de este error.",
    },
    sinDireccion: "Sin dirección verificada",
    probar: {
      etiqueta: "Probar ahora",
      probando: "Probando…",
      nombreAccesible: (nombre: string) => `Probar ahora ${nombre}`,
      nombreAccesibleProbando: (nombre: string) => `Probando ${nombre}`,
      okNotas: (n: number) =>
        n === 1 ? "Probada ahora: leímos 1 nota." : `Probada ahora: leímos ${n} notas.`,
      okVacio: "Probada ahora: responde, pero no trajo notas.",
      fallo: (motivo: string) => `Probada ahora: no se pudo leer. ${motivo}.`,
      falloSinMotivo: "Probada ahora: no se pudo leer.",
      falloApp: "No pudimos hacer la prueba. Probá de nuevo.",
    },
    activar: {
      activar: "Activar",
      desactivar: "Desactivar",
      activando: "Activando…",
      desactivando: "Desactivando…",
      nombreActivar: (nombre: string) => `Activar ${nombre}`,
      nombreDesactivar: (nombre: string) => `Desactivar ${nombre}`,
      motivoProbando: "Esperá a que termine la prueba.",
      anuncioActiva: (nombre: string) => `${nombre} quedó activa.`,
      anuncioInactiva: (nombre: string) => `${nombre} quedó inactiva.`,
      errorSinUrl: "Esta fuente no tiene dirección verificada.",
      errorGeneral: "No pudimos cambiar la fuente. Probá de nuevo.",
    },
    lista: {
      errorCarga: "No pudimos cargar las fuentes.",
      vacioTitulo: "No hay fuentes cargadas",
      vacioDescripcion: "Agregá una abajo.",
    },
    alta: {
      titulo: "Agregar una fuente propia",
      nombre: "Nombre",
      direccion: "Dirección del feed",
      direccionPlaceholder: "https://ejemplo.com/feed",
      direccionAyuda: "Pegá la dirección del feed, no la de la página.",
      ambito: "Ámbito",
      ambitoNacional: "Nacional",
      ambitoInternacional: "Internacional",
      agregar: "Agregar",
      revisando: "Revisando…",
      revisandoEstado: "Revisando que sea un feed. Puede tardar unos segundos.",
      errorNombre: "Escribí un nombre para la fuente.",
      errorDireccionVacia: "Pegá la dirección del feed.",
      errorDireccionHttps: "La dirección tiene que empezar con https://.",
      errorNoEsFeed: "Esa dirección es una página, no un feed.",
      exito: (nombre: string, notas: number) =>
        `Fuente agregada: ${nombre}. Leímos ${notas} ${notas === 1 ? "nota" : "notas"}. Queda inactiva hasta que la actives.`,
      errorLecturaTitulo: "No pudimos leer esa dirección",
      errorLecturaCuerpo: (motivo: string) => `${motivo} No se guardó nada.`,
      errorLecturaSinMotivo: "No sabemos por qué falló. No se guardó nada.",
      errorLecturaGenerico: "La dirección no es válida o ya está cargada. No se guardó nada.",
      errorRedTitulo: "No pudimos comunicarnos con Inversor",
      errorRedCuerpo:
        "Revisá que la aplicación siga abierta y probá de nuevo. No se guardó nada.",
      reintentar: "Reintentar",
    },
    candidatos: {
      titulo: "Direcciones que parecen feeds",
      subtitulo: "Elegí una y revisala antes de agregar.",
      usar: "Usar este",
      nombreAccesible: (nombre: string) => `Usar este: ${nombre}`,
      cargada: "Dirección cargada. Tocá Agregar para revisarla.",
      ninguno:
        "No encontramos ninguna dirección de feed en esa página. Buscá en el sitio un enlace que diga “RSS” o “Feed”.",
    },
  },
```

El resumen de grupo, el resumen general y las fechas usan `Intl` con `es-AR` y la zona `America/Argentina/Buenos_Aires`.
El formato de fecha corta es «17 dic»; el de fecha con hora, «19 dic, 14:32». Se prueba con un reloj fijo.

---

## 8. Criterios visuales y de accesibilidad verificables

Se revisan con capturas de Playwright en **claro y oscuro**, a **1280×820 y 1024×680**, y con axe. Los valores de
contraste de abajo se calcularon con los tokens actuales de `tokens.css` (WCAG 2.x). Si G26 cambia los tokens, el umbral
sigue siendo el de la columna «Mínimo».

### 8.1 Capturas

Cuatro combinaciones (claro/oscuro × 1280×820/1024×680) para cada estado S1 a S14 de la sección 6. Fixture: 12 fuentes:
7 nacionales (una con error, una sin leer, una inactiva sin dirección, el resto leídas hoy o ayer), 4 internacionales y
1 propia; más variantes para los estados de prueba y de formulario. Las respuestas de red son simuladas.

Qué debe verse en las capturas:

| Id | Criterio | Cómo se revisa |
|---|---|---|
| C1 | Los tres grupos aparecen en el orden Nacional, Internacional, Propias, con su resumen | Captura S1 |
| C2 | En cada grupo, todas las activas van antes que las inactivas | `evaluate`: por grupo, ninguna fila «Inactiva» antecede a una «Activa» |
| C3 | Cada estado de lectura muestra ícono **y** texto. Ningún chip es solo color ni solo «OK» / «Error» | Captura + comprobación del DOM (C9) |
| C4 | «Activar» deshabilitado (S5) es plano, de borde punteado y texto gris. No hay ningún relleno azul fuera de «Agregar» | Captura S5; `getComputedStyle`: fondo transparente, `border-style: dashed`, `opacity: 1` |
| C5 | Ninguna cifra, nombre ni botón se corta. El nombre pasa a dos líneas si hace falta. Solo se corta el motivo del chip de error, y tiene globo | Captura 1024×680 con nombre largo |
| C6 | Sin barra de desplazamiento horizontal | `documentElement.scrollWidth <= clientWidth` |
| C7 | «Activar» y «Desactivar» ocupan el mismo ancho | Medir el ancho del botón en los dos estados: diferencia 0 px |
| C8 | La línea de ayuda del formulario ocupa **una** línea a 1024 y a 1280 | `getClientRects().length === 1` o alto ≤ 16 px |
| C9 | Visión sin color: se distinguen ✓, ⚠ y — | Capturas con `Emulation.setEmulatedVisionDeficiency` en `achromatopsia` y `deuteranopia`, en S1 |
| C10 | Con 10 candidatos (S12), la lista se ve entera y cada dirección se lee completa | Captura S12 |
| C11 | Sin tarjeta dentro de tarjeta: los candidatos y los grupos no tienen borde propio de caja | Inspección de captura y regla de CSS |
| C12 | A 640×800 (equivale a zoom 200 % de 1280) las acciones pasan debajo de los datos y no hay scroll horizontal | Captura extra, claro y oscuro |

### 8.2 Contraste

| Id | Elemento | Mínimo | Valores actuales (claro / oscuro) |
|---|---|---|---|
| K1 | Texto común sobre superficie (`--texto`) | 4,5:1 | 18,9 / 15,9 |
| K2 | Texto secundario (`--texto-2`) en datos, resumen, subtítulo | 4,5:1 | 7,6 / 8,0 |
| K3 | Texto terciario (`--texto-3`) en botón deshabilitado y ayuda | 4,5:1 | 5,0 / 5,1. Sobre `--elevado`: 4,55 / 4,74 |
| K4 | Chip ✓ (positivo sobre positivo-fondo) | 4,5:1 | 4,56 / 7,5. El claro pasa justo: no empeorar |
| K5 | Chip ⚠ (cautela) | 4,5:1 | 5,2 / 7,9 |
| K6 | Chip «Oficial» (info), «Propia» (neutral) | 4,5:1 | 5,2 / 6,7 y 6,9 / 7,5 |
| K7 | Error de campo (`--negativo` sobre superficie y sobre `--hundido`) | 4,5:1 | Medir en captura: 4,75 sobre su fondo suave en claro |
| K8 | Anillo de foco (`--acento` sobre `--superficie`) | 3:1 | 5,9 / 7,3 |
| K9 | Texto del botón secundario | 4,5:1 | Igual a K1 |

Los íconos de estado de 12 px acompañan al texto y también cumplen 3:1 contra su fondo (mismos colores que el texto).
Observación fuera del alcance de esta etapa: el borde de los campos (`--borde-fuerte` sobre `--hundido`) mide 1,5:1 y no
llega al 3:1 de WCAG 1.4.11. Se anota para G26 (E1/E3); en esta pantalla cada campo tiene etiqueta visible.

### 8.3 Foco y teclado

| Id | Criterio |
|---|---|
| T1 | Todo se usa solo con teclado. Orden de Tab, de arriba abajo: por cada fila, el chip de error (solo si hay error), «Probar ahora», «Activar/Desactivar»; después Nombre, Dirección, Ámbito, «Agregar» y, si hay candidatos, cada «Usar este» |
| T2 | El foco se ve siempre: anillo de 2 px en `--acento`, separación 2 px, sin recortarse por `overflow` de la tarjeta ni de la fila |
| T3 | `Enter` y `Espacio` activan botones. `Enter` en cualquier campo envía el formulario |
| T4 | El globo del error se abre al enfocar el chip con Tab y se cierra con `Esc`, sin perder el foco |
| T5 | El botón deshabilitado con motivo recibe foco, muestra el globo y no ejecuta nada con `Enter` ni `Espacio` |
| T6 | Tras activar/desactivar, el foco queda en el botón de esa misma fila (se verifica con `document.activeElement`) aunque la fila se reubique |
| T7 | Tras «Usar este», el foco queda en «Agregar» |
| T8 | Con error de validación, el foco va al primer campo con error |
| T9 | Ningún elemento enfocable queda oculto ni fuera de pantalla. Sin trampas de foco |

### 8.4 Nombres y estructura accesibles

| Id | Criterio |
|---|---|
| A1 | Cada botón de fila tiene nombre único: `Probar ahora <nombre>`, `Activar <nombre>`, `Desactivar <nombre>` (con «…ando» durante la carga). Todos contienen el texto visible (WCAG 2.5.3) |
| A2 | Cada «Usar este» tiene nombre `Usar este: <título o dirección>` |
| A3 | Los chips de estado exponen el texto completo, incluido el detalle del error (texto `sr-only`). Los íconos son decorativos (`aria-hidden`, ya lo hace `Icono`) |
| A4 | Cada grupo es una lista (`ul`) nombrada por su `h3`. La cantidad de `li` es igual a la cantidad de fuentes del grupo |
| A5 | Títulos: `h2` de la tarjeta, `h3` por grupo y por bloque de candidatos. Sin saltos de nivel |
| A6 | Regiones vivas: resultado de prueba (`role="status"` por fila), anuncio de activación (un `role="status"` único), estado del formulario (`role="status"`), alertas (`role="alert"`). Nunca dos anuncios para el mismo hecho |
| A7 | Los campos tienen etiqueta visible. El error y la ayuda se asocian con `aria-describedby` (ya lo hace `Campo`). El campo con error lleva `aria-invalid="true"` |
| A8 | El botón en carga lleva `aria-busy="true"`. El formulario en carga lleva `aria-busy="true"` |
| A9 | Los botones deshabilitados con motivo exponen `aria-disabled="true"` y el motivo en `aria-describedby` |
| A10 | Tamaño de objetivo táctil/clic: todos los botones de la fila miden al menos 24×24 px (WCAG 2.2, 2.5.8). Los `sm` miden 28 px de alto |

### 8.5 Estado sin depender del color

- C9 (visión sin color) y C3 cubren que ✓, ⚠ y — se distinguen por forma y por texto.
- Prueba automática: en una fila con cada estado, el texto visible del chip es distinto («Leída hoy», «Error: …»,
  «Sin leer todavía») y el ícono es distinto (nombre del ícono en el DOM: `lucide-circle-check`, `lucide-triangle-alert`,
  `lucide-circle-minus`).
- «Activa» / «Inactiva» están escritos. La posición en la lista no es la única señal.

### 8.6 axe

- Etiquetas: `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`, `best-practice`.
- **Cero violaciones** en claro y oscuro, a 1280×820 y 1024×680, en cada estado S1 a S14.
- Con el globo abierto (S4 y S5), axe se corre con el globo visible: el contenido del `Tooltip` tiene que estar dentro de un
  elemento con `role="tooltip"` y el disparador tiene que apuntar a él.
- Reglas a mirar con atención: `color-contrast`, `button-name`, `label`, `list`, `listitem`, `aria-allowed-attr`,
  `aria-valid-attr-value`, `heading-order`, `scrollable-region-focusable`, `nested-interactive` (el chip de error con
  `tabIndex` no puede contener controles).

### 8.7 Movimiento y densidad

- Sin animaciones salvo el giro del ícono de carga. Con `prefers-reduced-motion: reduce`, el giro se reemplaza por el ícono
  fijo `LoaderCircle` (ya lo cubre el CSS global; verificar).
- Densidad compacta: la fila baja a 48 px y los botones siguen midiendo 28 px. Se captura S1 en compacta para claro/oscuro a
  1024×680.

### 8.8 Muestrario UI (E11)

«Muestrario UI» suma una sección «Fuentes» con: `EstadoFuente` en sus cuatro estados (hoy/ayer/antes, error con globo, sin
leer), `Boton` deshabilitado con motivo en las cuatro variantes, la fila de fuente (activa, inactiva, sin dirección,
probando) y los candidatos. Esa sección es la referencia antes de tocar la pantalla.

---

## 9. Decisiones que tomé y puntos para confirmar

Decisiones (no contradicen el documento de diseño):

1. Error en tono **cautela** con ⚠, como pide A5; rojo reservado para lo que bloquea.
2. «Activar» pasa a secundario; «Probar ahora» es fantasma; «Agregar» queda como único primario de la pantalla.
3. El botón deshabilitado con motivo usa `aria-disabled` para seguir siendo enfocable y mostrar el globo.
4. «Usar este» carga la dirección pero **no envía**; la persona confirma con «Agregar».
5. Éxito del alta y resultado de prueba se muestran en línea con `role="status"`, no como aviso flotante.
6. Un grupo vacío no se muestra.

Para confirmar con quien desarrolla:

1. Campos nuevos en la salud de la fuente: `motivo_corto`, `detalle` y fechas con hora (3.3).
2. Forma de `candidatos` y código real del error del sondeo de red (5.3, 5.4).
3. Endpoint y respuesta de «Probar ahora»: número de notas, motivo corto y detalle, además de que actualice la salud (4.1).
4. Si `Globo` va a admitir elementos en el futuro, el contenido del globo de error puede pasar a dos renglones. Mientras
   tanto, una sola cadena.
5. Que el aviso `avisar.*` no se use para lo que ya anuncia una región viva de esta pantalla.
