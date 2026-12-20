# G27 · Pantallas (E7, E9, E10 y cajas anidadas) · Especificación de UX/UI

Autora: UX/UI (dueña del design system v6). Base: `inversor7_fuentes_brokers_decidir_y_diseno.md` (H9, E7, E9, E10, E11), mis
specs `g24_spec_ux.md`, `g24_revision_ux.md` (objeción 5 y la franja en blanco), `g26_spec_ux.md` (§3.4 y criterios), el
pendiente DS6 a DS13 de `inversor5_documento_estructural.md` y `decisiones_autonomas.md` V5-127. Fecha: 19/12/2026.
Código leído (solo lectura, rama `v5/g26-tokens`, G26 todavía sin unir): `pantallas/DecidirHoy.tsx`,
`pantallas/decidir/*`, `pantallas/hubs/DecidirHub.tsx`, `dominio/*` (PreguntaleIA, BloqueIA, LineaTiempoIA,
TarjetaPropuesta, TarjetaMiPlan, PanelEvidencia, Mosaico, KpiCard, Cifra), `graficos/*`, `ui/Tarjeta`, `ui/PanelLateral`,
`rutas/__raiz.tsx`, `textos/*`, `eslint.config.mjs`, `e2e/visual.spec.ts` y las capturas `este-mes-*`.

Cómo leer esto: cada decisión dice qué es, por qué y cómo se revisa. Los números de ancho y alto salen de medir el código
y las capturas actuales; si algo no coincide con lo que ves al desarrollar, manda la medición con las herramientas del
navegador y me avisás. Los textos están en la Parte 6, listos para copiar.

**Dependencia de G26.** Esta etapa usa lo que G26 entrega: `Tarjeta` con `nivelTitulo`, `Hundido`, `SinDato`,
`incrustada` en `Tabla`/`EstadoVacio`/`EstadoError`, `Chip` con ícono obligatorio, tokens `--hover`, `--borde-campo`,
`--borde-tarjeta`, escala tipográfica y tokens de densidad. Si G26 no está unida a `main`, G27 no empieza (criterio G0 de
la Parte 5).

---

## 0. Qué hay hoy y qué cambia

Medido en `este-mes-1280x820-claro` y `este-mes-1024x680-claro` (página completa: 4.076 y 4.424 px de alto):

| Hecho medido (hoy) | 1280×820 | 1024×680 |
|---|---|---|
| Ancho del contenido (`main` menos padding) | 984 px (menú de 232) | 920 px (el menú se pliega solo entre 1024 y 1200: `__raiz.tsx:53`) o 744 px si la persona lo expande |
| La fila de seis resultados empieza a | ≈ 420 px (a la derecha de «Propuestas de la IA») | ≈ 975 px |
| La fila de resultados está en la primera pantalla | Parcial (arriba a la derecha) | **No**: queda a unos 300 px por debajo del borde de la pantalla |
| Hueco bajo «Preguntale a la IA» en la columna izquierda | ≈ 400 px en blanco | no aplica (todo apilado) |
| Bloques de ancho completo apilados en el resultado | 8 (fila, aviso, reparto, conviene, compras, comparar, pie, fundamentos), 5 con caja | igual |
| Progreso de la IA | 6 pasos con tiempos arriba de la columna, delante de las propuestas | idem |
| «Mi plan» | Tarjeta grande encima de toda la pantalla (`DecidirHub.tsx:22`) cuando hay planes | idem |

Qué cambia: la pantalla pasa de «Paso 1, 2, 3» a tres zonas con un solo trabajo cada una.

| Zona | Trabajo | Qué es |
|---|---|---|
| 1 · Barra de decisión | Decidir | Qué querés comprar: brokers, aporte, objetivo y riesgo. Fija arriba al hacer scroll |
| 2 · Resultado | Entender | Qué pasa con esa decisión: métricas, reparto, qué comprar, costos, aprobar. Después, contexto y «Mi plan» |
| 3 · IA | Consultar | Propuestas y preguntas. Panel lateral que se pliega; su progreso es una línea |

Piezas que desaparecen: `Tarjeta` «1. Brokers, aporte y objetivo» (`PasoUno`), los títulos «2. Propuestas de la IA» y
«3. Resultado en vivo», la grilla `xl:grid-cols-12` y la tarjeta grande de «Mi plan».

---

# PARTE 1 · «Decidir hoy» en tres zonas

## 1.1 Mapa y orden del DOM

El orden del DOM es el orden de lectura y de Tab. Todo cuelga de `DecidirHoy` (que sigue siendo la pantalla); `DecidirHub`
deja de poner `TarjetaMiPlan` arriba.

```
main#contenido-principal
├─ header (EncabezadoPagina de /decidir: h1 + meta + acciones)        ← la ruta pasa a tener encabezado propio
├─ section[aria-labelledby=h2 sr-only «Tu decisión»]                   ← ZONA 1 (sticky)
├─ div.contenedor-zonas  (grid)
│  ├─ section[aria-labelledby=h2 sr-only «Resultado»]                 ← ZONA 2
│  │   ├─ línea de contexto
│  │   ├─ LineaEstadoIA (variante «línea»)   ← solo si el panel NO está acoplado y abierto
│  │   ├─ AvisoPlanDecision, AprobacionExitosa
│  │   ├─ FilaMetricas
│  │   ├─ AvisosResultado
│  │   ├─ Reparto por clase y límites  (BarraLimites)
│  │   ├─ ConvieneBroker + «Qué comprar ahora»
│  │   ├─ Comparar brokers
│  │   ├─ Pie de aprobación («Aprobar esta compra»)
│  │   ├─ Fundamentos (cuatro indicadores + Visión del Observatorio)
│  │   ├─ FranjaMiPlan
│  │   └─ LecturaIA (BloqueIA en un disclosure cerrado)
│  └─ aside[aria-label=«Análisis de IA»]                              ← ZONA 3 (acoplado) o diálogo (drawer)
└─ PanelEvidencia, DialogoConfirmacion, PanelGenerarInforme (como hoy)
```

Archivos nuevos (todo en `pantallas/decidir/`): `BarraDecision.tsx`, `BarraDecisionResumen.tsx`, `MasOpciones.tsx`,
`ZonaResultado.tsx` (reemplaza a `PasoResultado.tsx`), `PanelIA.tsx` (reemplaza a `PasoPropuestas.tsx`),
`LineaEstadoIA.tsx`, `ListaPropuestas.tsx`, `LecturaIA.tsx`, `useEstadoIA.ts`, `usePanelIA.ts`, `useBarraPegada.ts`.
`dominio/TarjetaMiPlan.tsx` suma `variante="franja"`. Se borran `PasoUno.tsx`, `PasoPropuestas.tsx` y `PasoResultado.tsx`
cuando nadie los importe.

Contenedor de zonas: es un contenedor CSS (`@container` con nombre `pantalla`) sobre `.contenedor-zonas`, para que todo
dependa del **ancho del contenido** y no del de la ventana (el menú lateral cambia 188 px según esté plegado).

| Ancho del contenedor | Zona 3 | Zona 1 | Fila de métricas (por su propio contenedor, como en G24) |
|---|---|---|---|
| ≥ 960 px (1280 con menú abierto: 984; 1440 en adelante) | **Acoplada** a la derecha, 320 px, si está abierta; si está cerrada no hay columna | Modo línea | 3 × 2 con el centro de 640 px |
| 840 a 959 px (1024 con menú plegado: 920) | **Cajón** (diálogo) que se abre con «Ver»; nunca columna | Modo línea | 3 × 2 |
| < 840 px (1024 con menú abierto: 744; ventanas angostas) | Cajón | **Modo resumen** (una línea y «Cambiar») | 3 × 2 desde 600 px, 2 × 3 de 400 a 599, 1 × 6 debajo |

La columna de la zona 3 mide 320 px, el espacio entre columnas 24 px (`gap-6`). Centro a 1280×820: 984 − 320 − 24 = 640 px.
Es la misma medida que G24 usó para la fila (649 px): la fila de métricas y la tabla de compras caben sin cambios.

## 1.2 Zona 1 · Barra de decisión

### Anatomía (modo línea, ≥ 840 px)

Un solo renglón de controles con la etiqueta de cada uno arriba (12/16, `--texto-2`, peso 500). **Las etiquetas son
visibles siempre**: un campo sin etiqueta visible falla WCAG 3.3.2 y la persona que mira poco la pantalla pierde qué es cada
cosa. Alto total **64 px** (8 + 16 etiqueta + 4 + 32 control + 4 de aire inferior; sin padding extra: el padding lateral es 12).

| Orden | Control | Etiqueta visible | Ancho | Notas |
|---|---|---|---|---|
| 1 | `MultiSelector` (el de G24) | «Brokers» | 168 | Cerrado: chips como hoy («IOL», «PPI», «+2»). Sin la línea de ayuda debajo (pasa al globo del campo y a la línea de contexto de la zona 2) |
| 2 | `CampoMonto` | «Aporte (ARS)» | 136 | Alineado a la derecha, dígitos tabulares. `Enter` confirma y deja el foco en el campo |
| 3 | `Segmentado` `sm` (3 opciones) | «Objetivo» | ≈ 244 | «Largo plazo» · «6 meses» · «3 meses» |
| 4 | `Segmentado` `sm` (2 opciones) | «Riesgo» | ≈ 176 | «Prudente» · «Más riesgo». **Solo con 6 o 3 meses.** Con largo plazo, el lugar queda vacío y la barra no salta (el botón «Más opciones» está pegado a la derecha, no al último control) |
| 5 | `Boton` secundario `sm` con ícono `SlidersHorizontal` | — (el propio botón) | 120 | «Más opciones»; abre un `Popover` (no modal) con lo que hoy hay en `PasoUno` y no entra: el interruptor «Tener en cuenta lo que ya tengo» y, si está activo, «Solo comprar / Comprar y vender» |

Suma medida: 168 + 136 + 244 + 176 + 120 = 844, más 4 espacios de 12 = 892 px. Entra en 920 (1024 con menú plegado) con 28 de
margen y en 984 (1280) con 92. Por debajo de 840 no entra: modo resumen. **No se baja de 840 achicando controles**: el
área de clic mínima es 28 y no se negocia.

**Por qué las opciones cortas.** «Crecer a largo plazo / Rendir en 6 meses / Rendir en 3 meses» miden 380 px en el segmentado.
Con las etiquetas cortas (la etiqueta del grupo ya dice «Objetivo») el nombre accesible de cada opción es su texto visible
(WCAG 2.5.3). La frase completa («Rendir en 6 meses») vive en la línea de contexto de la zona 2 (1.3) y en el diálogo de
aprobación, que ya usan `etiquetaObjetivo`.

**Más opciones: señal de que hay algo activo.** Si el aporte inteligente está activado, el botón dice «Más opciones (1)»
(texto, no punto de color). Dentro del popover:

| Elemento | Detalle |
|---|---|
| `Interruptor` «Tener en cuenta lo que ya tengo» | Mismo `Globo` de hoy. Sin tenencias: deshabilitado con `motivoDeshabilitado` («Cargá tus tenencias en Mi cartera.») y el texto visible debajo (R5 de G26) |
| `Segmentado` «Solo comprar / Comprar y vender» | Solo si el interruptor está activo y hay tenencias. Con «Comprar y vender» a 3 o 6 meses se mantiene el diálogo de confirmación de costo de G23 |
| Aviso «La venta tiene costo» | Texto de 12/16 dentro del popover (hoy `data-testid="aviso-venta-cuesta"`, se conserva el id) y, mientras siga elegido, también como `Alerta cautela` al tope de la zona 2 |

El popover usa `ui/Popover` (G24): `--elevado`, borde `--borde-fuerte`, 320 px, `Esc` y clic afuera lo cierran, el foco vuelve al botón.

### Modo resumen (< 840 px)

La barra es una fila de **48 px**: `[ícono SlidersHorizontal]` texto de resumen (una línea, con puntos suspensivos) `[Cambiar]`.

- Resumen: «IOL, PPI · $ 500.000 · 6 meses · Prudente» (largo plazo: «IOL, PPI · $ 500.000 · Largo plazo»; todos los
  brokers: «Todos los brokers · …»; más de 2 brokers: «IOL, PPI y 2 más»).
- `Cambiar` abre un `PanelLateral` (modal, 400 px) con el título «Tu decisión» y los mismos cinco controles apilados, cada uno
  con su etiqueta, y el botón primario «Listo» al pie. El resultado se recalcula **en vivo** detrás (no hay «Aplicar»): «Listo»
  solo cierra.
- El cajón contiene al `MultiSelector` (un popover dentro de un diálogo): Radix lo soporta; se prueba (criterio ZB7).
- El nombre accesible del botón es «Cambiar» y su `aria-describedby` apunta al texto de resumen.

### Comportamiento de «pegarse»

- `position: sticky`, `top: 48px` (la altura de la cabecera, `h-12`), token nuevo `--z-barra: 10` (debajo de la cabecera, que
  es 20; los popovers de la barra salen por el portal a `--z-globo`, así que quedan encima).
- Ningún ancestro entre la barra y la ventana puede tener `overflow` distinto de `visible` (si lo tiene, deja de pegarse).
  Hoy `main` no lo tiene. Una prueba lo comprueba (ZB1).
