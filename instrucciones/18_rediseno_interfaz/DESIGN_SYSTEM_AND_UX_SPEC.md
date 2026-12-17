# DESIGN_SYSTEM_AND_UX_SPEC — Rediseño de la interfaz de Inversor (E31)

> Documento maestro para el agente que implementa. Es autosuficiente: cada decisión está expresada como token,
> medida, regla de layout o comportamiento verificable. Donde este documento contradiga a
> `instrucciones/13_estado_del_arte/08_diseno_visual.md`, **manda este documento**. Donde no diga nada, sigue
> valiendo `08_diseno_visual.md`, `07_frontend.md` y `AGENTS.md`.

**Alcance:** solo `interfaz/` (y `scripts/validar_paleta.py` si hiciera falta leerlo). **No se toca el backend,
la API, el motor, el golden de pytest ni los datos de la persona.**

**Rama:** `v3/e31-rediseno-interfaz`, creada desde `main`. Pruebas primero, `scripts\verificar.ps1` en verde,
informe en `instrucciones/planes/` y parar. **No unir a `main` sin la persona.**

---

## 0. Restricciones del proyecto que este rediseño NO puede romper

Leelas antes de escribir una línea. Cualquier conflicto entre "verse mejor" y una de estas reglas lo gana la regla.

| # | Regla | Consecuencia para el rediseño |
|---|---|---|
| R1 | Dependencias: lista cerrada de `07_frontend.md` §2 | **Cero paquetes npm nuevos.** Animaciones con CSS; paleta de comandos con `cmdk`; avisos con `sonner`; primitivas con `radix-ui`; íconos con `lucide-react`; gráficos con `d3-scale`/`d3-shape`/`d3-array`/`d3-time`. Prohibido `framer-motion`, `recharts`, `@fontsource/*`, `tailwindcss-animate`, etc. |
| R2 | "Prohibido: fuentes tipográficas descargables" + CSP `font-src 'self'` | Ninguna fuente desde Google Fonts ni CDN. Las fuentes nuevas se **autoalojan** en `interfaz/public/fuentes/` (ver §2.4 y ADR-002). |
| R3 | Textos en español rioplatense (voseo), centralizados en `src/textos/index.ts` | Todo texto nuevo va a `TEXTOS`. Ningún string visible hardcodeado en componentes. |
| R4 | Prohibido `dangerouslySetInnerHTML`, `innerHTML`, `eval` | Sin excepciones, tampoco para íconos SVG o resaltados. |
| R5 | Todo número viaja con su procedencia; si falta: `s/d` | El patrón `Cifra` (valor + botón ⓘ con procedencia) **se conserva** en todos los KPI, celdas y tooltips. Nunca mostrar `0`, `—` ni `N/A` en lugar de `s/d`. |
| R6 | Cada gráfico tiene título, `aria-describedby` y botón **"Ver como tabla"** | `scripts/validar_paleta.py` busca literalmente el texto "Ver como tabla" en `src/graficos/*.tsx`: no lo renombres. |
| R7 | Paleta categórica `--s1..--s8` validada por `scripts/validar_paleta.py` | **No se cambian sus valores.** Solo cambian superficies, texto, acento y semánticos (§2.1–2.2). |
| R8 | WCAG 2.2 AA, axe sin violaciones, `eslint-plugin-jsx-a11y` sin advertencias | Todo par texto/fondo de §2 ya fue verificado (≥ 4,5:1). No inventes combinaciones fuera de la tabla. |
| R9 | Paquete inicial ≤ 250 KB comprimido, código dividido por ruta | Las fuentes no cuentan como JS pero se precargan solo los dos archivos de §2.4. |
| R10 | La app corre en Windows (WebView2) | Los atajos se muestran como `Ctrl K`, nunca `⌘K`. |
| R11 | "Órdenes" (E13) está fuera de alcance | No se agrega ninguna UI que sugiera que se pueden enviar órdenes. |
| R12 | No aflojar pruebas para que pasen | Si un selector de una prueba e2e cambia porque cambió la estructura, se actualiza el selector manteniendo **la misma intención y la misma cantidad de aserciones**. Las capturas de `visual.spec.ts` se regeneran **solo en la Fase 4** (§7) y se documenta. |

---

## 1. Visión y principios de UX

Inversor es una herramienta de decisión, no un panel decorativo. La persona entra con una pregunta concreta —
**"¿qué compro ahora con mi aporte y por qué?"** — y la pantalla tiene que responderla en los primeros 600 px de
alto, sin scroll, con la evidencia a un clic.

### 1.1 Alta relación señal/ruido

- **Una acción primaria por pantalla.** Un único botón `primario` visible por vista (en Resumen actual:
  "Generar informe"). El resto son `secundario` o `fantasma`.
- **Jerarquía en tres niveles, nunca más:** (1) respuesta/KPI, (2) detalle accionable (tabla de compras),
  (3) contexto y fundamentos (colapsado o en pestañas).
- **El color es información, no decoración.** Gris para todo; acento solo para lo interactivo y el foco;
  semánticos solo para estados y variaciones realizadas (§2.2).
- **Una sola fuente de verdad por dato.** Si un número aparece en la cabecera, no se repite en una tarjeta.

### 1.2 Confianza institucional + velocidad de app moderna

- Estética sobria: superficies planas diferenciadas por tono + bordes hairline de 1 px. **Sin sombras en
  tarjetas**; sombra solo en capas flotantes (popover, menú, diálogo, panel lateral, paleta de comandos).
- Cifras alineadas en columna (`tabular-nums`) siempre; los números no "bailan" al recalcular.
- Respuesta inmediata: toda interacción local (cambiar perfil, editar aporte, cambiar tema) se refleja en
  ≤ 100 ms; si depende del servidor, se muestra estado optimista o esqueleto con la geometría final.

### 1.3 Divulgación progresiva

| Nivel | Dónde vive | Ejemplos |
|---|---|---|
| Primer plano | Cuerpo de la página, visible sin scroll en 1366×768 | KPI, "Qué comprar ahora", composición |
| Un clic | Pestañas, filas expandibles, popovers | Fundamentos, procedencia de una cifra, límites que actuaron |
| Dos clics / contexto aparte | Panel lateral derecho (drawer) o pantalla propia | Avisos sobre los datos, detalle de un instrumento, informe completo |

Regla: **si algo se lee menos de una vez por sesión, no va en primer plano.**

---

## 2. Design tokens

Reemplazan por completo los valores de `interfaz/src/estilos/tokens.css` (se conservan los **nombres** de las
variables existentes para no romper componentes; se agregan las nuevas). Todos los pares texto/fondo fueron
verificados con la fórmula WCAG 2.x; el mínimo obtenido figura en cada tabla.

### 2.1 Superficies, bordes y texto

**Tema oscuro (`[data-tema="oscuro"]`) — tema principal de uso**

| Token | HEX | Uso |
|---|---|---|
| `--plano` | `#0B0D10` | Lienzo de la app (fondo detrás de todo) |
| `--superficie` | `#111418` | Nivel 1: tarjetas, barra lateral, cabecera, tablas |
| `--elevado` | `#171B21` | Nivel 2: hover de filas/ítems, ítem activo, popovers, menús, diálogos, panel lateral |
| `--hundido` | `#0E1114` | Campos de entrada, pistas de controles segmentados, celdas de código |
| `--borde` | `#22272E` | Hairline 1 px de tarjetas, divisores de filas, separadores |
| `--borde-fuerte` | `#323944` | Bordes de campos, controles, capas flotantes, borde en hover |
| `--texto` | `#ECEEF1` | Texto primario y cifras (≥ 14,87:1) |
| `--texto-2` | `#A3ABB6` | Texto secundario, etiquetas, encabezados de tabla (≥ 7,45:1) |
| `--texto-3` | `#7D8794` | Texto atenuado: pies, unidades, fechas, ejes (≥ 4,74:1) |
| `--scrim` | `rgba(5, 7, 10, 0.72)` | Velo detrás de diálogos y paneles |

**Tema claro (`:root`)**

