# SPEC_V4_ESTADO_DEL_ARTE — Inversor v4

> Documento maestro para que **Gemini** implemente Inversor v4 de punta a punta, por fases. Es autosuficiente:
> cada decisión está bajada a flujo, contrato JSON, archivo, token o criterio verificable.
>
> **Jerarquía de documentos:** `AGENTS.md` (reglas del proyecto) > **este documento** >
> `instrucciones/18_rediseno_interfaz/DESIGN_SYSTEM_AND_UX_SPEC.md` (E31) > `instrucciones/13_estado_del_arte/*`.
> Este documento **reemplaza** la §3 (arquitectura de información) de E31 y **conserva** sus tokens (§2),
> componentes (§4), estados (§5) y anti-patrones (§6), que se resumen acá para que no haga falta abrirlo.
>
> **Fecha:** 16/12/2026. **Versión de partida:** 3.1.0 (`main` en `d877d58`).

---

## 0. Antes de escribir una línea

### 0.1 Mapa de nombres: lo que dice la documentación vieja vs. lo que existe hoy

La documentación `00`–`08` describe la versión 1/2 (biblioteca estándar, `unittest`, `motor.js`). La versión 3
reescribió todo. **Gemini trabaja sobre los nombres de la columna derecha.**

| Nombre en `00`–`08` | Qué existe en 3.1.0 |
|---|---|
| `agentes.py` | `codigo/inversor/aplicacion/ia.py` (esquemas de herramientas, marcas `{{…}}`, `Sesion`, `completar`) y `codigo/inversor/aplicacion/analisis_ia.py` (grafo de analistas → estratega → revisor → redactores) |
| `marcadores.py` | No existe como archivo: las marcas son `MARCA = {{clave}}` y `REF_HECHO = [[codigo]]` en `aplicacion/ia.py:28-29`, y `REF_EJE = AA-AAA` en `aplicacion/analisis_ia.py:27` |
| `cartera.py` | `codigo/inversor/dominio/cartera/asignacion.py` (`construir`, `compras`), `rebalanceo.py` |
| `proyecciones.py` | `codigo/inversor/dominio/riesgo/` + `dominio/planes/calculo.py` (`evaluar`, `calcular`) |
| `db.py` | `codigo/inversor/adaptadores/base/` (todo el SQL; migraciones en `migraciones.py`, hoy en la **16**) |
| `servidor.py` | FastAPI en `codigo/inversor/api/` (rutas en `api/rutas/*.py`, contrato en `codigo/openapi.json`) |
| `motor.js` | **No existe.** Hoy el recálculo de "Tu aporte" hace dos pedidos al servidor (`PUT /api/v1/aportes/{mes}` + `POST /api/v1/planes/calculo`, `interfaz/src/pantallas/EsteMes.tsx:109-158`). v4 crea `interfaz/src/motor/` (TypeScript puro). La prueba `codigo/tests/unidad/test_motor_js.py` conserva el nombre viejo pero hoy solo verifica el motor de planes en Python; sus casos sirven de semilla para los vectores de paridad (§5.3.3). |
| `unittest` | `pytest` (+ Hypothesis), `vitest` + MSW, Playwright (e2e, a11y, visual). Verificación: `scripts\verificar.ps1` (12 pasos). |
| `software/web/` (HTML a mano) | React 19 + TS + Tailwind v4 en `interfaz/`, construido a `software/web/` |
| "8 agentes en lote" | `analisis_ia.py`: analistas por región/clase en paralelo → `estratega` → `riesgo` (revisor) → `estratega_revision` (si objeta) → redactores por sección. Corre en un **trabajo** con eventos SSE. |

### 0.2 Reglas del proyecto que este documento NO levanta

Si algo de este documento parece contradecirlas, **ganan ellas** y Gemini lo anota en
`instrucciones/planes/decisiones_autonomas.md`:

1. La IA explica y propone; el código calcula y limita. Los límites duros viven en Python
   (`dominio/cartera/asignacion.py`, `dominio/planes/`). El motor TypeScript es un **espejo** para velocidad; la
   aprobación final siempre la recalcula Python (§5.4).
2. A la IA solo van datos de mercado y porcentajes. **Nunca** montos de la persona, cantidades, tenencias, broker
   elegido ni texto libre sin sanear (§2.5.3).
3. Todo pedido a la IA pasa por `PasarelaIA` (limitador, reintentos, respaldo, tope de gasto).
4. Ninguna llamada real a una API de IA ni a ningún broker durante el desarrollo y las pruebas: clientes
   simulados. PPI: solo en la Fase 8, solo entorno de prueba, solo con la persona presente (§4.4).
5. Dependencias: solo las listas cerradas (`13_estado_del_arte/03_backend.md` §2 y `07_frontend.md` §2). v4 **no
   agrega paquetes**. Si una fase parece necesitarlo, se detiene y se escribe un ADR para la persona.
6. Migraciones solo agregan; nunca borran ni reescriben corridas, recomendaciones, planes, órdenes ni auditoría.
   Las tablas nuevas de historia llevan los triggers de `_triggers_inmutable`.
7. Mismas entradas → mismo resultado. Azar solo con semilla fija.
8. Golden de pytest intacto salvo donde una fase lo autorice explícitamente (ninguna lo autoriza: los cambios
   de este documento son aditivos).