- Fondo `--superficie`, borde `--borde`, radio `--radio-lg`. Cuando está pegada (`data-pegada="true"`, lo marca un
  `IntersectionObserver` sobre un centinela de 1 px justo antes de la barra): borde inferior `--borde-fuerte` y radio 0 abajo.
  **No lleva sombra**. En oscuro la separación la dan el nivel y el borde (K16 y K19 de G26).
- `scroll-padding-top: 128px` en `html` mientras la pantalla está montada (atributo `data-barra-decision` en `<html>` y regla
  `html[data-barra-decision]{scroll-padding-top:8rem}`). Es 48 + 64 + 16. **Sin esto, al tabular hacia abajo el foco queda
  tapado por la barra** (WCAG 2.4.11, Foco no oscurecido). Se prueba (ZB5).
- Con `prefers-reduced-motion` no hay transición. Sin la preferencia, el único cambio animado es el borde (100 ms).

### Estados de la barra

| Estado | Qué se ve |
|---|---|
| Normal | Lo descrito |
| Cargando (`infQuery` o `brokersQuery` cargando) | Los cinco controles con su etiqueta real y los controles en esqueleto del mismo alto (64 px total). Nunca cambia de altura al llegar los datos |
| Error al cargar brokers | El `MultiSelector` en su estado de error con «Reintentar» (G24 §2.7); el resto sigue usable |
| Sin informe (primera vez) | La barra no se dibuja (no hay nada que decidir): queda el `EstadoVacio` de hoy |
| Aporte inválido (0 o vacío) | `CampoMonto` con su error de campo debajo **dentro de los 64 px**: el mensaje es `aria-describedby` y va como texto en el globo del campo; el campo muestra borde y ícono de error (no solo color). La zona 2 muestra «Cargá un aporte para ver este dato.» en las tarjetas (G24 §1.7) |
| Recalculando | Sin spinner. La región viva «Resultado recalculado» de la fila avisa una vez |
| Aprobada | La barra queda editable; cambiar algo «olvida» la aprobación (como hoy) y el banner de éxito desaparece |

## 1.3 Zona 2 · Resultado

Es una columna de bloques, cada uno con **su propia superficie** (no hay una tarjeta «Resultado» que los contenga: sería
caja dentro de caja). Separación entre bloques: 16 px (`gap-4`). Orden fijo:

1. **Línea de contexto** (12/16, `--texto-2`, sin caja, 16 px de alto + 8 de aire): «Resultado para $ 500.000 a 6 meses, con
   riesgo prudente.» (largo plazo: «Resultado para $ 500.000 a largo plazo. Sigue tu asignación estratégica: el nivel de
   riesgo no cambia nada acá.»). Es el único lugar donde aparece la frase completa del objetivo. Si el plan no está
   justificado, no se dibuja y manda `AvisoPlanDecision`.
2. **`LineaEstadoIA`** (variante «línea»): solo si el panel de IA **no** está acoplado y abierto. Ver 1.4.
3. **`AvisoPlanDecision`** y **`AprobacionExitosa`**, si corresponden. Los dos pasan a `Alerta` (componente de G26), no a cajas
   propias. `AprobacionExitosa` lleva `role="status"` y, al aparecer, el foco **no** se mueve.
4. **`FilaMetricas`** como en G24 (seis tarjetas, 3 × 2). Cambia la procedencia (Parte 2) y la altura de la etiqueta
   (objeción 1 de G24, que G26 resuelve con `min-h-8`).
5. **`AvisosResultado`**: los avisos pasan a `Alerta` (info / cautela) de G26. El componente propio `Aviso` de
   `AvisosResultado.tsx` (caja con borde y fondo) se borra.
6. **Reparto por clase y límites** (`BarraLimites`, tarjeta con «Ver como tabla»).
7. **`ConvieneBroker`** y **«Qué comprar ahora»** (`TablaCompras`). La frase de «Conviene operar en…» queda **dentro** de la
   misma sección de la tabla, como renglón previo al título de la tabla, no como bloque suelto.
8. **«Comparar brokers»** (`CompararBrokers`; no aparece con un solo broker, como hoy).
9. **Pie de aprobación**: «2 de 8 propuestas aplicadas · 6 meses · Prudente» y `Boton primario` «Aprobar esta compra». Ya **no es
   una caja**: es un renglón con `border-t border-borde` y `pt-4` sobre el fondo de la página, alineado a la derecha. Es el
   punto final de la decisión; la franja de «Mi plan» y lo de abajo son contexto.
10. **Fundamentos** (cuatro indicadores y «Visión del Observatorio»): los cuatro `Mosaico` en grilla 4 × 1 si el centro mide
    ≥ 720 px y 2 × 2 si no (a 1280 con panel acoplado: 2 × 2). Cada `Mosaico` muestra su procedencia a la vista (Parte 2).
11. **`FranjaMiPlan`** (1.5).
12. **`LecturaIA`**: el análisis largo (`BloqueIA`, ocho secciones) **no desaparece**: va dentro de un disclosure cerrado, con el
    título «Lectura de la IA» y el botón «Mostrar la lectura completa (8 secciones)». Es texto largo, de lectura, no de decisión,
    y no tiene lugar en un panel de 320 px.

**«Qué comprar ahora» con la tabla arreglada** (objeción 6 de G24, asignada a G26; G27 la verifica porque es la pieza central
de esta zona): el título está a ≤ 16 px del primer renglón de encabezados, sin franja en blanco; los indicadores de orden
solo se ven en la columna ordenada o con hover o foco en la cabecera. Si al abrir G27 la franja sigue, es bloqueante (ZR6).
Además, G27 pide en esta tabla:

- «Sin dato» en cantidad y precio pasa a `SinDato` (texto, 12 px, `--texto-2`, peso 400), no `<Chip>`.
- `font-mono` y `text-[13px]` salen (G26 4.3: los importes van en Inter tabular). El ticker puede seguir en `.cifra-tecnica`.
- Columnas numéricas con `data-numerico` y `white-space: nowrap`: ninguna cifra se parte (Parte 5, ZR8).
- «Pasar a órdenes» deshabilitado usa `motivoDeshabilitado` («Aprobá esta compra primero para armar el lote manual.») en vez
  de `title`.

## 1.4 Zona 3 · Panel de IA y línea de estado

### Línea de estado (`LineaEstadoIA`)

Un renglón de 40 px (mínimo; admite 2 renglones en < 400 px), que dice en qué está la IA **sin mostrar el proceso**:

`[ícono de estado]  Análisis de IA: listo · 8 propuestas, 2 aplicadas · [Ver]`

- Dos variantes del mismo componente, **nunca las dos a la vez**: `variante="linea"` (en la zona 2, con su propia superficie:
  `--superficie`, borde `--borde-tarjeta`, radio `--radio-lg`, `px-4`) y `variante="cabecera"` (dentro del panel acoplado,
  sin superficie propia, es la cabecera del panel).
- El ícono acompaña al texto (G26 `Chip` con ícono): en curso `LoaderCircle` (gira; fijo con `prefers-reduced-motion`), listo
  `CircleCheck`, error `CircleX`, con avisos `TriangleAlert`, sin análisis `Minus`, cancelado `CircleMinus`. Son decorativos
  (`aria-hidden`); el estado está en el texto.
- «Ver» es un `Boton` variante `enlace` `sm`. Nombre accesible: «Ver el análisis de IA» (contiene el texto visible «Ver»).
  `aria-expanded` (false en la línea, true en la cabecera acoplada) y `aria-controls` con el id del panel.
- La barra de avance de 4 px (`role="progressbar"`, `aria-valuenow`, `aria-label` «Avance del análisis de IA») aparece
  **solo en curso**, debajo del texto, pegada al borde inferior de la línea.
- **Anuncio para lector de pantalla:** un único `role="status"` (sr-only) que cambia de texto solo en tres momentos: empieza,
  termina bien y termina mal («Análisis de IA: en curso.» / «Análisis de IA: listo, 8 propuestas.» / «Análisis de IA: no se pudo
  completar.»). **Nada anuncia cada paso** (misma decisión de G24 §3.7). El aviso flotante de `trabajos.tsx` ya avisa el fin: el
  `status` de esta línea no repite si el aviso flotante está visible (un solo anuncio de fin por trabajo; criterio ZI9).

### Estados de la línea (texto literal en la Parte 6)

| Estado | Cuándo | Texto | Acción |
|---|---|---|---|
| Sin análisis | No hay propuestas ni trabajo de IA | «Análisis de IA: sin análisis · Las compras salen solo de las reglas.» | «Pedir análisis» (abre `PanelGenerarInforme` en modo IA, como hoy) |
| En curso | Hay trabajo de IA corriendo | «Análisis de IA: en curso · paso 3 de 6 · 40%» (con ETA: «… · unos 2 min») | «Ver» |
| Listo | Hay propuestas | «Análisis de IA: listo · 8 propuestas, 2 aplicadas» | «Ver» |
| Listo sin propuestas | El análisis no sumó propuestas | «Análisis de IA: listo · sin propuestas» | «Ver» |
| Listo con avisos | Alguna sección del análisis falló o el revisor observa | «Análisis de IA: listo con avisos · 1 sección sin redactar» o «… · el revisor tiene observaciones» | «Ver» |
| Error del trabajo | El trabajo terminó mal | «Análisis de IA: no se pudo completar» + «Reintentar» | «Reintentar» (relanza) y «Ver» |
| Error de carga | `propuestasQuery` o `analisisQuery` fallan | «Análisis de IA: no pudimos cargar las propuestas» | «Reintentar» (refetch) |
| Cancelado | La persona canceló | «Análisis de IA: cancelado» | «Pedir de nuevo» |

«aplicadas» es la cantidad con la casilla en «Aplicar» (la que hoy cuenta `aplicadasCount`).

### Panel acoplado (≥ 960 px)

`aside` de 320 px, una sola superficie (`--superficie`, borde `--borde-tarjeta`, radio `--radio-lg`, padding 16;
12 en densidad compacta). `position: sticky; top: 128px` (48 de cabecera + 64 de barra + 16 de aire) y
`max-height: calc(100dvh - 144px)`: a 1280×820 son 676 px. El alto interior se divide así:

| Parte | Alto | Contenido |
|---|---|---|
| Cabecera | 40 (fija) | `LineaEstadoIA variante="cabecera"` con `h2` «Análisis de IA» (16/24, peso 600) y el botón `BotonIcono` `PanelRightClose` «Cerrar panel de IA» (`aria-expanded="true"`, `aria-controls`). El texto de estado va debajo del `h2`, en 13/20 |
| Pasos | 0 o disclosure (fijo) | Disclosure «Pasos del análisis»: cerrado por defecto; **abierto** mientras corre y **abierto** si hay un paso fallido. Dentro, `LineaTiempoIA compacto` (renglones de 16 px con ícono + etiqueta + duración; sin cajas). Un resumen en la línea del disclosure: «6 de 6 listos · 1 min 12 s» |
| Tabs | 40 (fija) | `ui/Pestanas`: «Propuestas (8)» · «Preguntale». Radix Tabs: flechas ← → mueven, `Home`/`End`, el panel de la pestaña activa recibe el foco al tabular |
| Cuerpo | resto, `overflow-y: auto` | Contenido de la pestaña. `tabIndex={0}` y `role="region"` con nombre (la pestaña) para que se pueda desplazar con teclado (`scrollable-region-focusable`) |
| Pie | 0 o 24 (fija) | «IA: gemini · US$ 0,00» (12/16, `--texto-3`). Texto, no chips |

**Las dos pestañas están siempre montadas** (la inactiva con `hidden`): `PreguntaleIA` tiene una suscripción SSE y un trabajo
en curso que no pueden perderse al cambiar de pestaña.

**Pestaña «Propuestas».** Reemplaza a `PasoPropuestas`. Una lista (`ul`) sin cajas: cada propuesta es un `li` separado por
`border-t border-borde` y `pt-4 pb-4` (G26 3.3). Cada `li`:

1. Renglón de patas: etiqueta de clase o instrumento (14/20, peso 600) + «+2,0 pp» (12/16, `--texto-2`, tabular), y a la derecha
   el `Segmentado sm` «Ignorar / Aplicar». Con menos de 280 px de ancho útil el segmentado baja al renglón siguiente
   (`flex-wrap`), nunca se achica.
2. Motivo: 13/20, `--texto-2`, 2 renglones y «Ver más / Ver menos».
3. Evidencia: los códigos (`E1`, `H3`…) como `Boton` secundario `sm` (no spans con borde y fondo propios): abren
   `PanelEvidencia`.
4. Si la propuesta fue acotada: la barra de 6 px y la frase «La IA sugirió +4,0 pp; tu límite permite +2,0 pp» (12/16).
5. Impacto: «Impacto estimado: rinde esperado +0,3 pp · peor caso −0,1 pp» pasa a **«Con esto, el rendimiento real esperado
   cambia +0,3 pp y el escenario muy malo, −0,1 pp.»** (DS12; sin «peor caso»), y sin dato: «Sin dato del impacto.»
6. Una propuesta aplicada se distingue por **texto**, no solo por borde: el segmentado marca «Aplicar» y el `li` suma al
   principio el chip `positivo` «Aplicada» (ícono ✓). Hoy solo cambia el color del borde (`border-acento/50`).