| Token | HEX | Uso |
|---|---|---|
| `--plano` | `#F7F8FA` | Lienzo |
| `--superficie` | `#FFFFFF` | Nivel 1 |
| `--elevado` | `#F2F4F7` | Nivel 2 (hover, activo, capas flotantes) |
| `--hundido` | `#F4F5F8` | Campos y pistas |
| `--borde` | `#E4E7EC` | Hairline |
| `--borde-fuerte` | `#CDD2DA` | Bordes de controles y capas flotantes |
| `--texto` | `#0D1117` | (≥ 17,18:1) |
| `--texto-2` | `#4A5565` | (≥ 6,86:1) |
| `--texto-3` | `#647084` | (≥ 4,55:1) |
| `--scrim` | `rgba(13, 17, 23, 0.45)` | Velo |

### 2.2 Acento único y colores semánticos financieros

Un solo acento (azul institucional, tono ~224°). **No hay segundo acento.** Violeta, cian y degradés quedan
prohibidos (§6).

| Token | Oscuro | Claro | Uso |
|---|---|---|---|
| `--acento` | `#7AA2F7` | `#2F5BD3` | Enlaces, ícono del ítem activo, anillo de foco, selección, crosshair activo |
| `--primario-fondo` | `#3462D6` | `#2F5BD3` | Fondo del único botón primario |
| `--primario-hover` | `#3D6EE6` | `#2650C0` | Hover del primario |
| `--primario-texto` | `#FFFFFF` | `#FFFFFF` | Texto del primario (5,43:1 / 5,90:1) |
| `--positivo` | `#4CC38A` | `#157F4B` | Ganancia / variación positiva realizada / éxito |
| `--positivo-fondo` | `#0F2219` | `#E9F7EF` | Fondo de chip o alerta positiva |
| `--positivo-borde` | `#1E4A35` | `#A6DEC0` | Borde de chip o alerta positiva |
| `--negativo` | `#F0716B` | `#C2362F` | Pérdida / variación negativa realizada / error |
| `--negativo-fondo` | `#2A1416` | `#FDECEA` | |
| `--negativo-borde` | `#5A2327` | `#F3B8B3` | |
| `--cautela` | `#E2A93F` | `#8F5A00` | Alerta, pendiente, dato viejo |
| `--cautela-fondo` | `#261D0D` | `#FDF3DC` | |
| `--cautela-borde` | `#4D3A14` | `#F0D08A` | |
| `--info` | `#7AA2F7` | `#2F5BD3` | Informativo, en curso |
| `--info-fondo` | `#111C33` | `#EAF0FD` | |
| `--info-borde` | `#233C6B` | `#B9CBF7` | |
| `--neutral` | `#A3ABB6` | `#4A5565` | Chips neutros |
| `--neutral-fondo` | `#171B21` | `#F2F4F7` | |
| `--neutral-borde` | `#323944` | `#CDD2DA` | |

Contraste mínimo verificado del texto semántico sobre `--superficie`, `--elevado` y su propio `-fondo`:
oscuro ≥ 5,99:1, claro ≥ 4,56:1.

**Reglas de uso del color semántico (obligatorias):**

1. **Variación realizada** (precio de hoy vs. ayer, rendimiento pasado): valor en `--texto`, y a su lado el
   componente `Variacion` con flecha (`ArrowUpRight` / `ArrowDownRight`, 14 px) + signo explícito (`+1,2 %`,
   `−3,4 %`) en `--positivo`/`--negativo`. Color + ícono + signo: nunca solo color.
2. **Proyección o escenario** (rendimiento esperado, pérdida en peores casos, planes): **siempre en `--texto`**.
   Una proyección negativa no es una alarma; se acompaña de su rango en `--texto-3`.
3. **Estado** (dato viejo, fuente caída, límite activado): chip o punto de 6 px en `--cautela` + texto.
4. El rojo (`--negativo`) se reserva para pérdidas realizadas, errores y acciones destructivas.

**Paleta de datos `--s1..--s8`, `--gris1`, `--gris2`: se conservan exactamente como están hoy** (R7).

### 2.3 Elevación

| Nivel | Fondo | Borde | Sombra | Dónde |
|---|---|---|---|---|
| 0 | `--plano` | — | ninguna | Lienzo |
| 1 | `--superficie` | `1px solid var(--borde)` | **ninguna** | Tarjetas, tablas, barra lateral, cabecera |
| 2 | `--elevado` | `1px solid var(--borde-fuerte)` | `--sombra-flotante` | Popover, menú, globo, selector abierto, paleta de comandos, diálogo, panel lateral, tarjeta de progreso |

```css
/* oscuro */  --sombra-flotante: 0 12px 32px -8px rgba(0, 0, 0, 0.55), 0 2px 6px rgba(0, 0, 0, 0.35);
/* claro  */  --sombra-flotante: 0 12px 32px -8px rgba(13, 17, 23, 0.18), 0 2px 6px rgba(13, 17, 23, 0.06);
```

`--sombra-1` y `--sombra-2` se eliminan del uso en tarjetas; se mantienen definidas como alias de
`--sombra-flotante` para no romper código existente hasta la Fase 4, donde se buscan y eliminan sus usos.

**Se elimina el fondo con degradés radiales de `base.css` (`[data-tema="oscuro"] body { background-image … }`).**
El lienzo es un color plano.

### 2.4 Tipografía

**Familias (ADR-002, a escribir en la Fase 1):** la persona pidió Inter. Se autoaloja.

```css
@font-face {
  font-family: "Inter Variable";
  src: url("/fuentes/InterVariable.woff2") format("woff2-variations");
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
}
@font-face {
  font-family: "JetBrains Mono Variable";
  src: url("/fuentes/JetBrainsMono-Variable.woff2") format("woff2-variations");
  font-weight: 100 800;
  font-style: normal;
  font-display: swap;
}

--fuente-sans: "Inter Variable", "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif;
--fuente-mono: "JetBrains Mono Variable", "Cascadia Mono", Consolas, ui-monospace, monospace;
```

- Archivos: `interfaz/public/fuentes/InterVariable.woff2` (Inter 4.x, licencia SIL OFL 1.1) y
  `interfaz/public/fuentes/JetBrainsMono-Variable.woff2` (licencia SIL OFL 1.1), cada uno con su `OFL.txt` al
  lado. **El agente no los descarga por su cuenta:** si no están en el repositorio al empezar, deja la pila de
  respaldo funcionando (Segoe UI Variable viene con Windows 11), anota el pendiente en `avance_v3.md` y sigue.
  Nada del diseño puede depender de que la fuente principal esté presente.
- `font-feature-settings` globales en `body`: `"cv11" 1, "ss01" 1` (Inter: `1` y `l` más legibles en cifras) —
  inofensivo en la pila de respaldo.
- **Obligatorio:** `font-variant-numeric: tabular-nums` en `body` (global) **y** `slashed-zero` en la clase
  `.cifra-tecnica` (IDs, CUIT de brokers, hashes). Ningún número de la app puede renderizarse con dígitos
  proporcionales.
- Tickers (`SPY`, `GD30`, `AL29`), IDs de corrida y códigos de fuente: `--fuente-mono`, peso 500, tamaño 13 px.

**Escala (base 14 px, interlineado en px exactos):**

| Token | Tamaño / alto de línea | Peso | Tracking | Uso |
|---|---|---|---|---|
| `--texto-display` | 32 / 40 | 600 | −0,02 em | Una sola cifra héroe por pantalla, si existe |
| `--texto-kpi` | 24 / 32 | 600 | −0,015 em | Valor de tarjetas KPI |
| `--texto-titulo-pagina` | 20 / 28 | 600 | −0,01 em | H1 de cada pantalla |
| `--texto-titulo-seccion` | 15 / 22 | 600 | −0,005 em | Título de tarjeta/sección (H2) |
| `--texto-cuerpo` | 14 / 20 | 400 | 0 | Texto corrido, celdas de texto |
| `--texto-cuerpo-sm` | 13 / 20 | 400 | 0 | Celdas numéricas, ítems de navegación, botones |
| `--texto-etiqueta` | 12 / 16 | 500 | 0,005 em | Etiquetas de KPI, encabezados de tabla, chips, leyendas |
| `--texto-micro` | 11 / 16 | 500 | 0,02 em | Solo ejes de gráficos. **Nada de texto de lectura < 12 px.** |

