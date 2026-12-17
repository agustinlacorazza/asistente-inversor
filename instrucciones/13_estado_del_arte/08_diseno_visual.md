# 08 · Diseño visual, experiencia, gráficos, iconos y textos

> **Nota de vigencia (v4 / E31):** Para §2 (tokens y elevación), §3 (tipografía y layout), §6 y §7 en la versión 4 actual mandan [`instrucciones/18_rediseno_interfaz/DESIGN_SYSTEM_AND_UX_SPEC.md`](../18_rediseno_interfaz/DESIGN_SYSTEM_AND_UX_SPEC.md) y [`instrucciones/19_v4_estado_del_arte/SPEC_V4_ESTADO_DEL_ARTE.md`](../19_v4_estado_del_arte/SPEC_V4_ESTADO_DEL_ARTE.md) (arquitectura de 5 hubs). Este documento se conserva como referencia histórica de v3.

## 1. Personalidad

**Un instrumento de precisión, sereno.** Inversor tiene que transmitir calma y confianza, no adrenalina. Es más
parecido a un buen resumen bancario con herramientas de análisis modernas que a una plataforma de trading.

| Es | No es |
|---|---|
| Sereno: neutros, un solo color de acento, el color reservado para datos y estados | Un casino: verdes y rojos chillones, parpadeos, confeti, cuentas regresivas |
| Preciso: cifras alineadas, unidades siempre visibles, procedencia a un gesto | Vago: "aprox.", números sin unidad, gráficos sin escala |
| Honesto: dice `s/d`, muestra rangos y cuánto acertaron | Vendedor: promesas, rankings de "mejor inversión", superlativos |
| Claro: una idea principal por pantalla, explicaciones en lenguaje común | Denso por pose: jerga sin explicar, tablas de 20 columnas por defecto |
| Nativo de Windows 11: tipografía del sistema, ventana propia, atajos | Una página web metida en una ventana |

Reglas de estilo: sin degradados en la interfaz (solo en el ícono de la aplicación); sin vidrio esmerilado; sin
sombras pesadas; bordes finos y superficies apenas diferenciadas; mucho aire alrededor de lo importante y
densidad alta solo en tablas.

## 2. Tokens de diseño

Los tokens viven en `interfaz/src/estilos/tokens.css` como variables CSS y se exponen a Tailwind con `@theme`.
Ningún componente usa colores, tamaños o sombras fuera de los tokens (regla de revisión; ESLint marca colores
hexadecimales en archivos `.tsx`).

### 2.1 Color — superficies y texto

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `--plano` | `#f6f7f9` | `#0e0f11` | Fondo de la aplicación |
| `--superficie` | `#ffffff` | `#191919` | Tarjetas, barra lateral, diálogos |
| `--superficie-2` | `#f3f4f6` | `#222325` | Hover, filas alternas, zonas hundidas |
| `--superficie-3` | `#e9ebef` | `#2c2e31` | Presionado, seleccionado neutro |
| `--borde` | `rgba(11,11,11,.09)` | `rgba(255,255,255,.10)` | Bordes de tarjetas y tablas |
| `--borde-fuerte` | `rgba(11,11,11,.18)` | `rgba(255,255,255,.20)` | Campos de formulario |
| `--texto` | `#191919` | `#efefef` | Texto principal |
| `--texto-2` | `#4b5563` | `#b9bec6` | Texto secundario (≥ 7:1 claro) |
| `--texto-3` | `#6b7280` | `#9ca3af` | Texto terciario y marcadores; **mínimo** para cualquier texto (≥ 4,5:1) |
| `--grilla` | `#e7e7e7` | `#303030` | Líneas de grilla de gráficos |
| `--eje` | `#c2c2c2` | `#474747` | Línea base de gráficos |

### 2.2 Color — acento y estados

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `--acento` | `#257de0` | `#338ced` | Foco, selección, indicadores, elementos gráficos grandes |
| `--acento-texto` | `#1b64be` | `#5aa2f0` | Enlaces y texto de acento (≥ 4,5:1) |
| `--acento-fondo` | `rgba(37,125,224,.10)` | `rgba(51,140,237,.18)` | Ítem de menú activo, filas seleccionadas |
| `--primario-fondo` / `--primario-texto` | `#1b64be` / `#ffffff` | `#338ced` / `#0b0c0e` | Botón primario (≥ 4,5:1 en ambos) |
| `--bueno` | `#006c10` | `#53c556` | Texto de variaciones positivas y "aprobada" |
| `--malo` | `#b42d2e` | `#f08080` | Texto de variaciones negativas y errores |
| `--aviso` | `#8a5b00` | `#fbb315` | Texto de avisos |
| `--bueno-fondo` / `--aviso-fondo` / `--critico-fondo` | `rgba(10,172,35,.12)` / `rgba(251,179,21,.16)` / `rgba(220,60,61,.12)` | íd. con `.18` / `.20` / `.18` | Fondos de alertas y chips |
| `--estado-bueno` / `--estado-aviso` / `--estado-serio` / `--estado-critico` | `#0aac23` / `#fbb315` / `#f18a59` / `#dc3c3d` | iguales | Íconos y marcas de estado (siempre con ícono y texto) |

Un color de estado **nunca** transmite significado solo: siempre va con ícono y palabra ("Aprobada",
"Aviso", "Crítico"). Una variación siempre lleva signo (`+3,4%`, `−2,1%`) además del color.

### 2.3 Color — datos (paleta validada)

Paleta categórica de 8 tonos, validada para daltonismo y contraste en claro y oscuro (peor par adyacente con
daltonismo simulado ΔE 11,8 en claro y 10,1 en oscuro; sin daltonismo, ΔE ≥ 20,5). **El orden de los tonos es
parte de la validación: no se reordena ni se cambia un tono sin volver a validar** (ver §8.4).

