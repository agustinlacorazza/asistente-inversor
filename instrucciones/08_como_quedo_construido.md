# 08 · Cómo quedó construido

Los documentos 00 a 06 son la especificación original (el plan). Este describe lo que existe de verdad.

## Recorrido de una corrida (`codigo/inversor/pipeline.py`)

```
ingesta -> chequeos -> analítica -> backtest -> cartera -> [agentes IA] -> proyecciones -> informe
```

Si falla un chequeo crítico (sin CCL, S&P 500 o precios de bonos al día), no se genera recomendación.

La elección de bonos descarta los que no operaron. data912 pone el volumen en 0 al empezar cada día, así que
si **ninguno** operó (feriado, fin de semana, antes de la apertura) el volumen se toma como s/d: no se
descarta a nadie, se usan los precios del último cierre y queda un aviso.

## Módulos (`codigo/inversor/`)

| Archivo | Responsabilidad |
|---|---|
| `comun.py` | Rutas, configuración, carga del perfil, fechas, formato argentino |
| `perfil.py` | Validación del perfil |
| `fuentes.py` | Un cliente por fuente, con reintentos y copia en disco |
| `db.py` | Esquema SQLite y todo el SQL |
| `ingesta.py` | Descarga y controles de calidad |
| `renta_fija.py` | Flujos, TIR, duración, convexidad, paridad |
| `analitica.py` | Métricas de acciones, bonos, pesos, fondos y tablero macro |
| `backtest.py` | Prueba histórica mes a mes y aprobación de reglas |
| `cartera.py` | Reparto, límites duros, elección de bonos y letra, compras |
| `proyecciones.py` | Simulación y pruebas de estrés |
| `agentes.py` | IA opcional y verificación de cifras y fuentes |
| `proveedores.py` | Adaptadores de Claude, OpenAI y Gemini |
| `informe.py` | Textos por reglas, seguimiento, Markdown y HTML |
| `servidor.py` | Servidor local del panel |
| `escritorio.py` | Ventana propia, instancia única, registro, avisos de error y accesos directos |
| `vigia.py` | Cuándo apagarse según las ventanas abiertas |
| `acceso_directo.ps1` | Crea o quita un acceso directo de Windows |
| `__main__.py` | Línea de comandos |

El panel es `software/web/` (HTML, CSS y JavaScript sin librerías ni internet). Lee
`/api/estado`, `/api/progreso`, `/api/salud` y `/api/sesion`; envía `/api/simular`, `/api/actualizar`,
`/api/aprobar`, `/api/latido` y `/api/adios` (y el lanzador, `/api/abrir`).

## Base de la versión 2 (etapa 9)

- **Perfil:** `config/perfil.json` es el ejemplo; `software/datos/perfil_usuario.json` se superpone.
  La corrida lo valida y no genera nada si está mal.
- **Base:** migraciones numeradas en `db.MIGRACIONES` (nunca borran). Copia antes de migrar y antes de
  cada corrida (`software/datos/copias/`, últimas 12). Las tablas `aportes`, `perfiles`, `tiempos`,
  `tenencias`, `mapa_instrumentos`, `operaciones`, `ordenes` y `verificaciones` existen pero todavía no
  se usan.
- **Servidor:** `servidor.servir()` devuelve el objeto (`direccion`, `token`, `apagar()`, `esperar()`).
  Todo `POST` exige el encabezado `X-Inversor` con el token de ese arranque; hay política de contenido y
  no se comparten puertos.
- **Pruebas:** corren sobre carpetas temporales (`tests/__init__.py`), nunca sobre tus datos.

## Aplicación de escritorio (etapa 10)

- **Entrada:** `software/Inversor.pyw` (`--generar`, `--instalar`, `--quitar`). Con `.venv` usa su `pythonw`.
- **Instancia única:** `datos/instancia.lock` (lo libera el sistema aunque el proceso muera) y
  `datos/instancia.json` con el puerto; se confirma con `/api/salud`.
- **Después de actualizar:** el servidor cuenta en `/api/salud` la huella del código con el que arrancó. Si
  no coincide con la del disco, el icono le pide cerrarse (`POST /api/cerrar`, con token; se niega mientras
  genera) y ocupa el mismo puerto. Las ventanas que quedaron abiertas se recargan solas al ver otra huella.
  Un programa anterior a esta función no se puede cerrar así: se avisa.
- **Apagado:** la ventana avisa al cerrarse (`fetch` con `keepalive`; `sendBeacon` no admite el token) y el
  programa sale a los 5 s. De respaldo, 5 minutos sin latidos, o 30 si el navegador sigue vivo: el
  navegador frena los temporizadores de las ventanas ocultas, y el doc 10 pedía 40 s.
