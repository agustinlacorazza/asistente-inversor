# 07 · Frontend (React + TypeScript)

## 1. Objetivos

- Una interfaz rápida, accesible y consistente, construida con componentes y no con HTML en cadenas.
- Tipos compartidos con el servidor (generados del contrato OpenAPI): si el servidor cambia un campo, la
  interfaz no compila.
- Cero recursos externos: todo se empaqueta en `software/web/`.

## 2. Dependencias (lista cerrada)

| Paquete | Para qué |
|---|---|
| `react`, `react-dom` (19) | Interfaz |
| `typescript` (`strict`), `vite`, `@vitejs/plugin-react` | Lenguaje y construcción |
| `@tanstack/react-router` | Rutas tipadas (con parámetros de búsqueda validados) |
| `@tanstack/react-query` | Estado del servidor, caché, reintentos, invalidación |
| `openapi-typescript`, `openapi-fetch` | Tipos y cliente generados del contrato |
| `zod`, `react-hook-form`, `@hookform/resolvers` | Formularios y validación |
| `tailwindcss` (v4), `@tailwindcss/vite` | Estilos con tokens |
| `radix-ui` (primitivas) + componentes de shadcn/ui copiados en `src/ui/` | Diálogos, menús, pestañas, globos, selects accesibles |
| `class-variance-authority`, `clsx`, `tailwind-merge` | Variantes de componentes |
| `lucide-react` | Iconos de interfaz |
| `cmdk` | Paleta de comandos (Ctrl+K) |
| `d3-scale`, `d3-shape`, `d3-array`, `d3-time` | Escalas y formas de los gráficos (sin manipular el DOM) |
| `sonner` | Avisos breves (toasts) accesibles |

**Desarrollo:** `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/user-event`, `msw`,
`@playwright/test`, `@axe-core/playwright`, `eslint` (configuración plana) con `typescript-eslint` (strict),
`eslint-plugin-react-hooks`, `eslint-plugin-jsx-a11y`, `prettier`.

Prohibido: librerías de gráficos completas, librerías de estado global pesadas, cualquier paquete que cargue
recursos de internet, fuentes tipográficas descargables, analítica.

Instalación siempre con `npm ci --ignore-scripts` (los paquetes no ejecutan scripts al instalarse); si alguno
lo necesita de verdad, se documenta en un ADR.

## 3. Estructura

```text
interfaz/src/
├── main.tsx                 # arranque: sesión, router, query client, tema
├── api/
│   ├── esquema.d.ts         # GENERADO desde OpenAPI (no editar)
│   ├── cliente.ts           # openapi-fetch con credentials: "same-origin" y cabecera X-Inversor
│   ├── errores.ts           # problem+json → ErrorApi con title/detail en español
│   ├── sesion.ts            # canje del secreto de arranque (#k=) por la cookie
│   └── eventos.ts           # suscripción SSE con reconexión y Last-Event-ID
├── rutas/                   # una carpeta por pantalla (ver 08 §7)
│   ├── __raiz.tsx           # marco: barra lateral, cabecera, pie, paleta de comandos
│   ├── mes/  argentina/  mundo/  acciones/  bonos/  pesos/  fondos/
│   ├── planes/  proyecciones/  estrategias/  historial/  cartera/  ordenes/
│   └── sistema/             # datos y perfil, IA, fuentes, diagnóstico, respaldos
├── funciones/               # lógica de interfaz por tema (hooks y componentes de dominio)
│   ├── informe/  planes/  ia/  perfil/  trabajos/  procedencia/
├── ui/                      # componentes base del sistema de diseño (08 §6)
├── graficos/                # Lineas, Barras, BarrasApiladas, Abanico, Mosaico, Calor, Chispa, ejes, globo
├── formato/                 # números, montos, fechas, s/d (es-AR)
├── textos/                  # catálogo de textos fijos y glosario
├── estilos/                 # tokens.css, base.css, tailwind (@theme)
└── pruebas/                 # utilidades de prueba, manejadores MSW
```