Orden de la lista: aplicables, las que contradicen la tesis (con chip `cautela` «Contradice la tesis»), y al final el
disclosure «N propuestas que no se pueden aplicar · Ver» (sin caja, `border-t`). Las no aplicables no tienen segmentado.

**Pestaña «Preguntale».** Es `PreguntaleIA` sin su `Tarjeta` (se pasa `incrustada`): título de la pestaña = título; el
subtítulo «Consultá escenarios en porcentajes sin volver a bajar datos» va como texto de 12/16 al tope. Orden: motor
(`Motor: Automático`), chips de preguntas rápidas (`Boton` secundario `sm`, no `button` con borde propio), campo y «Preguntar»,
progreso (si hay: **sin caja**, una línea con `LineaTiempoIA compacto` y «Cancelar»), y la última respuesta dentro de un
**`Hundido`** (uno solo, porque es contenido de otra naturaleza: una cita). La etiqueta de tope («Gratis · Gemini») pasa al
pie del panel.

### Cajón (< 960 px)

El mismo contenido (cabecera, pasos, tabs, cuerpo, pie) dentro de `PanelLateral` (modal, 400 px, título «Análisis de IA»,
descripción «Propuestas y consultas sobre esta corrida»). Se abre con «Ver» de la `LineaEstadoIA variante="linea"`. `Esc` y la
X lo cierran, el foco vuelve a «Ver». Mientras está abierto, la zona 2 sigue recalculando detrás (se ve el cambio al cerrar).

### Abierto, plegado y qué se recuerda

| Ancho | Acoplado y abierto | Acoplado y plegado | Cajón |
|---|---|---|---|
| Qué se ve | Columna de 320 px | Sin columna; el centro ocupa todo; la `LineaEstadoIA` va en la zona 2 | Cerrado: solo la línea. Abierto: modal |
| Cómo se abre | — | «Ver» de la línea | «Ver» de la línea |
| Cómo se pliega | «Cerrar panel de IA» | — | `Esc` o X |

- **Valor inicial:** acoplado y **abierto** si hay propuestas por decidir o un trabajo de IA en curso; **plegado** si no hay
  análisis. Después, lo que la persona haya elegido (`localStorage["inversor:decidir:panel-ia"]` = `"abierto"` | `"cerrado"`,
  solo de interfaz; no toca el servidor ni el perfil). Si la persona plegó el panel y entra un análisis nuevo, **no** se
  vuelve a abrir solo: la línea de estado pasa a «listo · 8 propuestas».
- Abrir el panel con «Ver» **mueve el foco al `h2` del panel** (`tabIndex={-1}`); plegarlo con el foco adentro lo devuelve a
  «Ver» de la línea (que aparece en la zona 2 en ese mismo render).
- Al abrir o plegar, la columna aparece o desaparece **sin animación de layout** (solo 150 ms de opacidad, y nada con
  `prefers-reduced-motion`): una animación de ancho reflowea la fila de métricas y las cifras saltan.

### Convivencia con la tarjeta flotante de progreso

`TarjetaProgreso` (G24) vive abajo a la derecha, fija. Con el panel acoplado abierto tapa su pie. Decisión: **mientras el panel
acoplado está abierto y el trabajo en curso es el de IA, la tarjeta flotante arranca minimizada** (la píldora de 32 px) y el panel
reserva 48 px abajo (`pb-12` en el cuerpo con trabajo activo). Con el panel plegado o en cajón, la tarjeta se comporta como en G24.
Es la misma información duplicada en dos lugares; el panel es el lugar «bueno» y la píldora es el recordatorio.

## 1.5 «Mi plan»: franja compacta

`TarjetaMiPlan` suma `variante?: "completa" | "franja"` (por defecto `completa`, que sigue usándose en `Historial`).
`DecidirHub` deja de renderizarla arriba. En `DecidirHoy` va como bloque 11 de la zona 2.

- **Una fila por plan** (máximo 2; con más: «y 1 más en Seguimiento»), `min-h-10`, sobre una superficie de una sola fila
  (`--superficie`, borde `--borde-tarjeta`, `px-4 py-3`). Sin tabla de meses, sin «Para revisar», sin tres subtítulos.
- Contenido de cada fila: `Chip` de estado (con ícono: «En curso», «Para revisar», «Terminado: le ganó»…), el texto «Mi plan ·
  Moderado, 6 meses · desde el 3 dic: +1,2% sobre la inflación. Le ganaste a la inflación 1 de 1 mes.» y, al final, el enlace
  «Ver seguimiento» (`Link` a `/estrategia` con `search={{ pestana: "seguimiento" }}`).
- `Esqueleto` de 40 px mientras carga (hoy 128). Error o sin planes: **no se dibuja nada** (como hoy). No ocupa lugar en la
  primera pantalla.
- Si un plan está «Para revisar», el chip `cautela` ya lo dice; la fila no cambia de color.
- Nombre de la región: «Mi plan». El enlace nombra el destino: «Ver seguimiento de Mi plan» (contiene el texto visible).

## 1.6 Estados de la pantalla (resumen)

| Estado | Zona 1 | Zona 2 | Zona 3 |
|---|---|---|---|
| Cargando el informe | Barra en esqueleto (64 px) | Línea de contexto vacía, fila en `aria-busy` con esqueletos (G24 §1.7) | Línea «Análisis de IA: cargando…» sin acciones |
| Informe con error | Sin barra | `EstadoError` con «Reintentar» (como hoy) | Sin panel |
| Sin informe | Sin barra | `EstadoVacio` «Todavía no hay un informe» + «Generar informe» | Sin panel |
| Normal, sin análisis | Barra | Todo; `LineaEstadoIA` «sin análisis» arriba (panel plegado) | Plegado |
| Normal, con análisis | Barra | Todo | Acoplado abierto (≥ 960) o línea «listo» |
| IA en curso | Barra | Todo; las propuestas anteriores siguen aplicables | Pasos abiertos, progreso en la línea |
| IA con error | Barra | Todo | Línea de error; pasos abiertos mostrando el paso que falló |
| Plan no justificado (G23) | Barra | `AvisoPlanDecision` arriba, fila con «Sin dato» donde corresponda | Sin cambios |
| Sin tarifas | Barra | `ConvieneBroker` con el aviso y «Cargar comisiones» (G24 §2.10) | Sin cambios |
| Aprobada | Barra editable | Banner `AprobacionExitosa`, «Pasar a órdenes» habilitado | Sin cambios |

El esqueleto de carga reproduce **la misma geometría**: barra de 64, fila de 308, panel de 320. Criterio: el cambio de
posición vertical de la fila entre esqueleto y datos es ≤ 8 px (ZR9).

## 1.7 Teclado, foco y regiones

### Landmarks y encabezados

| Elemento | Rol | Nombre |
|---|---|---|
| `main#contenido-principal` | `main` | (el de hoy) |
| Zona 1 | `region` (`section` + `aria-labelledby`) | «Tu decisión» (`h2` sr-only) |
| Zona 2 | `region` | «Resultado» (`h2` sr-only) |
| Zona 3 acoplada | `complementary` (`aside`) | «Análisis de IA» (`aria-labelledby` al `h2` visible) |
| Zona 3 cajón | `dialog` modal | «Análisis de IA» |
| `FilaMetricas` | `region` | «Resultados esperados» (hoy es un `h3` sr-only; pasa a `h3` bajo el `h2` «Resultado», sin cambios) |
| `FranjaMiPlan` | `region` | «Mi plan» |

Encabezados: `h1` «Decidir hoy» → `h2` «Tu decisión» (sr-only) → `h2` «Resultado» (sr-only) → `h3` «Resultados esperados» (sr-only) →
`h3` «Reparto por clase y límites» → `h3` «Qué comprar ahora» → `h3` «Comparar brokers» → `h3` «Fundamentos de esta corrida» →
`h3` «Mi plan» (sr-only) → `h3` «Lectura de la IA»; en el panel: `h2` «Análisis de IA» → `h3` «Pasos del análisis». Las `Tarjeta` y
`MarcoGrafico` de la zona 2 usan `nivelTitulo={3}` (G26 3.3); `heading-order` de axe sin violaciones.
Los tres `h2` y los demás encabezados dan la navegación por encabezados que usa un lector de pantalla para saltar entre zonas.

### Orden de Tab (el primero es lo primero que se llega con la tecla)

1. Cabecera de la app (como hoy) → enlace «Saltar al contenido» salta al `main`.
2. Encabezado de página: «Ver informe», «Generar informe».
3. **Zona 1:** Brokers → Aporte → Objetivo (un solo punto de Tab: flechas cambian la opción) → Riesgo (idem; si está) → «Más
   opciones». En modo resumen: «Cambiar».
4. **Zona 2:** «Pedir análisis» o «Ver» de la línea (si está), «Ver detalle» ×6 (G24), las acciones de los avisos, «Ver como tabla»
   del reparto, «Cargar comisiones», acciones de la tabla (Copiar lista, Pasar a órdenes, Exportar CSV, cabeceras ordenables), «Comparar
   brokers», «Aprobar esta compra», enlaces de Fundamentos, «Ver seguimiento», «Mostrar la lectura completa».
5. **Zona 3 acoplada:** «Cerrar panel de IA» → disclosure «Pasos del análisis» → pestañas → región desplazable → controles de cada
   propuesta → pie. El `aside` viene **después** de la zona 2 en el DOM, que es también su posición visual (derecha).

### Atajos y foco

- No se agregan atajos de teclado globales. La navegación entre zonas es por landmarks y encabezados (rotor del lector) y por Tab.
- `Esc`: cierra popover (el de «Más opciones», el de detalle de una métrica, el del multiselector) → cierra cajón o diálogo →
  en el panel **acoplado no hace nada** (plegarlo con `Esc` sería sorprendente: se pliega con su botón).
- **Foco no oscurecido:** con `scroll-padding-top: 128px` ningún elemento enfocable de la zona 2 o 3 queda bajo la barra pegada.
- Cuando se rehace el cálculo por un cambio en la barra, el foco **no se mueve**: la persona sigue tipeando.
- Al cerrar `PanelEvidencia` el foco vuelve al botón de evidencia que lo abrió (Radix lo hace; se prueba con el panel acoplado).
- Al aprobar: el diálogo de confirmación devuelve el foco al botón «Aprobar esta compra» (como hoy).

## 1.8 Comportamiento por tamaño

### 1280×820 (centro 640, panel acoplado abierto)

Presupuesto vertical en el primer render, sin scroll, con el informe de prueba (sin avisos ni plan no justificado):

| Tramo | Alto | Acumulado desde arriba |
|---|---|---|
| Cabecera de la app | 48 | 48 |
| `main` padding superior | 24 | 72 |
| Encabezado de página (h1 + meta + acciones, en una fila) | 56 | 128 |
| Espacio | 16 | 144 |
| **Barra de decisión** | 64 | 208 |
| Espacio | 16 | 224 |
| Línea de contexto | 24 | 248 |
| **Fila de métricas** (2 filas de 148 + 12) | 308 | **556** |
| Espacio | 16 | 572 |
| Reparto por clase (empieza; ≈ 300 de alto) | | 872 |

La fila entera entra con 264 px de sobra y empieza a verse el reparto. «Qué comprar ahora» queda en el segundo tercio de
pantalla (≈ 1.200 px): hay que bajar. **Es la consecuencia directa del orden que pide E7 (métricas, reparto, qué comprar).** Si
al revisar en uso pesa, la opción es mover «Qué comprar ahora» sobre el reparto (objeción O3, Parte 7). El panel de IA
queda a la derecha desde y = 224, pegado a y = 128 al hacer scroll, 676 px de alto.

### 1024×680 (menú plegado, centro 920, panel en cajón) — **criterio de esta etapa**

| Tramo | Alto | Acumulado |
|---|---|---|
| Cabecera + padding + encabezado + espacio | 144 | 144 |
| Barra de decisión (modo línea, 892 de 920) | 64 | 208 |
| Espacio | 16 | 224 |
| `LineaEstadoIA` (variante línea) | 40 | 264 |
| Espacio | 12 | 276 |
| Línea de contexto | 24 | 300 |
| **Fila de métricas** | 308 | **608** |
| Aire | 16 | 624 |

**La fila entera termina en 608 px y la pantalla mide 680: sobran 72.** Con un aviso de una línea de por medio (+ 56), termina en 664, sin
sobra: ahí está el límite. El criterio es `fila.bottom ≤ 664` (680 − 16). Si una futura pieza agrega altura sobre la fila, hay que
sacar otra (primero la línea de contexto, que pasa al `title` de la barra).

Con la barra pegada (después de bajar), al scrollear 600 px quedan a la vista 680 − 48 − 64 = 568 px de contenido.

### 1024×680 con el menú expandido (centro 744) y ventanas angostas

- La barra pasa a **modo resumen** (48 px, una línea). Con eso la fila termina en 592 (16 px menos que con la barra de 64): entra.
- Fila de métricas: 3 × 2 (744 ≥ 600).
- Panel de IA: cajón.
- Por debajo de 600 px de contenedor: fila 2 × 3 y luego 1 × 6; la tabla de compras mantiene su desplazamiento horizontal, con
  `tabIndex={0}` y nombre (`Tabla` ya lo hace).