- Pesos permitidos: 400, 500, 600. **Prohibido 700/800** salvo el logotipo.
- Mayúsculas sostenidas (`uppercase`) **prohibidas** en todo el producto (incluidos los grupos de la barra
  lateral). Los títulos de grupo usan *sentence case*.
- Ancho máximo de lectura de párrafos: `68ch`.

Agregar al bloque `@theme inline` de `tokens.css`:

```css
--font-sans: var(--fuente-sans);
--font-mono: var(--fuente-mono);
--text-display: 32px;      --text-display--line-height: 40px;
--text-kpi: 24px;          --text-kpi--line-height: 32px;
--text-titulo: 20px;       --text-titulo--line-height: 28px;
--text-seccion: 15px;      --text-seccion--line-height: 22px;
--text-cuerpo: 14px;       --text-cuerpo--line-height: 20px;
--text-cuerpo-sm: 13px;    --text-cuerpo-sm--line-height: 20px;
--text-etiqueta: 12px;     --text-etiqueta--line-height: 16px;
--text-micro: 11px;        --text-micro--line-height: 16px;
--color-scrim: var(--scrim);
```

### 2.5 Espaciado, radios, tamaños y movimiento

**Grilla de 4 px. Solo estos valores** (en Tailwind v4 con `--spacing: 4px` son `1, 2, 3, 4, 5, 6, 8, 10, 12, 16`):

`4 · 8 · 12 · 16 · 20 · 24 · 32 · 40 · 48 · 64` px. Prohibidos `py-2.5`, `px-3.5`, `mb-3.5`, `p-[var(--esp-tarjeta)]`
con 1,125 rem y cualquier valor fuera de la lista.

| Token | Valor | Uso |
|---|---|---|
| `--esp-tarjeta` | `20px` (compacta: `16px`) | Padding interno de tarjetas |
| `--esp-celda-y` | `10px` (compacta: `6px`) | Padding vertical de celdas → filas de 40 px (compacta 32 px) |
| `--esp-celda-x` | `12px` (compacta: `8px`) | Padding horizontal de celdas |
| `--gap-grilla` | `16px` | Separación entre tarjetas en la grilla |
| `--gap-seccion` | `24px` | Separación vertical entre bloques de la página |

| Radio | Valor | Uso |
|---|---|---|
| `--radio-sm` | `4px` | Chips, insignias, barras de gráficos (extremo de datos), `kbd` |
| `--radio-md` | `6px` | Botones, campos, ítems de navegación, segmentados |
| `--radio-lg` | `10px` | Tarjetas, tablas, tarjeta de progreso |
| `--radio-xl` | `12px` | Diálogos, paleta de comandos, panel lateral (solo esquinas internas) |
| `--radio-pill` | `9999px` | Puntos de estado e interruptores |

| Altura de control | Valor |
|---|---|
| `sm` | 28 px (texto 12/16) |
| `md` (por defecto) | 32 px (texto 13/20) |
| `lg` | 36 px (texto 14/20) — solo en diálogos y bienvenida |
| Área táctil mínima | 24×24 px (WCAG 2.5.8); íconos-botón de 28 px |

**Movimiento:**

```css
--dur-rapida: 120ms;   /* hover, presión, cambio de color */
--dur-base: 160ms;     /* popovers, menús, pestañas, globos */
--dur-panel: 200ms;    /* diálogos, panel lateral, barra lateral colapsable */
--curva-salida: cubic-bezier(0.16, 1, 0.3, 1);   /* entradas */
--curva-entrada: cubic-bezier(0.7, 0, 0.84, 0);  /* salidas */
```

- Entrada de capas flotantes: `opacity 0→1` + `translateY(4px→0)` (popover) o `translateX(16px→0)` (panel
  lateral) o `scale(0.98→1)` (diálogo), con `--curva-salida`. Salida: solo `opacity` con `--dur-rapida`.
- Prohibido animar `width`, `height`, `top`, `left`, `box-shadow` o `filter` (solo `opacity` y `transform`),
  salvo el ancho de la barra lateral (`grid-template-columns`) con `--dur-panel`.
- `prefers-reduced-motion: reduce` ya está cubierto en `base.css`: no se toca.

**Foco (todas las superficies):** `outline: 2px solid var(--acento); outline-offset: 2px;` con
`border-radius` heredado. En campos: `box-shadow: 0 0 0 1px var(--acento)` + borde `--acento` (sin `outline`
duplicado). Nunca `outline: none` sin reemplazo.

---

## 3. Arquitectura de información y layout

### 3.1 Marco de la aplicación

```
┌──────────────┬──────────────────────────────────────────────────────────────┐
│ Barra lateral│ Barra superior (48 px, sticky)                               │
│ 232 px       ├──────────────────────────────────────────────────────────────┤
│ (56 px       │ Contenido: max-width 1280 px, centrado                       │
│ colapsada)   │   Encabezado de página (H1 + meta + acciones)                │
│              │   Grilla de 12 columnas, gap 16 px                           │
└──────────────┴──────────────────────────────────────────────────────────────┘
```

- Contenedor raíz: `display: grid; grid-template-columns: 232px 1fr;` (colapsada `56px 1fr`), transición de
  `grid-template-columns` con `--dur-panel`. El estado colapsado se persiste en `localStorage`
  (`inversor.barraLateral = "colapsada" | "expandida"`; dato de interfaz no sensible).
- Padding horizontal del contenido: 32 px (≥ 1440), 24 px (1024–1439), 16 px (< 1024). Padding superior 24 px,
  inferior 48 px (más 88 px extra mientras la tarjeta de progreso esté visible, §4.7).

### 3.2 Barra lateral (232 px)

- Fondo `--superficie`, borde derecho hairline `--borde`.
- **Cabecera (48 px):** logotipo `inversor.svg` 20 px + "Inversor" (14/20, 600) + botón colapsar (28 px,
  `PanelLeftClose`), alineado al alto de la barra superior.
- **Ítems:** alto 32 px, radio 6 px, padding `0 10px`, gap 10 px, ícono 16 px `--texto-3`, texto 13/20
  `--texto-2`. Hover: fondo `--elevado`, texto `--texto`. **Activo:** fondo `--elevado`, texto `--texto` 500,
  ícono `--acento`. Sin anillos ni bordes en el ítem activo.
- **Títulos de grupo:** 12/16, 500, `--texto-3`, *sentence case*, padding `16px 10px 4px`.
- **Estructura nueva (de 21 ítems en 6 grupos a 18 ítems en 4 grupos + pie):**

| Grupo | Ítems (ruta) |
|---|---|
| *(sin título)* | Resumen actual (`/mes`), Informe completo (`/informe`), Actividad (`/actividad`) |
| Mercados | Argentina (`/argentina`), Mundo (`/mundo`), Acciones y CEDEARs (`/acciones`), Bonos soberanos (`/bonos`), Pesos y tasas (`/pesos`), Fondos (`/fondos`) |
| Análisis | Observatorio (`/observatorio`), Planes 3 y 6 meses (`/planes`), Proyecciones (`/proyecciones`), Reglas y pruebas (`/estrategias`), Historial (`/historial`) |
| Mi cartera | Tenencias (`/cartera`), Costos y brokers (`/costos`) |
| **Pie fijo** (borde superior hairline) | Configuración (`/sistema`), Registros (`/registros`), y una línea 12/16 `--texto-3`: `v3.1.0` + botón tema (28 px) |

- **Se elimina el ítem "Órdenes · Inactivo"** de la navegación (R11): es ruido que no se puede usar. La
  explicación de que no envía órdenes ya vive en el aviso legal y en Configuración.