9. Textos de interfaz en español rioplatense (voseo), escapados; prohibido `dangerouslySetInnerHTML`/`innerHTML`.
10. Nunca tocar `software/datos/`, `software/informes/` ni `%APPDATA%\Inversor\`. Nunca pedir claves en el chat.
11. Trabajo en ramas `v4/fNN-…`, pruebas primero, `scripts\verificar.ps1` en verde, informe y **parar**. La
    autorización de modo autónomo de `AGENTS.md` era para v3: **para v4 no se une a `main` sin la persona**,
    salvo que ella extienda por escrito `instrucciones/planes/modo_autonomo.md` a v4.

### 0.3 Decisión sobre "s/d" (pedido de la persona del 16/12/2026)

La regla de datos no cambia: **si falta un dato, no se inventa** y la API sigue devolviendo `null` con su
procedencia. Lo que cambia es la **presentación**: la interfaz ya no muestra el literal `s/d`. Muestra el chip
`Sin dato` (§3.4.1) con un globo que dice por qué falta ("La fuente data912 no informó precio para AO27 hoy").
Gemini registra esta decisión en `decisiones_autonomas.md` en la Fase 1. Los informes HTML/Markdown exportados
siguen usando `s/d` (no se toca el golden).

---

## 1. Arquitectura de información: de 18 vistas a 5 hubs

### 1.1 Los 5 hubs

| # | Hub | Ruta base | Pregunta que responde | Ícono (lucide) |
|---|---|---|---|---|
| 1 | **Decidir hoy** | `/decidir` | ¿Qué compro con este aporte y por qué? | `Target` |
| 2 | **Mi cartera** | `/cartera` | ¿Qué tengo, cuánto me cuesta mantenerlo y qué órdenes cargué? | `Wallet` |
| 3 | **Mercados** | `/mercados` | ¿Cómo está cada mercado hoy? | `ChartCandlestick` |
| 4 | **Estrategia y futuro** | `/estrategia` | ¿Qué puede pasar y cómo vienen funcionando las reglas y recomendaciones? | `Compass` |
| 5 | **Observatorio y sistema** | `/observatorio` | ¿Qué está pasando en la economía y está todo sano? | `Radar` |

`/` redirige a `/decidir`. La navegación lateral tiene **exactamente 5 ítems** más un pie (Configuración ·
versión · tema). Dentro de cada hub, las secciones son **pestañas subrayadas** sincronizadas con la URL.

### 1.2 Qué pasa con cada vista actual

| Vista 3.1.0 (ruta) | Destino en v4 | Tipo de cambio |
|---|---|---|
| Resumen actual (`/mes`, `/`) | Decidir hoy (`/decidir`) | **Se rediseña** con el flujo de 3 pasos (§2) |
| Informe completo (`/informe`, `/informe/$corrida`) | Decidir hoy → botón "Ver informe completo" abre **panel lateral** de 720 px con el informe; versión imprimible en `/decidir/informe/$corrida` | Pasa a drawer + ruta de lectura |
| Actividad (`/actividad`, `/actividad/$trabajo`) | **Indicador de trabajo** en la barra superior → popover con los trabajos en curso; historial completo en Observatorio y sistema → pestaña **Salud** → "Trabajos" | Se elimina como vista; vive en indicador + pestaña |
| Costos y brokers (`/costos`) | Mi cartera → pestaña **Costos** | Se fusiona |
| Argentina (`/argentina`) | Mercados → pestaña **Argentina** | Se fusiona |
| Mundo (`/mundo`) | Mercados → pestaña **Mundo** | Se fusiona |
| Acciones y CEDEARs (`/acciones`) | Mercados → pestaña **Acciones y CEDEARs** | Se fusiona |
| Bonos soberanos (`/bonos`) | Mercados → pestaña **Bonos en dólares** | Se fusiona |
| Pesos y tasas (`/pesos`) | Mercados → pestaña **Pesos, CER y ON** (amplía con CER, TAMAR, duales, dollar linked, ON, BOPREAL, §4.1) | Se fusiona y amplía |
| Fondos (`/fondos`) | Mercados → pestaña **Fondos** | Se fusiona |
| Observatorio (`/observatorio`) | Observatorio y sistema → pestañas **Hoy**, **Visión**, **Señales**, **Agenda**, **Fuentes** | Se conserva y se reordena |
| Planes 3 y 6 meses (`/planes`, `/planes/$id`) | Estrategia y futuro → pestaña **Planes**. El **cálculo** de un plan se hace en Decidir hoy (objetivo 3 o 6 meses); acá queda la comparación y el detalle | Se divide |
| Proyecciones (`/proyecciones`) | Estrategia y futuro → pestaña **Proyecciones** (abanico P10–P90) | Se fusiona |
| Reglas y pruebas (`/estrategias`) | Estrategia y futuro → pestaña **Reglas** | Se fusiona |
| Historial (`/historial`, `/historial/$corrida`) | Estrategia y futuro → pestaña **Seguimiento** (resultados a 1/3/6/12 meses, §4.3). El detalle de una corrida pasada abre en panel lateral | Se fusiona |
| Tenencias (`/cartera`) | Mi cartera → pestaña **Tenencias** | Se conserva |
| Órdenes (inactivo) | Mi cartera → pestaña **Órdenes** (checklist manual desde la Fase 6; PPI desde la Fase 8) | **Se implementa** |
| Configuración (`/sistema`, `/sistema/$seccion`) | Observatorio y sistema → pestaña **Configuración** (subsecciones: Perfil, IA, Fuentes de datos, Apariencia, Respaldos) | Se fusiona |
| Registros (`/registros`) | Observatorio y sistema → pestaña **Salud** → "Registros" | Se fusiona |
| Muestrario (`/sistema/muestrario`, solo depuración) | Igual, sin entrada en la navegación | Se conserva |
| Bienvenida (`/bienvenida`) | Igual (asistente sin barra lateral) | Se conserva |

**Redirecciones obligatorias** (para enlaces guardados y pruebas viejas), en `interfaz/src/rutas/enrutador.tsx`:
`/mes→/decidir`, `/informe→/decidir?panel=informe`, `/informe/$c→/decidir/informe/$c`,
`/actividad→/observatorio?pestana=salud&seccion=trabajos`, `/costos→/cartera?pestana=costos`,
`/argentina→/mercados?pestana=argentina` (ídem `mundo`, `acciones`, `bonos`, `pesos`, `fondos`),
`/planes→/estrategia?pestana=planes`, `/planes/$id→/estrategia/planes/$id`,
`/proyecciones→/estrategia?pestana=proyecciones`, `/estrategias→/estrategia?pestana=reglas`,
`/historial→/estrategia?pestana=seguimiento`, `/historial/$c→/estrategia?pestana=seguimiento&corrida=$c`,
`/sistema→/observatorio?pestana=configuracion`, `/sistema/$s→/observatorio?pestana=configuracion&seccion=$s`,
`/registros→/observatorio?pestana=salud&seccion=registros`.
Parámetros de búsqueda validados con zod; un valor desconocido cae en la pestaña por defecto.

### 1.3 Barra superior y selector global persistente

Alto 48 px, fondo `--plano`, borde inferior hairline. De izquierda a derecha:

1. **Migas** (13/20): `Mercados / Bonos en dólares`.
2. Espacio flexible.
3. **Selector de moneda** (`Segmentado sm`, 3 opciones): `ARS` · `USD` · `ARS reales`.
4. **Indicador de datos** (un solo chip, 24 px): punto de estado de 6 px + texto.
5. **Indicador de trabajo** (solo si hay uno en curso).
6. **Buscador** `Ctrl K` (240 px, nunca truncado; < 1024 px pasa a botón-ícono).

#### 1.3.1 Moneda de visualización

Afecta **solo la presentación** de montos (nunca porcentajes, nunca cálculos ni lo que se guarda).
Persistida en `preferencias` con la clave nueva `moneda_vista` (`"ARS" | "USD" | "ARS_REAL"`; agregar a
`CLAVES_PREFERENCIAS` en `adaptadores/base/preferencias.py`).

| Opción | Fórmula para un monto `m` en pesos de la fecha `t` | Fuente |
|---|---|---|
| `ARS` | `m` | — |
| `USD` | `m / CCL(t)` | serie `ar.ccl` del contexto (§5.2), procedencia en globo |
| `ARS reales` | `m × IPC(base) / IPC(t)`, con `base` = mes de la corrida vigente; etiqueta "pesos de dic 2026" | serie `ar.ipc` (índice) del contexto |

Si falta el divisor (sin CCL o sin IPC de ese mes): el monto se muestra en `ARS` con chip `Sin dato` y globo
"No hay CCL del 16/12; se muestra en pesos". Nunca se interpola en silencio.

#### 1.3.2 Indicador de datos (reemplaza la banda amarilla)

| Estado | Condición (calculada en el servidor, `GET /api/v1/salud/datos`, §5.1) | Chip |
|---|---|---|
| `al_dia` | Todas las fuentes críticas con dato del último día hábil | punto `--positivo` + "Datos al 16 dic" |
| `con_avisos` | Alguna fuente no crítica vieja o caída, o avisos de calidad | punto `--cautela` + "Datos al 16 dic · 3 avisos" |
| `critico` | Falta CCL, S&P 500 o precios de bonos (la corrida no recomienda) | punto `--negativo` + "Faltan datos críticos" **y** además una `Alerta` de ancho completo arriba de Decidir hoy |

Clic en el chip → panel lateral **Salud de datos** (480 px): una fila por fuente (nombre, último dato, estado,
"se usó el dato del …"), y abajo los avisos de calidad agrupados por instrumento. **Las bandas de avisos
`BandaAvisosDatos` desaparecen del cuerpo de las pantallas** salvo el estado `critico`.

#### 1.3.3 Objetivo y riesgo (dentro de Decidir hoy, no en la barra)

El "horizonte/modo" no es global: solo afecta a Decidir hoy y se persiste en `preferencias`
(`objetivo_vista`). Ver §2.2 paso 1.

---

## 2. Decidir hoy: recomendación guiada + recálculo instantáneo

### 2.1 Layout (≥ 1200 px)

```
┌─ Encabezado: "Decidir hoy" · meta "Corrida #9 · 16 dic 2026 · Análisis IA: listo" ── [Ver informe] [Generar informe]
├─ Paso 1 · Tu aporte y objetivo ───────────────────────────────── (12 col, 1 fila de 88 px)
├─ Paso 2 · Propuestas de la IA (4 col, riel con scroll propio) │ Paso 3 · Resultado en vivo (8 col)
│   Tarjeta de propuesta ×N                                      │   KPI ×4 (rinde, peor caso, costo, liquidez)
│   "Preguntale a la IA" (chips + campo)                         │   Reparto por clase + barra de límites
│                                                                │   Qué comprar ahora (tabla)
└─ Fundamentos (pestañas) · Visión del Observatorio (teaser) ─── (12 col)
```

1024–1199 px: Paso 2 pasa debajo del Paso 3 (12 col cada uno). < 1024 px: todo apilado en el orden 1 → 3 → 2.
La acción primaria de la pantalla es **"Aprobar esta compra"** (en el pie fijo del Paso 3); "Generar informe"
es secundaria.

### 2.2 Paso 1 · Tu aporte y objetivo

Una sola fila, de izquierda a derecha:

| Control | Componente | Valores | Persistencia |
|---|---|---|---|
| **Monto a invertir** | `CampoMonto` 200 px, prefijo `$`, formato es-AR al escribir | `> 0` y `< 10.000.000.000` (mismo `MONTO_MAXIMO` de `dominio/planes/calculo.py`) | `aportes` (tabla existente) al aprobar; mientras tanto, estado local |
| **Aporte inteligente** | `Switch` + etiqueta "Tener en cuenta lo que ya tengo" + globo "Usa tus tenencias para comprar lo que está por debajo de tu reparto objetivo" | apagado / encendido. Deshabilitado con globo "Cargá tus tenencias en Mi cartera" si no hay tenencias valuadas | `preferencias.aporte_inteligente` |
| Modo de rebalanceo (visible solo con Aporte inteligente) | `Segmentado sm` | `Solo comprar` (defecto) · `Comprar y vender` | `preferencias.modo_rebalanceo` |
| **Objetivo** | `Segmentado md` | `Crecer a largo plazo` · `Rendir en 6 meses` · `Rendir en 3 meses` | `preferencias.objetivo_vista` |
| **Riesgo** (solo con 3 o 6 meses) | `Segmentado md` + globo técnico | `Prudente` · `Más riesgo` | idem |
| Tope de pérdida fino (opcional) | Botón `fantasma sm` "Ajustar" → popover con `Slider` entre el mínimo de la frontera y `topes.maximo` | fracción CVaR | no se persiste |
| **Broker** | `Selector sm` | brokers de `GET /api/v1/brokers` + "Sin broker" | `preferencias.broker_vista` |

Mapeo a los planes existentes (no cambia el motor):

| Objetivo + riesgo | `plan` | `horizonte` |
|---|---|---|
| Crecer a largo plazo | `largo` | 12 |
| Rendir en 6 meses · Prudente | `moderado` | 6 |
| Rendir en 6 meses · Más riesgo | `alto` | 6 |
| Rendir en 3 meses · Prudente | `moderado` | 3 |
| Rendir en 3 meses · Más riesgo | `alto` | 3 |

### 2.3 Paso 2 · Tarjetas de propuesta de la IA

Reemplazan el toggle `Por reglas` / `Con ajustes IA` (`POST /{corrida_id}/variante`) y la lista de "recortes".
El toggle desaparece: **la cartera por reglas es "todas las tarjetas en Ignorar"**.

#### 2.3.1 Anatomía (`src/dominio/TarjetaPropuesta.tsx`)

```
┌──────────────────────────────────────────────────────────┐ nivel 1, radio 10, padding 16
│ Bonos en dólares   +5,0 pp          [ Ignorar | Aplicar ] │ título 14/20 600 · delta mono 13 · Segmentado sm
│ Letras en pesos    −5,0 pp                               │ (una línea por pata del ajuste)
│ La tasa real de las letras cayó a 0,4 % mensual y el      │ por qué: 13/20 --texto-2, máx. 2 líneas
│ riesgo país bajó 120 pts en el mes.  [AR-MON] [ccl]       │ chips de evidencia (clic → panel lateral)
│ ─────────────────────────────────────────────────────────│ hairline
│ Impacto: rinde esperado +0,3 pp · peor caso −0,1 pp      │ 12/16 --texto-3, calculado por el motor local
│ ▓▓▓▓▓▓▓▓▓▓▓░░  IA pidió +12 pp · tu límite permite +10 pp │ barra de acotamiento, solo si estado = acotada
└──────────────────────────────────────────────────────────┘
```

- **Qué propone:** etiqueta humana del objetivo (§3.4) + `delta_pp` con signo (`+5,0 pp`). Si la IA propone un
  par compensado (sube A / baja B), se muestra como una tarjeta con dos líneas. Fuente: campo `grupo` (§2.4.2).
- **Por qué:** `motivo` ya pasado por `completar` (marcas reemplazadas por valores con procedencia), recortado a
  2 líneas con "Ver más" en línea.
- **Evidencia:** un chip por ID citado (`Chip` neutro, mono 12). Clic → panel lateral **Evidencia** (480 px):
  para un eje, su lectura y los hechos con citas (enlaces externos vía `EnlaceExterno`); para una marca, la cifra
  con su procedencia completa; para un hecho, la afirmación y sus 1–3 citas.
- **Impacto estimado:** diferencia entre la cartera con **todas las tarjetas aplicadas actualmente** y la misma
  cartera con esta tarjeta invertida (marginal), calculada por el motor local (§5.3) sobre los escenarios del
  horizonte elegido: `Δ rinde esperado` y `Δ pérdida en el peor caso` en puntos porcentuales. Si no hay
  escenarios: "Impacto: sin dato".
- **Switch:** `Segmentado sm` de 2 opciones (`Ignorar`, `Aplicar`), `role="radiogroup"`. Estado inicial:
  `Aplicar` si el estado es `aplicable` o `acotada` **y** el veredicto del revisor fue `aprobar`; si no,
  `Ignorar`. Cambiarlo dispara el recálculo (< 50 ms).
- **Estados de tarjeta** (vienen del servidor, §2.4):

| `estado` | Presentación | ¿Se puede aplicar? |
|---|---|---|
| `aplicable` | Normal | Sí |
| `acotada` | Barra de acotamiento: pista `--hundido`, relleno `--acento` hasta lo aplicable, marca de 2 px `--texto-3` donde estaba lo pedido; texto "La IA sugirió +12 pp; tu límite de seguridad lo acota a +10 pp". Globo: qué límite (`banda por clase ±10 pp`) | Sí (lo acotado) |
| `contradice_tesis` | Chip `cautela` "Va contra la visión del Observatorio" + globo con la implicancia | Sí, arranca en `Ignorar` |
| `sin_respaldo` | En el grupo colapsado "No se pueden aplicar (n)": "La IA no citó un dato verificable que lo respalde" | No |
| `fuera_de_cartera` | Mismo grupo: "AO27 no está en tu reparto; agregalo al universo en Configuración" | No |

- **Orden:** `aplicable`/`acotada` por `|Δ rinde esperado|` descendente; luego `contradice_tesis`; el grupo
  "No se pueden aplicar" al final, colapsado.
- **Sin análisis IA:** el riel muestra un estado vacío "La recomendación se armó solo con reglas" + botón
  `secundario` "Pedir análisis con IA" (abre el panel de generar con la sección IA marcada) + costo estimado.
- **Análisis en curso:** las tarjetas aparecen **a medida que llegan** (evento SSE `propuesta_lista`, §5.1);
  mientras, 3 esqueletos con la geometría de la tarjeta.

#### 2.3.2 Mensajes humanos (diccionario `TEXTOS.propuestas`, prohibido mostrar el texto técnico)

| Situación técnica | Texto visible |
|---|---|
| `banda_instrumento` / `banda_clase` | "Tu límite de seguridad permite mover como máximo ±{banda} pp en {objetivo}" |
| `max_por_instrumento` | "Ningún instrumento puede superar el {limite} % de la cartera" |
| `max_por_tema` | "{tema} no puede superar el {limite} % entre todos sus instrumentos" |
| `fuera_de_cartera` | "{objetivo} no está en tu reparto" |
| `sin_respaldo` | "La IA no citó un dato verificable que lo respalde" |
| Revisor `observar` | Chip neutro "El revisor pidió cambios" + sus objeciones en "Ver más" |

### 2.4 Corrección del bug "descartado: sin evidencia citada"

#### 2.4.1 Diagnóstico (código actual)

1. **La IA no recibe la lista de lo que puede citar.** `tesis_compacta_estratega`
   (`aplicacion/analisis_ia.py:995-1010`) solo lleva `eje`, `estado`, `conviccion`, implicancias de escenarios y
   señales. **No lleva los códigos de los hechos validados** (`HechoValidado.codigo`), así que `[[codigo]]` es
   imposible de citar. Las marcas `{{clave}}` están en `foto_compacta`, pero mezcladas con ~cientos de cifras y,
   si el texto supera el presupuesto, **cortadas a mitad de lista** (`construir_foto_compacta`,
   `aplicacion/ia.py:363`).
2. **La cita se busca con regex en texto libre.** El esquema `proponer` (`aplicacion/ia.py:47`) tiene
   `motivo: string` y nada más. `_filtrar_con_evidencia` (`analisis_ia.py:1027-1038`) acepta el ajuste solo si
   el `motivo` contiene literalmente `{{x}}`, `[[x]]` o `AA-AAA`. Los modelos (en especial `local/qwen3:14b` con
   el perfil compacto) parafrasean: "el eje monetario", `AR_MON`, `(ccl)`, `AR-MON.` dentro de comillas tipográficas
   → **falso rechazo**.
3. **El filtro no valida que el ID exista.** `{{inventado}}` o `[[H-999]]` pasan el filtro → **falso
   aceptado** (después `completar` lo marca como malo, pero el ajuste ya entró).
4. **La regla solo existe cuando hay tesis**, y el texto de sistema la agrega como una línea al final del prompt
   largo del estratega: con el Observatorio activo, casi todo ajuste cae.
5. **El descarte se muestra como un "recorte"** (`recortes_p = recortes_cand + recortes_evidencia`,
   `analisis_ia.py:1108`) con el texto técnico, en la misma lista que los acotamientos de banda. Los recortes de
   `construir()` (`dominio/cartera/asignacion.py:69-100`) también son strings, así que la interfaz no puede
   dibujar "pidió +12, quedó +10".

#### 2.4.2 Contrato nuevo

**a) Catálogo de evidencia citable** — función nueva pura
`codigo/inversor/aplicacion/evidencia.py::catalogo_citable(disponibles, tesis, hechos) -> CatalogoEvidencia`:

```json
{
  "version": 1,
  "items": [
    {"id": "AR-MON", "tipo": "eje", "titulo": "Política monetaria", "resumen": "Estado: mejora · convicción: media"},
    {"id": "H-AR-MON-0003", "tipo": "hecho", "titulo": "El BCRA bajó la tasa de pases", "resumen": "2 fuentes · confianza alta"},
    {"id": "ccl", "tipo": "marca", "titulo": "Dólar CCL", "resumen": "1.512,30 · data912 · 16/12/2026"}
  ]
}
```

- Incluye: los 17 ejes de `config/ejes_economicos.json` que tengan estado en la tesis vigente, los hechos
  validados del dossier vigente (máx. 40, los de mayor confianza y más recientes), y las marcas de
  `disponibles` **que no sean privadas** (`info[2]` falso) agrupadas por relevancia: tablero macro, clases, los
  instrumentos de la cartera por reglas (máx. 80 marcas).
- Orden determinista (tipo, luego id). Huella SHA-256 incluida en `calcular_huellas_analisis(textos_extra=…)`.
- Se envía al estratega como **bloque propio** al principio del pedido:
  `Evidencia que podés citar (usá el id exacto en "evidencia"):\n- AR-MON · Política monetaria · …`.

**b) Esquema `proponer` v2** (`aplicacion/ia.py`), construido por request:

```python
def esquema_proponer(ids_citables: list[str]) -> dict:
    item = _objeto(
        objetivo=TEXTO,
        delta_pp={"type": "number"},
        motivo=TEXTO,
        evidencia={"type": "array", "items": {"type": "string", "enum": ids_citables}, "minItems": 1, "maxItems": 3},
        grupo={"type": "string"},   # mismo valor en las patas de un par compensado; "" si es simple
    )
    return _objeto(ajustes={"type": "array", "items": item, "maxItems": 6}, razonamiento=LISTA, riesgos=LISTA)