- 640×800 (zoom del 200 % de 1280): modo resumen, fila 2 × 3, sin desplazamiento horizontal de la página (WCAG 1.4.10).
  A 320 CSS px (zoom del 400 %): fila 1 × 6 y barra en resumen con el texto cortado con puntos y `title`.

### Densidad compacta

La barra mide 60 (`--esp-barra-y` 6 en lugar de 8) y la línea de estado 36. La fila usa `--esp-tarjeta-metrica` de G26. Los controles
(28, 32, 36) **no** cambian.

## 1.9 Fin de «tarjeta dentro de tarjeta» en esta pantalla

Cada superficie se marca con `data-superficie` (`tarjeta` | `tabla` | `grafico` | `metrica` | `panel` | `barra` | `linea` |
`hundido`). Reglas, comprobables en el DOM (ZR10):

1. Ningún `[data-superficie]` tiene como ancestro a otro `[data-superficie]` (los diálogos, popovers y cajones salen por portal y
   no cuentan como descendientes).
2. Excepción única: `hundido` dentro de `tarjeta` o `panel` (una cita, un registro), y **nunca** un `hundido` dentro de otro.
3. «Ver como tabla» dentro de `MarcoGrafico` usa `Tabla incrustada` (sin atributo).

Qué cambia en concreto (lo que hoy rompe la regla en esta pantalla):

| Hoy | Después |
|---|---|
| `PasoUno`: `Tarjeta` con los controles | Barra: una sola superficie |
| `PasoPropuestas`: `TarjetaPropuesta` = `article` con `border` y `bg-superficie` en cada propuesta, y el grupo «no aplicables» en otro marco | Panel: una superficie; propuestas como `li` con divisor |
| `PasoPropuestas`: `Tarjeta` → `EstadoVacio` | `EstadoVacio incrustada` en la pestaña |
| `PreguntaleIA`: `Tarjeta` con dos bloques `bg-hundido border` (progreso y respuesta) y chips con borde | Sin `Tarjeta` propia; progreso sin caja; respuesta en un `Hundido` |
| `LineaTiempoIA` completa (`li` con `border bg-hundido/50`) | Se usa solo la versión compacta en esta pantalla; la completa (otras pantallas) pasa a divisores en G26 |
| `AvisosResultado` (`Aviso` propio con borde y fondo) | `Alerta` (G26) |
| `PasoResultado`: pie en caja (`border bg-superficie`) | Renglón con `border-t` |
| `TarjetaMetrica` | Se mantiene: es estructural y no contiene otras cajas |
| `BarraLimites`, `TablaCompras`, `CompararBrokers` | Cada uno su superficie, hermanos entre sí (no anidados) |
| `TarjetaMiPlan` completa con tabla | Franja de una superficie |
| `Fundamentos`: `Mosaico` (tarjeta) y `Tarjeta` «Visión del Observatorio» | Hermanos; no hay contenedor |

## 1.10 Cambios por archivo

| Archivo | Cambio |
|---|---|
| `pantallas/DecidirHoy.tsx` | Compone las tres zonas; el estado de IA (`useEstadoIA`) y del panel (`usePanelIA`) salen a hooks. Ya no importa `PasoUno`, `PasoPropuestas`, `PasoResultado` |
| `pantallas/hubs/DecidirHub.tsx` | Saca `TarjetaMiPlan` y el `mb-4`; la ruta pasa a tener encabezado propio (`RUTAS_CON_ENCABEZADO_PROPIO` suma `/decidir`) con `meta` (chip de la corrida y fecha) y `acciones` («Ver informe», «Generar informe»), `className="mb-4"` |
| `rutas/__raiz.tsx` | Sin cambios de comportamiento: solo la regla `html[data-barra-decision]` (CSS) y el set de rutas con encabezado propio |
| `estilos/base.css`, `tokens.css` | `--z-barra: 10`, `--esp-barra-y`, `html[data-barra-decision]{scroll-padding-top:8rem}`, `.contenedor-zonas{container: pantalla / inline-size}` |
| `dominio/TarjetaMiPlan.tsx` | `variante="franja"` |
| `dominio/PreguntaleIA.tsx` | Prop `incrustada`; sin `Tarjeta`; chips con `Boton`; progreso sin caja; respuesta en `Hundido` |
| `dominio/TarjetaPropuesta.tsx` | Sale de `article` con caja: pasa a `li` sin borde (el divisor lo pone la lista). Evidencia con `Boton`. Chip «Aplicada». Texto de impacto sin «peor caso» |
| `dominio/BloqueIA.tsx` | Se usa dentro de `LecturaIA` con `incrustada` (sin `Tarjeta`: la caja la pone el disclosure) |
| `textos/index.ts`, `textos/decidirZonas.ts` (nuevo) | Parte 6 |

---

# PARTE 2 · E9 · Procedencia uniforme en cada tarjeta de métrica

## 2.1 Gramática

Una sola línea de 12/16, `--texto-3` (≥ 4,9:1, K3 de G26), `white-space: nowrap`, en la parte de abajo de la tarjeta:

```
<fuente>[ · <fecha corta>][ · <calificativo>]
```

| Parte | Regla | Ejemplos exactos |
|---|---|---|
| `fuente` | Sigla o nombre propio como se escribe («BCRA», «INDEC», «ArgentinaDatos», «Yahoo Finance»); lo demás, en minúscula inicial. Para tarifas: «tarifario de IOL», «cargado por vos» | `BCRA`, `tarifario de IOL`, `cálculo propio` |
| `fecha corta` | La **fecha del dato**, no la de descarga: «18 dic» (con año si es de otro año: «18 dic 2025»). `fechaDiaMes` de `formato/` | `BCRA · 18 dic`, `tarifario de IOL · 19 dic` |
| `calificativo` | Máximo uno, el más importante, en este orden de prioridad: «hace N días» (tarifa de más de 30 días), «orientativo» (Bull), «supuesto» (derechos de IOL). El resto va en el detalle | `tarifario de Bull · 19 dic · orientativo` |

**«cálculo propio» no lleva fecha.** Es lo que pediste en el ejemplo y tiene una razón: la fecha del dato de un cálculo propio es
la del informe, que ya está en el encabezado de la página («19 dic 2026»), y si la tarjeta la repitiera cambiaría con el
día (las capturas dejarían de ser reproducibles). La fecha completa del dato sigue en «Ver detalle» («Con datos del
19 dic 2026»). Si el informe es viejo, lo avisa `AvisosResultado` («paquete viejo»), como hoy. Si preferís la fecha
siempre, es una línea en `procedenciaCalculo` (Parte 7, decisión D3).

Sin dato: `sin dato` (en minúscula, mismo estilo; el motivo va en el texto de la tarjeta, no acá).

Para el lector de pantalla, la línea lleva delante un texto sr-only: «Fuente: » («Fuente: BCRA, 18 dic»). El renglón
visible no lleva el prefijo «Procedencia:» (hoy lo lleva solo en «Sin dato»).

## 2.2 Qué muestra cada tarjeta de «Decidir hoy»

| Tarjeta | Línea |
|---|---|
| Ganancia esperada | `cálculo propio` |
| Rendimiento real esperado | `cálculo propio` |
| Chance de perderle a la inflación | `cálculo propio` |
| Escenario muy malo | `cálculo propio` |
| Costo con IOL | `tarifario de IOL · 19 dic`; con tarifa vieja: `tarifario de IOL · 12 nov · hace 37 días`; propia: `cargado por vos`; sin tarifa: `sin dato` |
| Queda en liquidez | `cálculo propio` |
| Dólar CCL (Fundamentos) | `BCRA · 18 dic` (o la fuente real del dato) |
| Riesgo país | `ArgentinaDatos · 18 dic` |
| Inflación mensual | `INDEC · 18 dic` (la fuente que declare el dato) |
| S&P 500 | `Yahoo Finance · 18 dic` |

La fuente y la fecha salen del objeto `Procedencia` que ya viaja con cada número (`fuente`, `fecha_dato`); no se escriben a mano en
la pantalla. Una función única, `formato/procedencia.ts::lineaProcedencia({ fuente, fecha, calificativo }, anioReferencia)`, arma
la cadena. `procedenciaCorta` (`costosFormato.ts`) y `textos/decidirMetricas.ts` (`procedenciaCalculo`, `procedenciaTarifario`…) la
usan; no se arma la cadena a mano en ningún otro lado.

## 2.3 Qué otras tarjetas la adoptan

`TarjetaMetrica`, `Mosaico` (Fundamentos, `ArgentinaMundo`), `KpiCard` (`PresupuestoIA`, muestrario) y `Cifra` en modo tarjeta.
Hoy `Mosaico` y `KpiCard` esconden la fuente detrás del botón ⓘ; pasa a estar a la vista y el ⓘ se queda solo para el
detalle largo (método, referencia). `Mosaico` suma la línea debajo de la cifra, `mt-auto`, para que las cuatro del grupo alineen.

## 2.4 Cómo se comprueba

- **Prueba de unidad** (`formato/procedencia.test.ts`): la función contra la tabla de 2.1 (sigla, minúscula, año distinto, calificativo,
  sin fecha, sin dato) y contra esta expresión, que toda línea tiene que cumplir:

  `^(cálculo propio|cargado por vos|sin dato|tarifario de [\p{L}\d .&-]+|[A-ZÁÉÍÓÚÑ][\p{L}\d .&/-]*)( · \d{1,2} [a-z]{3}( \d{4})?)?( · (hace \d+ días|orientativo|supuesto))?$`
- **Prueba de componente** (`procedenciaDecidir.test.tsx`, ya existe): las seis tarjetas de la fila cumplen la expresión en los cinco
  planes y en los tres estados (normal, vacío, sin dato). `[data-procedencia-linea]` es el selector.
- **e2e** (`procedencia.spec.ts`): en «Decidir hoy», «Mercados → Argentina y mundo» y «Sistema → IA», **todo** `[data-metrica-card]`
  contiene un `[data-procedencia-linea]` visible, cuyo texto cumple la expresión. Una tarjeta sin la línea falla.
- **ESLint:** `Mosaico` y `KpiCard` pasan `procedencia` como prop obligatoria (el tipo la exige: `Procedencia | null`, no opcional
  con `undefined`); sin ella, no compila.

---

# PARTE 3 · E10 · Cierres de DS6 a DS13

Estado real al leer el código (no el del documento de 2026-12-09: parte del trabajo ya está hecha). Cada punto dice qué
queda, en qué archivos y **con qué regla automática falla si vuelve**. Las reglas de ESLint van en `eslint.config.mjs`
(`no-restricted-syntax`); las pruebas, en `interfaz/src/pruebas/reglas/` (nueva carpeta, Vitest, sin red).
`verificar.ps1` ya corre `npm run lint` y `vitest`: no hace falta un paso nuevo.

## DS6 · Texto de 12 px o más

| | |
|---|---|
| **Queda** | `Seguimiento.tsx:222` y `:226` (`text-[11px]` en el SVG); `--texto-micro` (11 px) en `rutas/__raiz.tsx:467` y `ui/PaletaComandos.tsx:82` (el atajo `Ctrl K`) |
| **Decisión** | Se **elimina la excepción** de 11 px en ejes de gráficos que el documento de DS6 admitía. Todo el texto mide ≥ 12 (G26 retira `--texto-micro`). Los ejes de un gráfico usan `--texto-etiqueta` (12) |
| **Archivos** | `pantallas/Seguimiento.tsx` (el gráfico pasa a `GraficoDispersion`, ver DS10), `rutas/__raiz.tsx`, `ui/PaletaComandos.tsx` (el `<kbd>` pasa a `text-etiqueta`) |
| **Regla** | ESLint, tres selectores: `Literal[value=/text-\\[(?!(12\|13\|14\|16\|22\|24\|28\|32)px\\])\\d+(\\.\\d+)?px\\]/]` («tamaño de letra fuera de la escala»); `Literal[value=/texto-micro/]`; `TemplateElement[value.raw=/texto-micro/]`. Más `validar_paleta.py` V11 (ya la define G26). Más la prueba de página F2 de G26 (ningún `font-size` computado < 12 en el muestrario y en las pantallas de e2e) |

## DS7 · Grilla de 4 px

| | |
|---|---|
| **Hoy** | Las clases de la escala de Tailwind (`p-1.5`, `gap-7`…) ya están en **0** fuera de la grilla (la regla actual funciona). Quedan **valores arbitrarios**: `mt-[3px]`, `mt-[2px]` (G26 los toma), `w-[90px]` (G26), `leading-[22px]` (8 usos: `Tarjeta`, `PanelLateral`, `PasoPropuestas`…), `--esp-celda-y: 10px` y `6px` (G26 6.1), `translate-x-[15px]` (interruptor) |
| **Qué se agrega** | Que la regla de G26 (7.2) cubra también `leading-[Npx]`, `top|right|bottom|left|inset-[Npx]` y `translate-*` con valores de **posición** pero **no** `underline-offset`, `translate-y-[0.5px]` del botón activo (efecto de 0,5 px, documentado) ni radios, bordes ni tamaño de letra (esos son otra escala) |
| **Selector (suma al de G26)** | `Literal[value=/(^\|[\\s:])leading-\\[(\\d*[13579]\|\\d*[02468][26]\|\\d*[13579][048]\|[26]\|\\d+\\.\\d+)px\\]/]` → «Interlineado fuera de la grilla de 4 px». Hoy falla en los 8 usos de `leading-[22px]`, que pasan a `leading-6` (24) en títulos de sección (la escala de G26 4.3 ya dice 16/24) |
| **CSS e inline** | ESLint no mira CSS ni `style={{}}`. `pruebas/reglas/grilla.test.ts`: (1) lee `estilos/*.css` y falla si un token `--esp-*` o `--gap-*` no es múltiplo de 4 (excepto `--esp-0`); (2) recorre `src/**/*.tsx` buscando `style=\\{\\{[^}]*(padding\|margin\|gap\|width\|height)[A-Za-z]*:\\s*(\\d+)` y falla si el número no es múltiplo de 4 |
| **En ejecución** | `grilla.spec.ts` (Playwright, sobre la pantalla y el muestrario): para todos los elementos visibles (menos `.sr-only`), `padding`, `margin` y `gap` computados en px son múltiplos de 4 (se aceptan `0`, `2` de bordes enfocados y `auto`). Es la red por si algo entra por otro camino (por ejemplo una librería) |