- **Colapsada (56 px):** solo íconos centrados en botones de 32×32; cada uno con `Globo` a la derecha (delay
  300 ms) con la etiqueta; títulos de grupo reemplazados por un separador hairline de 16 px de ancho.
- < 768 px: la barra lateral se oculta y se abre como panel desde la izquierda (264 px, nivel 2) con el botón
  `Menu` de la barra superior; cierra con `Escape`, clic en el velo o al navegar.

### 3.3 Barra superior (48 px)

- Fondo `--plano` sólido (sin `backdrop-blur`), borde inferior hairline `--borde`, `position: sticky; top: 0`.
- **Izquierda:** migas 13/20: grupo en `--texto-3` + `/` + pantalla en `--texto-2` (ej. `Análisis / Observatorio`).
  En `/mes` muestra solo "Resumen actual". El H1 **ya no vive en la barra superior** (pasa al encabezado de
  página, §3.4).
- **Derecha, en este orden, gap 8 px:**
  1. `IndicadorTrabajo` (solo si hay un trabajo en curso): chip `info` 24 px de alto: punto animado 6 px +
     `Generando informe · 3 de 8`. Clic → abre `/actividad/$trabajo`. Se elimina el chip duplicado actual.
  2. `FrescuraDatos`: chip neutro `Datos del 16 dic` + si hay avisos, punto `--cautela` + `6 avisos`. Clic →
     abre el panel lateral "Avisos sobre los datos".
  3. Disparador de búsqueda: botón falso-campo de **240 px fijos** (`min-width: 240px`), alto 28, fondo
     `--hundido`, borde `--borde-fuerte`, ícono `Search` 14 px + "Buscar o ir a…" `--texto-3` + `kbd` `Ctrl K`
     a la derecha. < 1024 px: se reduce a botón-ícono 28 px. **Nunca se trunca** (problema actual).
- Se elimina de la barra superior: chip de versión (→ pie de barra lateral) y botón de tema (→ pie).

### 3.4 Encabezado de página (componente nuevo `EncabezadoPagina`)

Todas las pantallas empiezan con él. Alto mínimo 56 px, margen inferior 24 px.

```
H1 (20/28, 600)                                         [controles de vista] │ [secundaria] [PRIMARIA]
Meta (13/20, --texto-2): Corrida #8 · Datos al 16 dic 2026 · ● 6 avisos
```

- Props: `titulo`, `meta?: ReactNode`, `controles?: ReactNode` (filtros/segmentados que afectan a toda la
  página), `acciones?: ReactNode` (máx. 1 primaria + 2 secundarias; más → menú `MoreHorizontal`).
- Separador vertical 1×20 px `--borde` entre `controles` y `acciones`.
- < 1024 px: `controles` y `acciones` bajan a una segunda fila, alineadas a la izquierda.

### 3.5 Paleta de comandos (`Ctrl K`)

Ya existe (`PaletaComandos.tsx`, `cmdk`). Ajustes:
- Diálogo nivel 2, ancho 640 px, `top: 15vh`, radio 12 px. Campo de 48 px sin borde, divisor hairline.
- Grupos: **Ir a** (todas las rutas), **Acciones** (Generar informe, Actualizar datos, Actualizar noticias,
  Aprobar corrida, Cambiar tema, Alternar densidad), **Instrumentos** (tickers del universo; al elegir → abre su
  pantalla de mercado con el ticker filtrado). Ítem 36 px, ícono 16 px, atajo a la derecha en `kbd`.
- Atajos globales registrados (mostrados en la paleta): `Ctrl K` paleta, `G` luego `R` Resumen, `G` luego `O`
  Observatorio, `N` Generar informe (solo si no hay trabajo en curso), `[` colapsar barra lateral.

### 3.6 Grilla y puntos de quiebre

| Nombre | Ancho de ventana | Barra lateral | Columnas útiles |
|---|---|---|---|
| `amplio` | ≥ 1440 px | 232 px | 12 |
| `laptop` | 1200–1439 px | 232 px | 12 |
| `laptop-sm` | 1024–1199 px | 56 px (colapsada por defecto si no hay preferencia guardada) | 12 |
| `estrecho` | 768–1023 px | oculta (panel) | 6 |
| `minimo` | < 768 px | oculta (panel) | 1 (todo apilado) |

La app es de escritorio; `minimo` debe funcionar (ventana angosta) pero no se optimiza para teléfono.

### 3.7 Resumen actual (`/mes`) — rediseño completo

Orden vertical en `amplio`/`laptop`:

| # | Bloque | Columnas | Contenido |
|---|---|---|---|
| 1 | `EncabezadoPagina` | 12 | H1 "Resumen actual"; meta `Corrida #8 · Datos al 16 dic 2026 · ● 6 avisos` (el enlace de avisos abre el panel lateral); `controles`: `Segmentado` **Perfil** `Largo plazo · Moderado · Alto`; `acciones`: `Aprobar corrida` (secundario, ícono `CircleCheck`) + `Generar informe` (primario, ícono `RefreshCw`). |
| 2 | Alertas críticas | 12 | Solo si existen alertas de nivel `peligro` o "sin plan para ese tope": `Alerta` de ancho completo. Las de nivel `cautela`/`info` sobre datos **no** se muestran acá (viven en el panel de avisos). |
| 3 | Fila KPI | 4 × 3 | `KpiCard` ×4: **Aporte a invertir** (editable, §4.1), **Rendimiento esperado**, **Pérdida en peores casos**, **Liquidez y reserva**. |
| 4a | Qué comprar ahora | 8 | `TablaFinanciera` (§4.2). Cabecera de tarjeta: título + subtítulo `Total asignado $ 2.500.000 · Sin asignar $ 0`; acciones `Copiar lista` y `Exportar CSV` como botones `fantasma sm`. |
| 4b | Composición | 4 | Barra apilada de clases + leyenda (§4.3) + pie "Límites" (§3.7.1). |
| 4c | Contexto de mercado | 4 (debajo de 4b) | Lista de 4 filas: Dólar CCL, Riesgo país, Inflación mensual, S&P 500 (los actuales `Mosaico`). |
| 5 | Fundamentos | 12 | Tarjeta con `Pestanas` (§3.7.2). |
| 6 | Visión del Observatorio | 6 | Teaser (§3.7.3). |
| 7 | Explicación con IA | 6 | Acordeón colapsado (§3.7.4). |

En `laptop-sm`: fila KPI pasa a 2×2 (cada KPI 6 columnas); 4a ocupa 12; 4b y 4c quedan lado a lado (6+6)
debajo. En `estrecho` y `minimo`: todo a 12/6/1 columnas en el orden de la tabla.

**Mapeo con el diseño anterior:**

| Elemento actual | Destino |
|---|---|
| Chip "Corrida #8" sobre la página | Se **fusiona** en la meta del encabezado |
| Banda "Avisos sobre los datos (6)" | Se **fusiona**: enlace `● 6 avisos` en la meta + chip de la barra superior; detalle en panel lateral |
| Tarjeta "Tu aporte actual" con campo + 3 tiles | Se **divide**: el campo se convierte en el KPI editable "Aporte a invertir"; los 3 tiles pasan a la fila KPI |
| Segmentado Largo plazo/Moderado/Alto dentro de la tarjeta | Se **mueve** a `controles` del encabezado (afecta a toda la página) |
| "Qué comprar ahora" | Se **conserva** (8 columnas) con la nueva tabla |
| "Reparto por clase" + "Límites que actuaron" | Se **fusionan** en "Composición" |
| 4 `Mosaico` de mercado al final | Se **mueven** a "Contexto de mercado" en la columna derecha |
| "Opciones y cartera objetivo", "Por qué esta cartera", "Riesgos y cambios", "Ajustes propuestos por la IA" | Se **fusionan** en "Fundamentos" con pestañas |
| "Observatorio económico · Visión de la IA" | Se **conserva** como teaser compacto |
| `BloqueIA` siempre expandido | Se **colapsa** en acordeón |
| Chip "v3.1.0" en la barra superior | Se **mueve** al pie de la barra lateral |
| Ítem "Órdenes · Inactivo" | Se **elimina** de la navegación |