```

- Si `len(ids_citables) > 150` o el proveedor activo no soporta `enum` en su modo de esquema (declararlo en
  `config/ia.json` por proveedor: `"esquema_enum": true|false`, valor por defecto `true` para gemini, claude,
  openai y local; `false` para openrouter hasta probarlo), `evidencia` es `string` con `pattern`
  `^([A-Z]{2}-[A-Z]{3}|H-[A-Z0-9-]+|[a-z0-9_.]+)$` y la validación es solo en código (punto c).
- `Sesion.pedir` acepta un esquema explícito además del nombre de herramienta
  (`sesion.pedir("estratega", sistema, pedido, "proponer", "high", esquema=esquema_proponer(ids))`); la
  `PasarelaIA` y sus adaptadores ya reciben el esquema por herramienta: se agrega el parámetro opcional sin
  romper las llamadas existentes. La huella de caché incluye la huella del esquema.

**c) Validación en código** — `evidencia.py::validar_ajuste(ajuste, catalogo) -> ResultadoEvidencia`:

1. Normalizar cada ID: `strip`, quitar `{{ }}`/`[[ ]]`/comillas, mayúsculas para ejes y hechos, `_`→`-` en ejes
   (`AR_MON → AR-MON`), minúsculas para marcas.
2. `validos = [id for id in normalizados if id in catalogo]`.
3. Si `evidencia` vino vacía o sin válidos, buscar IDs del catálogo dentro de `motivo` con las mismas
   normalizaciones (compatibilidad con proveedores sin `enum` y con respuestas viejas en caché).
4. `len(validos) ≥ 1` → `ok`; si no → `sin_respaldo`.
5. **Una reparación por análisis, no por ajuste:** si hay ≥ 1 ajuste `sin_respaldo`, se hace **un** pedido
   corto `estratega_evidencia` (esquema: `{"ajustes":[{"indice":int,"evidencia":[ids]}]}`, mismo catálogo) solo
   con esos ajustes. Lo que siga sin válidos queda `sin_respaldo`. Este pedido pasa por `PasarelaIA` y cuenta
   para el tope de gasto; si el tope no alcanza, se omite.
6. **La regla aplica siempre** (con o sin tesis): sin tesis, el catálogo tiene solo marcas.

**d) Recortes estructurados** — `dominio/cartera/asignacion.py::construir` devuelve además
`recortes_detalle: list[dict]`, **sin cambiar** `recortes: list[str]` (el golden y los informes no cambian):

```json
{"tipo": "banda_clase", "objetivo": "bonos_usd", "pedido_pp": 12.0, "aplicado_pp": 10.0, "limite": 10.0,
 "grupo": "g1"}
```

`tipo ∈ {"banda_instrumento","banda_clase","max_por_instrumento","max_por_tema","fuera_de_cartera"}`.
Para no romper la firma, se agrega `construir_detallado(...) -> (filas, recortes, recortes_detalle)` y `construir`
queda como envoltorio que devuelve `(filas, recortes)`.

**e) Persistencia** — cada ajuste se guarda como fila de `propuestas_ia` (§5.5) con su `estado` calculado:
`sin_respaldo` / `fuera_de_cartera` (de `recortes_detalle`) / `acotada` (si `aplicado_pp ≠ pedido_pp`) /
`contradice_tesis` (marcado por `_marcar_coherencia`) / `aplicable`. El texto "descartado: sin evidencia
citada" **deja de existir** en `recortes_p`.

**Pruebas obligatorias** (`codigo/tests/ia_grafo/test_evidencia.py`, clientes simulados):
- catálogo determinista (misma entrada → misma huella) y sin marcas privadas;
- `AR_MON`, `{{ ccl }}`, `[[h-ar-mon-0003]]` se normalizan y validan;
- `{{inventado}}` y `[[H-999]]` → `sin_respaldo`;
- respuesta sin `evidencia` pero con `AR-MON` en `motivo` → `ok`;
- reparación: 2 ajustes sin respaldo → exactamente 1 pedido `estratega_evidencia`; con tope agotado → 0;
- `construir_detallado` devuelve `pedido_pp=12, aplicado_pp=10` para banda 10; `construir` devuelve lo mismo
  que antes (comparación contra el golden actual).

### 2.5 "Preguntale a la IA" (consulta corta sin rehacer la corrida)

#### 2.5.1 Interfaz

Debajo de las tarjetas, bloque "Preguntale a la IA":
- **Chips** (`Chip` interactivo, alto 28): catálogo fijo en `config/consultas_ia.json` (nuevo, validado con
  esquema), máx. 5 visibles:

| `id` | Texto del chip | Tipo |
|---|---|---|
| `cobertura_dolar` | Priorizar cobertura en dólares | propone ajustes |
| `mas_conservador` | Más conservador este mes | propone ajustes |
| `mas_crecimiento` | Más crecimiento | propone ajustes |
| `explicar:{ticker}` | ¿Por qué {TICKER} pesa {peso} %? (se genera para los 2 de mayor peso) | solo explica |
| `cambio_vs_anterior` | ¿Qué cambió desde la corrida anterior? | solo explica |
| `riesgo_principal` | ¿Cuál es el mayor riesgo hoy? | solo explica |

- **Campo libre**: 1 línea, máx. 280 caracteres, `Enter` envía. Contador `n/280`.
- **Respuesta**: aparece debajo como bloque con 1–4 párrafos (marcas reemplazadas con procedencia) y, si propone
  ajustes, **tarjetas nuevas** con chip `Consulta` que se suman al riel (arrancan en `Ignorar`).
- Costo estimado visible antes de enviar: texto 12/16 "≈ US$ 0,004 · Gemini" (o "Gratis · local").
- Mientras responde: el bloque muestra la etapa ("Leyendo la corrida", "Pensando", "Verificando cifras") con el
  mismo SSE de trabajos; botón "Cancelar".

#### 2.5.2 Arquitectura

- Caso de uso nuevo `codigo/inversor/aplicacion/consulta_ia.py::consultar(corrida_id, analisis_version, entrada)`.
- Un **solo** pedido a la `PasarelaIA` con rol nuevo `consultor` (agregar a `config/ia.json` → rutas por rol,
  con el mismo respaldo que `estratega`), esquema `responder`:
  `{"parrafos": [string], "ajustes": [ítem de proponer v2]}` (`ajustes` vacío y `maxItems: 0` para chips de
  tipo "solo explica").
- Contexto enviado (todo ya existe en la base; **nada se vuelve a descargar**): `foto_compacta` de la corrida,
  catálogo de evidencia (§2.4.2a), cartera vigente **en porcentajes** (`[ticker, clase, peso]`), estados de las
  tarjetas actuales (`objetivo`, `delta_pp`, `estado`, aplicada sí/no), límites del perfil en pp, y la pregunta
  saneada.
- Los ajustes devueltos pasan por **el mismo** `validar_ajuste` + `construir_detallado` y se guardan en
  `propuestas_ia` con `origen='consulta'`.
- Corre como trabajo del carril IA (`aplicacion/trabajos.py`, tipo nuevo `consulta_ia`), con SSE.
- Presupuesto: plazo 90 s; si el tope mensual de IA no alcanza para el costo estimado, el botón queda
  deshabilitado con globo "Llegaste al tope de US$ 10,00 de este mes".

#### 2.5.3 Saneamiento de privacidad (obligatorio, en el servidor)

`aplicacion/consulta_ia.py::sanear_pregunta(texto) -> (texto_saneado, bloqueos)`:
1. Rechazar (no enviar) si contiene montos: regex sobre el texto normalizado
   `(\$|ars|usd|us\$|u\$s|pesos|d[oó]lares)\s*\d` , `\d[\d.,]*\s*(mil|millones|palos|k|m)\b`,
   `\b\d{1,3}(\.\d{3}){1,}\b`, y cualquier número ≥ 1.000 que no sea año (1900–2100) ni porcentaje (`\d+([.,]\d+)?\s*%`).
2. Rechazar si menciona tenencias propias con cantidad: `\b(tengo|compr[eé]|vend[ií])\b.*\d`.
3. Quitar correos, CUIT/CUIL (`\b\d{2}-?\d{8}-?\d\b`), CBU/CVU (22 dígitos) y alias (`[a-z]+\.[a-z]+\.[a-z]+`).
4. Si hubo rechazo: **no se envía nada** y la interfaz muestra en línea "La IA solo trabaja con porcentajes:
   sacá el monto y volvé a preguntar (por ejemplo, 'si pongo el 20 % en bonos…')".
5. La pregunta saneada se guarda en `consultas_ia`; la original **no se guarda**.

Pruebas: 20 casos en `codigo/tests/ia_grafo/test_consulta_ia.py` (montos en todas las formas, porcentajes
permitidos, años permitidos, CUIT, CBU, alias, texto normal), y prueba de que el pedido simulado a la pasarela
no contiene ningún monto de `aportes` ni cantidad de `tenencias` (buscar los valores literales sembrados).

### 2.6 Paso 3 · Resultado en vivo

Todo lo que sigue se recalcula **en el navegador** con el motor local (§5.3) ante cualquier cambio del Paso 1 o
del Paso 2, en < 50 ms (p95), sin pedidos al servidor.

**Fila KPI (4 × `KpiCard`)**

| KPI | Valor | Contexto (12/16) | Globo técnico |
|---|---|---|---|
| Rinde esperado | `+4,1 %` en `--texto` (nunca verde/rojo: es una proyección) | "Entre −3,8 % y +11,2 % en 8 de cada 10 escenarios" (P10–P90) | "Mediana de N escenarios a 6 meses; método: …" |
| En un escenario muy malo | `−$ 171.109` (moneda de la barra) en `--texto` | "1 de cada 20 escenarios podría bajar hasta esto" | "CVaR 95 % = promedio del peor 5 % de los escenarios = −6,8 %" |
| Costo estimado | `$ 12.480` | "Comisión + derechos + IVA de {broker}" o "Elegí un broker para estimarlo" | desglose de `DesgloseCosto` |
| Queda en liquidez | `$ 377.368` | "15 % del aporte · reserva del perfil" | — |

**Reparto por clase + barra de límites**
- Barra apilada horizontal (alto 8 px) con la paleta `--s1..--s8` en el orden fijo de `CLASES`, leyenda con
  etiquetas humanas (§3.4), y debajo una **fila por clase**: nombre · `% actual` · mini-barra 120×4 con el rango
  permitido (pista `--hundido` = banda del perfil, marca 2 px `--texto-3` = estratégico, punto 6 px `--texto` =
  actual). Si una clase está en su límite: punto `--cautela` + texto "en el límite".
- Botón "Ver como tabla".

**Qué comprar ahora** (`TablaFinanciera`, columnas): Instrumento (mono) · Clase (etiqueta humana) · Cantidad ·
Precio límite sugerido · Monto · Peso · (con Aporte inteligente) Ya tenés · Diferencia. Fila final "Liquidez".
Con `Comprar y vender`: las ventas se muestran primero, con signo `−` y etiqueta `Vender`, y un total neto.
Acciones de tabla: `Copiar lista`, `Exportar CSV`, `Pasar a órdenes` (→ Mi cartera / Órdenes con el lote
precargado, §4.4).

**Pie fijo del Paso 3** (64 px, `position: sticky; bottom: 0`, nivel 1 con borde superior): texto 13/20
"3 de 5 propuestas aplicadas · Plan Rendir en 6 meses · Prudente" + botón `primario` **"Aprobar esta compra"**.
Al aprobar: diálogo de confirmación (§3.6) → `POST /api/v1/decidir/aprobaciones` (§5.4).

### 2.7 Criterios de aceptación de §2

- [ ] Cambiar el monto, una tarjeta, el objetivo, el riesgo, el broker o el Aporte inteligente actualiza KPI,
      reparto, límites y tabla **sin pedidos de red** (verificado en Playwright con `page.on('request')`) y en
      < 50 ms p95 (prueba de rendimiento del motor, §5.3.4).
- [ ] Con una tesis simulada y un estratega simulado que cita `AR_MON` en `motivo` y nada en `evidencia`, el
      ajuste llega como `aplicable` (hoy se descarta).
- [ ] Un ajuste de +12 pp con banda 10 se ve como tarjeta `acotada` con la barra y el texto humano.
- [ ] Ningún texto de la interfaz contiene `descartado`, `recortado de`, `mercado_amplio`, `bonos_usd` ni `s/d`
      (prueba e2e que recorre los 5 hubs con el servidor sembrado y busca esas cadenas en `document.body.innerText`).
- [ ] Una pregunta con "$ 2.500.000" no genera ningún pedido a la pasarela simulada.

---

## 3. Sistema de diseño

### 3.1 Color (modo oscuro por defecto)

`aplicarPreferenciasIniciales()` usa `oscuro` cuando no hay preferencia guardada (hoy `sistema`). Los nombres de
variables son los existentes de `interfaz/src/estilos/tokens.css`. Todos los pares texto/fondo fueron verificados
(fórmula WCAG 2.x): mínimo indicado entre paréntesis.

| Token | Oscuro (defecto) | Claro | Uso |
|---|---|---|---|
| `--plano` | `#0B0D10` | `#F7F8FA` | Lienzo |
| `--superficie` | `#111418` | `#FFFFFF` | Nivel 1: tarjetas, tablas, barra lateral |
| `--elevado` | `#171B21` | `#F2F4F7` | Nivel 2: hover, activo, popovers, diálogos, paneles |
| `--hundido` | `#0E1114` | `#F4F5F8` | Campos, pistas de segmentados y barras |
| `--borde` | `#22272E` | `#E4E7EC` | Hairline 1 px |
| `--borde-fuerte` | `#323944` | `#CDD2DA` | Controles y capas flotantes |
| `--texto` | `#ECEEF1` (14,87:1) | `#0D1117` (17,18:1) | Texto primario y cifras |
| `--texto-2` | `#A3ABB6` (7,45:1) | `#4A5565` (6,86:1) | Secundario, etiquetas |
| `--texto-3` | `#7D8794` (4,74:1) | `#647084` (4,55:1) | Atenuado: unidades, fechas, ejes |
| `--acento` | `#7AA2F7` (6,86:1) | `#2F5BD3` (5,36:1) | Único acento: interactivo, foco, selección |
| `--primario-fondo` / `--primario-hover` | `#3462D6` / `#3D6EE6` | `#2F5BD3` / `#2650C0` | Botón primario (texto `#FFFFFF`, ≥ 5,43:1) |
| `--positivo` / `-fondo` / `-borde` | `#4CC38A` / `#0F2219` / `#1E4A35` | `#157F4B` / `#E9F7EF` / `#A6DEC0` | Ganancia realizada, éxito |
| `--negativo` / `-fondo` / `-borde` | `#F0716B` / `#2A1416` / `#5A2327` | `#C2362F` / `#FDECEA` / `#F3B8B3` | Pérdida realizada, error, destructivo |
| `--cautela` / `-fondo` / `-borde` | `#E2A93F` / `#261D0D` / `#4D3A14` | `#8F5A00` / `#FDF3DC` / `#F0D08A` | Aviso, dato viejo, límite alcanzado |
| `--info` / `-fondo` / `-borde` | `#7AA2F7` / `#111C33` / `#233C6B` | `#2F5BD3` / `#EAF0FD` / `#B9CBF7` | Informativo, en curso |
| `--neutral` / `-fondo` / `-borde` | `#A3ABB6` / `#171B21` / `#323944` | `#4A5565` / `#F2F4F7` / `#CDD2DA` | Chips neutros |
| `--scrim` | `rgba(5,7,10,0.72)` | `rgba(13,17,23,0.45)` | Velo de diálogos |
| `--sombra-flotante` | `0 12px 32px -8px rgba(0,0,0,.55), 0 2px 6px rgba(0,0,0,.35)` | `0 12px 32px -8px rgba(13,17,23,.18), 0 2px 6px rgba(13,17,23,.06)` | Solo nivel 2 |