## DS8 · Chip «Sin dato» uniforme

| | |
|---|---|
| **Decisión** | No es un chip: es `SinDato` (G26 5.2, texto de peso 400 y `--texto-2` con ícono). Hay **un** componente |
| **Dónde queda texto crudo** (45 sitios; `grep` del 19/12) | `Cifra.tsx:42,45,225,231` (la cadena interna `"s/d"` se queda para el CSV; el `Chip` pasa a `SinDato`), `DesgloseCosto.tsx:50`, `ListaCompras.tsx:23,54,56,64`, `PresupuestoIA.tsx:48,117`, `ResumenRiesgo.tsx:46,61` (G26), `Variacion.tsx:18`, `Chispa.tsx:21`, `GraficoLineas.tsx:112,263`, `Acciones.tsx:118,145`, `Bonos.tsx:77`, `Cartera.tsx:150,152,159,160,232,262`, `Fondos.tsx:49`, `Observatorio.tsx:166,180`, `Proyecciones.tsx:76,83`, `Registros.tsx:33,76` (`"s/d"`), `ActualizacionesDatosTab.tsx:60,85`, `FuentesTab.tsx:39,46`, `ui/CeldaCalor.tsx:19`, `pantallas/decidir/TablaCompras.tsx:42,52` |
| **Cómo se arregla cada uno** | Un valor mostrado en pantalla: `<SinDato tamano="…" motivo="…">`. Un texto armado dentro de una frase, un CSV o un `aria-label`: `TEXTOS.estados.sinDato` (constante, vale «Sin dato») |
| **Regla (ESLint)** | `JSXText[value=/^\\s*(Sin dato\|s\\/d)\\s*$/]`; `Literal[value=/^(Sin dato\|s\\/d)$/]`; `TemplateElement[value.raw=/(^\|[^\\p{L}])(Sin dato\|s\\/d)([^\\p{L}]\|$)/u]`. Excepciones por `files` en la config: `src/textos/**`, `src/ui/SinDato.tsx`, `src/formato/**` (el CSV «s/d» interno), `**/*.test.*`, `src/motor/**` |
| **e2e** | `sindato.spec.ts`: en cada pantalla del recorrido, todo nodo de texto exactamente igual a «Sin dato» está dentro de `[data-sin-dato]`, y todos los `[data-sin-dato]` comparten `font-weight` y `color` computados (C4 de G26, ahora en todas las pantallas). Ningún texto visible es «s/d» |

## DS9 · Un solo diccionario de etiquetas

| | |
|---|---|
| **Hoy** | `textos/etiquetas.ts` (`ETIQUETA_CLASE`) es el canónico y tiene prueba de paridad con Python. **Pero hay copias que dicen otra cosa**: `motor/planes.ts` (`NOMBRES_CLASES`: `pesos` → «Letras y bonos CER», `liquidez` → «Liquidez en pesos», `refugio` → «Refugio»), `motor/decisionPlazo.ts` (`NOMBRES`: `pesos` → «Pesos», `refugio` → «Refugio»), `motor/asignacion.ts` (`CLASES_CARTERA`), `pantallas/observatorio/EstudioEconomico.tsx:~50` (`CLASES`) y un segundo `pantallas/observatorio/etiquetas.ts` |
| **Consecuencia visible** | La misma clase se llama «Pesos», «Letras y bonos CER» o «Liquidez en pesos» según la pantalla. En «Planes» se ve distinto que en «Decidir hoy» |
| **Decisión de redacción** | Una clase tiene **un nombre corto** (el de `etiquetas.ts`: `pesos` «Pesos», `refugio` «Refugio (oro)», `liquidez` «Liquidez») y **una descripción larga** opcional para el globo: `pesos` → «Letras y bonos CER en pesos», `liquidez` → «Liquidez en pesos». Se suma `descripcionClase(clave)` en el mismo archivo. Nunca dos nombres cortos |
| **Qué se hace** | Los cuatro archivos importan `etiquetaClase`/`descripcionClase` de `textos/etiquetas.ts`; `motor/` sigue exportando **claves** y nunca etiquetas. Los textos de «Efectos» (`EFECTOS`) pasan al mismo archivo (`ETIQUETA_EFECTO`) |
| **Riesgo** | Si algún vector de paridad compara una etiqueta del motor, el cambio lo rompe. Antes de tocar, `grep` de «Letras y bonos CER» en `codigo/tests` y en `vectores/`; si aparece, la etiqueta queda en el motor solo para ese caso y el UI no la usa |
| **Regla (prueba)** | `pruebas/reglas/diccionarioUnico.test.ts`: recorre `src/**/*.{ts,tsx}` (menos `textos/etiquetas.ts`, tests y `api/esquema.d.ts`); falla si un archivo contiene 3 o más propiedades distintas de la forma `(mercado_amplio\|tecnologia_ia\|energia\|refugio\|bonos_usd\|acciones_ar\|cripto\|dolares\|pesos\|liquidez)\\s*:\\s*"[^"]+"` (un mapa de clase → texto). Los mapas de números (`Bienvenida.tsx`, `Proyecciones.tsx`) no coinciden |
| **Regla (ESLint)** | `Property[key.name=/^(mercado_amplio\|tecnologia_ia\|bonos_usd\|acciones_ar)$/][value.type='Literal'][value.value=/[A-Za-zÁ-ú]{3}/]` con la excepción de `etiquetas.ts` |
| **e2e** | `etiquetas.spec.ts`: el texto de la clase `pesos` en «Reparto por clase», «Qué comprar ahora» y «Planes» es idéntico |

## DS10 · Gráficos con crosshair y «Ver como tabla»

| | |
|---|---|
| **Hoy** | `GraficoLineas` tiene crosshair (puntero + ← → + lectura en `role="status"`). `GraficoAbanico`, `GraficoBarras` y `GraficoDispersion` **no**. «Ver como tabla» ya está en `MarcoGrafico` y lo usan los cuatro y `Seguimiento` y `GraficoDesvioDivergente`. Hay SVG propios: `Seguimiento.tsx` (dispersión a mano, sin crosshair), `cartera/GraficoDesvioDivergente.tsx` (sin crosshair) y `dominio/KpiCard.tsx` (sparkline decorativo con `--positivo`/`--negativo`) |
| **Contrato** | Todo gráfico: (1) vive dentro de `MarcoGrafico` (con «Ver como tabla» y descarga CSV); (2) es **un** elemento enfocable (`tabIndex=0`, `role="img"` con nombre y descripción); (3) con `←` / `→` mueve el cursor entre puntos, `Home` / `End` van a los extremos, `Esc` lo oculta; (4) con el puntero, el crosshair sigue al mouse; (5) la lectura es **texto** en un `role="status"` («Mar 2026: Plan +1,2%; Inflación +0,9%») y el cursor es una línea vertical (u horizontal en barras) más el punto resaltado: nunca solo color; (6) sin movimiento con `prefers-reduced-motion` |
| **Cómo** | Un hook `graficos/useCursorGrafico.ts` (`puntos: { clave: string; etiqueta: string; x: number }[]` → `{ indice, propsDelElemento, texto }`) que sale de `GraficoLineas` y lo reusan los otros cuatro. Los gráficos de barras y dispersión mueven el cursor por barra o por punto, en el orden de la tabla |
| **Archivos** | `graficos/useCursorGrafico.ts` (nuevo), `GraficoLineas.tsx` (lo adopta), `GraficoAbanico.tsx`, `GraficoBarras.tsx`, `GraficoDispersion.tsx`, `pantallas/Seguimiento.tsx` (borra el SVG: usa `GraficoDispersion`), `pantallas/cartera/GraficoDesvioDivergente.tsx` (pasa a `graficos/` como variante de `GraficoBarras` con `divergente`), `dominio/KpiCard.tsx` (el sparkline usa `Chispa`; sin `--positivo`/`--negativo`: la dirección la da la flecha ↗ ↘ del texto) |
| **Regla (ESLint)** | `JSXOpeningElement[name.name='svg']` con mensaje «Todo gráfico vive en `src/graficos/` y usa `MarcoGrafico`». Excepciones por `files`: `src/graficos/**`, `src/ui/Icono.tsx`. Hoy falla en `Seguimiento`, `GraficoDesvioDivergente` y `KpiCard` |
| **Regla (prueba)** | `pruebas/reglas/graficos.test.tsx`: para cada `Grafico*` exportado de `graficos/index.ts` (la lista sale del propio `index.ts`): renderiza con datos de ejemplo, verifica que está dentro de una sección con un botón «Ver como tabla», que hay exactamente un elemento con `tabindex="0"` y `role="img"`, que `ArrowRight` produce un `role="status"` no vacío y que existe `[data-cursor]` visible; que `Home`/`End`/`Esc` funcionan. Un gráfico nuevo no exportado desde `index.ts` falla otra prueba que compara `readdir('graficos')` con los exports |
| **e2e** | `graficos.spec.ts`: recorre «Planes», «Proyecciones», «Seguimiento», «Mi cartera», «Mercados → Bonos» y el muestrario; por cada `svg[role="img"]` fuera de `[data-chispa]`: foco + `ArrowRight` + comprobar que el `status` cambió, y `hover` + que `[data-cursor]` se mueve; y que su sección tiene «Ver como tabla» |
| **Colores** | Las series ya validadas (`validar_paleta.py` V8). Sin cambios |

## DS11 · Fuentes

No se reabre: sigue **pendiente de la persona** (V5-145, G26 4.1). El criterio F4 de G26 cubre el respaldo.

## DS12 · Métricas traducidas

| | |
|---|---|
| **Queda** | Los textos de «Decidir hoy» ya están traducidos (G24). Falta lo que quedó afuera: `textos/metricas.ts` (globos con «CVaR 95 %», «VaR 95 %», «Percentiles 10 y 90», «Duración modificada», «Spread vs. curva UST», «ex ante»), `ResumenRiesgo.tsx:64` («CVaR 95%»), `GraficoAbanico.tsx:83-84` («Banda central (P25–P75)», «Banda amplia (P10–P90)»), `TarjetaPropuesta.tsx:197` («rinde esperado … peor caso»), el comparador de `Planes.tsx` («Esperado», «Banda») |
| **Regla de redacción** | Toda métrica dice **moneda y plazo** y se lee sin saber estadística: «Rinde +2,5% por encima de la inflación a 12 meses», no «Esperado: 2,5%». Si un término técnico es inevitable (TIR, duración), se muestra la palabra común y el término va en `TerminoGlosario` (`ui/TerminoGlosario.tsx`) |
| **Traducciones** (a `textos/metricas.ts`) | «CVaR 95 %» → «Promedio de los peores escenarios (el 5% más malo)». «VaR 95 %» → «Pérdida que no se supera en 19 de cada 20 escenarios». «Percentiles 10 y 90» → «Rango de 8 de cada 10 escenarios». «Banda central (P25–P75)» → «La mitad de los escenarios cae acá». «Banda amplia (P10–P90)» → «8 de cada 10 escenarios caen acá». «Duración modificada» → «Sensibilidad a la tasa». «Spread vs. curva UST» → «Diferencia con los bonos de EE. UU.». «Tasa real ex ante» → «Tasa real esperada». «peor caso» → «escenario muy malo». «Esperado: x%» → «Rendimiento real esperado: +x% a N meses» |
| **Regla (prueba)** | `pruebas/reglas/jerga.test.ts`: recorre los **literales de cadena** de `src/textos/**` y `src/**/*.tsx` (sin tests) y falla si contiene `\\b(CVaR\|VaR\|P(10\|25\|50\|75\|90)\|percentil(es)?\|ex ante\|ex post\|peor caso)\\b` o `\\bs\\/d\\b`. Lista blanca en `textos/glosario.ts` (donde sí se explica el término) y `src/motor/**`. Para la regla de moneda y plazo, la prueba del componente de cada tarjeta (`TarjetaMetrica`, `KpiCard`, `Mosaico`) verifica que el texto de contexto contiene un plazo (`/\\d+ (mes\|meses\|años?)\|por (mes\|año)/`) o una moneda (`/pesos\|dólares\|inflación/`) |
| **e2e** | `jerga.spec.ts`: el texto visible de «Decidir hoy», «Planes» y «Proyecciones» no contiene los términos de la lista |

## DS13 · Claves estables