| Ranura | Claro | Oscuro | Entidad fija (siempre el mismo color) |
|---|---|---|---|
| `--s1` | `#257de0` | `#338ced` | Mercado amplio |
| `--s2` | `#f47230` | `#e76624` | Tecnología e IA |
| `--s3` | `#00b894` | `#00a888` | Energía |
| `--s4` | `#f2a600` | `#d28e05` | Refugio (oro) |
| `--s5` | `#ee7fac` | `#e24d8b` | Cripto |
| `--s6` | `#008a17` | `#0aac23` | Acciones argentinas |
| `--s7` | `#6a4ce2` | `#9887ef` | Bonos en dólares |
| `--s8` | `#ec4647` | `#eb6263` | Letras en pesos |
| `--gris1` | `#9aa0a8` | `#9aa0a8` | Dólares sin invertir |
| `--gris2` | `#d5d8dd` | `#4a4e55` | Liquidez en pesos |

- El color **sigue a la entidad**, no a su posición: si un filtro oculta una clase, las demás no cambian de color.
- En barras apiladas, las clases van **en este orden** (así los pares adyacentes son los validados).
- En gráficos donde todos los pares se tocan (dispersión, varias líneas que se cruzan) se usan como máximo
  **3 series** con color propio; el resto va en gris como "Otros" o en gráficos separados.
- En claro, las ranuras 2, 3, 4 y 5 tienen menos de 3:1 contra el fondo: esas series llevan **etiqueta directa**
  o el gráfico ofrece "Ver como tabla" (siempre lo ofrece, ver §8).
- Secuencial (magnitud, mapas de calor): un solo tono azul, de `#cce3fd` a `#0e3d7e`. Divergente (ganancia /
  pérdida): azul ↔ rojo con gris neutro en el centro (`#efefef` claro, `#383838` oscuro). Nunca arcoíris.
- Textura de rayas a 45° y 135° disponible para modo de alto contraste, impresión y la preferencia "No usar solo
  el color" (en Sistema → Apariencia).

### 2.4 Tipografía

Fuentes del sistema (no se descargan fuentes):

```css
--fuente: "Segoe UI Variable Text", "Segoe UI Variable", "Segoe UI", system-ui, sans-serif;
--fuente-titulo: "Segoe UI Variable Display", "Segoe UI Variable", "Segoe UI", system-ui, sans-serif;
--fuente-mono: "Cascadia Mono", Consolas, ui-monospace, monospace;
```

| Estilo | Tamaño / interlineado | Peso | Uso |
|---|---|---|---|
| `cifra-heroica` | 40 / 44 | 600, `tabular-nums` | El aporte del mes, la cifra principal de una pantalla |
| `display` | 32 / 40 | 600 | Título de bienvenida, estados vacíos grandes |
| `h1` | 24 / 32 | 600, `letter-spacing: -0.01em` | Título de pantalla |
| `h2` | 18 / 26 | 600 | Título de tarjeta o sección |
| `h3` | 15 / 22 | 600 | Subtítulo |
| `cuerpo` | 14 / 22 | 400 | Texto general |
| `cuerpo-chico` | 13 / 20 | 400 | Notas, tablas densas |
| `etiqueta` | 12 / 16 | 500 | Etiquetas de campos, encabezados de tabla, ejes |
| `grupo` | 11 / 14 | 600, mayúsculas, `letter-spacing: .06em` | Grupos del menú |

Todas las cifras: `font-variant-numeric: tabular-nums`. Textos largos: máximo 72 caracteres por línea.

### 2.5 Espacio, radios, elevación, movimiento

- **Espaciado** (base 4 px): `0, 2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 64`.
- **Radios**: `4` (extremos de barras, chips internos), `6` (campos, botones chicos), `8` (botones, ítems de
  menú), `12` (tarjetas), `16` (diálogos y paneles), `999` (píldoras).
- **Elevación** (solo en claro; en oscuro se usan borde y superficie más clara):
  - `nivel-1` tarjetas: `0 1px 2px rgba(16,24,40,.05), 0 4px 16px rgba(16,24,40,.04)`
  - `nivel-2` menús y globos: `0 2px 6px rgba(16,24,40,.08), 0 12px 28px rgba(16,24,40,.10)`
  - `nivel-3` diálogos y paneles: `0 8px 24px rgba(16,24,40,.12), 0 24px 64px rgba(16,24,40,.16)`
- **Movimiento**: `rapido 120 ms` (hover, presionar), `medio 200 ms` (menús, pestañas, globos), `lento 320 ms`
  (diálogos, paneles laterales). Curvas: estándar `cubic-bezier(.2,0,0,1)`, salida `cubic-bezier(.3,0,1,1)`.
  Con `prefers-reduced-motion: reduce`: sin desplazamientos ni escalas, solo opacidad en ≤ 120 ms, sin brillo en
  los esqueletos de carga. Prohibido animar cifras (contadores que suben).
- **Capas (z-index)**: contenido 0, encabezados fijos 10, barra lateral 20, menús 40, globos de gráfico 50,
  diálogos 60, avisos (toasts) 70, globos de ayuda 80.
- **Foco**: contorno de 2 px `--acento` con separación de 2 px, en todo elemento interactivo, siempre visible
  con teclado (`:focus-visible`). Prohibido quitarlo.

## 3. Estructura de la ventana

```text
┌────────────┬──────────────────────────────────────────────────────────────┐
│  ◆ Inversor│  Diciembre 2026            ● Datos del 08/12 14:02 · 2 avisos │
│            │  Recomendación del mes     [Aprobar]  [⟳ Generar informe]     │
│  RESUMEN   ├──────────────────────────────────────────────────────────────┤
│  Este mes  │                                                              │
│  CONTEXTO  │                 contenido (máx. 1.280 px)                     │
│  Argentina │                                                              │
│  Mundo     │                                                              │
│  INSTRUM.  │                                                              │
│  …         │                                                              │
│            │                                                              │
│  ⌘ Buscar  ├──────────────────────────────────────────────────────────────┤
│  ◐ Tema    │  Información automática con fines educativos. No es …         │
└────────────┴──────────────────────────────────────────────────────────────┘
```