- **Paleta de datos `--s1..--s8`, `--gris1`, `--gris2`: sin cambios** (la valida `scripts/validar_paleta.py`).
- **Semántica financiera:** verde/rojo solo para **variaciones realizadas** (precio de hoy vs. ayer, resultado de
  una recomendación pasada), siempre con flecha (`ArrowUpRight`/`ArrowDownRight` 14 px) y signo. **Proyecciones
  y escenarios siempre en `--texto`.**
- Sin degradés (se elimina el `radial-gradient` del `body` oscuro en `base.css`), sin sombras en nivel 1.

### 3.2 Tipografía

- `--fuente-sans: "Inter Variable", "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif;`
- `--fuente-mono: "JetBrains Mono Variable", "Cascadia Mono", Consolas, ui-monospace, monospace;`
- Fuentes **autoalojadas** en `interfaz/public/fuentes/` (`InterVariable.woff2`, `JetBrainsMono-Variable.woff2`,
  licencia SIL OFL 1.1 con su `OFL.txt`), `@font-face` con `font-display: swap`. La CSP ya permite
  `font-src 'self'`. ADR-002 en `instrucciones/planes/`. **Gemini no descarga las fuentes**: si no están en el
  repositorio, deja la pila de respaldo y anota el pendiente para la persona.
- `body { font-variant-numeric: tabular-nums; font-feature-settings: "cv11" 1, "ss01" 1; }` — **toda cifra es
  tabular**, sin excepción. Tickers, IDs de evidencia y códigos: mono 500 13 px.
- Escala (tamaño/alto de línea, peso): Display 32/40 600 · KPI 24/32 600 · Título de página 20/28 600 · Título de
  sección 15/22 600 · Cuerpo 14/20 400 · Cuerpo chico 13/20 400 · Etiqueta 12/16 500 · Ejes 11/16 500.
  Prohibido < 12 px para lectura, pesos ≥ 700 y mayúsculas sostenidas.

### 3.3 Espacio, radios, movimiento

- Grilla de 4 px; solo `4 8 12 16 20 24 32 40 48 64`.
- Radios: chips 4 · botones/campos 6 · tarjetas/tablas 10 · diálogos/paneles 12.
- Controles: `sm` 28 px · `md` 32 px · `lg` 36 px. Filas de tabla 40 px (compacta 32).
- Duraciones: 120 ms (hover/color) · 160 ms (popover, pestañas) · 200 ms (diálogo, panel, barra lateral).
  Entrada `cubic-bezier(0.16,1,0.3,1)`, salida `cubic-bezier(0.7,0,0.84,0)`. Solo `opacity` y `transform`.
  `prefers-reduced-motion` ya cubierto en `base.css`.
- Foco: `outline: 2px solid var(--acento); outline-offset: 2px`.

### 3.4 Humanización de datos

#### 3.4.1 Diccionario único de etiquetas

Archivo nuevo `interfaz/src/textos/etiquetas.ts`, **la única** fuente de etiquetas de claves internas:

```ts
export const ETIQUETA_CLASE = {
  mercado_amplio: "Mercado amplio",
  tecnologia_ia: "Tecnología e IA",
  energia: "Energía",
  refugio: "Refugio (oro)",
  bonos_usd: "Bonos en dólares",
  pesos: "Pesos",
  liquidez: "Liquidez",
} as const satisfies Record<string, string>;

export const ETIQUETA_INSTRUMENTO_TIPO = {
  bono_usd: "Bono en dólares", bono_cer: "Bono CER", bono_tamar: "Bono TAMAR", bono_dual: "Bono dual",
  bono_dl: "Dollar linked", on: "Obligación negociable", bopreal: "BOPREAL", letra: "Letra",
  cedear: "CEDEAR", accion_ar: "Acción argentina", fci: "Fondo común",
} as const;

export function etiquetaClase(clave: string): string // devuelve la etiqueta o, si no existe, "Otra clase" y registra un aviso en consola de desarrollo
```

- Mismas claves que `CLASES` de `dominio/cartera/asignacion.py`. Prueba de paridad: un test de pytest exporta
  las claves de `CLASES` y de los tipos de instrumento a `interfaz/src/textos/__claves__.json`, y un test de
  vitest falla si alguna clave no tiene etiqueta.
- Regla ESLint nueva (`no-restricted-syntax`) que prohíbe literales JSX que coincidan con
  `/^[a-z]+(_[a-z]+)+$/` (claves con guion bajo como texto visible).
- `Cifra` con valor `null` → chip `Sin dato` (`Chip neutral`, alto 20) con globo: motivo de la procedencia o
  "La fuente no informó este dato".

#### 3.4.2 Traducción de métricas (`interfaz/src/textos/metricas.ts`)

| Métrica técnica | Texto principal | Globo técnico |
|---|---|---|
| CVaR 95 % | "En un escenario muy malo (1 de cada 20), podrías perder hasta {monto} ({pct})" | "CVaR 95 %: promedio del peor 5 % de {n} escenarios a {h} meses" |
| VaR 95 % | "En 19 de cada 20 escenarios, no perderías más de {pct}" | "VaR 95 %: percentil 5 de los escenarios" |
| P10–P90 | "En 8 de cada 10 escenarios, entre {p10} y {p90}" | "Percentiles 10 y 90" |
| TIR | "Rinde {tir} anual en dólares si lo tenés hasta el final" | "TIR: tasa que iguala precio y flujos" |
| Duración | "Sensibilidad a tasas: si la tasa sube 1 punto, el precio baja ~{dur} %" | "Duración modificada" |
| Paridad | "Cotiza al {paridad} % de su valor técnico" | "Paridad = precio / valor técnico" |
| Spread | "{spread} puntos sobre los bonos del Tesoro de EE. UU." | "Spread vs. curva UST" |
| TEM / TEA | "{tem} por mes ({tea} por año)" | "Tasa efectiva" |
| Tasa real | "Le gana a la inflación esperada por {real} por mes" o "Pierde contra la inflación…" | "Tasa real ex ante con inflación esperada {fuente}" |
| Riesgo país | "Riesgo país: {pts} puntos" | "EMBI Argentina, ArgentinaDatos" |

### 3.5 Gráficos

SVG con d3 (escalas y formas, sin tocar el DOM). Grilla solo horizontal (máx. 5 líneas, `--borde`), sin marco,
líneas 2 px, áreas al 8 % sin degradé, barras ≤ 24 px con radio 2 en el extremo de datos. **Crosshair**
obligatorio (línea vertical 1 px `--borde-fuerte`, sigue al puntero y a ← →), globo nivel 2 con fecha + una fila
por serie (punto 8 px, nombre, valor tabular a la derecha). Leyenda con ≥ 2 series. Cabecera con selector de plazo
y botones **"Ver como tabla"** (texto exacto: lo busca `validar_paleta.py`) y **"CSV"** (BOM UTF-8, separador `;`,
decimales con coma). Prohibido: tortas, donas, 3D, doble eje.

### 3.6 Estados, capas y confirmaciones