| | |
|---|---|
| **Hoy** | `Math.random()` como clave ya no existe (se quitó). Quedan claves por **índice**: `BandaAvisosDatos.tsx:97`, `IndicadorDatos.tsx:157` (índice + prefijo del texto), `PreguntaleIA.tsx:322`, `SeccionInforme.tsx` (10 sitios), `TarjetaPropuesta.tsx:84` (`objetivo-idx`), `GraficoLineas.tsx:169`, `AsistenteImportarCsv.tsx:272`, `InformeMes.tsx:171`, `EstudioEconomico.tsx:89,136,144,265` y `MarcoGrafico.tsx` (`claveFila(f, filasTabla.indexOf(f))`: índice, y además cuadrático) |
| **Decisión** | Una clave sale del **contenido** o de un id, no de la posición. Para listas de textos que pueden repetirse: `claveDeTexto(items)` (`ui/claves.ts`) devuelve `[texto, ocurrencia]` → `"texto#2"`. Para las filas de tabla: `claveFila` recibe solo la fila |
| **Regla (ESLint)** | Cuatro selectores: `JSXAttribute[name.name='key'] > JSXExpressionContainer > Identifier[name=/^(i\|j\|n\|idx\|index\|indice)$/]`; `JSXAttribute[name.name='key'] TemplateLiteral Identifier[name=/^(i\|j\|idx\|index\|indice)$/]`; `JSXAttribute[name.name='key'] CallExpression[callee.object.name='Math'][callee.property.name='random']`; y global `MemberExpression[object.name='Math'][property.name='random']` («Mismas entradas, mismo resultado: sin azar sin semilla») |
| **Prueba** | `claves.test.ts` de `ui/claves.ts` (duplicados, orden, estabilidad ante reordenamiento) y la prueba de `MarcoGrafico` con filas reordenadas: el DOM conserva los nodos (misma clave) |

## Resumen de reglas nuevas (para `verificar.ps1`)

| Regla | Dónde vive | Cubre |
|---|---|---|
| ESLint: tamaño de letra fuera de escala, `texto-micro` | `eslint.config.mjs` | DS6 |
| ESLint: `leading-[…]`, `top/left/…-[…]` fuera de la grilla | `eslint.config.mjs` | DS7 |
| `grilla.test.ts` (CSS, `style`) y `grilla.spec.ts` (computado) | Vitest, Playwright | DS7 |
| ESLint: «Sin dato» / «s/d» literales | `eslint.config.mjs` | DS8 |
| `sindato.spec.ts` | Playwright | DS8 |
| `diccionarioUnico.test.ts` + ESLint de mapas de clases | Vitest, ESLint | DS9 |
| ESLint: `<svg>` fuera de `graficos/` | `eslint.config.mjs` | DS10 |
| `graficos.test.tsx`, `graficos.spec.ts` | Vitest, Playwright | DS10 |
| `jerga.test.ts`, `jerga.spec.ts` | Vitest, Playwright | DS12 |
| ESLint: claves por índice y `Math.random` | `eslint.config.mjs` | DS13 |
| V10 con `data-superficie` y `baseline_cajas.json` en cero | `validar_paleta.py`, `cajas.spec.ts` | Cajas anidadas |

---

# PARTE 4 · Otras pantallas con cajas anidadas y objeciones pendientes

## 4.1 Cajas anidadas asignadas a G27 (inventario de §3.4 de G26, revisado contra el código de hoy)

Regla: la de G26 3.3 (una superficie por sección; adentro, espacio, divisor o un `Hundido` único). Las **primitivas** que ya
resuelve G26 (`Tabla incrustada`, `Alerta`, `Hundido`, `Boton`) se usan; no se inventan cajas nuevas. Un control (botón, campo, chip
accionable) que hoy se dibuja con `rounded border bg-*` a mano pasa a su primitiva de `ui/`.

| Archivo y línea | Qué hay | Qué pasa |
|---|---|---|
| `pantallas/Cartera.tsx:268` | Panel de 6 campos con `border bg-hundido` dentro de una `Tarjeta` | Se quita la caja: los 6 campos van en una grilla con `border-t pt-4` arriba |
| `pantallas/cartera/AsistenteImportarCsv.tsx:159` y `:172` | Bloque hundido con un `<select>`/input con otro borde y fondo adentro | El bloque queda sin borde (`Hundido`); el campo pasa a `Selector` de `ui/` |
| `pantallas/PanelGenerarInforme.tsx:266` y `:302` | Dos `bg-hundido border` dentro de un panel lateral | Un solo `Hundido` (la vista previa de costos); el otro pasa a divisor |
| `pantallas/decidir/PasoPropuestas.tsx:104`, `PasoResultado.tsx:63` | Marco del grupo «no aplicables»; pie de aprobación | **Se resuelven en 1.9** (el archivo se borra) |
| `pantallas/Observatorio.tsx:79` y `:185` | `li`/bloque con `border` (79) y bloque hundido con acciones (185) dentro de `Tarjeta` | Divisor y espacio; el de 185 pasa a `Hundido` |
| `pantallas/Observatorio.tsx:375` | Píldora clicable con borde y fondo | Es un control: `Boton secundario sm` |
| `pantallas/Registros.tsx:127` y `:160` | Filtro y filas con `border bg-superficie` (127 usa **`bg-fondo`, token que no existe**) y filas del registro | Las filas pasan a `divide-y`; el filtro a `Selector`/`Campo`; `bg-fondo` → el token correcto (V6 de G26 lo detecta) |
| `pantallas/Actividad.tsx:90` | Cada actividad es un botón con borde y fondo | `Boton` fantasma de ancho completo con divisor entre filas |
| `pantallas/observatorio/EstudioEconomico.tsx:89` y `:232` | `li` con `border rounded p-3` sin fondo dentro de `Tarjeta` | Divisores |
| `pantallas/sistema/IaTab.tsx:320` | Fila con `border` dentro de una `Tarjeta` | Divisor |
| `pantallas/cartera/LoteOrdenes.tsx:158` | Campo con **`bg-superficie-2`** (token que no existe; lo corrige G26 como `bg-hundido`) | Pasa a `CampoMonto`/`Campo` de `ui/` (el campo propio se va) |
| `dominio/TarjetaPropuesta.tsx:168` | Botones de evidencia con caja propia | Se resuelve en 1.10 (`Boton`) |

Para este inventario, `V10` ya tiene que contar con `data-superficie` además del patrón de clases (ZR10): las dos cosas, porque
el patrón no ve las cajas hechas con `Tarjeta` dentro de `Tarjeta`. Con una prueba de ejecución se descubren las que el
patrón no ve: `cajas.spec.ts` recorre las ocho pantallas del visual y falla con cualquier anidamiento. **Pantallas donde
se espera encontrar anidamientos «ocultos» y que hay que mirar con esa prueba:** `Observatorio.tsx` (11 `Tarjeta`), `Cartera.tsx`
(7), `EstudioEconomico.tsx` (7), `IaTab.tsx` (5), `Bienvenida.tsx` (5), `ActualizacionesDatosTab.tsx` (4), `Planes.tsx` (4).

Objetivo al cerrar G27: `scripts/baseline_cajas.json` en cero fuera de la lista estructural (G26 3.4) y `cajas.spec.ts` en verde.

## 4.2 Objeciones de UX que quedaron en V5-127

Estado según lo que leí en el código (G26 todavía sin unir). Todas dependen de G26 salvo la última, que es de esta etapa.