- **Ventana:** Edge o Chrome con `--app`, perfil propio y `--disable-features=msImplicitSignin
  --disable-sync`. Sin eso, un perfil nuevo de Edge **inicia sesión solo con la cuenta de Windows y
  sincroniza** historial y contraseñas. La primera opción no está documentada por Microsoft: si una
  versión de Edge volviera a mostrar el cartel de sincronización, hay que revisarlo.
- **Iconos:** `herramientas/iconos.py` los regenera desde los SVG (`canvas` y `--dump-dom`, no
  `--screenshot`). Los `-chico.svg` son el dibujo para 16 y 24 px.
- **Pendiente de otras etapas:** pantalla de carga (11) y botón de accesos en Configuración (12). La ventana
  abierta desde la barra de tareas se agrupa como Edge, no bajo el acceso anclado.

## Planes a 3 y 6 meses (doc 12)

La corrida mensual (y el botón "Armar los planes") hace:

```
cerrar vencidos -> [prueba histórica] -> escenarios -> frontera -> elegir -> paquete -> guardar
```

| Archivo | Responsabilidad |
|---|---|
| `planes_config.py` + `config/planes.json` | Configuración; lo propio va en `software/datos/planes_usuario.json` |
| `riesgo.py`, `escenarios.py` | VaR, CVaR, contribuciones y matriz de escenarios |
| `expectativas.py`, `mercado_plan.py` | Instrumentos de hoy, rendimiento esperado y escenarios |
| `planificador.py` | Límites, grilla, frontera, elección y sensibilidad |
| `planes.py` | Los cuatro planes y el paquete del inicio interactivo |
| `validacion.py` | Prueba histórica sin ver el futuro |
| `gestion_planes.py` | Guardado, ajustes del usuario e informe |
| `seguimiento_planes.py` | Cierre al vencer, acierto acumulado y disparadores |
| `web/motor.js` | Repite en el navegador `planes.calcular` (una prueba compara los dos) |
| `web/planes.js` | Inicio interactivo y pestaña Planes |

- **API:** `GET /api/plan/paquete`, `/api/planes`, `/api/planes/{id}`; `POST /api/planes/generar`,
  `/api/planes/guardar`, `/api/aporte`. Al guardar, el servidor recalcula todo.
- **Base:** migración 3 (`paquetes_plan`, `planes`, `plan_posiciones`, `plan_resultados`,
  `validaciones_plan`). La etapa también empezó a usar `aportes`.
- **Seguimiento:** un plan se cierra una sola vez, al día siguiente de vencer, con su resultado en dólares
  neto del costo estimado. Si falta un precio queda abierto. Los disparadores se calculan en cada corrida y
  al abrir; el aviso del inicio es solo de los planes que guardaste tú.

**Diferencias con el doc 12**

| Tema | Qué se hizo | Motivo |
|---|---|---|
| Clases | Se agregó "Dólares sin invertir" (`permitir_dolares`) | Sin nada estable en dólares, ningún plan moderado entraba en su tope |
| Estrés | De cada crisis se toman sus peores 3 o 6 meses (según el plazo) | Aplicar 16 meses de 2008 a un plan de 3 inflaba el riesgo |
| Centrado de escenarios | Proporcional, no sumando una constante | La resta daba pérdidas de más del 100% en cripto |
| `paquetes_plan` | Con identificador propio | No pisar paquetes anteriores |
| Paridad JS/Python | Los casos se generan al correr la prueba | No quedan archivos de referencia viejos |
| Prueba histórica | Automática solo en corridas que descargan datos, si falta, tiene más de 90 días o cambió un parámetro | Tarda un minuto |
| Reglas | Tendencia y rotación solo inclinan el rendimiento esperado | No cambian instrumentos |
| Dólar esperado | Sin REM de tipo de cambio | La API del BCRA no lo publica |
| Prueba de acciones argentinas | Usa todas las que tienen historia | No hay registro de cuáles eran las más operadas antes |

**Propuesto y no cargado** (decisión del 08/12/2026: quedan en `null`; el plan lo avisa). Si algún día se
quieren usar, van en `software/datos/planes_usuario.json`:

- Prima de las acciones: 4,62% anual, prima implícita de Damodaran al 01/12/2026
  (<https://pages.stern.nyu.edu/~adamodar/New_Home_Page/home.htm>).
- Costos de ida y vuelta, del cuadro de Balanz con IVA (<https://balanz.com/comisiones/>): CEDEARs, bonos y
  acciones locales 1,21%; letras 0,24%. No incluyen derechos de BYMA ni la diferencia compra-venta.

**Límites conocidos**

- El rango probable (10 a 90) cubrió en la prueba cerca del 50% de los casos, no el 80%.
- Con el perfil de ejemplo, `max_por_tema` 15% frena el 35% que admite el plan alto en tecnología o energía.
- La parte argentina tiene poca historia y cambios de reglas.
- No se calculan impuestos.

## IA: Claude, OpenAI o Gemini

`agentes.py` no sabe con quién habla: pide una entrega con un esquema y el adaptador de `proveedores.py` la
consigue. Plan en `instrucciones/planes/2026-12-08-ia-openai-gemini.md`.

- OpenAI: API Responses con `store: false`, función estricta y `web_search` limitada a los dominios del perfil.
- Gemini: `generateContent`, con la búsqueda y la entrega en **dos pedidos** (combinarlos todavía es una
  función de prueba). Las fuentes las pone el código a partir de lo que devolvió la búsqueda.
- Claves en variables de entorno o cargadas desde el diálogo **Actualizar informe**: se prueban sin costo contra
  el listado de modelos del proveedor y se guardan cifradas en `software/datos/secretos/ia.bin` mediante DPAPI de
  Windows + contraseña/PIN (`secretos.py`, doble sobre con PBKDF2-SHA256) y 2 preguntas de seguridad escritas por el
  usuario para recuperar el acceso. `GET /api/ia` dice si hay clave, nunca cuál; los errores se limpian antes de
  mostrarse y las cabeceras con la clave no se reenvían en una redirección.

Límites conocidos: no se probó contra las API reales (las pruebas imitan las respuestas según la
documentación); Gemini no limita dominios ni cantidad de búsquedas; los términos de Google piden mostrar sus
"sugerencias de búsqueda" junto a resultados basados en la búsqueda, y el panel no las muestra.

## Fuentes de datos

BCRA (API v4), ArgentinaDatos (dólar, riesgo país, letras, plazos fijos, fondos), data912 (precios
locales), BYMA (cauciones), DolarApi (dólar del día) y Yahoo Finance (historia internacional).
Son gratuitas y sin garantía: pueden cambiar o caerse. data912, BYMA y Yahoo no son APIs oficiales
documentadas para este uso.

## Diferencias con la especificación

| Tema | Se planeó | Se hizo | Motivo |
|---|---|---|---|
| Dependencias | pandas, pydantic, yaml, typer, uv | Solo biblioteca estándar; `anthropic` opcional | Se instala y corre con doble clic |
| Panel | Streamlit + Plotly | Panel web propio con gráficos SVG | Mejor diseño, sin dependencias pesadas, funciona sin internet |
| Configuración | YAML | JSON | Sin dependencias |
| Pruebas | pytest | `unittest` | Sin dependencias |
| IA: acceso a datos | Herramientas de lectura | Se le entrega una foto de las métricas con marcas `{{id}}` | Más simple y más barato |
| Base de datos | Tablas por tipo de dato | Series, fotos diarias, corridas, recomendaciones y llamadas de IA | Suficiente para un usuario |

## Lo que falta (en orden sugerido)

> Casi todo lo de esta lista está planificado, con etapas y prompts, en la versión 2:
> [09_v2_plan_y_prompts.md](09_v2_plan_y_prompts.md).

**Para confiar en los números**
- Verificar los cronogramas 2038, 2041 y 2046 contra el prospecto.
- Comparar TIR y paridad de AL30, GD30 y GD35 con tu broker y agregar esos valores como prueba.
- Revisar los supuestos: caídas de estrés, probabilidad de reestructuración, escenarios de pesos.
- Hacer una primera corrida real con IA (Claude, OpenAI y Gemini): solo se probaron con clientes simulados.

**Instrumentos**
- Bonos CER, TAMAR, duales y dollar linked; obligaciones negociables.
- Cronogramas de BOPREAL y de los bonos nuevos (AO27, AO28, AO29, AN29): hoy figuran sin analizar.

**Cartera**
- Cargar tus tenencias reales para que el aporte compre lo que está por debajo del objetivo.
- Solo el filtro de tendencia puede modificar la cartera si algún mes queda aprobado; la rotación de
  sectores es informativa aunque apruebe.
- Estrategias para bonos y pesos (carry, valor) y referencia de reparto igual.

**Panel y seguimiento**
- Selector pesos / dólares / pesos reales, descarga a CSV, historia de la TIR de cada bono, costo de IA
  acumulado por mes.
- Resultado de cada recomendación a 1, 3, 6 y 12 meses y contra la asignación fija.

**Ejecución**
- Órdenes por la API de PPI (primero en su entorno de prueba, con confirmación por orden). No está
  implementado: requiere tu cuenta y credenciales de prueba.

## Reglas para seguir desarrollando

1. La IA explica y propone; el código calcula y limita.
2. Ningún número sin origen en la base o en una fuente citada.
3. Ninguna regla de inversión se usa sin pasar la prueba histórica.
4. Los límites viven en `cartera.py` y tienen pruebas: si tocas la cartera, corre las pruebas.
5. Nada envía órdenes sin confirmación explícita.