#### 3.7.1 Pie "Límites" de Composición

Separado por hairline, alto 40 px, 13/20:
- Ningún límite actuó: ícono `ShieldCheck` 16 px `--texto-3` + "Ningún límite recortó la cartera".
- N límites actuaron: ícono `ShieldAlert` 16 px `--cautela` + "N límites recortaron la cartera" + botón
  `fantasma sm` "Ver" que abre un popover (nivel 2, 320 px) con la lista actual de límites.

#### 3.7.2 Fundamentos (pestañas)

`Pestanas` subrayadas (no "píldoras"): alto 40 px, texto 13/20 500, inactiva `--texto-2`, activa `--texto` con
subrayado 2 px `--acento` pegado al borde inferior hairline de la lista. Orden: **Por qué esta cartera** (por
defecto) · **Riesgos y cambios** · **Opciones y cartera objetivo** · **Ajustes de la IA** (solo si hay; con
contador en chip neutro). La pestaña activa se refleja en el parámetro de búsqueda `?fundamento=` de la ruta
(validado con zod en el enrutador) para que sea enlazable.

#### 3.7.3 Teaser del Observatorio

Tarjeta de 6 columnas: título "Visión del Observatorio" + fecha en `--texto-3`; dos líneas máximo por eje
(`Argentina:` y `Mundo:` en 500, texto con `line-clamp: 2`); pie con enlace "Abrir Observatorio →" (`--acento`).
Si no hay tesis: estado vacío compacto (§5.2) con CTA "Actualizar noticias".

#### 3.7.4 Explicación con IA (acordeón)

Fila de 56 px con: ícono `Sparkles` 16 px `--texto-3`, título "Explicación con IA", resumen de estado
(`Gemini · 5 de 6 secciones · US$ 0,03`) y chevron. Expandido: las secciones actuales de `BloqueIA` con su
botón "Reintentar" por sección. Colapsado por defecto; el estado se recuerda en la sesión (`sessionStorage`).

### 3.8 Plantillas para el resto de las pantallas

Cada pantalla usa `EncabezadoPagina` + una de estas plantillas. Ninguna pantalla mezcla plantillas.

| Plantilla | Estructura | Pantallas |
|---|---|---|
| **A · Tablero** | Fila KPI (2–4) + contenido principal 8 col + riel 4 col | Resumen actual, Tenencias, Costos y brokers |
| **B · Mercado** | Fila KPI (hasta 4, con sparkline) + gráfico principal 12 col (alto 320 px) con selector de plazo `1m · 3m · 6m · 1a · 5a` en la cabecera + `TablaFinanciera` 12 col con filtros rápidos | Argentina, Mundo, Acciones y CEDEARs, Bonos soberanos, Pesos y tasas, Fondos |
| **C · Lectura** | Columna de texto de 768 px máx. centrada + índice lateral fijo de 200 px (≥ 1200 px) | Informe completo, Planes (detalle), Historial (detalle), Observatorio → "Visión de la IA" |
| **D · Lista + detalle** | `TablaFinanciera` 12 col; clic en fila → panel lateral de 480 px con el detalle | Actividad, Historial, Registros, Reglas y pruebas, Observatorio → "Fuentes" y "Historial" |
| **E · Configuración** | Navegación secundaria vertical 200 px + formulario de 640 px máx. en secciones con título y descripción a la izquierda (240 px) y controles a la derecha | Configuración (`/sistema/*`) |
| **F · Asistente** | Sin barra lateral; tarjeta centrada de 560 px; `Pasos` arriba; acciones abajo a la derecha | Bienvenida |

**Observatorio:** plantilla mixta por pestaña, pero la página siempre tiene `EncabezadoPagina` con H1
"Observatorio", meta `15 fuentes activas · actualizado hace 2 h` y acción primaria "Actualizar noticias".
Pestañas subrayadas (como §3.7.2) reflejadas en `?pestana=`: Hoy (plantilla A), Visión de la IA (C),
Escenarios y señales (A: fila KPI del tablero de aciertos + lista de señales con chip de estado), Agenda (D),
Historial (D), Fuentes (D, con interruptor por fila; el interruptor deshabilitado no existe: una fuente sin URL
verificada no aparece).

---

## 4. Anatomía de componentes

Todos viven en `src/ui/` (genéricos) o `src/dominio/` (de negocio), con variantes vía
`class-variance-authority`. Cada componente nuevo o modificado tiene prueba de componente (render, estados,
teclado) en `componentes.test.tsx` o `dominio.test.tsx`.

### 4.1 `KpiCard` (nuevo, `src/dominio/KpiCard.tsx`) — reemplaza a `Mosaico` y a los tiles de `ResumenRiesgo`

```
┌──────────────────────────────────────┐  alto 112 px, padding 20 px, nivel 1, radio 10 px
│ Rendimiento esperado          ⓘ      │  etiqueta 12/16 500 --texto-2 ; ⓘ = procedencia (Cifra)
│ −1,2 %                     ╱╲_╱      │  valor 24/32 600 --texto tabular ; sparkline opcional 72×24
│ rango −3,8 % a 1,8 % · US$ −17,89    │  contexto 12/16 --texto-3 (1 línea, ellipsis)
└──────────────────────────────────────┘
```

- Props: `etiqueta`, `valor` + `formato` + `procedencia` (delegan en `Cifra`), `contexto?: ReactNode`,
  `variacion?: { valor: number; periodo: string }` (renderiza `Variacion` a la derecha del valor, 12/16),
  `serie?: number[]` (sparkline), `editable?: { alConfirmar(v: number): void }`.
- **Sparkline:** 72×24 px, línea 1,5 px `--texto-3` (o `--positivo`/`--negativo` solo si el KPI tiene
  `variacion` realizada), sin ejes, sin relleno, último punto con círculo de 3 px. `aria-hidden="true"` (el dato
  ya está en el valor).
- **Editable (Aporte a invertir):** el valor muestra un ícono `Pencil` 14 px `--texto-3` al hover/foco. Clic o
  `Enter` → se reemplaza por `CampoMonto` de 32 px del mismo ancho, con el valor seleccionado; `Enter` confirma,
  `Escape` cancela, perder el foco confirma. Validación inline (§5.3). El recálculo de compras es local e
  inmediato (como hoy).
- Valor `s/d`: se muestra literal `s/d` en `--texto-3`, mismo tamaño.

### 4.2 `TablaFinanciera` (evolución de `src/ui/Tabla.tsx`)

- Contenedor: tarjeta nivel 1 sin padding interno; la cabecera de tarjeta (título + acciones) con padding
  `16px 20px`; la tabla ocupa el ancho completo con su primer y último padding de celda en 20 px.
- **Encabezado:** alto 32 px, fondo `--superficie`, texto 12/16 500 `--texto-2`, borde inferior hairline,
  `position: sticky; top: 48px` (debajo de la barra superior) cuando la tabla supera el alto visible.
  Columnas ordenables: botón de ancho completo con ícono `ArrowUpDown` 12 px que aparece al hover y queda fijo
  (`ArrowUp`/`ArrowDown`, `--texto`) si está ordenada; `aria-sort` correcto.
- **Filas:** alto 40 px (compacta 32), divisor hairline `--borde` entre filas, **sin cebra**. Hover: fondo
  `--elevado` con `--dur-rapida`. Fila con foco de teclado (navegación con flechas): mismo fondo + anillo de
  foco interno `inset 0 0 0 2px var(--acento)`.
- **Alineación:** texto a la izquierda; **todo número a la derecha**, `tabular-nums`, 13/20; la columna de
  instrumento en `--fuente-mono` 500 13 px `--texto`; unidades y monedas con el mismo formato es-AR actual
  (`$ 508.000`, `20,3 %`). Columna de peso: número + barra de 40×4 px a la izquierda del número
  (`--borde-fuerte` pista, `--texto-3` relleno) — no usar colores semánticos para el peso.