- **Esqueletos** con la geometría final (tarjeta de propuesta: 2 barras de 12 px + 2 líneas de 13 px + barra de
  impacto; KPI: 96×12 + 128×24 + 160×12; tabla: encabezado real + 8 filas de 40 px), visibles a los 150 ms,
  mínimo 300 ms. Prohibidos los spinners de página.
- **Vacíos**: ícono 20 px en círculo de 40 px, título 14/20, descripción ≤ 48ch, **una** acción.
- **Errores** dentro del bloque que falló, con "Reintentar". Los errores de IA nunca muestran trazas: diccionario
  `TEXTOS.errores_ia` (`cuota_agotada`, `sin_conexion`, `plazo_vencido`, `esquema_invalido`, `proveedor_caido`)
  con qué pasó + qué hacer.
- **Panel lateral** (480 px; 720 px para informe y flujo de bono): evidencia, salud de datos, detalle de bono
  (flujo de fondos con tabla y gráfico de barras), detalle de corrida pasada.
- **Avisos** `sonner` abajo a la izquierda, máx. 3, éxito 4 s, error 8 s.
- **Confirmaciones:** "Aprobar esta compra" → diálogo 480 px con: plan, monto, n.º de instrumentos, propuestas
  aplicadas, costo estimado; botones "Cancelar" (foco inicial) y "Aprobar". Acciones destructivas y órdenes:
  §4.4.
- Microinteracciones: un valor que cambió por recálculo hace un destello de color `--acento → --texto` en 120 ms
  (sin animar dígitos); región `aria-live="polite"` anuncia "Resultado recalculado".

---

## 4. Cierre de brechas funcionales

Cada bloque indica: esquema SQLite (migración), módulos, endpoints y pruebas. Todas las migraciones son
**aditivas** y numeradas a continuación de la 16.

### 4.1 Renta fija y pesos completos

**Modelo.** Migración **18**:

```sql
CREATE TABLE instrumentos (
  ticker TEXT PRIMARY KEY,
  tipo TEXT NOT NULL CHECK (tipo IN ('bono_usd','bono_cer','bono_tamar','bono_dual','bono_dl','on','bopreal',
                                     'letra','cedear','accion_ar','fci')),
  emisor TEXT NOT NULL, ley TEXT CHECK (ley IN ('ny','ar') OR ley IS NULL),
  moneda_emision TEXT NOT NULL CHECK (moneda_emision IN ('ARS','USD')),
  moneda_pago TEXT NOT NULL CHECK (moneda_pago IN ('ARS','USD','USD_MEP','USD_CCL')),
  indexacion TEXT NOT NULL CHECK (indexacion IN ('ninguna','cer','tamar','badlar','a3500','dual_tamar_fija')),
  vencimiento TEXT, lamina_minima TEXT,
  estado TEXT NOT NULL CHECK (estado IN ('analizado','sin_cronograma','sin_precio')),
  fuente_prospecto TEXT, actualizado TEXT NOT NULL) STRICT;

CREATE TABLE verificaciones_cronograma (
  id INTEGER PRIMARY KEY, ticker TEXT NOT NULL, fecha TEXT NOT NULL,
  tipo TEXT NOT NULL CHECK (tipo IN ('prospecto','broker')),
  referencia TEXT NOT NULL, campo TEXT NOT NULL CHECK (campo IN ('flujos','tir','paridad','valor_tecnico')),
  esperado TEXT, obtenido TEXT, tolerancia TEXT, resultado TEXT NOT NULL CHECK (resultado IN ('ok','difiere','sin_dato')),
  creado TEXT NOT NULL) STRICT;  -- + _triggers_inmutable
```

- **Cronogramas:** se amplía `codigo/config/bonos.json` (hoy: AL/GD 29, 30, 35, 38, 41, 46) con una clave por
  instrumento nuevo (AO27, AO28, AO29, AN29, BOPREAL series, CER, TAMAR, duales, dollar linked, ON). **Regla:**
  cada cronograma lleva `_fuente` (URL del prospecto o aviso de pago) y `verificado: true|false`. Gemini **no
  completa cupones ni amortizaciones de memoria**: si no tiene el prospecto, el instrumento queda con
  `estado='sin_cronograma'`, se muestra con precio y "Sin análisis: falta el cronograma" y se anota en
  pendientes. El esquema de `bonos.json` (`codigo/config/esquemas/`) se amplía con `indexacion`, `moneda_pago`,
  `tasa` (`{"tipo":"fija"|"tamar"|"badlar","margen":…}`) y `capitaliza`.
- **Cálculo** en `dominio/renta_fija/`:
  - `indexados.py`: flujos de bonos CER (capital × CER(t−10 hábiles)/CER(emisión)) y TAMAR/BADLAR (tasa
    = promedio del período + margen), proyección del índice con la curva implícita **o**, si no hay, con el
    último dato y aviso "supuesto: índice constante". Series de CER y TAMAR desde BCRA (ya ingeridas o, si
    faltan, agregar la variable en `adaptadores/fuentes/bcra.py`).
  - `duales.py`: flujo = máx(fija, TAMAR) según cláusula del prospecto.
  - `dollar_linked.py`: capital ajustado por A3500.
  - Para todos: TIR (real para CER, en dólares para DL), duración, paridad, valor técnico con `brentq` como el
    código actual.
- **Calibración:** `codigo/tests/unidad/renta_fija/test_cronogramas.py` gana casos parametrizados por bono: suma de
  amortizaciones = 100, fechas de pago dentro de calendario, primer y último flujo contra prospecto; y
  `test_contra_broker.py` lee `codigo/tests/unidad/renta_fija/referencias_broker.json` (TIR/paridad de AL30, GD30, GD35 cargadas
  por la persona con fecha y precio) y verifica con tolerancia TIR ±5 pb, paridad ±0,1 pp. Si el archivo no tiene
  datos: `pytest.skip("cargá referencias de tu broker")` (ya es el comportamiento actual) y queda listado en
  Salud → "Verificaciones pendientes".
- **Endpoints:** `GET /api/v1/mercado/instrumentos?tipo=bono_cer` → lista con métricas; `GET
  /api/v1/mercado/instrumentos/{ticker}/flujos` → flujo de fondos con procedencia por fila;
  `GET /api/v1/mercado/verificaciones` → últimas verificaciones.
- **UI:** Mercados → "Pesos, CER y ON": filtros rápidos por tipo; tabla con TIR, duración, paridad, vencimiento,
  volumen; clic → panel lateral 720 px con flujo de fondos (tabla + barras apiladas interés/amortización).

### 4.2 Tenencias reales + costos por broker en "Qué comprar ahora"

Ya existen `tenencias`, `importaciones_tenencias`, `mapeos_importacion`, `dominio/cartera/rebalanceo.py`
(`valuar_tenencias`, `rebalancear_con_flujo`) y `dominio/costos/calculo.py` (`costo_operacion`, `ida_y_vuelta`).
v4 los conecta a Decidir hoy:

- **Modos** (`modo` en el contexto del motor):
  - `aislado`: `compras(filas, aporte, precios, lotes)` (actual).
  - `rebalanceo_compra`: objetivo por instrumento = `(valor_tenencias + aporte) × peso`; se compra solo lo que
    está por debajo, en orden de mayor faltante, sin vender; el sobrante va a liquidez.
  - `rebalanceo_compra_venta`: además vende lo que supera el objetivo en más de `umbral_rebalanceo_pp`
    (nuevo en `perfil.limites`, defecto 5 pp), redondeando a lotes; las ventas se muestran primero.
- **Costos:** para cada fila, `costo_operacion(broker, clase, lado, monto)`; el costo total se **descuenta del
  aporte antes de repartir** (iteración: repartir → costear → si costo > liquidez, recortar la compra de menor
  prioridad hasta que cierre). Comisiones sin dato (`null` en `comisiones.json` y sin `comisiones_persona`): costo
  `Sin dato` y aviso "Cargá la comisión de {broker} en Mi cartera / Costos"; **nunca 0 por defecto**.
- El cálculo existe en Python (`dominio/cartera/compras_con_costos.py`, nuevo, puro) **y** en el motor TS
  (§5.3) con vectores de paridad.
- **Pruebas** (pytest + vitest con los mismos vectores): aporte aislado = salida actual de `compras`; rebalanceo
  sin tenencias = aislado; con una tenencia que ya supera su objetivo, `Solo comprar` no la compra y
  `Comprar y vender` la vende hasta el objetivo; el costo nunca deja liquidez negativa.

### 4.3 Estrategias faltantes y seguimiento real

- **Estrategias nuevas** en `dominio/reglas/backtest.py::ESTRATEGIAS`, con el mismo walk-forward, ajuste de Holm
  y criterio de aprobación existentes (`evaluar_criterio_regla`). Parámetros fijados **antes** de correr la prueba
  y escritos en `config/perfil.json → reglas`; prohibido ajustarlos para que aprueben:
  - `carry_pesos`: cada fin de mes, si la tasa real ex ante de la mejor letra (TEM − inflación esperada REM del
    mes) > 0,5 % mensual **y** la brecha CCL/oficial no subió más de 5 % en el mes, la clase `pesos` toma +5 pp
    desde `bonos_usd`; si no, peso estratégico.
  - `valor_bonos`: dentro de `bonos_usd`, sobrepondera (+5 pp) el tercio de bonos con mayor spread por unidad de
    duración respecto de la mediana de los últimos 12 meses, y subpondera el tercio inferior (−5 pp).
  - Referencia `reparto_igual` (1/N por clase) para comparar.
  - Si alguna no aprueba, queda **informativa** (se muestra en Reglas, no toca la cartera), igual que la rotación
    de sectores hoy.
- **Seguimiento** — migración **19**:

```sql
CREATE TABLE seguimiento_recomendaciones (
  id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id),
  horizonte_meses INTEGER NOT NULL CHECK (horizonte_meses IN (1,3,6,12)),
  fecha_evaluacion TEXT NOT NULL,
  rend_recomendada TEXT, rend_fija TEXT, rend_sp500 TEXT,   -- Decimal en texto, en USD CCL, con cupones y amortizaciones reinvertidos en la misma posición
  incluye_flujos INTEGER NOT NULL CHECK (incluye_flujos IN (0,1)),
  procedencia_json TEXT NOT NULL, version_metodo INTEGER NOT NULL, creado TEXT NOT NULL,
  UNIQUE (corrida_id, horizonte_meses, version_metodo)) STRICT;  -- + _triggers_inmutable
```

  - Caso de uso `aplicacion/seguimiento.py::evaluar_pendientes(hoy)`: para cada corrida aprobada con
    `fecha + h meses ≤ hoy` sin fila, calcula con precios de cierre de la base (sin descargar nada extra) y
    flujos de `renta_fija`. Si falta un precio: fila con `rend_* = NULL` y procedencia "falta precio de X".
    Se ejecuta al final de cada corrida.
  - `GET /api/v1/seguimiento?horizonte=3` → `{"filas":[{corrida_id, fecha, rend_recomendada, rend_fija,
    rend_sp500, procedencia}], "resumen":{"ganadas_vs_fija": 7, "total": 11}}`.
  - UI: Estrategia y futuro → Seguimiento: `Segmentado` 1/3/6/12 meses; tabla (verde/rojo permitido: son
    resultados realizados) + gráfico de puntos "recomendada vs. fija" con diagonal de referencia.

### 4.4 Órdenes: checklist manual (Fase 6) y PPI en entorno de prueba (Fase 8)

**Migración 20** (la tabla `ordenes` de la v2 no se toca):

```sql
CREATE TABLE lotes_orden (
  id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id), aprobacion_id INTEGER NOT NULL,
  broker TEXT NOT NULL, entorno TEXT NOT NULL CHECK (entorno IN ('manual','ppi_prueba','ppi_real')),
  creado TEXT NOT NULL) STRICT;
CREATE TABLE ordenes_v4 (
  id INTEGER PRIMARY KEY, lote_id INTEGER NOT NULL REFERENCES lotes_orden(id),
  ticker TEXT NOT NULL, lado TEXT NOT NULL CHECK (lado IN ('compra','venta')),
  cantidad INTEGER NOT NULL CHECK (cantidad > 0), precio_limite TEXT NOT NULL, tolerancia_pct TEXT NOT NULL,
  monto_estimado TEXT NOT NULL, costo_estimado TEXT, creado TEXT NOT NULL) STRICT;   -- inmutable
CREATE TABLE eventos_orden (
  id INTEGER PRIMARY KEY, orden_id INTEGER NOT NULL REFERENCES ordenes_v4(id),
  estado TEXT NOT NULL CHECK (estado IN ('borrador','confirmada','enviada','aceptada','rechazada','ejecutada',
                                         'ejecutada_manual','cancelada','vencida')),
  detalle_json TEXT NOT NULL, momento TEXT NOT NULL) STRICT;   -- inmutable; el estado vigente es el último evento
```