Reglas: una pantalla no importa archivos de otra pantalla; lo compartido va a `funciones/` o `ui/`. Archivos de
≤ 300 líneas; componentes de ≤ 150 líneas.

## 4. Rutas

| Ruta | Pantalla | Parámetros de búsqueda |
|---|---|---|
| `/` → `/mes` | Este mes (inicio) | `plan`, `horizonte`, `monto` (para compartir el estado en la ventana) |
| `/informe`, `/informe/$corrida` | Informe del mes completo, con el análisis con IA por secciones (`14` §6) | `version`, `seccion` |
| `/actividad`, `/actividad/$trabajo` | Actividad: lo que hace el sistema, en vivo (`14` §7) | `tipos`, `vista` (`simple` o `tecnica`) |
| `/costos` | Costos y brokers (`13` §8) | `broker` |
| `/argentina`, `/mundo` | Contexto | `plazo` (`1m`,`3m`,`6m`,`1a`,`5a`) |
| `/acciones`, `/bonos`, `/pesos`, `/fondos` | Instrumentos | `plazo`, `orden`, `instrumento` (abre el panel lateral) |
| `/planes`, `/planes/$id` | Planes guardados y detalle | — |
| `/proyecciones` | Simulador | parámetros del simulador |
| `/estrategias` | Reglas y prueba histórica | `regla` |
| `/historial`, `/historial/$corrida` | Corridas anteriores | — |
| `/cartera` (E12) | Tenencias reales | — |
| `/ordenes` (E13) | Órdenes | `estado` |
| `/sistema`, `/sistema/ia`, `/sistema/perfil`, `/sistema/fuentes`, `/sistema/diagnostico`, `/sistema/respaldos`, `/sistema/actualizaciones`, `/sistema/datos`, `/sistema/acerca` | Sistema | — |
| `/bienvenida` | Primer uso: importar o empezar de cero (`08` §7.14) | `paso` |

El aviso de actualización (`08` §7.16) vive en el armazón de la app, no en una ruta: consulta
`GET /api/v1/app/actualizacion` al abrir y cada 60 s mientras el estado sea `buscando` o `descargando`.

Navegación con historial del navegador (no `#`). El servidor devuelve `index.html` para estas rutas.

## 5. Estado

- **Del servidor**: TanStack Query. Claves jerárquicas: `["informe","ultimo"]`, `["planes","paquete",huella]`,
  `["ia"]`, `["fuentes"]`, etc. `staleTime` 60 s salvo el paquete (por `ETag`, infinito hasta invalidar).
  Al terminar un trabajo (`evento fin`) se invalidan `["informe"]`, `["planes"]` y `["fuentes"]`.
- **De la interfaz**: estado local de React; preferencias (tema, densidad, barra lateral) en
  `/api/v1/preferencias` con copia en `localStorage` para pintar sin parpadeo al abrir.
- **De la URL**: lo que convenga conservar al volver (plazo, plan, filtros) va en parámetros de búsqueda
  validados con Zod.
- Nada de estado global adicional.

## 6. Cliente de la API

- Generación: `scripts/exportar_openapi.py` escribe `codigo/openapi.json` (en git desde E6, `16` D-04);
  `npx openapi-typescript ../codigo/openapi.json -o src/api/esquema.d.ts` escribe los tipos.
  `exportar_openapi.py --verificar` y `verificar.ps1` regeneran y fallan si hay diferencias sin commitear.
- Cuerpos, respuestas y catálogo de códigos de error (`Problema.codigo`): `16` §2. La interfaz decide por
  `codigo`, nunca por el texto de `title`.
- Todas las llamadas con `credentials: "same-origin"`; las que no son `GET` llevan además la cabecera
  `X-Inversor: 1` (el servidor las rechaza sin ella, ver `09_seguridad.md` T1).
- Errores `problem+json` se convierten en `ErrorApi` y se muestran con `title` y `detail` tal cual (ya vienen en
  español y legibles). Error de red: "No se pudo conectar con Inversor. Cerrá y volvé a abrir la aplicación."
- Recalcular planes: espera de 150 ms sin cambios, `AbortController` para cancelar el pedido anterior, resultado
  previo visible y atenuado (`aria-busy`) mientras llega el nuevo.