- **Barra lateral** de 240 px, plegable a 64 px (solo íconos con globo de ayuda); grupos y entradas:
  - **Resumen**: Este mes (`layout-dashboard`), Informe del mes (`file-text`).
  - **Contexto**: Argentina, Mundo.
  - **Instrumentos**: Acciones, Bonos, Pesos, Fondos.
  - **Planificación**: Planes, Proyecciones, Estrategias, Costos y brokers (`receipt`).
  - **Mi cartera** (E12): Tenencias, Órdenes (E13).
  - **Sistema**: Perfil, IA, Fuentes, Actividad (`activity`, con un punto animado mientras hay un trabajo
    corriendo), Actualizaciones, Datos, Diagnóstico, Acerca de.
- **Cabecera** de cada pantalla: título (`h1`), subtítulo de una línea, indicador de frescura de los datos
  (punto de estado + fecha + avisos, que abre el detalle) y acciones de la pantalla a la derecha.
- **Contenido**: grilla de 12 columnas, separación 16 px (24 px en pantallas amplias), márgenes
  `clamp(16px, 3vw, 40px)`, ancho máximo 1.280 px.
- **Pie** fijo con el texto legal de `01` §8.
- **Tamaños**: ventana mínima 1.024 × 680. Por debajo de 768 px (por si se abre en otra pantalla), la barra
  lateral pasa a un panel desplegable y las tarjetas a una columna.
- **Densidad**: "Cómoda" (por defecto) y "Compacta" (filas de tabla de 40 → 32 px y rellenos −25%), en
  Sistema → Apariencia.

## 4. Iconografía

### 4.1 Íconos de interfaz

Lucide (`lucide-react`), trazo 1,75, `currentColor`. Tamaños: 16 px junto a texto chico, 20 px en menú y botones,
24 px en encabezados de estados vacíos (dentro de un círculo de 48 px con `--superficie-2`).

Los nombres de abajo son los de Lucide; al implementar, el agente DEBE confirmar que existen en la versión
instalada (Lucide renombró varios íconos de gráficos a `chart-*`) y, si alguno no existe, elegir el más cercano
y anotarlo.

| Concepto | Ícono |
|---|---|
| Este mes | `calendar-check` |
| Argentina | `landmark` |
| Mundo | `globe` |
| Acciones e índices | `chart-candlestick` |
| Bonos | `scroll-text` |
| Pesos | `banknote` |
| Fondos | `layers` |
| Planes | `route` |
| Proyecciones | `chart-spline` |
| Estrategias | `flask-conical` |
| Historial | `history` |
| Mi cartera | `briefcase` |
| Órdenes | `send` |
| Datos y perfil / Sistema | `settings-2` |
| Generar informe | `refresh-cw` |
| IA | `sparkles` |
| Procedencia / información | `info` |
| Fuente externa (enlace) | `external-link` |
| Aviso | `triangle-alert` |
| Crítico / error | `octagon-alert` |
| Correcto / aprobada | `circle-check` |
| Pendiente | `circle-dashed` |
| En curso | `loader-circle` (girando; quieto con movimiento reducido) |
| Omitido | `circle-minus` |
| Copia local de un dato | `archive` |
| Clave / secreto | `key-round` |
| Candado (PIN) | `lock-keyhole` |
| Tema | `sun-moon` |
| Paleta de comandos | `search` |
| Exportar | `download` |
| Copiar | `copy` |
| Tabla | `table-2` |
| Subió / bajó | `arrow-up-right` / `arrow-down-right` |

Un botón con solo ícono lleva `aria-label` y globo de ayuda con el mismo texto.

### 4.2 Ícono de la aplicación

Se conserva la identidad actual (`software/web/iconos/inversor.svg`): cuadrado redondeado azul con degradado
`#2f8bee → #12508f`, tres barras blancas al 45% que suben y una flecha blanca ascendente. Mejoras:

- **Maestro** en `interfaz/public/iconos/inversor.svg` sobre una grilla de 1.024 con radio de esquina de 22,5%,
  trazo de la flecha de 92 unidades, extremos y uniones redondeadas, y la flecha centrada ópticamente (no
  geométricamente).
- **Versión chica** (`inversor-chico.svg`) para 16, 20, 24 y 32 px: color plano `#1f6fd1` sin degradado, dos
  barras en vez de tres, flecha más gruesa, coordenadas alineadas a la grilla de píxeles de 16 px.
- **Glifo monocromo** (`inversor-glifo.svg`, `currentColor`, sin fondo) para usar dentro de la interfaz.
- **Ícono "Generar informe del mes"** (tarea de la lista de saltos, `10` §11.1): el mismo, con una insignia
  circular ámbar `#f2a600` y un rayo blanco abajo a la derecha (como `generar.svg` actual).
- **Imagen del instalador** (`empaquetado/instalador.png`, la muestra Velopack mientras instala): 600 × 360 px,
  fondo `#12508f` → `#2f8bee` en diagonal (el mismo degradado del ícono), el ícono maestro en blanco al centro a
  160 px y debajo "Inversor" en blanco, Segoe UI Variable Display semibold 32 px. Sin textos que cambien por
  versión (la imagen no se regenera en cada publicación).
- **Recurso de versión y Aplicaciones instaladas**: nombre "Inversor", descripción "Análisis y recomendación
  mensual de inversiones", el mismo ícono.
- **Exportaciones** con `scripts/iconos.py` (el actual `herramientas/iconos.py`, que dibuja los SVG con Edge sin
  cabeza y arma el ICO sin dependencias, movido y ampliado): ICO con 16, 20, 24, 32, 40, 48, 64, 96, 128 y 256 px (cada tamaño ≤ 32 desde la versión chica); PNG
  de 16 a 512; PNG "maskable" de 512 con zona segura del 80% para el manifiesto.