Cada evento también se escribe en `auditoria` (cadena SHA-256 existente).

**Límites en código** (`dominio/ordenes/limites.py`, puro, con pruebas) leídos de `perfil.limites_ordenes`
(nuevo; sin valores por defecto: si la persona no los cargó, **no se puede confirmar ninguna orden** y la UI
dice "Definí tus topes en Configuración / Perfil"):
`max_por_orden_ars`, `max_mensual_ars` (suma de órdenes confirmadas del mes calendario de Buenos Aires),
`tolerancia_max_pct` (precio límite ≤ precio de referencia × (1 + tolerancia) en compras; ≥ × (1 − tolerancia)
en ventas).

**Flujo (Mi cartera → Órdenes):**
1. "Pasar a órdenes" desde Decidir hoy (solo después de "Aprobar esta compra") crea un lote en `borrador` con
   una orden por fila de la tabla, precio límite = último precio × (1 ± tolerancia por defecto del perfil).
2. Vista del lote: tabla con Ticker · Lado · Cantidad · Precio límite (editable dentro de la tolerancia) ·
   Monto · Costo · Estado · Acción. Barra arriba: "Usado este mes $ X de $ Y" con mini-barra.
3. **Modo manual** (sin PPI configurado, o elegido): por fila, botones `Copiar` (copia
   `TICKER;CANTIDAD;PRECIO` al portapapeles) y casilla "La cargué en mi broker". Al tildar: diálogo corto para
   confirmar cantidad y precio **efectivamente ejecutados** (prellenados) → evento `ejecutada_manual` + alta en
   `operaciones` + actualización de `tenencias` (nueva fila con `origen='orden_manual'`). Deshacer: evento
   `cancelada` + operación inversa (nunca se borra).
4. **Modo PPI** (Fase 8): por fila, botón "Confirmar y enviar" → diálogo con ticker, lado, cantidad, precio
   límite, monto, costo, entorno ("Entorno de prueba de PPI") y casilla obligatoria "Entiendo que esta orden se
   envía a PPI". Una confirmación = **una** orden (prohibido "enviar todas"). El servidor revalida límites,
   escribe `confirmada`, llama al adaptador, escribe `enviada`/`aceptada`/`rechazada`.
5. Adaptador `adaptadores/brokers/ppi.py` detrás de un puerto `PuertoBroker` (`cotizar`, `enviar_orden`,
   `estado_orden`, `cancelar_orden`), con `ClientePpiSimulado` para pruebas. Credenciales solo en el
   Administrador de credenciales (`WinVaultKeyring`). Endpoints concretos de PPI: se documentan en un ADR a
   partir de la documentación oficial **que provea la persona**; Gemini no los inventa. `ppi_real` queda
   bloqueado por código (`if entorno == 'ppi_real': raise ErrorAPI('no_habilitado', 403, …)`) hasta que la
   persona lo habilite con una preferencia que solo se puede cambiar desde Configuración con PIN.

**Endpoints:** `POST /api/v1/ordenes/lotes` `{aprobacion_id, broker, entorno}` → lote;
`GET /api/v1/ordenes/lotes/{id}`; `PATCH /api/v1/ordenes/{id}` `{precio_limite}` (solo en `borrador`);
`POST /api/v1/ordenes/{id}/ejecucion-manual` `{cantidad, precio}`;
`POST /api/v1/ordenes/{id}/envio` `{confirmacion: "ENVIAR-{id}"}` (el cliente debe repetir el ID: evita
reenvíos accidentales); `POST /api/v1/ordenes/{id}/cancelacion`.

**Pruebas:** límites (por orden, mensual cruzando meses en hora de Buenos Aires, tolerancia en ambos lados),
sin topes cargados → 409, `ppi_real` → 403, idempotencia de `envio` (mismo pedido dos veces → una sola llamada al
cliente simulado), ejecución manual actualiza tenencias, cancelación nunca borra filas.

### 4.5 Calidad y costo de IA

Ya existen: proveedores `gemini`, `claude`, `openai`, `openrouter`, `local` (Ollama) en
`adaptadores/ia/proveedores`, `PasarelaIA` con respaldo y tope (`config/ia.json → tope_mensual_usd`), tablas
`cuota_ia`, `cache_ia`, `llamadas_ia`, telemetría (`GET /api/v1/ia/telemetria`). v4 agrega la **vista**:

- Observatorio y sistema → Configuración → IA: bloque **Presupuesto del mes**: `KpiCard` "Gastado" (US$ con 4
  decimales), mini-barra contra el tope, proyección a fin de mes (gasto diario medio × días restantes, en
  `--texto`), tabla por proveedor y rol (llamadas, tokens de entrada/salida, costo, tasa de respaldo, % de
  respuestas con esquema inválido). Costos con `null` en el catálogo → "Sin dato de precio" (nunca 0).
- Orden de respaldo editable con arrastrar o flechas (`PUT /api/v1/ia/rutas`, existente).
- **Calidad**: por análisis, `% de afirmaciones con cita válida`, `n.º de marcas inválidas reemplazadas`,
  `ajustes sin_respaldo / total`. Endpoint `GET /api/v1/ia/calidad?meses=3`. Si `sin_respaldo / total > 30 %`
  en el último análisis, chip `cautela` en la tarjeta del proveedor: "Muchas propuestas sin respaldo con este
  modelo".
- Citas reales: los chips de evidencia (§2.3) y el panel lateral de Evidencia son la visualización; las fuentes
  del Observatorio muestran dominio, fecha y enlace.

---

## 5. Contratos técnicos

Todos los endpoints nuevos: FastAPI en `api/rutas/`, modelos Pydantic en `api/esquemas/`, regenerar
`codigo/openapi.json` (`scripts/exportar_openapi.py`) y `interfaz/src/api/esquema.d.ts`. Montos como **strings
decimales** (como hoy); porcentajes como números.

### 5.1 Endpoints nuevos o modificados

| Método y ruta | Fase | Descripción |
|---|---|---|
| `GET /api/v1/decidir/contexto?corrida_id=` | 3 | Todo lo que el motor local necesita (§5.2) |
| `GET /api/v1/decidir/propuestas?corrida_id=&analisis_version=` | 2 | Tarjetas (`propuestas_ia`) |
| `POST /api/v1/decidir/aprobaciones` | 4 | Aprobación con verificación de paridad (§5.4) |
| `POST /api/v1/decidir/consultas` | 5 | Consulta corta a la IA → trabajo |
| `GET /api/v1/decidir/consultas/{id}` | 5 | Resultado de la consulta |
| `GET /api/v1/salud/datos` | 1 | Estado del indicador de datos |
| `GET /api/v1/ia/calidad` | 5 | Métricas de calidad |
| `GET /api/v1/mercado/instrumentos`, `…/{ticker}/flujos`, `GET /api/v1/mercado/verificaciones` | 7 | Renta fija |
| `GET /api/v1/seguimiento` | 7 | Seguimiento 1/3/6/12 |
| `POST/GET/PATCH /api/v1/ordenes/…` | 6/8 | Órdenes (§4.4) |
| `POST /{corrida_id}/variante` | 4 | **Se mantiene** por compatibilidad; la interfaz deja de usarlo |
| SSE `GET /api/v1/trabajos/{id}/eventos` | 2 | Evento nuevo `propuesta_lista` `{propuesta_id, estado}` |

Ejemplo `GET /api/v1/salud/datos`:

```json
{"estado": "con_avisos", "fecha_datos": "2026-12-16",
 "fuentes": [{"id": "data912", "nombre": "data912", "ultimo_dato": "2026-12-16T17:05:00-03:00", "estado": "ok"},
             {"id": "byma", "nombre": "BYMA", "ultimo_dato": "2026-12-13T17:00:00-03:00", "estado": "vieja",
              "texto": "Se usó el dato del 13/12"}],
 "avisos": [{"instrumento": "AO27", "texto": "Sin precio hoy", "nivel": "cautela"}]}
```

Ejemplo `GET /api/v1/decidir/propuestas`:

```json
{"corrida_id": 9, "analisis_version": 2, "veredicto_revisor": "aprobar",
 "propuestas": [
  {"id": 31, "origen": "analisis", "grupo": "g1",
   "patas": [{"objetivo": "bonos_usd", "tipo_objetivo": "clase", "pedido_pp": 12.0, "aplicable_pp": 10.0},
             {"objetivo": "pesos", "tipo_objetivo": "clase", "pedido_pp": -12.0, "aplicable_pp": -10.0}],
   "motivo": "La tasa real de las letras cayó a 0,4 % mensual…",
   "evidencia": [{"id": "AR-MON", "tipo": "eje", "titulo": "Política monetaria"},
                 {"id": "ccl", "tipo": "marca", "titulo": "Dólar CCL"}],
   "estado": "acotada",
   "limite": {"tipo": "banda_clase", "valor": 10.0},
   "aplicar_por_defecto": true}]}
```

Ejemplo `POST /api/v1/decidir/consultas`:

```json
// pedido
{"corrida_id": 9, "analisis_version": 2, "chip": "cobertura_dolar", "pregunta": null}
// respuesta 202
{"trabajo_id": 120, "consulta_id": 14, "costo_estimado_usd": "0.0041", "proveedor": "gemini"}
// 422 si la pregunta tiene montos
{"codigo": "pregunta_con_montos", "titulo": "La IA solo trabaja con porcentajes",
 "detalle": "Sacá el monto y volvé a preguntar."}
```

### 5.2 Contexto del motor local

`GET /api/v1/decidir/contexto?corrida_id=9` (≈ 150–400 KB; se cachea en React Query con `staleTime: Infinity`
por `huella`):

```json
{
  "huella": "9f2c…",
  "corrida_id": 9, "fecha": "2026-12-16",
  "perfil": {
    "vehiculos": {"mercado_amplio": {"SPY": 20, "VEA": 15}, "bonos_usd": {"GD30": 15, "AL29": 15}},
    "asignacion": {"bonos_usd": 30, "pesos": 15},
    "limites": {"banda_instrumento_pp": 5, "banda_clase_pp": 10, "max_por_instrumento": 25, "max_por_tema": 15,
                "umbral_rebalanceo_pp": 5}
  },
  "tendencias": {"XLE": false},
  "bonos_elegidos": ["GD30", "AL29"], "letra_elegida": "S30E7",
  "precios": {"SPY": "20320.00", "GD30": "1192.50"},
  "lotes": {"GD30": 1},
  "series_vista": {"ccl": [["2026-12-16", "1512.30"]], "ipc_indice": [["2026-11", "8123.4"]]},
  "planes": {
    "nivel": 0.95,
    "largo": [35, 10, 5, 5, 30, 15],
    "frontera": {"moderado": {"3": [{"w": [..], "esperado": 0.021, "cvar": 0.041}], "6": [..]}, "alto": {..}},
    "topes": {"moderado": {"3": {"defecto": 0.05, "maximo": 0.06, "referencia": "60/40"}}},
    "limites": {"moderado": {"3": {"…": "…"}}},
    "robustez": {"…": "…"},
    "escenarios": {"3": {"R": [[0.012, -0.004, …]], "p": [0.0005, …], "nombres": ["2008-09", …]}, "6": {}, "12": {}}
  },
  "comisiones": {"balanz": {"cedear": {"arancel_pct": null, "derechos_pct": "0.0008", "iva": "0.21"}}},
  "tenencias_valuadas": [{"ticker": "SPY", "cantidad": "10", "valor_ars": "203200.00", "clase": "mercado_amplio"}],
  "etiquetas_version": 1
}
```

- **Privacidad:** este endpoint es local (127.0.0.1, cookie de sesión); `tenencias_valuadas` **nunca** se arma ni
  se reenvía a la IA. Prueba que lo verifica: ningún módulo de `aplicacion/*ia*.py` importa el armador del
  contexto (`import-linter`, contrato nuevo).
- `escenarios` son rendimientos de mercado por clase (datos de mercado, no personales).

### 5.3 Motor de recálculo en el navegador

#### 5.3.1 Archivos (`interfaz/src/motor/`, TypeScript puro, sin React, sin E/S)

| Archivo | Espejo de (Python) | Exporta |
|---|---|---|
| `decimal.ts` | `decimal.Decimal` | `Dec` sobre `BigInt` con escala fija 10⁻¹⁰, `ROUND_DOWN` y `ROUND_HALF_EVEN` |
| `asignacion.ts` | `dominio/cartera/asignacion.py::construir_detallado` | `construir(perfil, bonos, letra, tendencias, ajustes) → {filas, recortes, recortesDetalle}` |
| `compras.ts` | `asignacion.py::compras` + `cantidad_lotes` | `compras(filas, aporte, precios, lotes)` |
| `rebalanceo.ts` | `dominio/cartera/compras_con_costos.py` (nuevo) | `comprasConModo(modo, …)` |
| `costos.ts` | `dominio/costos/calculo.py::costo_operacion` | `costoOperacion(…)` |
| `riesgo.ts` | `dominio/planes/calculo.py::evaluar` + `dominio/riesgo/medidas.py` (`rendimientos`, `metricas`, `contribuciones`) | `evaluar(escenarios, w, nivel)` |
| `planes.ts` | `dominio/planes/calculo.py::calcular` (solo la elección en la frontera y las infracciones) | `calcularPlan(contexto, plan, h, tope)` |
| `index.ts` | — | `recalcular(contexto, entrada): Resultado` (función única que usa la UI) |