- Progreso: `EventSource` a `/trabajos/{id}/eventos`, con reconexión automática; si la conexión se corta más de
  10 s, se consulta `GET /trabajos/{id}`.

## 7. Formato (es-AR)

Una sola implementación en `src/formato/` y una tabla de casos compartida con Python
(`codigo/tests/datos_sinteticos/formato_casos.json`) que ambas pruebas usan.

| Tipo | Ejemplo | Regla |
|---|---|---|
| Número | `1.234.567,89` | Punto de miles, coma decimal |
| Pesos | `$ 1.234.567` | Sin decimales salvo < $ 100 |
| Dólares | `US$ 12.345` | Sin decimales salvo < US$ 100 |
| Porcentaje | `12,3%` | Sin espacio; 1 decimal por defecto |
| Variación | `+3,4%` · `−2,1%` | Signo siempre; menos tipográfico `−` |
| Puntos porcentuales | `+2 pp` | Para diferencias de pesos |
| Grande | `1,2 M` · `345 mil` | En mosaicos y ejes |
| Fecha corta | `8 dic 2026` | Mes en minúscula, sin punto |
| Fecha numérica | `08/12/2026` | En tablas |
| Mes | `diciembre de 2026` | En títulos |
| Sin dato | `s/d` | Siempre, para `null`, `undefined`, `NaN` |

Las cifras se muestran con `font-variant-numeric: tabular-nums` y alineadas a la derecha en tablas.

Ingreso de montos: el campo acepta `150000`, `150.000` o `150.000,50`; muestra el valor formateado al salir del
campo; teclado numérico (`inputMode="decimal"`); flechas arriba y abajo suman o restan $ 10.000.

## 8. Accesibilidad (obligatorio)

Nivel WCAG 2.2 AA. Detalle visual en `08_diseno_visual.md` §10. En código:

- Primitivas de Radix para diálogos, menús, pestañas, globos y selects (foco atrapado, `Escape`, roles ARIA).
- Navegación completa con teclado; orden de foco lógico; enlace "Saltar al contenido".
- Cada gráfico tiene título, descripción breve (`aria-describedby`) y un botón "Ver como tabla".
- Regiones vivas (`aria-live="polite"`) para el progreso y los recálculos.
- `eslint-plugin-jsx-a11y` sin advertencias; axe sin violaciones en las pruebas e2e.

## 9. Seguridad en el código de la interfaz

- Prohibido `dangerouslySetInnerHTML`, `eval`, `new Function`, `innerHTML`, `document.write` (regla de ESLint
  `no-restricted-syntax` / `no-restricted-properties` que falla la verificación).
- Enlaces externos: componente `EnlaceExterno` que solo acepta `https:` y abre en el navegador del sistema
  (pywebview intercepta la navegación externa, ver `10_escritorio.md` §2).
- Claves de API: el campo es `type="password"`, `autoComplete="off"`, `spellCheck={false}`; el valor vive en el
  estado del formulario solo hasta enviarlo y se borra al terminar (éxito o error). Nunca va a `localStorage`, a
  la URL ni a mensajes de error.
- Política de seguridad de contenido sin `unsafe-inline` ni `unsafe-eval` para scripts (ver `09_seguridad.md`
  §5). Vite se configura para no generar scripts en línea.

## 10. Rendimiento

- División de código por ruta (cada pantalla se carga al entrar). Paquete inicial ≤ 250 KB comprimido.
- Gráficos con muchas series: memoizar escalas y caminos; ≤ 2.000 puntos por serie (reducción con
  "largest-triangle-three-buckets" si hay más).
- Tablas largas (historial, auditoría): paginadas desde el servidor; virtualizadas si superan 200 filas.
- Prohibido recalcular en cada render lo que depende solo de datos: `useMemo` con dependencias exactas.

## 11. Pruebas de la interfaz

Ver `11_calidad_y_pruebas.md` §6 y §7. Mínimo por pantalla: una prueba de componente con MSW (carga, vacío,
error) y un recorrido e2e en Playwright contra el servidor real con base sintética.