- **Revisión visual obligatoria**: una lámina `iconos-revision.png` con todos los tamaños sobre fondo claro,
  oscuro y la barra de tareas, adjunta al informe de la etapa.

## 5. Voz, tono y textos

- **Español rioplatense con voseo**, en todo: "Generá el informe", "Revisá la clave", "Tu aporte de diciembre".
  Hoy hay mezcla ("Desbloquea", "Ingresa", "verifícalo"): se unifica en la etapa E10 (interfaz) y E6 (mensajes
  del servidor).
- Oraciones cortas. Primero lo importante. Sin signos de exclamación. Sin superlativos ("increíble",
  "imperdible"). Sin promesas ("vas a ganar").
- Mayúscula solo al inicio de la frase y en nombres propios ("Bonos en dólares", no "Bonos En Dólares").
- **Botones con verbo** que dice lo que pasa: "Generar informe", "Guardar plan", "Probar conexión", "Borrar
  clave". Nunca "Aceptar", "OK" o "Sí" sueltos.
- **Errores**: qué pasó + qué hacer. "No se pudo descargar el precio de los bonos. Se usó la copia del 05/12.
  Volvé a generar el informe más tarde."
- **Jerga**: cada término del glosario (`01` §9) se subraya con puntos la primera vez que aparece en una pantalla
  y muestra su definición al pasar el mouse o con el foco.
- **Términos fijos**: "aporte" (no "depósito"), "informe del mes" (no "reporte"), "plan" (no "estrategia" para
  los planes), "clave de API" (no "token" ni "key"), "s/d" (no "N/A" ni "—"), "dólar CCL".

| Antes | Después |
|---|---|
| "Desbloquea tus claves guardadas antes de modificarlas." | (desaparece con el almacén de Windows) |
| "Primero genera el informe del mes." | "Todavía no hay un informe. Generá el primero para ver tu recomendación." |
| "Error: TypeError: ..." | "Algo falló al armar los planes. El resto del informe está bien. Detalle en Sistema → Diagnóstico." |
| "Fuente con problemas: Yahoo. HTTPError 429" | "Yahoo no respondió (demasiados pedidos). Se usaron los precios del 05/12." |

Todos los textos fijos y el glosario viven en `interfaz/src/textos/` (un archivo por área) para revisarlos
juntos.

## 6. Componentes

Cada componente vive en `interfaz/src/ui/`, tiene variantes con `class-variance-authority`, estados
documentados y una prueba de accesibilidad.

### 6.1 Base

| Componente | Variantes | Estados | Notas |
|---|---|---|---|
| `Boton` | `primario`, `secundario`, `fantasma`, `peligro`, `enlace`; tamaños `chico` (32), `normal` (36), `grande` (44) | normal, hover, presionado, foco, deshabilitado, cargando (spinner + texto "…ando") | Un solo primario por zona |
| `BotonIcono` | iguales | iguales | `aria-label` obligatorio |
| `Campo` | texto, número, monto (ARS/USD), clave, búsqueda | vacío, lleno, foco, error, deshabilitado | Etiqueta siempre visible arriba; ayuda y error debajo, enlazados con `aria-describedby` |
| `CampoMonto` | ARS, USD | + recalculando | Formato es-AR al salir; flechas ± 10.000 |
| `Selector` | simple | | Radix Select |
| `Segmentado` | 2 a 5 opciones | | Para plazo, plan, horizonte, tema |
| `Interruptor`, `Casilla`, `Radio` | | | Con etiqueta clicable |
| `TarjetaOpcion` | radio grande con título y descripción | seleccionada | Para elegir riesgo, proveedor de IA |
| `Pestanas` | | | Radix Tabs |
| `Tarjeta` | normal, destacada (borde de acento) | | Título `h2`, acciones arriba a la derecha, pie con procedencia |
| `Chip` | neutro, acento, bueno, aviso, crítico, clase de activo (punto de color) | | Ícono + texto |
| `Alerta` | info, aviso, crítico, bueno | | Ícono, título, texto, acción opcional, se puede cerrar si no es crítica |
| `Dialogo` | normal, confirmación, peligro | | Radix Dialog; botón de acción con verbo |
| `PanelLateral` | derecha 480 px | | Detalle de instrumento, generar informe |
| `Globo` | ayuda | | Radix Tooltip; aparece a los 400 ms |
| `Aviso` (toast) | info, éxito, error | | `sonner`; 5 s; con acción opcional |
| `Esqueleto` | línea, bloque, tabla, gráfico | | Con la forma del contenido final |
| `EstadoVacio` | | | Ícono en círculo, título, una oración, acción principal |
| `EstadoError` | | | Qué pasó, qué hacer, "Reintentar" |
| `Tabla` | normal, compacta | ordenada, fila seleccionada | Encabezado fijo, cifras a la derecha, ordenar por columna con `aria-sort`, exportar CSV |
| `CeldaCalor` | secuencial, divergente | | Fondo del mapa de calor con texto siempre legible |
| `PaletaComandos` | | | `cmdk`, Ctrl+K |
| `Pasos` | lista vertical | pendiente, en curso, ok, aviso, error, omitido | Para el progreso del informe |

### 6.2 De dominio