- **Fila de totales/residuo** (ej. LIQUIDEZ): separada por borde superior `--borde-fuerte`, texto 500.
- **Acciones de fila:** columna final de 40 px sin encabezado visible (`aria-label` "Acciones"); el botón-ícono
  `MoreHorizontal` 28 px se ve solo con hover o foco de la fila (y siempre en táctil). Nunca más de un ícono
  visible por fila.
- **Filtros rápidos** (plantilla B y D): fila de 40 px encima de la tabla con campo de búsqueda de 240 px
  (filtra en cliente con `useMemo`) + hasta 3 `Segmentado`/`Selector` sm. Contador "12 de 48" a la derecha en
  `--texto-3`.
- \> 200 filas: virtualizar (regla existente de `07_frontend.md` §10) manteniendo alto fijo de fila.
- Scroll horizontal en anchos chicos: la primera columna queda fija (`position: sticky; left: 0`) con borde
  derecho hairline al desplazarse.

### 4.3 Gráficos (`src/graficos/`)

Reglas comunes (aplican a `GraficoBarras`, `MarcoGrafico` y cualquier serie temporal):

- **Grilla:** solo líneas horizontales, 1 px, `--borde`, máx. 5. Sin grilla vertical. Sin marco/borde del
  área de trazado. Línea base del eje Y en cero con `--borde-fuerte` cuando hay valores negativos.
- **Ejes:** etiquetas 11/16 `--texto-3` tabular; eje Y a la derecha en series de precios (estilo terminal),
  a la izquierda en barras. Formato es-AR abreviado (`1,2 M`, `350 k`, `5 %`).
- **Líneas:** 2 px, `stroke-linecap: round`, sin puntos salvo el último (círculo 4 px con anillo 2 px del color de
  `--superficie`). **Áreas:** relleno plano del color de la serie al 8 % de opacidad, sin degradé.
- **Barras:** ancho máx. 24 px, separación ≥ 2 px, radio 2 px solo en el extremo de datos, nacen de la base.
  Barra apilada de composición: alto 8 px, radio 4 px en los extremos del total, 2 px de separación
  (`--superficie`) entre segmentos.
- **Interacción (obligatoria):** crosshair vertical 1 px `--borde-fuerte` que sigue al puntero (y a las
  flechas ← → con foco en el gráfico), círculo de 6 px en cada serie en el punto activo, globo nivel 2
  (radio 6 px, padding 8×12, 12/16): fecha en `--texto-3` arriba, una fila por serie con punto de color 8 px +
  nombre `--texto-2` + valor `--texto` 500 tabular alineado a la derecha. El globo se desplaza para no salir del
  área visible.
- **Leyenda:** siempre presente con ≥ 2 series, arriba a la izquierda, 12/16, punto 8 px + nombre; con ≤ 4
  series además etiqueta directa al final de cada línea.
- **Cabecera del gráfico:** título 15/22 + `aria-describedby`; a la derecha selector de plazo (`Segmentado sm`)
  y botón **"Ver como tabla"** (`fantasma sm`, ícono `Table2`) — R6.
- **Prohibido:** tortas, donas, 3D, doble eje Y, degradés, sombras en marcas, animaciones de entrada de
  series.

### 4.4 Botones

| Variante | Fondo | Texto | Borde | Hover | Uso |
|---|---|---|---|---|---|
| `primario` | `--primario-fondo` | `--primario-texto` | ninguno | `--primario-hover` | Una por pantalla |
| `secundario` | `--superficie` | `--texto` | `1px --borde-fuerte` | fondo `--elevado` | Acciones secundarias |
| `fantasma` | transparente | `--texto-2` | ninguno | fondo `--elevado`, texto `--texto` | Acciones terciarias, de tarjeta y de fila |
| `peligro` | transparente | `--negativo` | `1px --negativo-borde` | fondo `--negativo-fondo` | Solo acciones destructivas |
| `enlace` | transparente | `--acento` | ninguno | subrayado 1 px, offset 3 px | Navegación dentro de texto |

- Alturas §2.5; padding horizontal `sm` 10 px, `md` 12 px, `lg` 16 px; gap ícono-texto 6 px; ícono 14 px
  (`sm`) / 16 px (`md`, `lg`); radio 6 px; texto 13/20 500 (`sm` 12/16).
- Sin sombra en ningún botón. Estado presionado: `transform: translateY(0.5px)` con `--dur-rapida`.
- `cargando`: spinner 14 px reemplaza al ícono, el texto se conserva o cambia a gerundio desde `TEXTOS`
  ("Generando…"), `aria-busy="true"`, ancho mínimo fijado para que el botón no cambie de tamaño.
- **Botón "Generar informe" con trabajo en curso:** deshabilitado con `cargando` y texto
  `Generando · 3 de 8` (se actualiza en vivo, región `aria-live="polite"`). Nunca habilitado mientras el
  servidor reporte un trabajo `informe_mensual` en curso (corrige el problema de la captura).

### 4.5 Formularios

- Campo: alto 32 px, fondo `--hundido`, borde `1px --borde-fuerte`, radio 6 px, padding `0 10px`, texto
  14/20; placeholder `--texto-3`. Hover: borde `--texto-3`. Foco: borde `--acento` + `box-shadow 0 0 0 1px
  var(--acento)`. Error: borde `--negativo` + mensaje 12/16 `--negativo` debajo con ícono `CircleAlert` 12 px,
  enlazado con `aria-describedby`; `aria-invalid="true"`.
- Etiqueta arriba (12/16 500 `--texto-2`, margen 6 px); ayuda opcional debajo (12/16 `--texto-3`).
- `CampoMonto`: prefijo `$` dentro del campo en `--texto-3`, valor alineado a la derecha, `tabular-nums`,
  formato es-AR mientras se escribe.
- `Segmentado`: pista `--hundido` con borde `--borde`, alto 32 (sm 28), padding 2 px; opción activa fondo
  `--elevado`, texto `--texto` 500, borde `--borde-fuerte`; inactiva `--texto-2`. Navegable con flechas
  (`role="radiogroup"`).
- Interruptor (`Switch` de Radix): 32×18 px, pista `--borde-fuerte` → `--primario-fondo` al activar.

### 4.6 Confirmaciones y acciones sensibles

| Tipo de acción | Patrón |
|---|---|
| Reversible y local (cambiar perfil, tema, densidad) | Sin confirmación. Efecto inmediato. |
| Persistente pero no destructiva (**Aprobar corrida**, guardar configuración) | `Dialogo` de confirmación de 480 px: título en infinitivo ("¿Aprobar la corrida #8?"), resumen de 2–4 líneas con los datos clave (total asignado, perfil, cantidad de instrumentos), botones `secundario` "Cancelar" + `primario` "Aprobar corrida". Tras confirmar: aviso `sonner` de éxito. |
| Destructiva o irreversible (borrar una fuente propia, borrar una clave de IA) | `Dialogo` con botón `peligro` y texto explícito de la consecuencia ("Se borra la clave guardada en el Administrador de credenciales. No se puede deshacer."). El foco inicial va a "Cancelar". |
| Con costo (análisis con IA de un proveedor pago) | El botón muestra el costo estimado (`Generar con IA · ~US$ 0,03`); si supera el tope configurado, el botón se deshabilita con globo explicativo. |

Diálogos: nivel 2, radio 12 px, padding 24 px, título 15/22 600, cuerpo 14/20 `--texto-2`, acciones abajo a la
derecha con gap 8 px. `Escape` cierra (salvo el aviso legal, que no es descartable).

### 4.7 Capas flotantes

- **Panel lateral (`PanelLateral`):** desde la derecha, ancho 480 px (≥ 1200) / 400 px (1024–1199) / 100 %
  (< 768); nivel 2; cabecera de 56 px con título 15/22 y botón cerrar 28 px; cuerpo con scroll propio y padding
  24 px; pie opcional de 64 px con acciones. Usos: avisos sobre los datos, detalle de instrumento, detalle de
  fila en plantilla D, procedencia extendida.