```ts
export interface EntradaDecision {
  aporte: string;                      // decimal en texto
  objetivo: { plan: "largo" | "moderado" | "alto"; horizonte: 3 | 6 | 12; tope?: number };
  propuestasAplicadas: number[];       // ids de propuestas_ia
  modo: "aislado" | "rebalanceo_compra" | "rebalanceo_compra_venta";
  broker: string | null;
}
export interface Resultado {
  filas: Fila[]; compras: Compra[]; clases: Record<string, number>;
  metricas: { esperado: number | null; p10: number | null; p90: number | null; cvar: number | null; var: number | null };
  costo: { total: string | null; desglose: Desglose[] };
  recortesDetalle: RecorteDetalle[]; impactoPorPropuesta: Record<number, { dEsperado: number; dCvar: number }>;
  huellaEntrada: string;               // SHA-256 de JSON canónico de (contexto.huella, entrada)
}
```

#### 5.3.2 Estado en la interfaz

- `useContextoDecision(corridaId)` (React Query) + `useState<EntradaDecision>` en `pantallas/DecidirHoy.tsx`.
- `const resultado = useMemo(() => recalcular(contexto, entrada), [contexto, entrada])` — síncrono.
- Si `recalcular` supera 16 ms en una medición de desarrollo, pasar a un `Worker` de módulo (Vite lo soporta
  sin dependencias; CSP `worker-src 'self'`: agregar a `api/seguridad.py` en esa fase con su prueba).
- El monto se escribe con *debounce* de 0 ms (recalcula en cada tecla) porque el cálculo es local.

#### 5.3.3 Paridad exacta con Python

- Script nuevo `scripts/exportar_vectores_motor.py`: con `random.Random(20261216)` genera **500 casos** por
  función (perfiles válidos, ajustes dentro y fuera de banda, precios con 2 decimales, lotes 1/10/100, aportes de
  1.000 a 100.000.000, tenencias aleatorias, brokers con y sin comisión) y escribe
  `interfaz/src/motor/__vectores__/{asignacion,compras,rebalanceo,costos,riesgo,planes}.json` con
  `{entrada, salida}` producidos **por las funciones de Python**.
- `interfaz/src/motor/paridad.test.ts` recorre los vectores: montos y cantidades **idénticos** (string a string),
  porcentajes con `|Δ| ≤ 1e-9`, mismos `recortesDetalle`.
- Paso nuevo en `scripts\verificar.ps1` (13): regenerar los vectores en una carpeta temporal y compararlos con
  los commiteados; si difieren, falla con "El motor de Python cambió: regenerá los vectores y revisá el motor TS".

#### 5.3.4 Rendimiento

`interfaz/src/motor/rendimiento.test.ts`: contexto sintético con 8 clases × 2.000 escenarios × 3 horizontes, 25
instrumentos, 6 propuestas; 200 llamadas a `recalcular` (incluye `impactoPorPropuesta`, que hace 1 + N
evaluaciones): p95 < 50 ms. `impactoPorPropuesta` reutiliza `R·w` por diferencias (rendimiento del portafolio =
`R·w`, se suma `R·Δw` por propuesta) para no recalcular desde cero.

### 5.4 Aprobación con autoridad de Python

`POST /api/v1/decidir/aprobaciones`:

```json
// pedido
{"corrida_id": 9, "huella_contexto": "9f2c…", "entrada": { …EntradaDecision… },
 "resultado_cliente": {"huella": "a81e…", "compras": [{"ticker": "GD30", "cantidad": 426, "monto": "507945.00"}]}}
// respuesta 201
{"aprobacion_id": 17, "coincide": true, "resultado": { …calculado por Python… }}
// respuesta 409 si no coincide
{"codigo": "resultado_distinto", "titulo": "El cálculo final cambió",
 "detalle": "Revisá la compra actualizada antes de aprobar.", "resultado": { … }}
```

El servidor recalcula **todo** con Python a partir de `entrada` y el contexto vigente (`huella_contexto` vieja →
409 `contexto_viejo`), compara con `resultado_cliente`, guarda en `aprobaciones_decision` (§5.5), registra en
`auditoria`, actualiza `aportes` y `elecciones_variante` (compatibilidad: `con_ajustes_ia` si hay ≥ 1
propuesta aplicada). Ante 409, la UI reemplaza la tabla por el resultado del servidor, marca las filas
distintas y vuelve a pedir confirmación.

### 5.5 Migraciones SQLite

| N.º | Tablas | Fase |
|---|---|---|
| 17 | `propuestas_ia`, `consultas_ia`, `aprobaciones_decision` | 2 y 4 |
| 18 | `instrumentos`, `verificaciones_cronograma` | 7 |
| 19 | `seguimiento_recomendaciones` | 7 |
| 20 | `lotes_orden`, `ordenes_v4`, `eventos_orden` | 6 |

```sql
CREATE TABLE propuestas_ia (
  id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id), analisis_version INTEGER NOT NULL,
  origen TEXT NOT NULL CHECK (origen IN ('analisis','consulta')), consulta_id INTEGER,
  grupo TEXT NOT NULL DEFAULT '', objetivo TEXT NOT NULL,
  tipo_objetivo TEXT NOT NULL CHECK (tipo_objetivo IN ('clase','instrumento','desconocido')),
  pedido_pp REAL NOT NULL, aplicable_pp REAL NOT NULL, motivo TEXT NOT NULL, evidencia_json TEXT NOT NULL,
  estado TEXT NOT NULL CHECK (estado IN ('aplicable','acotada','contradice_tesis','sin_respaldo','fuera_de_cartera')),
  limite_json TEXT, creado TEXT NOT NULL) STRICT;
CREATE TABLE consultas_ia (
  id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id), analisis_version INTEGER,
  chip TEXT, pregunta_saneada TEXT, estado TEXT NOT NULL CHECK (estado IN ('en_curso','lista','fallida','cancelada')),
  respuesta_json TEXT, proveedor TEXT, costo_usd TEXT, creado TEXT NOT NULL, cerrado TEXT) STRICT;
CREATE TABLE aprobaciones_decision (
  id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id), huella_contexto TEXT NOT NULL,
  entrada_json TEXT NOT NULL, resultado_json TEXT NOT NULL, coincide INTEGER NOT NULL CHECK (coincide IN (0,1)),
  momento TEXT NOT NULL) STRICT;
```

`propuestas_ia` y `aprobaciones_decision` con `_triggers_inmutable`. `consultas_ia` admite solo el `UPDATE` de
`estado`, `respuesta_json`, `proveedor`, `costo_usd`, `cerrado` (trigger que rechaza cambios en las demás
columnas). Prueba de migración: una base sintética en la versión 16 con corridas, migrada a la 20, conserva todas
las filas y el conteo de `auditoria`.

---

## 6. Prohibido para Gemini

1. Enviar a la IA montos, cantidades, tenencias, broker, aportes o texto libre sin pasar por `sanear_pregunta`.
2. Llamar a una API de IA o de un broker real durante el desarrollo o las pruebas. Llamar a PPI fuera de la Fase 8
   o en `ppi_real`.
3. Enviar órdenes en lote, enviar sin confirmación por orden, o confirmar sin topes cargados.
4. Mover un límite duro a TypeScript como fuente de verdad: el motor TS es espejo; Python decide al aprobar.
5. Agregar paquetes npm o de Python, fuentes desde internet, frameworks de gráficos o de estado.
6. Mostrar claves internas (`mercado_amplio`, `bonos_usd`, `con_ajustes_ia`), `s/d`, trazas, códigos de error o
   textos técnicos de recorte en la interfaz.
7. Romper `tabular-nums`, alinear números a la izquierda, mezclar cantidades de decimales en una columna.
8. Verde/rojo en proyecciones; color como único portador de significado.
9. Degradés (en especial violeta/azul "de IA"), sombras en tarjetas, bordes > 1 px, emojis, spinners de página,
   mayúsculas sostenidas, pesos ≥ 700, texto < 12 px.
10. Inventar cupones, amortizaciones, comisiones, precios de IA o endpoints de PPI: `null` + "Sin dato" + pendiente.
11. Ajustar parámetros de estrategias para que aprueben la prueba histórica.
12. Borrar, saltear o aflojar pruebas; actualizar el golden; regenerar capturas visuales fuera de la fase que lo
    indica.
13. Escribir SQL fuera de `adaptadores/base/`; migraciones que borren o reescriban filas.
14. `dangerouslySetInnerHTML`, `innerHTML`, `eval`; strings visibles fuera de `src/textos/`.
15. Unir a `main`, hacer `git push`, `--force` o `reset --hard`; publicar versiones.

---

## 7. Hoja de ruta (8 fases)

Reglas comunes a todas las fases:
- Rama `v4/fNN-<nombre>` desde `main` (o desde la rama de la fase anterior si la persona todavía no la unió;
  anotarlo).