| Componente | Qué muestra |
|---|---|
| `Cifra` | Un valor con unidad, formato es-AR, `s/d` si falta, y su `Procedencia` al pasar el mouse o con foco |
| `Variacion` | `+3,4%` con flecha y color; en pp para pesos |
| `Mosaico` | Indicador: etiqueta, cifra, variación, chispa (sparkline) de 3 meses, procedencia |
| `CifraHeroica` | El aporte editable de la pantalla de inicio |
| `BarraAsignacion` | Barra 100% horizontal por clase, con etiquetas directas y leyenda |
| `ListaCompras` | Tabla de compras: instrumento, clase, cantidad, precio de referencia, monto, peso; total y sin asignar; "Copiar lista" y "Exportar CSV" |
| `ResumenRiesgo` | Rendimiento esperado, rango probable (con "acertó N de cada 10"), CVaR en $ y US$ |
| `BloqueIA` | Texto de IA con su marco, proveedor, costo y fuentes (ver `06` §10) |
| `FrescuraDatos` | Punto de estado + fecha de datos + cantidad de avisos; abre el detalle de fuentes |
| `PasosInforme` | Los pasos de la corrida con su estado, tiempo y barra de avance si se puede medir |
| `EstadoProveedorIA` | Proveedor, nivel (Gratuito / Pago / Local), modelos principal y económico, origen de la clave, estado de `15` §9.2 con ícono y texto, uso del día contra la cuota, Probar conexión / Probar generación / Cambiar / Borrar |
| `TarjetaProgreso` | Progreso flotante de `14` §7.1: paso, última línea, avance, IA por secciones, "Último movimiento" |
| `IndicadorVida` | Estado de un trabajo en palabras + "Último movimiento: hace N s"; tono de aviso pasado el tiempo esperado |
| `RegistroActividad` | Lista virtualizada de eventos con filtros, búsqueda, vista simple o técnica (monoespaciada) |
| `SeccionInforme` | Sección del informe con sus estados (pendiente, generándose, lista, falló, sin IA) y su pie de proveedor y tiempo |
| `AvisoActualizacion` | Franja de `§7.16` |
| `SelectorBrokers` | Tarjetas con casilla de `13` §3.1, broker principal y plan de comisiones |
| `Monograma` | Dos letras en `--texto-2` dentro de un círculo `--superficie-3` de 32 px que identifican a un broker (sin logotipos de terceros) |
| `DesgloseCosto` | Comisión, mínimo aplicado, derechos, IVA y total, en $ y %, con procedencia y chip "Puede ser menor" si es incierto |
| `BrutoNeto` | Interruptor y rótulo que dice si una cifra de rendimiento es bruta o neta de costos |

### 6.3 Procedencia (patrón central)

Toda `Cifra` que viene de datos muestra, al pasar el mouse, con el foco o tocando el ícono `info`:

```text
Riesgo país · 645 puntos
Fuente: ArgentinaDatos (riesgo-pais)
Dato del: 5 dic 2026 · Obtenido: 8 dic 2026, 14:02
```

Si vino de copia local: chip `archive` "Copia del 5 dic". Si es calculado: "Calculado · Fórmula 05 §2 (TIR) ·
con: precio AL30 (data912, 8 dic), cronograma (prospecto)". Si es `s/d`: "Sin dato: la fuente no informó este
valor desde el 20 nov."

## 7. Pantallas

Para cada pantalla: propósito, contenido en orden de importancia, estados vacío, carga y error.

### 7.1 Este mes (inicio)

**Propósito:** responder en 5 segundos "qué compro con mi aporte y cuánto riesgo corro".