- **Tarjeta de progreso (`TarjetaProgreso`):** fija abajo a la derecha a 16 px de los bordes, ancho 320 px,
  nivel 2, radio 10 px. Contenido: título 13/20 600, barra de progreso 4 px (`--hundido` pista, `--acento`
  relleno, radio 2 px), paso actual 12/16 `--texto-2`, botones `fantasma sm` "Ver detalle" y "Cancelar".
  Botón para **minimizar** a una píldora de 32 px de alto (`Generando · 3 de 8`). Mientras está visible, el
  contenido principal suma 88 px de padding inferior: **nunca tapa contenido ni queda cortada** por el borde
  (usar `right: 16px` respecto del viewport, `max-width: calc(100vw - 32px)`).
- **Avisos (`sonner`):** posición `bottom-left` (no compiten con la tarjeta de progreso), ancho 360 px, nivel 2,
  máx. 3 visibles. Éxito 4 s, informativo 4 s, error 8 s con acción opcional. Texto 13/20, ícono 16 px del
  color semántico, sin bordes de color a la izquierda.
- **Globos (`Globo`):** delay de apertura 400 ms (300 ms en barra lateral colapsada), radio 6 px, padding
  6×10, 12/16, máx. 280 px de ancho.

### 4.8 Chips, insignias e indicadores

- `Chip`: alto 20 px, padding `0 8px`, radio 4 px, texto 12/16 500, fondo `-fondo` + texto semántico + borde
  `-borde`. Variante neutra con `--neutral*`. Opcional punto de 6 px antes del texto.
- Punto de estado: 6 px, `--radio-pill`; animación de pulso solo para "en curso" (`opacity` 1↔0.4, 1,2 s).
- `kbd`: alto 18 px, padding `0 4px`, radio 4 px, borde `--borde-fuerte`, fondo `--hundido`, 11/16 mono.

---

## 5. Estados de interfaz y microinteracciones

### 5.1 Carga (esqueletos con la geometría final)

- Prohibidos los spinners centrados de página. Spinner solo dentro de botones (14 px) y en el punto de
  `IndicadorTrabajo`.
- `Esqueleto` (`src/ui/Esqueleto.tsx`): bloque `--elevado`, radio 4 px, animación `opacity` 0,55↔1 en 1,4 s
  `ease-in-out` infinita (desactivada con movimiento reducido). Cada pantalla exporta su esqueleto
  con la misma grilla que el contenido final:
  - `KpiCard`: barra 96×12 (etiqueta) + barra 128×24 a 12 px (valor) + barra 160×12 a 8 px (contexto).
  - `TablaFinanciera`: encabezado real (los títulos de columna se conocen) + 8 filas de 40 px con barras de
    ancho 60 % de cada columna, alineadas como el dato (derecha en números).
  - Gráfico: área de 320 px con 5 líneas horizontales de grilla reales y una barra 120×12 de título.
- Esqueleto visible recién a los 150 ms (evita parpadeo en cargas rápidas); mínimo 300 ms una vez mostrado.
- Recargas en segundo plano (`isFetching` con datos previos): no se muestra esqueleto; un indicador de 2 px
  `--acento` en el borde superior de la tarjeta afectada.

### 5.2 Estados vacíos

`EstadoVacio`: centrado en el área del componente que reemplaza (no en la página), ícono 20 px dentro de un
círculo de 40 px `--elevado`, título 14/20 600 `--texto`, descripción 13/20 `--texto-2` máx. 48ch, **una**
acción (`secundario md`, o `primario` si es la única acción de la pantalla). Textos en `TEXTOS.vacios`.

| Contexto | Título | Acción |
|---|---|---|
| Resumen sin informe | "Todavía no generaste ningún informe" | `primario` "Generar informe" |
| Tenencias vacía | "No cargaste tenencias" | "Importar CSV" |
| Observatorio sin tesis | "Todavía no hay una lectura de noticias" | "Actualizar noticias" |
| Tabla filtrada sin resultados | "Ningún resultado para «texto»" | `fantasma` "Limpiar filtros" |
| Límites (vacío normal) | No es un estado vacío: es la línea "Ningún límite recortó la cartera" (§3.7.1) | — |

### 5.3 Errores y respuesta

- **Error de carga de un bloque:** `EstadoError` dentro del bloque (no de la página) con ícono `CircleAlert`
  `--negativo`, mensaje del `TEXTOS`, y botón "Reintentar". El resto de la pantalla sigue usable.
- **Error de envío de formulario:** validación inline al perder el foco y al enviar (zod + react-hook-form); el
  primer campo inválido recibe el foco; resumen de errores arriba del formulario solo si hay ≥ 3.
- **Errores de acción (servidor):** aviso `sonner` de error con el motivo legible + acción "Ver registros" si
  aplica. Nunca mostrar trazas ni códigos internos.
- **Actualizaciones optimistas** (con reversión + aviso de error): activar/desactivar fuente del Observatorio,
  cambiar tema, cambiar densidad, cambiar perfil por defecto. **No** optimistas: aprobar corrida, generar
  informe, guardar claves (esperan respuesta del servidor).
- **Cifras que cambian por recálculo local** (aporte, perfil): transición de color de 120 ms a `--texto` desde
  `--acento` en el valor que cambió (destello sutil), sin animar los dígitos. Región `aria-live="polite"`
  anuncia "Compras recalculadas".

### 5.4 Transiciones y foco

| Interacción | Propiedad | Duración | Curva |
|---|---|---|---|
| Hover de ítems, filas, botones | `background-color`, `color`, `border-color` | 120 ms | `ease-out` |
| Popover / menú / selector / globo | `opacity`, `transform: translateY(4px)` | 160 ms | `--curva-salida` |
| Diálogo | `opacity`, `transform: scale(0.98)` | 200 ms | `--curva-salida` |
| Panel lateral | `opacity`, `transform: translateX(16px)` | 200 ms | `--curva-salida` |
| Colapsar barra lateral | `grid-template-columns` | 200 ms | `--curva-salida` |
| Cambio de pestaña | subrayado `transform: translateX` | 160 ms | `--curva-salida` |
| Cierre de cualquier capa | `opacity` | 120 ms | `--curva-entrada` |

Foco visible siempre (§2.5). Orden de foco: barra superior → encabezado de página (controles, acciones) →
contenido en orden de lectura. "Saltar al contenido" se conserva.

---

## 6. Prohibido para el implementador

1. **Degradés** de cualquier tipo (fondos, botones, áreas de gráficos, texto). En particular los violetas/azules
   "estilo IA" y los `radial-gradient` del fondo actual.
2. **Sombras en tarjetas** o cualquier superficie de nivel 1; sombras difusas grandes; `box-shadow` de color.
3. **Bordes de más de 1 px** (salvo el anillo de foco de 2 px y el subrayado de la pestaña activa) y bordes de
   color a la izquierda de tarjetas o avisos.
4. **Romper la alineación tabular:** números con dígitos proporcionales, números alineados a la izquierda o
   centrados en tablas, cifras con distinta cantidad de decimales en una misma columna.
5. **Color semántico en proyecciones** (rojo para un rendimiento esperado negativo) y **color como único
   portador de significado** (siempre ícono o signo + texto).
6. **Texto de relleno** (`Lorem ipsum`, "Título", "Descripción", números inventados): todo texto sale de
   `TEXTOS`; todo número, de la API; lo que falta es `s/d`.
7. **Emojis** en la interfaz. Íconos solo de `lucide-react`, trazo 1,5 px (`strokeWidth={1.5}`), 14/16/20 px.
8. **Mayúsculas sostenidas**, pesos 700+, texto de lectura < 12 px, más de 3 tamaños tipográficos distintos
   dentro de una misma tarjeta.
9. **Más de un botón `primario`** por pantalla, o botones de acción repetidos (la misma acción en cabecera y
   cuerpo).
10. **Spinners de página completa** o esqueletos genéricos que no respeten la geometría.
11. **Paquetes nuevos**, fuentes desde internet, `dangerouslySetInnerHTML`, estilos en línea con colores
    literales (todo color pasa por un token).