| Objeción de V5-127 | De mi revisión de G24 | Dónde se resuelve | Qué verifica G27 |
|---|---|---|---|
| «Reservar dos líneas de etiqueta en todas las tarjetas» | N.º 1 | G26 (`min-h-8` y `line-clamp-2` en `TarjetaMetrica`) | ZR4: la `top` de las seis cifras es idéntica a 1280 y 1024 |
| «Motivos de “Comparar brokers” sin jerga» | N.º 2 | G26 (`motivoVisible`) | ZR5: el motivo no contiene «catálogo» ni «cedear» ni empieza con el nombre del broker |
| «“Sin dato” con el mismo peso en toda la tabla» | N.º 4 | G26 (`SinDato`) | DS8 lo extiende a todas las pantallas |
| «Franja en blanco en “Qué comprar ahora”» | N.º 6 | G26 (`Tabla`: la barra de filtro solo si hay contenido) | ZR6 |
| «El multiselector y las casillas de Configuración eligen lo mismo» | N.º 7 | G26 («Tus brokers»: tarjetas sin casilla) | En `sistema-perfil`: un solo control de selección (N7 de G26) |
| «Avatar “I(” de IEB y “estandar” sin tilde» | N.º 8 | G26 (`Monograma`, `etiquetaPlan`) | N8 de G26 |
| «Secciones del muestrario §5.8» | N.º 9 | Hecho en G24; G26 las revisa | E11 (Parte 5, ZM) |
| «Tres zonas de Decidir hoy» | N.º 5 | **G27 (esta spec)** | Parte 5 |

Si al abrir G27 alguna de las de G26 sigue abierta, se anota como **no cumplida de G26**, no se arrastra a G27 en silencio.
Lo que queda para G25 del Economista (N1, N5 a N8, OG-8 a OG-14) no es de UX y no entra acá, salvo **dos que son de texto en esta
pantalla** y que hay que mirar: «OG-8» (el aviso de primer tramo por volumen) y «OG-13» (edad del paquete): el aviso de tarifa
vieja ya está en la procedencia (2.2, «hace N días»); el aviso de tramos se queda en el detalle de la tarjeta de costo.

---

# PARTE 5 · Criterios verificables y capturas

Todo se comprueba con Playwright (servidor sembrado, el mismo de `visual.spec.ts`), en **claro y oscuro**, a **1280×820**,
**1024×680 (menú plegado)**, **1024×680 con el menú expandido** y **640×800** (zoom del 200 %). Un spec nuevo, `decidir_zonas.spec.ts`,
guarda las pruebas. Cada fila dice cómo.

## 5.1 Zona 1 · Barra

| Id | Criterio | Cómo |
|---|---|---|
| G0 | G26 está unida a `main` y V1 a V12 de `validar_paleta.py` pasan antes de empezar | `git log`, comando |
| ZB1 | Con `scrollY = 900`, `barra.getBoundingClientRect().top === 48` (±0) y `bottom <= 112`; ningún ancestro de la barra tiene `overflow` distinto de `visible` | `getBoundingClientRect`, recorrido de ancestros |
| ZB2 | A 1280×820 y a 1024×680 (menú plegado) los controles de la barra están en **una sola fila**: la `top` de los cuatro controles es la misma (±1); la altura de la barra es 64 (±0) | `getBoundingClientRect` |
| ZB3 | Las etiquetas «Brokers», «Aporte (ARS)», «Objetivo» y «Riesgo» son texto visible y nombre accesible de su control (`getByLabel`) | Prueba de rol |
| ZB4 | Con el menú expandido a 1024 (centro 744), la barra mide 48 y muestra el texto de resumen y «Cambiar»; «Cambiar» abre un diálogo con los 5 controles y el multiselector funciona adentro | Captura + prueba |
| ZB5 | Al tabular por la zona 2 con la barra pegada, el elemento enfocado cumple `getBoundingClientRect().top >= barra.bottom` en cada Tab (≥ 40 Tab seguidos) | Bucle de `Tab` |
| ZB6 | `Más opciones (1)` aparece cuando el aporte inteligente está activo; el estado deshabilitado con motivo se anuncia | Prueba |
| ZB7 | Teclado: Brokers (Enter abre, Esc cierra y vuelve), Aporte (Enter confirma), Objetivo y Riesgo (una parada de Tab, flechas cambian), Más opciones (Enter abre) | Prueba de teclado |
| ZB8 | Cambiar el objetivo a «3 meses» muestra «Riesgo» sin que la barra cambie de alto ni los demás controles de posición (±0) | `getBoundingClientRect` antes y después |

## 5.2 Zona 2 · Resultado

| Id | Criterio | Cómo |
|---|---|---|
| ZR1 | **A 1024×680 (menú plegado) la fila de seis resultados está entera en la primera pantalla:** `fila.bottom <= 664` con `scrollY = 0`, y las seis cifras tienen `IntersectionRatio = 1` | `getBoundingClientRect`, `IntersectionObserver` |
| ZR2 | A 1280×820, la fila está entera y su `bottom <= 580`; el reparto ya se ve a la vista | idem |
| ZR3 | A 1280×820 la columna del centro mide 640 (±8) y la de la IA 320 (±0), con 24 de espacio; a 1024 no hay columna de IA | `getBoundingClientRect` |
| ZR4 | La `top` de las seis cifras de la fila es idéntica (±0), y también a 1280 y a 1024 | `getBoundingClientRect` |
| ZR5 | «Comparar brokers»: ningún motivo empieza con el nombre del broker ni contiene «catálogo» ni «cedear» | Texto del DOM |
| ZR6 | «Qué comprar ahora»: del título al primer encabezado ≤ 16 px; ningún `svg` visible en encabezados sin orden activo en reposo | `getBoundingClientRect` |
| ZR7 | Sin huecos: la separación vertical entre bloques consecutivos de la zona 2 es 16 (±2) salvo la línea de contexto (8) | `getBoundingClientRect` |
| ZR8 | **Ninguna cifra partida a 1024×680:** todo `[data-cifra]`, todo `td[data-numerico]` y las seis cifras de la fila cumplen `getClientRects().length === 1` y `scrollWidth <= clientWidth`; la altura de cada elemento ≤ 1,5 × su `line-height`. Se corre con aporte de 500.000 **y** de 999.999.999 (G24 N-C1) | Recorrido de DOM |
| ZR9 | Esqueleto de carga: la `top` de la fila cambia ≤ 8 px entre el esqueleto y los datos; la barra no cambia de alto | Captura de las dos fases |
| ZR10 | Ningún `[data-superficie]` tiene otro `[data-superficie]` como ancestro (excepción: un `hundido` dentro de `tarjeta` o `panel`, nunca dentro de otro `hundido`) | Recorrido de DOM sobre las 8 pantallas del visual y el muestrario |
| ZR11 | El pie de aprobación no tiene borde ni fondo propios (`border-top` sí) | `getComputedStyle` |
| ZR12 | «Mi plan» no está sobre la barra; aparece al final de la zona 2 como una fila de alto ≤ 56 por plan; con 3 planes, 2 filas y «y 1 más» | DOM y `getBoundingClientRect` |

## 5.3 Zona 3 · IA

| Id | Criterio | Cómo |
|---|---|---|
| ZI1 | La línea dice exactamente «Análisis de IA: listo · 8 propuestas, 2 aplicadas · Ver» con 8 propuestas y 2 aplicadas; y las siete variantes de 1.4 con los textos de la Parte 6 | Texto del DOM con fixtures |
| ZI2 | Con el panel acoplado abierto, `aside.top === 128` después de scrollear (±0) y su alto es `100dvh - 144` | `getBoundingClientRect` |
| ZI3 | «Ver» con el panel plegado lo abre y el foco queda en el `h2` «Análisis de IA»; «Cerrar panel de IA» lo pliega y el foco queda en «Ver» | `document.activeElement` |
| ZI4 | La preferencia se recuerda: plegar, recargar, sigue plegado; y no se reabre solo al llegar un análisis nuevo | Prueba con recarga |
| ZI5 | El cuerpo del panel es un `region` con nombre, `tabindex=0` y `scrollable-region-focusable` de axe sin violaciones con 20 propuestas | axe |
| ZI6 | Las dos pestañas están en el DOM; cambiar de pestaña con un trabajo de Preguntale en curso no lo cancela ni pierde su estado | Prueba con SSE simulado |
| ZI7 | Cajón a 1024: «Ver» lo abre, `Esc` lo cierra y el foco vuelve a «Ver»; el panel de evidencia abierto desde adentro devuelve el foco al botón de evidencia | `document.activeElement` |
| ZI8 | Una propuesta aplicada se distingue **sin color**: lleva el chip «Aplicada» con ícono ✓ | Captura con `achromatopsia` y texto del DOM |
| ZI9 | Ningún elemento del panel o la línea tiene `aria-live` salvo el `status` único; al terminar un trabajo, el texto del `status` cambia una sola vez | `MutationObserver` en el test |
| ZI10 | Con el panel acoplado abierto y un trabajo de IA en curso, la tarjeta flotante está minimizada; con el panel plegado, expandida (G24) | Prueba |
| ZI11 | Estados: sin análisis, en curso, listo, con avisos, error del trabajo, error de carga, cancelado, cargando: cada uno tiene captura en el muestrario y su texto exacto | Muestrario (5.5) |

## 5.4 Procedencia, E10 y accesibilidad

| Id | Criterio | Cómo |
|---|---|---|
| PR1 | Toda tarjeta de métrica tiene una línea de procedencia que cumple la expresión de 2.4 | e2e y unidad |
| PR2 | «cálculo propio» no lleva fecha; las fuentes externas sí; sin dato dice «sin dato» | Unidad |
| DS-reglas | Las reglas de la tabla «Resumen de reglas nuevas» están y fallan con un caso a propósito (cada una tiene una prueba negativa: un archivo temporal que la rompe) | `pruebas/reglas/*.test.ts` |
| A1 | **axe sin violaciones** (etiquetas `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`, `best-practice`) en claro y oscuro, a los cuatro tamaños, en estos estados de «Decidir hoy»: normal con panel acoplado abierto; panel plegado; cajón abierto; popover «Más opciones» abierto; popover de detalle abierto; MultiSelector abierto; estado de error de IA; sin análisis; con el modo resumen y su cajón | `a11y.spec.ts` (se suma la pantalla de Decidir hoy; hoy cubre otras) |
| A2 | Reglas a mirar: `color-contrast`, `landmark-unique`, `region`, `heading-order`, `aria-allowed-attr`, `aria-required-children` (tabs), `scrollable-region-focusable`, `nested-interactive`, `button-name`, `label` | axe |
| A3 | **Contraste:** las cifras principales ≥ 7:1 (Z7 de G26) y todo texto ≥ 4,5:1 (axe); el borde de campo ≥ 3:1 (Z6 de G26) en la barra, dentro del popover y dentro del cajón | `getComputedStyle` y fórmula |
| A4 | **Nada solo por color:** con `Emulation.setEmulatedVisionDeficiency` en `achromatopsia` y `deuteranopia` se leen: estado de la línea de IA, «Aplicada», chips de estado, estados deshabilitados, error del aporte. Cada `[data-estado]` tiene un ícono `svg[aria-hidden]` y texto | Captura y DOM |
| A5 | **Objetivo táctil:** todo control de la barra y del panel mide ≥ 24 × 24 (WCAG 2.5.8); los de la barra, ≥ 28 de alto | `getBoundingClientRect` |
| A6 | **Reflujo:** a 320 px de ancho (zoom del 400 %) no hay desplazamiento horizontal de la página (excepto el de las tablas con su región) | `scrollWidth <= clientWidth` |
| A7 | **Movimiento:** con `prefers-reduced-motion: reduce`, `animation-name` es `none` en el spinner de la línea y en el panel; no hay transiciones de layout | `getComputedStyle` |
| A8 | **Modo de contraste forzado** (`forced-colors: active`): la barra, el panel y las tarjetas tienen límite visible (el borde transparente se ve) | Captura con `forcedColors` |
| A9 | **Foco no oscurecido y orden:** el orden de Tab es el de 1.7 (se compara la lista de nombres accesibles de los primeros 30 Tab con la lista esperada) | Bucle de `Tab` |

## 5.5 Muestrario (E11)

Se suman al muestrario (modo depuración), después de las de G26: **Barra de decisión** (línea, resumen, cargando, error de brokers,
aporte inválido, «Más opciones» abierto, pegada), **Panel de IA** (los ocho estados de la línea; panel acoplado con propuestas,
pestaña Preguntale, sin análisis, error de carga; cajón), **Franja de Mi plan** (uno, dos, tres planes), **Procedencia** (las cuatro
formas de 2.1 y una larga que corta con puntos), **Gráficos con cursor** (los cuatro con el cursor forzado) y **SinDato** en los tres
tamaños. Cada estado con un atributo `data-forzar-estado` como en G26 5.7.

## 5.6 Capturas que cambian (y las que no)

`visual.spec.ts` compara con `maxDiffPixelRatio: 0.01`. Se regeneran **a propósito** en un commit aparte («Capturas regeneradas a
propósito (G27)»), después de pasar axe y las reglas, y yo las reviso contra 5.1 a 5.4.

| Capturas | Cantidad | Qué cambia |
|---|---|---|
| `este-mes-1280x820-{claro,oscuro}` | 2 | Todo: tres zonas, panel acoplado a la derecha, barra, sin «Paso 1/2/3», franja de Mi plan al pie |
| `este-mes-1024x680-{claro,oscuro}` | 2 | Barra en una fila; fila de resultados en la primera pantalla; panel como línea |
| `planes-1280x820-*`, `planes-1024x680-*` | 4 | DS9 (clases con el nombre canónico: «Pesos» en lugar de «Letras y bonos CER», «Liquidez» en lugar de «Liquidez en pesos»), DS8 y DS12 (textos del comparador) |
| `proyecciones-1280x820-*` | 2 | DS12 (leyenda del abanico: «La mitad de los escenarios cae acá») y cursor (no se ve en estático) |
| `estrategias-1280x820-*` | 2 | DS9 si usa el mapa de efectos o de clases (probable: «Favorece», «Perjudica» pasan al diccionario común; solo cambia si el texto difiere) |
| `bonos-1280x820-*` | 2 | DS8 si hay «Sin dato» de ley (posible) |
| `observatorio-*` (pestañas) | 7 | Cajas anidadas del Observatorio (4.1) y `EstudioEconomico` si aparece en «Visión» |
| `sistema-perfil-*`, `sistema-ia-*` | 6 | Cajas de `IaTab` y de la actualización (4.1); procedencia de KPI de `PresupuestoIA` (Parte 2) |
| Capturas **nuevas** (se suman) | 10 | `decidir-barra-pegada-1280x820-{claro,oscuro}` (scroll 900), `decidir-panel-plegado-1280x820-claro`, `decidir-cajon-1024x680-{claro,oscuro}`, `decidir-resumen-1024x680-menu-expandido-claro`, `decidir-mas-opciones-claro`, `decidir-ia-sin-analisis-claro`, `decidir-ia-en-curso-claro`, `decidir-ia-error-claro` |
| `capturas_e9/muestrario_{claro,oscuro}.png` | 2 | Secciones nuevas (5.5) |
| Capturas del README (`CAPTURAS_README=1 …--project=readme`) | todas | De G28, no de esta etapa |
| No cambian | | `observatorio-hoy/vision/escenarios/historial` solo si no tienen cajas anidadas a quitar (se revisa; si cambian más de lo esperado, es un error) |

Total de capturas a revisar: 8 (decidir) + 22 que pueden cambiar poco + 10 nuevas + 2 del muestrario.

---

# PARTE 6 · Textos literales (voseo)

Archivo nuevo `interfaz/src/textos/decidirZonas.ts`, y se cuelga de `TEXTOS.decidir.zonas` en `textos/index.ts`.
Los montos y porcentajes llegan formateados con `formato/`: acá no se arma ningún número a mano.

```ts
/** Textos de «Decidir hoy» en tres zonas (G27 E7). Voseo, frases cortas. */

const propuestas = (n: number) => (n === 0 ? "sin propuestas" : n === 1 ? "1 propuesta" : `${n} propuestas`);
const aplicadas = (n: number) => (n === 0 ? "ninguna aplicada" : n === 1 ? "1 aplicada" : `${n} aplicadas`);

export const TEXTOS_ZONAS = {
  barra: {
    region: "Tu decisión",
    brokers: "Brokers",
    aporte: "Aporte (ARS)",
    objetivo: "Objetivo",
    riesgo: "Riesgo",
    objetivoLargo: "Largo plazo",
    objetivo6m: "6 meses",
    objetivo3m: "3 meses",
    riesgoPrudente: "Prudente",
    riesgoAlto: "Más riesgo",
    masOpciones: "Más opciones",
    masOpcionesActivas: (n: number) => `Más opciones (${n})`,
    masOpcionesTitulo: "Más opciones",
    cambiar: "Cambiar",
    cajonTitulo: "Tu decisión",
    cajonListo: "Listo",
    resumen: (brokers: string, aporte: string, objetivo: string, riesgo: string | null) =>
      [brokers, aporte, objetivo, riesgo].filter(Boolean).join(" · "),
    brokersResumen: (nombres: readonly string[]) =>
      nombres.length <= 2 ? nombres.join(", ") : `${nombres[0]}, ${nombres[1]} y ${nombres.length - 2} más`,
    todosLosBrokers: "Todos los brokers",
    aporteInvalido: "Ingresá un aporte mayor que cero.",
    tenerEnCuenta: "Tener en cuenta lo que ya tengo",
    sinTenencias: "Cargá tus tenencias en Mi cartera.",
  },
  resultado: {
    region: "Resultado",
    contexto: (aporte: string, plazo: string, riesgo: string | null) =>
      riesgo
        ? `Resultado para ${aporte} a ${plazo}, con riesgo ${riesgo}.`
        : `Resultado para ${aporte} a ${plazo}.`,
    contextoLargo: (aporte: string) =>
      `Resultado para ${aporte} a largo plazo. Sigue tu asignación estratégica: el nivel de riesgo no cambia nada acá.`,
    plazoMeses: (n: 3 | 6) => `${n} meses`,
    pieResumen: (aplicadasN: number, total: number, objetivo: string) =>
      `${aplicadasN} de ${total} propuestas aplicadas · ${objetivo}`,
    pasarAOrdenesMotivo: "Aprobá esta compra primero para armar el lote manual.",
    lecturaTitulo: "Lectura de la IA",
    lecturaMostrar: (n: number) => `Mostrar la lectura completa (${n} secciones)`,
    lecturaOcultar: "Ocultar la lectura",
  },
  ia: {
    region: "Análisis de IA",
    prefijo: "Análisis de IA",
    ver: "Ver",
    verNombre: "Ver el análisis de IA",
    cerrarPanel: "Cerrar panel de IA",
    cajonDescripcion: "Propuestas y consultas sobre esta corrida",
    sinAnalisis: "sin análisis · Las compras salen solo de las reglas.",
    enCurso: (paso: number, total: number, pct: string, eta?: string) =>
      `en curso · paso ${paso} de ${total} · ${pct}${eta ? ` · ${eta}` : ""}`,
    listo: (n: number, a: number) => `listo · ${propuestas(n)}${n > 0 ? `, ${aplicadas(a)}` : ""}`,
    listoConAvisos: (detalle: string) => `listo con avisos · ${detalle}`,
    avisoSeccionesFallidas: (n: number) => (n === 1 ? "1 sección sin redactar" : `${n} secciones sin redactar`),
    avisoRevisor: "el revisor tiene observaciones",
    error: "no se pudo completar",
    errorCarga: "no pudimos cargar las propuestas",
    cancelado: "cancelado",
    cargando: "cargando…",
    pedir: "Pedir análisis",
    pedirDeNuevo: "Pedir de nuevo",
    reintentar: "Reintentar",
    anuncioEnCurso: "Análisis de IA: en curso.",
    anuncioListo: (n: number) => `Análisis de IA: listo, ${propuestas(n)}.`,
    anuncioError: "Análisis de IA: no se pudo completar.",
    avanceNombre: "Avance del análisis de IA",
    tabPropuestas: (n: number) => `Propuestas (${n})`,
    tabPreguntale: "Preguntale",
    pasosTitulo: "Pasos del análisis",
    pasosResumen: (hechos: number, total: number, duracion: string) => `${hechos} de ${total} listos · ${duracion}`,
    leerAnalisisCompleto: "Leer el análisis completo",
    vacioTitulo: "Todavía no hay análisis de IA",
    vacioDesc:
      "Las compras salen solo de las reglas. Si pedís un análisis, sumamos propuestas que podés aplicar o ignorar.",
    vacioAccion: "Pedir análisis con IA",
    errorCargaTitulo: "No pudimos cargar las propuestas",
    errorCargaDesc: "Revisá la conexión y probá de nuevo.",
    cargandoPropuestas: "Cargando propuestas…",
    aplicada: "Aplicada",
    noAplicables: (n: number) => (n === 1 ? "1 propuesta que no se puede aplicar" : `${n} propuestas que no se pueden aplicar`),
    impacto: (esperadoPp: string, cvarPp: string) =>
      `Con esto, el rendimiento real esperado cambia ${esperadoPp} y el escenario muy malo, ${cvarPp}.`,
    impactoSinDato: "Sin dato del impacto.",
    topeYMotor: (proveedor: string, costo: string) => `IA: ${proveedor} · ${costo}`,
    preguntaleSubtitulo: "Consultá escenarios en porcentajes sin volver a bajar datos.",
  },
  miPlan: {
    region: "Mi plan",
    fila: (perfil: string, horizonte: number, desde: string) => `Mi plan · ${perfil}, ${horizonte} meses · desde el ${desde}`,
    acumulado: (valor: string) => `${valor} sobre la inflación.`,
    ganados: (g: number, t: number) =>
      t === 0
        ? "Todavía no terminó ningún mes."
        : `Le ganaste a la inflación ${g} de ${t} ${t === 1 ? "mes" : "meses"}.`,
    verSeguimiento: "Ver seguimiento",
    verSeguimientoNombre: "Ver seguimiento de Mi plan",
    masPlanes: (n: number) => `y ${n} más en Seguimiento`,
  },
  procedencia: {
    calculoPropio: "cálculo propio",
    cargadoPorVos: "cargado por vos",
    sinDato: "sin dato",
    tarifarioDe: (broker: string) => `tarifario de ${broker}`,
    haceDias: (n: number) => `hace ${n} días`,
    orientativo: "orientativo",
    supuesto: "supuesto",
    prefijoLector: "Fuente: ",
  },
} as const;
```

Textos que se **modifican** en `textos/index.ts` / `decidirMetricas.ts` / `decidirProcedencia.ts`:

| Clave | Antes | Después |
|---|---|---|
| `decidir.metricas.procedenciaCalculo` | «Cálculo propio · 19 dic» | «cálculo propio» |
| `procedenciaTarifario` | «Tarifario de IOL · 19 dic» | «tarifario de IOL · 19 dic» |
| `procedenciaPropia` | «Cargado por vos» | «cargado por vos» |
| `procedenciaSinTarifa`, `procedenciaSinDato` | «Sin tarifa», «Procedencia: sin dato» | «sin dato» |
| `decidir.montoLabel` | «Aporte a invertir (ARS)» | «Aporte (ARS)» (la etiqueta larga queda en el globo y en `aria-description`) |
| `decidir.objetivoLargo/6m/3m` (barra) | «Crecer a largo plazo», «Rendir en 6 meses», «Rendir en 3 meses» | «Largo plazo», «6 meses», «3 meses» **en la barra**; las frases largas se conservan para el diálogo y el resumen de aprobación |
| `decidir.paso1Titulo`, `paso2Titulo`, `paso3Titulo` | «1. …», «2. …», «3. …» | Se retiran (los reemplazan `barra.region`, `resultado.region`, `ia.region`) |
| `textos.estados.sinDato` | «s/d» / «Sin dato» | «Sin dato» (G26) |
| `TarjetaPropuesta` impacto | «Impacto estimado: rinde esperado +0,3 pp · peor caso −0,1 pp» | `ia.impacto(...)` |
| Glosario (DS12) | «CVaR 95 %», «VaR 95 %», «Percentiles 10 y 90» | Ver DS12 |

---

# PARTE 7 · Decisiones, objeciones y riesgos

## 7.1 Decisiones que tomé

1. **D1 · Las etiquetas de la barra son visibles y la barra mide 64.** Cuesta 16 px de alto pero cumple 3.3.2 y la persona sabe qué
   es cada campo al volver a mirar. La alternativa (sin etiquetas) obliga a leer placeholders que desaparecen al escribir.
2. **D2 · Modo resumen por debajo de 840 px, no «dos filas».** Dos filas serían 120 px pegados arriba de una pantalla de 680 de alto:
   casi un cuarto de la pantalla. El costo es un clic más en una ventana angosta.
3. **D3 · «cálculo propio» sin fecha.** Sigue lo que pediste y evita que las capturas cambien con el día. El costo: la
   tarjeta no dice la edad de los datos; eso lo dicen el encabezado y el aviso de «paquete viejo». Si preferís fecha, es cambiar una
   función.
4. **D4 · El panel de IA es una columna solo a partir de 960 px de contenido.** Con menos, un panel acoplado dejaría el centro
   en 600 px o menos y la tabla de compras se volvería a partir. Para 1024 está resuelto con el cajón.
5. **D5 · El análisis largo (ocho secciones) no está en el panel**: queda como «Lectura de la IA», cerrada, en la zona 2. Es lectura,
   no decisión, y 320 px no alcanzan.
6. **D6 · Las propuestas viven en el panel**, no en el centro. Son lo que la IA aporta y se aplican desde ahí; la línea de estado
   dice cuántas hay y cuántas se aplicaron sin abrir nada.
7. **D7 · Se elimina la excepción de 11 px en ejes de gráficos** (DS6). Todo texto ≥ 12.
8. **D8 · `SinDato` es texto, no chip** (G26) y ahora en todas las pantallas (DS8).
9. **D9 · Una clase tiene un nombre corto y una descripción larga** (DS9): «Pesos» en todas partes; «Letras y bonos CER en pesos» solo
   en el globo.
10. **D10 · `Esc` no pliega el panel acoplado.** Plegar es una acción de diseño de pantalla, no un cierre; un `Esc` accidental
    movería todo el layout.
11. **D11 · Un solo `status` de IA** que habla tres veces (empieza, termina bien, termina mal). Nunca por paso.

## 7.2 Objeciones al diseño (para quien decide)

- **O1. «Qué comprar ahora» queda a ≈ 1.200 px de arriba a 1280.** Es lo que pide el orden de E7 (métricas, reparto, qué comprar).
  Para una persona que entra a comprar, la tabla es lo principal y hay que bajar. Mi propuesta alternativa: mover «Qué comprar
  ahora» **sobre** el reparto (a ≈ 600 px) y dejar el reparto como contexto. No lo hice porque contradice el orden escrito de
  E7; lo dejo para que lo decidas con la pantalla real delante. Es un cambio de orden de dos bloques y no mueve ninguna prueba salvo
  ZR2.
- **O2. Los controles de la barra no entran en 840 px sin sacrificar objetivos táctiles.** Por eso el modo resumen existe. Si querés
  que a 1024 con el menú expandido (744) la barra siga completa, hay que sacar «Riesgo» a «Más opciones» o plegar el menú
  siempre en ventanas de ≤ 1100 (hoy lo hace solo entre 1024 y 1200). Lo primero esconde una variable de decisión central; lo
  segundo es una decisión de `__raiz.tsx` que no tomé.
- **O3. El panel y la tarjeta flotante de progreso se pisan.** Resuelto con «minimizada» (1.4). Es un parche a una duplicación:
  el trabajo de IA se ve en dos lugares. La solución de fondo es que `TarjetaProgreso` no se muestre para el trabajo de IA mientras
  Decidir hoy esté abierta. Eso cambia G24 y lo dejo como pregunta.
- **O4. «Aplicadas» cuenta casillas, no propuestas guardadas.** Si la persona recarga, la selección se pierde (hoy se pierde también).
  La línea de estado lo hace más visible. No lo arreglo acá; si preocupa, la persistencia de la selección es de G23.
- **O5. El cierre de DS9 puede mover el motor.** Si las etiquetas viajan en vectores de paridad, hay que ajustar los vectores (con
  `--actualizar-golden` autorizado). Lo anoté como riesgo y como paso previo de verificación.

## 7.3 Riesgos

| Riesgo | Efecto | Cómo se atiende |
|---|---|---|
| Barra pegada + `overflow` en algún ancestro | La barra deja de pegarse sin error | ZB1 recorre los ancestros |
| La barra tapa el foco al tabular | Falla WCAG 2.4.11 | `scroll-padding-top` y ZB5 |
| Reflujo de la fila al abrir o plegar el panel | Las cifras saltan | Sin animación de ancho; la fila se adapta por su propio contenedor (G24) |
| `PreguntaleIA` pierde su suscripción al cambiar de pestaña | Se cancela una consulta sin querer | Pestañas montadas siempre (1.4) y ZI6 |
| Popover dentro del cajón (MultiSelector dentro de un diálogo) | Foco atrapado o cierre doble | ZB4 lo prueba; si falla, el multiselector abre como lista en línea en el cajón |
| Pruebas existentes que buscan «1. Brokers, aporte y objetivo», «2. Propuestas de la IA» o `aria-label` de los pasos | Rojo masivo | `DecidirHoyBrokers.test.tsx`, `DecidirHoyPlazo.test.tsx`, `decidirUnidades.test.tsx`, `PreguntaleIA*.test.tsx`, `TarjetaPropuesta.test.tsx`, `TarjetaMiPlan.test.tsx` se **actualizan para buscar por rol y nombre nuevos**, no se aflojan (regla de `AGENTS.md`) |
| Capturas: 22 + 10 nuevas se mueven | Revisión larga | Un solo commit de capturas, después de axe y reglas; yo reviso contra 5.1 a 5.4 y 5.6 |
| Las reglas de ESLint de DS8 y DS13 fallan en muchos sitios a la vez (≈ 45 y ≈ 25) | Una etapa larga | Primero la regla con una lista de archivos con excepción temporal que **solo puede encogerse** (`scripts/baseline_reglas.json`), igual que `baseline_cajas.json`; se cierra en cero al final |
| Inter y JetBrains Mono todavía no están (V5-145) | Inter es más ancha: la barra a 1024 podría pasar de 892 a más de 920 | Medir otra vez cuando lleguen. Hoy el cálculo es con Segoe UI. Si no entra, el segmentado de objetivo pierde `px-2` o «Riesgo» pasa a «Más opciones» (O2). ZB2 lo detecta |
| El orden de E7 deja la tabla de compras abajo | Se siente más lejos | Ver O1 |
| G26 incompleta al empezar | G27 se apoya en componentes que no existen | G0 |

## 7.4 Dependencias que confirma quien desarrolla

1. Que `ui/Popover`, `ui/Pestanas` (Radix Tabs con `forceMount`), `ui/PanelLateral` y `Segmentado` admitan lo que 1.2 y 1.4 piden.
   Si `Pestanas` no soporta `forceMount`, se arma con `hidden` a mano manteniendo `role="tablist"`.
2. Que el `IntersectionObserver` del centinela funcione en jsdom (no existe): en las pruebas de unidad se simula; en e2e es real.
3. Que `ctx`, `analisisQuery`, `propuestasQuery` y `estadoTrabajo` den lo que necesita `useEstadoIA` (cantidad de propuestas, aplicadas,
   secciones con error, paso y total del trabajo, ETA). `EstadoProgresoTrabajo.etapas` y `progresoPonderado` ya traen paso y avance.
4. Que `Procedencia` de cada dato traiga `fuente` y `fecha_dato` (lo trae hoy; los `Mosaico` de Fundamentos usan `procPorDefecto`
   con una fecha del informe, que debería ser la del dato).
5. Que `Link` a `/estrategia?pestana=seguimiento` esté tipado (lo está en `enrutador.tsx`).
6. Que nada del motor Python ni TypeScript cambie: esta etapa es solo de pantalla (los vectores de paridad no se regeneran, salvo
   la excepción de DS9 si hace falta).