- **Pruebas primero.** Al terminar: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\verificar.ps1`
  en `0`, más los comandos de la fase. Informe en `instrucciones/planes/2026-12-xx-v4-fNN-<nombre>.md` (qué se
  hizo, pruebas, pendientes humanos), actualizar `ESTADO.md`, commit y **parar**.
- Flake conocido: `codigo/tests/propiedades/test_aporte.py` puede fallar por `FailedHealthCheck` de Hypothesis
  bajo carga; correrlo aislado y documentarlo. Cualquier otra falla se corrige.

### Fase 1 — Fundaciones visuales y los 5 hubs

- **Objetivo:** tokens de §3, oscuro por defecto, fuentes, marco con 5 hubs, redirecciones, indicador de datos,
  selector de moneda, diccionario de etiquetas.
- **Archivos:** `interfaz/src/estilos/{tokens,base}.css`; `interfaz/src/rutas/{__raiz,enrutador}.tsx`;
  `interfaz/src/funciones/{navegacion,preferencias}.ts`; nuevos `interfaz/src/textos/{etiquetas,metricas}.ts`,
  `interfaz/src/dominio/{IndicadorDatos,SelectorMoneda,EncabezadoPagina}.tsx`, `interfaz/src/pantallas/hubs/*.tsx`
  (contenedores con pestañas que montan las pantallas existentes); `codigo/inversor/api/rutas/sistema.py` (+
  `GET /api/v1/salud/datos`); `adaptadores/base/preferencias.py` (`moneda_vista`, `objetivo_vista`,
  `aporte_inteligente`, `modo_rebalanceo`, `broker_vista`); `instrucciones/planes/ADR-002-tipografia-autoalojada.md`;
  `decisiones_autonomas.md` (decisión `Sin dato`).
- **Aceptación:** 5 ítems de navegación; todas las rutas viejas redirigen (prueba vitest por ruta); ningún
  `uppercase`/degradé; `validar_paleta.py` verde; axe sin violaciones en claro y oscuro; e2e existentes verdes con
  selectores actualizados **sin quitar aserciones**.
- **Comandos:** `cd interfaz; npm run verificar; npx playwright test e2e.spec.ts a11y.spec.ts`;
  `uv run pytest codigo/tests/integracion/api -q`; `uv run python scripts/validar_paleta.py`.

> **Prompt para Gemini — Fase 1**
> ```
> Sos el implementador de Inversor v4. Leé completos AGENTS.md y instrucciones/19_v4_estado_del_arte/SPEC_V4_ESTADO_DEL_ARTE.md
> (secciones 0, 1, 3 y 7). Trabajá solo la Fase 1. Creá la rama v4/f01-fundaciones desde main.
> Escribí primero las pruebas (rutas viejas → hubs, 5 ítems de navegación, endpoint /api/v1/salud/datos,
> preferencias nuevas, etiquetas para todas las claves de CLASES). Después implementá. No agregues dependencias,
> no descargues fuentes, no toques software/datos ni %APPDATA%. No regeneres capturas visuales.
> Terminá con scripts\verificar.ps1 en 0, escribí el informe de la fase, commiteá en la rama y pará.
> ```

### Fase 2 — Contrato de evidencia, recortes estructurados y propuestas

- **Objetivo:** corregir el descarte (§2.4), tabla `propuestas_ia` (migración 17, parte), endpoint de propuestas,
  evento SSE `propuesta_lista`.
- **Archivos:** nuevos `codigo/inversor/aplicacion/evidencia.py`, `codigo/tests/ia_grafo/test_evidencia.py`;
  modificar `aplicacion/ia.py` (`esquema_proponer`, parámetro `esquema` en `Sesion.pedir`, rol
  `estratega_evidencia`), `aplicacion/analisis_ia.py` (catálogo al estratega, `validar_ajuste`, reparación,
  persistencia), `dominio/cartera/asignacion.py` (`construir_detallado`), `adaptadores/base/{migraciones,analisis_repo}.py`,
  `api/rutas/informes.py` o nuevo `api/rutas/decidir.py`, `config/ia.json` (+ `esquema_enum` por proveedor),
  adaptadores de `adaptadores/ia/proveedores/*` (pasar el esquema dinámico).
- **Aceptación:** pruebas de §2.4.2; golden intacto (`uv run pytest codigo/tests/golden -q`); `evaluar-ia
  --simulada` sin regresiones; con estratega simulado que cita `AR_MON` solo en `motivo`, la propuesta queda
  `aplicable`.
- **Comandos:** `uv run pytest codigo/tests/ia_grafo codigo/tests/unidad -q`; `uv run inversor evaluar-ia
  --simulada`; `uv run lint-imports`; `scripts\verificar.ps1`.

> **Prompt para Gemini — Fase 2**
> ```
> Fase 2 de Inversor v4 (SPEC §2.4, §5.1, §5.5). Rama v4/f02-evidencia. Primero escribí
> codigo/tests/ia_grafo/test_evidencia.py con todos los casos de §2.4.2 y una prueba de que construir()
> devuelve exactamente lo mismo que hoy. Implementá catalogo_citable, esquema_proponer con enum, validación
> con normalización, una única reparación por análisis, construir_detallado y la tabla propuestas_ia
> (migración 17) con triggers inmutables. Todo con clientes de IA simulados: ninguna llamada real.
> El texto "descartado: sin evidencia citada" no puede quedar en ningún lado. Regenerá openapi.json.
> verificar.ps1 en 0, informe, commit y pará.
> ```

### Fase 3 — Motor local con paridad

- **Objetivo:** `interfaz/src/motor/*`, `GET /api/v1/decidir/contexto`, vectores de paridad, paso 13 de
  `verificar.ps1`, `dominio/cartera/compras_con_costos.py`.
- **Aceptación:** 500 vectores por función idénticos; p95 < 50 ms; contrato de `import-linter` que impide a los
  módulos de IA importar el armador de contexto; contexto sin tenencias si no hay tenencias.
- **Comandos:** `uv run python scripts/exportar_vectores_motor.py --verificar`; `cd interfaz; npx vitest run
  src/motor`; `scripts\verificar.ps1`.

> **Prompt para Gemini — Fase 3**
> ```
> Fase 3 de Inversor v4 (SPEC §4.2 y §5.2–5.3). Rama v4/f03-motor. Primero: compras_con_costos.py en Python con
> pytest, y scripts/exportar_vectores_motor.py con semilla 20261216. Después el motor TypeScript puro en
> interfaz/src/motor/ con Dec sobre BigInt y paridad exacta contra los vectores. Agregá el endpoint de contexto
> y el paso 13 de verificar.ps1. No cambies ninguna función de Python existente salvo agregar
> construir_detallado si falta. Ninguna dependencia nueva. verificar.ps1 en 0, informe, commit y pará.
> ```

### Fase 4 — Decidir hoy

- **Objetivo:** pantalla `DecidirHoy.tsx` con los 3 pasos (§2.2, §2.3, §2.6), tarjetas, barra de límites,
  aprobación con autoridad de Python (§5.4, tablas `aprobaciones_decision`), Fundamentos y teaser del
  Observatorio.
- **Archivos:** nuevos `interfaz/src/pantallas/DecidirHoy.tsx`, `interfaz/src/dominio/{TarjetaPropuesta,
  BarraLimites,FilaKpiDecision,PanelEvidencia}.tsx`; `api/rutas/decidir.py`; `adaptadores/base/` (repo de
  aprobaciones); `EsteMes.tsx` queda sin uso (borrar recién en la Fase 8 si nada lo importa).
- **Aceptación:** criterios de §2.7 (salvo consultas); 409 ante diferencia simulada; e2e nuevo "decidir sin red";
  axe sin violaciones.
- **Comandos:** `cd interfaz; npm run verificar; npx playwright test`; `uv run pytest codigo/tests/integracion/api -q`;
  `scripts\verificar.ps1`.

> **Prompt para Gemini — Fase 4**
> ```
> Fase 4 de Inversor v4 (SPEC §2.1–2.3, §2.6–2.7, §3, §5.4). Rama v4/f04-decidir. Escribí primero las pruebas
> de componente de TarjetaPropuesta (5 estados), BarraLimites, el e2e "decidir sin red" (ningún request al
> cambiar monto, tarjeta, objetivo, riesgo, broker o aporte inteligente) y la prueba de 409 en aprobaciones.
> Implementá la pantalla con el motor local de la Fase 3. Textos solo desde src/textos. Sin verde/rojo en
> proyecciones. verificar.ps1 en 0, informe, commit y pará.
> ```

### Fase 5 — Preguntale a la IA + calidad y costo de IA

- **Objetivo:** §2.5 completo (chips, campo, saneamiento, rol `consultor`, trabajo `consulta_ia`) y §4.5 (panel
  de presupuesto y calidad).
- **Archivos:** nuevos `codigo/inversor/aplicacion/consulta_ia.py`, `codigo/config/consultas_ia.json` + esquema,
  `codigo/tests/ia_grafo/test_consulta_ia.py`, `interfaz/src/dominio/{PreguntaleIA,PresupuestoIA}.tsx`;
  modificar `aplicacion/trabajos.py`, `config/ia.json` (rol), `api/rutas/{decidir,ia}.py`, `IaTab.tsx`.
- **Aceptación:** 20 casos de saneamiento; ninguna cifra sembrada de `aportes`/`tenencias` en los pedidos simulados;
  respuesta con ajustes crea tarjetas `origen=consulta`; tope agotado deshabilita el envío.
- **Comandos:** `uv run pytest codigo/tests/ia_grafo/test_consulta_ia.py -q`; `cd interfaz; npm run verificar`;
  `scripts\verificar.ps1`.

> **Prompt para Gemini — Fase 5**
> ```
> Fase 5 de Inversor v4 (SPEC §2.5 y §4.5). Rama v4/f05-consultas. Primero las pruebas de sanear_pregunta (20
> casos) y la prueba de privacidad que busca en los pedidos simulados los montos y cantidades sembrados.
> Implementá consulta_ia.py con un solo pedido por PasarelaIA (rol consultor), reutilizando validar_ajuste y
> construir_detallado. Agregá el panel de presupuesto y calidad en Configuración → IA. Ninguna llamada real.
> verificar.ps1 en 0, informe, commit y pará.
> ```

### Fase 6 — Mi cartera: tenencias, rebalanceo, costos y checklist manual de órdenes

- **Objetivo:** Aporte inteligente con los 3 modos (§4.2) conectado a Decidir hoy; hub Mi cartera con pestañas
  Tenencias, Costos, Órdenes; checklist manual (§4.4 pasos 1–3), migración 20, límites de órdenes.
- **Archivos:** `dominio/ordenes/limites.py` (nuevo), `aplicacion/ordenes.py` (nuevo), `api/rutas/ordenes.py`
  (nuevo), `adaptadores/base/ordenes_repo.py` (nuevo), `config/modelos.py` (`limites_ordenes`,
  `umbral_rebalanceo_pp`), `interfaz/src/pantallas/cartera/{Ordenes,LoteOrdenes}.tsx`.
- **Aceptación:** pruebas de §4.2 y §4.4 (sin `ppi_*`); ejecución manual actualiza tenencias y nunca borra;
  sin topes cargados no se puede confirmar.
- **Comandos:** `uv run pytest codigo/tests/unidad codigo/tests/integracion -q`;
  `cd interfaz; npx playwright test`; `scripts\verificar.ps1`.

> **Prompt para Gemini — Fase 6**
> ```
> Fase 6 de Inversor v4 (SPEC §4.2 y §4.4 pasos 1–3, migración 20). Rama v4/f06-cartera. No escribas ningún
> código que hable con un broker: el entorno de esta fase es solo 'manual'. Primero pruebas de límites (por
> orden, mensual en hora de Buenos Aires, tolerancia), de modos de rebalanceo y de ejecución manual. Después
> implementá. Comisiones sin dato = "Sin dato", nunca 0. verificar.ps1 en 0, informe, commit y pará.
> ```

### Fase 7 — Renta fija ampliada, estrategias nuevas y seguimiento

- **Objetivo:** §4.1 y §4.3 (migraciones 18 y 19), pestañas Mercados → "Pesos, CER y ON" y Estrategia y futuro →
  "Seguimiento".
- **Aceptación:** cronogramas sin fuente quedan `sin_cronograma` (prueba); verificaciones contra broker con
  `skip` si no hay datos; estrategias con parámetros fijados antes de la prueba (commit separado que los fija,
  **anterior** al commit que corre el backtest); seguimiento con cupones; ningún golden cambia.
- **Comandos:** `uv run pytest codigo/tests/unidad codigo/tests/integracion codigo/tests/golden -q`;
  `scripts\verificar.ps1`.

> **Prompt para Gemini — Fase 7**
> ```
> Fase 7 de Inversor v4 (SPEC §4.1 y §4.3, migraciones 18 y 19). Rama v4/f07-renta-fija. No completes cupones
> ni amortizaciones de memoria: sin prospecto citado, el instrumento queda 'sin_cronograma' y va a pendientes.
> Fijá los parámetros de carry_pesos y valor_bonos en un commit propio antes de correr el backtest y no los
> cambies después. Seguimiento 1/3/6/12 con flujos. verificar.ps1 en 0, informe, commit y pará.
> ```

### Fase 8 — PPI en entorno de prueba, pulido y cierre (requiere a la persona)

- **Condición de entrada:** la persona confirma por escrito que quiere empezar la Fase 8 y entrega la
  documentación oficial de la API de PPI. Sin eso, Gemini hace solo la parte "Pulido y cierre".
- **PPI:** ADR-003 con los endpoints de la documentación entregada; `adaptadores/brokers/{puerto,ppi,simulado}.py`;
  envío una por una con confirmación (`ENVIAR-{id}`); `ppi_real` bloqueado (403). Pruebas solo con
  `ClientePpiSimulado`. La primera llamada al entorno de prueba real la hace la persona, presente, con sus
  credenciales cargadas en el Administrador de credenciales.
- **Pulido y cierre:** recorrer §3.6 en todas las pestañas; borrar código muerto (`EsteMes.tsx`, toggle de
  variante en la UI) solo si nada lo importa; regenerar capturas `npx playwright test visual.spec.ts
  --update-snapshots` revisando cada imagen y listándolas en el informe; actualizar `07_manual_de_uso.md`,
  `ESTADO.md`, `NOVEDADES.md` (sección 4.0.0 sin publicar).
- **Comandos:** `scripts\verificar.ps1`; `cd interfaz; npx playwright test`.

> **Prompt para Gemini — Fase 8**
> ```
> Fase 8 de Inversor v4 (SPEC §4.4 pasos 4–5, §3.6, §7). Rama v4/f08-cierre. Si la persona no confirmó por
> escrito el inicio de PPI y no entregó su documentación, hacé solo "Pulido y cierre". Si confirmó: escribí el
> ADR-003, implementá el puerto de broker con cliente simulado y el envío de una orden por confirmación;
> 'ppi_real' debe responder 403. No llames a PPI. Regenerá las capturas visuales revisando cada una.
> verificar.ps1 en 0, informe final, commit y pará. No publiques ninguna versión.
> ```

### Checklist final de v4

- [ ] 5 hubs; rutas viejas redirigen; ningún texto técnico ni clave interna visible.
- [ ] Decidir hoy recalcula sin red en < 50 ms p95; Python confirma al aprobar.
- [ ] Ningún ajuste se descarta por formato de cita; los acotados se ven como barra.
- [ ] Preguntale a la IA nunca envía montos (prueba de privacidad verde).
- [ ] Aporte inteligente con 3 modos y costos por broker; comisiones sin dato nunca valen 0.
- [ ] Órdenes: checklist manual completo; PPI (si se habilitó) solo en prueba, una por una, con topes.
- [ ] Renta fija ampliada sin datos inventados; seguimiento 1/3/6/12 con flujos; estrategias nuevas con
      parámetros fijados de antemano.
- [ ] Migraciones 17–20 aditivas; golden intacto; `verificar.ps1` (13 pasos) en verde; ninguna dependencia nueva.