12. **Tortas, donas, gráficos 3D, doble eje Y**, animaciones de entrada de series.
13. Valores de espaciado fuera de la escala de 4 px o radios fuera de `--radio-*`.
14. Cambiar `--s1..--s8`, renombrar "Ver como tabla" o quitar el botón ⓘ de procedencia.
15. Agregar cualquier UI que sugiera envío de órdenes a brokers.

---

## 7. Plan de implementación y verificación

Trabajo en `v3/e31-rediseno-interfaz`. Cada fase termina con su verificación en verde y un commit. Comandos
desde `D:\trading\interfaz` salvo indicación.

### Fase 0 — Preparación

- Crear la rama desde `main`. Leer este documento, `07_frontend.md`, `08_diseno_visual.md` y `AGENTS.md`.
- Escribir el plan en `instrucciones/planes/2026-12-xx-v3-e31-rediseno-interfaz.md`.
- Correr `npm run verificar` y `npx playwright test` **antes de tocar nada** y guardar los resultados como base.

### Fase 1 — Tokens y layout base

1. Reescribir `src/estilos/tokens.css` con §2.1–2.5 (mismos nombres + nuevos). Conservar `--s1..--s8`,
   `--gris1`, `--gris2` y los `--z-*` sin cambios.
2. `base.css`: quitar el `radial-gradient`, agregar `@font-face` (§2.4), `tabular-nums` global, `font-feature-settings`.
3. Escribir `instrucciones/planes/ADR-002-tipografia-autoalojada.md` (contexto: pedido de la persona del
   16/12/2026; decisión: Inter + JetBrains Mono autoalojadas con OFL; consecuencias: sin red, CSP sin cambios,
   respaldo Segoe UI Variable). Si los `.woff2` no están, anotar el pendiente.
4. Marco (`__raiz.tsx`): grilla de §3.1, barra lateral §3.2 (nueva agrupación, pie con versión y tema, sin
   "Órdenes"), barra superior §3.3, componente `EncabezadoPagina` §3.4.
5. **Pruebas primero:** prueba de componente para `EncabezadoPagina` (renderiza título, meta, una primaria) y
   para la navegación (no existe el ítem "Órdenes"; el ítem activo tiene `aria-current="page"`; la barra
   colapsada muestra globos).

**Verificación Fase 1:** `npm run verificar` verde · `uv run python ..\scripts\validar_paleta.py` verde (desde
`interfaz/`: `uv run python ../scripts/validar_paleta.py`) · revisión en el navegador con el servidor de
pruebas (`uv run python interfaz/e2e/servidor_prueba.py --sembrado` desde la raíz) en claro y oscuro a 1440,
1280, 1024 y 760 px de ancho: el buscador nunca se trunca, no hay degradés, ningún número proporcional.

### Fase 2 — Componentes core

`KpiCard` (§4.1), `TablaFinanciera` (§4.2), gráficos (§4.3), botones (§4.4), formularios y `Segmentado`
(§4.5), `Dialogo` de confirmación (§4.6), `PanelLateral`, `TarjetaProgreso`, `sonner`, `Globo` (§4.7), chips
(§4.8), `Esqueleto` y `EstadoVacio` (§5). Agregar cada uno al muestrario (`/sistema/muestrario`) con todas
sus variantes y estados (carga, vacío, error, `s/d`).

**Pruebas primero** (vitest + Testing Library): `KpiCard` editable (Enter confirma, Escape cancela, valor
inválido muestra error); `TablaFinanciera` (orden con `aria-sort`, números alineados a la derecha vía clase,
acciones de fila accesibles por teclado); botón primario con `cargando` mantiene el ancho y expone
`aria-busy`; esqueleto no aparece antes de 150 ms (temporizadores falsos).

**Verificación Fase 2:** `npm run verificar` verde · axe del muestrario sin violaciones en claro y oscuro.

### Fase 3 — Pantallas

1. Resumen actual según §3.7 completo (incluye el botón "Generar informe" deshabilitado con trabajo en curso y
   la confirmación de "Aprobar corrida").
2. Observatorio según §3.8.
3. Resto de pantallas con su plantilla de §3.8, una por commit, en este orden: Argentina, Mundo, Acciones,
   Bonos, Pesos, Fondos, Planes, Proyecciones, Reglas y pruebas, Historial, Tenencias, Costos y brokers,
   Actividad, Registros, Informe completo, Configuración, Bienvenida.
4. Actualizar los recorridos de `e2e/e2e.spec.ts` y `e2e/a11y.spec.ts` que cambien de estructura, **sin
   quitar aserciones** (R12). Agregar un recorrido nuevo: con un trabajo en curso, "Generar informe" está
   deshabilitado y muestra el progreso.

**Verificación Fase 3:** `npm run verificar` · `npx playwright test e2e.spec.ts a11y.spec.ts` verdes · en cada
pantalla, a 1366×768, la respuesta principal (KPI + acción primaria) es visible sin scroll.

### Fase 4 — Estados, pulido y cierre

1. Revisar §5 pantalla por pantalla (carga, vacío, error, `s/d`).
2. Buscar y eliminar: `--sombra-1`/`--sombra-2` en superficies de nivel 1, `uppercase`, `font-bold`,
   `tracking-wide`, valores de espaciado fuera de escala (`grep -rnE "py-2\.5|px-3\.5|mb-3\.5|text-\[1[01]px\]" src`
   debe quedar vacío salvo ejes de gráficos), colores literales en `className` (`grep -rnE "#[0-9a-fA-F]{6}" src --include=*.tsx`
   vacío).
3. Regenerar capturas de regresión visual: `npx playwright test visual.spec.ts --update-snapshots`, revisar
   **cada** imagen nueva a ojo y listar en el informe las pantallas cuya captura cambió (son todas: es un
   rediseño). Regenerar también las capturas del README (`instrucciones/planes/capturas_observatorio/`) con el
   servidor de pruebas sembrado — nunca con datos reales.
4. Agregar al principio de `08_diseno_visual.md` una nota que remita a este documento para §2, §3, §6 y §7.
5. Correr `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1` desde la raíz: 12/12 en
   verde. Si falla `test_aporte.py` solo por `FailedHealthCheck` de Hypothesis (flake conocido y documentado en
   `decisiones_autonomas.md`), correrlo aislado y dejarlo asentado; cualquier otra falla se corrige.
6. Informe de la etapa en `instrucciones/planes/` + `avance_v3.md` + `ESTADO.md`, commit y **parar sin unir a
   `main`**.

### Checklist final (el agente la tilda en su informe)

- [ ] Ningún paquete nuevo en `package.json` ni `package-lock.json`.
- [ ] `tokens.css` contiene exactamente los HEX de §2.1–2.2; `--s1..--s8` sin cambios; `validar_paleta.py` verde.
- [ ] Sin `radial-gradient`/`linear-gradient` en `src/` (salvo las tramas `trama-positivo`/`trama-negativo`
      de accesibilidad en modo de colores forzados/impresión, que se conservan).
- [ ] `font-variant-numeric: tabular-nums` aplicado globalmente; tickers en mono.
- [ ] Una sola acción `primario` por pantalla.
- [ ] "Generar informe" deshabilitado con progreso mientras hay un trabajo en curso.
- [ ] Buscador de 240 px que no se trunca a ≥ 1024 px; versión en el pie de la barra lateral.
- [ ] Ítem "Órdenes" eliminado de la navegación.
- [ ] Todo gráfico con "Ver como tabla", crosshair, leyenda y `aria-describedby`.
- [ ] Toda cifra con procedencia conserva el botón ⓘ; faltantes como `s/d`.
- [ ] Esqueletos con geometría real; sin spinners de página.
- [ ] `TarjetaProgreso` no tapa contenido ni queda cortada a 1024 px de ancho.
- [ ] axe sin violaciones en claro y oscuro; navegación completa con teclado.
- [ ] `npm run verificar`, Playwright y `scripts\verificar.ps1` en verde; capturas visuales revisadas y
      listadas en el informe.