1. **Tarjeta héroe** (12 columnas):
   - Izquierda: "Tu aporte de diciembre" con `CifraHeroica` editable (guarda en `/aportes/{mes}`), y debajo dos
     `Segmentado`: plan ("Largo plazo · Moderado · Alto") y plazo ("3 meses · 6 meses"; deshabilitado en largo
     plazo, que muestra su riesgo a 12 meses).
   - Derecha: `ResumenRiesgo` en tres mosaicos: "Rendimiento esperado" (US$ y %, con rango), "Pérdida en los
     peores casos" (CVaR 95% en $ y US$), "Dólares sin invertir / liquidez".
   - Al cambiar cualquier cosa, recálculo en vivo (atenuado mientras llega; `aria-live` anuncia "Plan
     recalculado").
2. **Qué comprar** (8 columnas): `ListaCompras`. Al lado (4 columnas): `BarraAsignacion` y "Límites que
   actuaron".
3. **Por qué** (6) y **Qué cambió desde noviembre** (6): viñetas con reglas aprobadas, límites y diferencias en
   pp.
4. **Contexto rápido**: 4 `Mosaico` (dólar CCL, riesgo país, inflación mensual, S&P 500), con enlace a
   Argentina y Mundo.
5. **Análisis con IA**, si existe (`BloqueIA`).
6. Texto fijo del plan (`01` §8).

Acciones de la cabecera: "Aprobar" (secundario; marca la corrida) y "Generar informe" (primario).
Alertas arriba del héroe: perfil de ejemplo ("Estás viendo un perfil de ejemplo. Configurá el tuyo." →
`/sistema/perfil`), corrida parcial, sin recomendación (con el motivo crítico).

- **Vacío** (nunca se generó): `EstadoVacio` "Todavía no hay un informe" + "Generar el primer informe".
- **Carga:** esqueletos con la forma del héroe y la tabla.
- **Error:** `EstadoError` con reintento; el resto de la app sigue usable.

### 7.2 Generar informe (panel lateral) y progreso

- Panel lateral derecho con: interruptor "Descargar datos nuevos" (muestra la última descarga), interruptor
  "Sumar análisis con IA" → `TarjetaOpcion` por proveedor con su estado; costo estimado y gasto del mes
  ("Estimado US$ 0,40–0,90 · Este mes US$ 1,20 de US$ 5"); si falta la clave, un formulario breve "Pegá tu clave
  de API" + "Probar y guardar". Botón "Generar informe".
- Arriba del botón, "¿Qué querés actualizar?" con las opciones de `14` §6.1 (Todo, Recalcular sin descargar,
  Solo el análisis con IA), cada una con cuánto suele tardar. Con IA: estado de cada proveedor y su nivel; si el
  preferido está saturado o sin cuota, lo dice y nombra el respaldo ("Gemini (gratuito) sin cuota hoy: se usará
  Claude, estimado US$ 0,30").
- **Progreso** no bloqueante: `TarjetaProgreso` (`14` §7.1) abajo a la derecha, plegable. La app sigue navegable.
  La cabecera muestra "Generando… 6 de 9".
- Al terminar lo determinista: aviso "Informe de diciembre listo" con "Ver informe" (y, si hay IA, "El análisis
  con IA sigue en segundo plano"). Si terminó parcial: aviso de tipo aviso con "Ver qué faltó".

### 7.3 Argentina y Mundo

Mosaicos de indicadores (grilla de 4), narrativa (por reglas, o IA si hay), gráficos de líneas de las series
principales con selector de plazo (1 m, 3 m, 6 m, 1 a, 5 a) y "base 100" donde se comparan cosas distintas.
Argentina: dólar CCL / MEP / oficial con bandas, riesgo país, reservas, inflación mensual y REM, tasas.
Mundo: tasas del Tesoro, S&P 500, Nasdaq, petróleo, oro, dólar (DXY), VIX, emergentes.

### 7.4 Acciones e índices

Tabla con rendimiento a 1, 3, 6 y 12 meses (celdas de calor divergentes), volatilidad, caída desde máximo,
encima o debajo de su promedio de 200 días. Gráfico base 100 con hasta 8 series elegidas (color por clase del
instrumento; si hay más de 3 que se cruzan, el resto en gris). Clic en una fila → `PanelLateral` con el detalle
del instrumento (precio, métricas, procedencia, en qué clase y vehículo del perfil está).

### 7.5 Bonos

Tabla: ticker, ley (local / Nueva York), precio en US$, TIR, duración, paridad, spread, volumen, chip
"Cronograma sin verificar" cuando corresponda. Gráfico de dispersión TIR vs duración (2 series: ley local y
Nueva York, con etiqueta directa en cada punto). Detalle: tabla de flujos futuros e historia de precio.

### 7.6 Pesos

Letras (vencimiento, días, precio, TEM, TNA), curva de cauciones por plazo, mejores plazos fijos, y un gráfico de
barras que compara la TEM de cada letra con la devaluación mensual de los tres caminos del dólar.

### 7.7 Fondos

Tabla por categoría (money market, renta fija, renta variable, mixtos) con rendimientos a 1, 3 y 12 meses y su
fecha real, patrimonio, celdas de calor.

### 7.8 Planes

- **Comparador**: 5 columnas (Largo plazo, Moderado 3 m, Alto 3 m, Moderado 6 m, Alto 6 m) con rendimiento
  esperado, rango (y cobertura histórica), CVaR, carry, reparto (`BarraAsignacion` en miniatura). "Elegir este
  plan" lleva al inicio con ese plan.
- **Guardados**: lista con estado (vigente, vence en N días, cerrado), y su seguimiento: resultado real contra
  el rango (gráfico de abanico con el punto real), disparadores de revisión.

### 7.9 Proyecciones

Formulario a la izquierda (aporte, monto inicial, años, meta, probabilidad de reestructuración, reparto) y
gráfico de abanico a la derecha (bandas 10–90 y 25–75, mediana en línea, línea horizontal de la meta con
etiqueta). Debajo: tabla de escenarios de estrés reales (episodio, caída de la cartera, meses de recuperación).

### 7.10 Estrategias

Tabla de reglas con las 4 condiciones del criterio (`05` §6.2) como íconos con texto, estado ("Aprobada",
"No aprobó", "Referencia"), y el total "Se probaron N reglas desde el inicio". Gráfico de líneas de la regla vs
la referencia (base 100) y de caída desde máximos.

### 7.11 Historial

Lista de corridas (fecha, estado, aprobada, IA y costo), detalle de cada una (solo lectura, idéntico a como se
vio ese día), y resultado de cada recomendación a 1, 3, 6 y 12 meses contra la asignación fija.

### 7.12 Sistema

Subpantallas en pestañas:

- **Perfil**: editor por secciones (aporte; asignación por clase con barra 100% en vivo y campos que deben sumar
  100; vehículos por clase; límites con su explicación; plan por defecto; tope de gasto de IA). Errores del
  servidor junto a cada campo. "Guardar perfil" (hace copia del anterior). El asistente de primer uso usa este
  mismo formulario en pasos.
- **Perfil → Brokers**: `SelectorBrokers` (`13` §3).
- **IA** (`15_pasarela_ia.md`): un `EstadoProveedorIA` por proveedor (Gemini, Claude, OpenAI, OpenRouter, Local);
  selector de nivel con su nota de privacidad (`15` §12); modelos principal y económico elegidos de la lista que
  devuelve el proveedor; pestaña **Rutas** (tabla tarea → destinos en orden, que se reordenan con arrastre o con
  los botones subir y bajar; aviso "Puede bajar la calidad" si una tarea de análisis va a un modelo económico);
  orden de respaldo y "Un respaldo pago puede entrar si el gratuito se satura"; pestaña **Uso** (por proveedor y
  modelo: pedidos, éxito, latencia, `429`, `503`, respaldos y costo, en tabla y barras por día; cuota del día
  como barra de progreso); gasto por mes (barras) contra el tope.
- **Fuentes**: salud por fuente (último éxito, antigüedad, si se usó copia, tiempo de respuesta), historial de
  los últimos 30 días.
- **Apariencia**: tema (sistema / claro / oscuro), densidad, "No usar solo el color" (texturas).
- **Diagnóstico**: versión, huella, base (tamaño, migración, integridad), tiempos por paso de la última corrida,
  últimas líneas del registro (ya sin secretos), "Exportar diagnóstico" (zip sin datos personales).
- **Respaldos**: lista de copias (las de antes de actualizar se distinguen: "Antes de actualizar a 2.9.0"),
  "Hacer copia ahora", "Restaurar" (con confirmación).
- **Actualizaciones**: versión instalada, "Buscar ahora" (con estado: buscando, al día, descargando con barra,
  lista para instalar), fecha de la última búsqueda, interruptor "Buscar actualizaciones automáticamente",
  origen de las actualizaciones (campo con validación; texto de ayuda: "Carpeta de esta computadora o dirección
  https"), "Ver todas las novedades" (historial de `NOVEDADES.md`). En modo desarrollo: "Estás usando la
  versión del repositorio: no se actualiza sola."
- **Datos**: ubicación de la carpeta de datos con "Abrir carpeta"; "Importar datos" (`10` §11.2); "Borrar mis
  datos y claves" en una zona separada al final, con botón de variante peligro, explicación de qué se borra y
  confirmación escribiendo `BORRAR`.
- **Acerca de Inversor**: ícono, nombre, versión, modo (instalado o desarrollo), carpeta de datos, "Licencias de
  terceros" (muestra `TERCEROS.txt`) y el texto legal.

### 7.13 Mi cartera (E12) y Órdenes (E13)

Ver `05` §9 y `09` §8. Diseño: tabla de tenencias con valor actual y desvío contra el objetivo (barras
divergentes en pp); importación en 3 pasos (elegir archivo → mapear columnas → revisar y confirmar). Órdenes:
lista por estado y el flujo de confirmación de `09` §8.4.

### 7.14 Primer uso (bienvenida)

Se muestra la primera vez que abre la versión instalada. Pantalla completa, sin barra lateral, con indicador de
pasos arriba:

1. **Bienvenida y aviso legal.**
2. **Tus datos.** Si encontró datos de la versión anterior: tarjeta "Encontramos tus datos de la versión
   anterior" con lo que hay (cantidad de informes, fecha del último, "con claves de IA guardadas" si aplica) y
   dos opciones: **"Importar mis datos"** (principal) y "Empezar de cero". Nota: "Se copian; la carpeta original
   no se toca." Durante la importación, barra de avance con los pasos (copiar, verificar, actualizar formato).
   Si no encontró nada: "Elegir carpeta…" o "Empezar de cero". Si hay accesos viejos (`10` §13), una casilla
   marcada "Reemplazar los accesos de la versión anterior".
3. **Tus brokers** (`13` §3.1): con qué brokers opera (varios), cuál usa más y su plan de comisiones. Si
   importó datos, aparece igual (es nuevo).
4. Si importó: resumen ("Listo: 14 informes importados") y salta al final. Si empieza de cero: **aporte
   mensual**, **reparto** (tres puntos de partida: "Prudente", "Equilibrado", "Más riesgo", editables; texto: "Es
   un punto de partida, no una recomendación personalizada") e **IA opcional** (proveedor y nivel; "Probar
   conexión" liviana).
5. **Listo**: "Generar el primer informe" o "Ir al inicio".

### 7.15 Paleta de comandos y atajos

Ctrl+K abre la paleta: ir a cualquier pantalla, buscar un instrumento (abre su detalle), "Generar informe",
"Cambiar tema", "Abrir glosario". Atajos: `Ctrl+K` paleta, `Ctrl+Shift+G` generar informe, `?` lista de
atajos, `Esc` cierra paneles y diálogos.

### 7.16 Aviso de actualización y novedades

- **Aviso** (componente `AvisoActualizacion`): franja de una línea arriba del contenido, bajo la cabecera, con
  fondo `--superficie`, borde `--borde` y borde izquierdo de 3 px en el color de acento (no en un color de estado: no es
  un problema). Ícono `download` (o `refresh-cw` si ya está descargada), texto "Inversor 2.9.0 está lista para
  instalar." y acciones a la derecha: **"Reiniciar y actualizar"** (botón principal chico), "Novedades"
  (enlace) y "Después" (botón fantasma). Con "Después" cambia a "Se va a instalar cuando cierres Inversor." y
  se puede cerrar con ×. Nunca es un diálogo modal ni interrumpe una tarea.
- Si hay un informe generándose, "Reiniciar y actualizar" queda deshabilitado con el globo "Cuando termine el
  informe".
- **Novedades** (diálogo, después de actualizar y desde el aviso): título "Novedades de la versión 2.9.0",
  viñetas de `NOVEDADES.md` como texto, botón "Entendido". Se muestra una sola vez por versión.
- **Mientras se aplica**: la ventana muestra la pantalla de carga con "Actualizando Inversor…" antes de cerrarse,
  para que el cierre no parezca una falla.

### 7.17 Informe del mes

Diseño, secciones, estados de la IA y cómo se regenera: `14_informe_ia_y_actividad.md` §6. Detalles visuales:
columna de lectura de 720 px con tipografía de cuerpo de 15 px e interlineado 1,6; títulos de sección con número;
índice lateral fijo de 200 px con los puntos de estado; los bloques de IA con el marco de `BloqueIA` (`06` §10) y,
mientras se generan, esqueleto con un brillo lento (desactivado con "reducir movimiento").

### 7.18 Actividad

Diseño y comportamiento: `14` §7. Detalles visuales: la vista técnica usa `--fuente-mono` (§2.4)
a 12 px sobre `--superficie-2`; cada nivel lleva ícono y palabra (`info`, `triangle-alert` Aviso,
`circle-x` Error), nunca solo color; la hora en cifras tabulares; el "Último movimiento" late con un punto de 6 px
que se apaga con "reducir movimiento".

### 7.19 Costos y brokers

Diseño y comportamiento: `13_brokers_y_comisiones.md` §8. Detalles visuales: tabla con una columna por broker
elegido (el principal primero, con el chip "Principal"), diferencias en pp con `Variacion` (verde si es más
barato que el principal); el gráfico de costo según monto sigue `§8` (una línea por broker con colores fijos de la
paleta, etiquetas directas al final de cada línea y leyenda).

## 8. Gráficos

### 8.1 Elección de forma

| Dato | Forma |
|---|---|
| Una cifra clave | Mosaico con número (no un gráfico) |
| Serie en el tiempo | Líneas (2 px); área solo para una única serie acumulada |
| Comparar cosas distintas en el tiempo | Líneas base 100 |
| Reparto de un total | Barra 100% horizontal apilada (nunca torta ni dona) |
| Comparar valores entre instrumentos | Barras horizontales ordenadas |
| Diferencias positivas y negativas (pp, desvíos) | Barras divergentes desde cero |
| Rango de resultados futuros | Abanico (bandas de percentiles + mediana) |
| Relación entre dos medidas | Dispersión con etiquetas directas, máximo 3 series |
| Rendimientos de muchos instrumentos y plazos | Tabla con celdas de calor |
| Tendencia chica junto a una cifra | Chispa (sparkline) sin ejes |

### 8.2 Reglas de marcas y anatomía

- **Un solo eje vertical.** Nunca dos escalas en el mismo gráfico: dos medidas distintas son dos gráficos o
  base 100.
- Líneas de 2 px; marcadores de ≥ 8 px solo en puntos señalados; barras con extremos redondeados de 4 px del lado
  del dato (anclados a la base, sin redondear) y separación de 2 px entre segmentos y barras vecinas.
- Grilla horizontal tenue (`--grilla`), sin grilla vertical; línea base en `--eje`; ejes con 4 a 6 marcas y
  formato corto (`1,2 M`, `ene 26`).
- **Leyenda siempre** con 2 o más series; con 4 o menos, además, etiqueta directa al final de cada línea. Una sola
  serie: sin leyenda (el título la nombra).
- Los textos (valores, etiquetas, leyendas) usan colores de texto, nunca el color de la serie; el color va en una
  marca al lado.
- Títulos que dicen la conclusión cuando es objetiva ("El CCL subió 4,2% en el mes") o el contenido ("Dólar CCL,
  último año") cuando no.
- Fuente y fecha debajo de cada gráfico ("Fuente: ArgentinaDatos · dato del 5 dic 2026").

### 8.3 Interacción

- Líneas y áreas: cruz vertical que sigue al mouse y globo con el valor de cada serie en esa fecha (componente
  React). Barras, puntos y celdas: globo por marca. Zona sensible más grande que la marca.
- Teclado: el gráfico recibe foco; flechas izquierda y derecha mueven la cruz; el globo se anuncia.
- Botón "Ver como tabla" en cada gráfico (abre la tabla con los mismos datos y formato).
- Filtros y plazo en una fila arriba de los gráficos; cambiar el plazo no cambia los colores.

### 8.4 Validación de la paleta

`scripts/validar_paleta.py` (etapa E11) calcula, para claro y oscuro: diferencia de color en OKLab con y sin
simulación de daltonismo (protanopía, deuteranopía, tritanopía) para los pares adyacentes y para todos los
pares, contraste contra la superficie, y falla si: algún par adyacente con daltonismo < 8 (ΔE OKLab × 100),
algún par sin daltonismo < 15, o algún tono de serie sin etiqueta directa < 3:1 contra la superficie sin
"Ver como tabla". Con la paleta del §2.3 debe reproducir: peor par adyacente con daltonismo ≈ 11,8 (claro) y
≈ 10,1 (oscuro). Cualquier cambio de la paleta pasa por este script.

## 9. Estados del sistema

| Situación | Cómo se ve |
|---|---|
| Datos frescos | Punto verde + "Datos del 08/12 14:02" |
| Algún aviso | Punto ámbar + "2 avisos" (abre lista) |
| Corrida parcial | Alerta de aviso arriba de la pantalla con lo que faltó |
| Sin recomendación | Alerta crítica con el motivo y qué hacer; tarjetas de contexto visibles |
| Generando | `TarjetaProgreso` + "Generando… N de 9" en la cabecera; con IA, "IA: N de 6 secciones" |
| Tarda más de lo normal | La línea "Último movimiento" de la tarjeta y de Actividad pasa a tono de aviso y dice qué espera (`14` §4.2) |
| Proveedor de IA saturado o sin cuota | Chip de estado en la tarjeta y en Sistema → IA; un aviso por episodio con el respaldo que se usa (`15` §9.2) |
| Sin conexión a internet | Aviso: "Sin internet: se muestran los últimos datos guardados" |
| Servidor caído (no debería pasar) | Pantalla completa: "Inversor se cerró inesperadamente. Volvé a abrirlo." con el ícono de la app |
| Actualización lista | Aviso de `§7.16` |
| Modo seguro (`10` §15) | Alerta de aviso fija: "Inversor abrió en modo seguro después de varios cierres inesperados. Revisá Sistema → Diagnóstico." |
| Datos de una versión más nueva | Pantalla completa con el mensaje de protección de esquema (`10` §7.4) y "Salir" |

## 10. Accesibilidad (lista de control)

- Contraste: texto ≥ 4,5:1 (≥ 3:1 en texto de 18 px o 14 px negrita); bordes de campos y marcas de gráficos
  ≥ 3:1.
- Todo funciona con teclado, en orden lógico, con foco visible.
- Objetivos táctiles y de clic ≥ 24 × 24 px (≥ 32 en botones de íconos).
- Nada depende solo del color (íconos, texto, signo, textura opcional).
- Gráficos con título, descripción y tabla equivalente.
- Respeta `prefers-reduced-motion`, `prefers-color-scheme` y `forced-colors` (modo de alto contraste de
  Windows: se usan colores del sistema y bordes visibles).
- Zoom al 200% sin perder contenido ni funciones.
- Lectores de pantalla: títulos jerárquicos, regiones (`nav`, `main`, `aside`), nombres accesibles, regiones
  vivas para progreso y recálculos.

## 11. Impresión y exportación

- El informe del mes se puede imprimir o guardar como PDF desde Historial: tema claro forzado, sin barra lateral,
  saltos de página antes de cada sección, gráficos en SVG, pie legal en cada página.
- Tablas exportables a CSV (separador `;`, coma decimal, UTF-8 con BOM para que Excel en español lo abra bien).
- "Copiar lista de compras" copia texto plano listo para pegar ("AL30 · 120 nominales · ref. US$ 0,64").
