# Novedades de Inversor

## 3.5.0 · 21/12/2026

- **La chance máxima de quedar por debajo de la inflación ahora se respeta:** si un nivel de riesgo tiene un máximo de chance
  y ningún reparto lo cumple, ya no se ignora el máximo: se elige el reparto más prudente dentro del riesgo aceptado y
  el plan lo avisa («ningún reparto dentro del riesgo aceptado llega a ese máximo»). «Más riesgo» nunca queda con un
  reparto más riesgoso que «Moderado» en ese caso.
- **El costo de comprar y vender se reparte en 24 meses:** antes se descontaba completo en un plazo de 3 o 6 meses, lo que
  penalizaba de más a lo que se compra para sostener. Ahora el costo se reparte en el tiempo que se supone que se tiene
  la inversión (24 meses, configurable en `planes.json`). Si vendés al terminar el plazo, te queda menos que lo esperado
  y en un escenario muy malo perdés más: «Planes» y «Decidir hoy» lo dicen.
- **Más avisos en «Planes» y «Decidir hoy»:** cada plan muestra sus avisos y «Decidir hoy» suma el de la chance máxima y el
  del costo repartido.
- **Las cifras cambian:** con la regla nueva y el costo repartido, los planes de 3 y 6 meses muestran otro reparto y otras
  cifras que en la 3.4.0. Los porcentajes son estimaciones con datos pasados, no una promesa; la prueba histórica se
  vuelve a correr con los datos reales en la próxima corrida del informe.

## 3.4.0 · 21/12/2026

- **«Decidir hoy» decide según el plazo:** «6 meses» y «3 meses» usan el mismo reparto que «Planes» para tu nivel de riesgo, elegido contra la
  inflación. Antes, con esos objetivos, la pantalla podía mostrar otro reparto. Si ningún reparto cumple el piso, la plata
  queda en lo más seguro y la pantalla lo dice.
- **Cuánto se espera ganar, en pesos:** además del porcentaje, la ganancia esperada del aporte por encima de la inflación, en pesos de hoy; el rango está en el detalle de la tarjeta. Es el promedio de los escenarios, no una promesa.
- **Varios brokers:** elegís los que usás y se compara el costo de la misma compra en cada uno. Un broker sin tarifa no puede
  «ganar» la comparación.
- **Tarifas que se leen solas:** las de IOL, PPI y el resumen de Bull se leen de su página pública, con fecha y antigüedad.
  Un cambio grande queda retenido hasta que lo confirmás. Balanz, Cocos e IEB siguen con carga a mano. Los derechos de
  mercado se toman de la página de IOL como supuesto declarado y el costo sale marcado «Estimado». Los lectores no se
  probaron contra las páginas reales: si el marcado difiere, el costo queda «Sin dato».
- **«Decidir hoy» en tres zonas:** una barra fija con brokers, aporte y objetivo; el resultado al centro, con las cifras en la
  primera pantalla; y la IA en un panel lateral que se puede cerrar. «Mi plan» pasa a una franja que lleva a Seguimiento.
- **Cada cifra dice de dónde sale:** fuente y fecha del dato. Si no se sabe la fuente, dice «fuente sin dato».
- **Fuentes de noticias:** antes de guardar una fuente se comprueba que la dirección tenga un feed; queda
  inactiva hasta que la activás, y ahora sigue activa al recargar. Hay un botón para probarlas. Se sumaron medios de economía y se quitaron o desactivaron los que no permiten la
  lectura automática.
- **Diseño nuevo:** paleta generada con contrastes comprobados, tema «Sistema» que ahora sí sigue a Windows, densidad cómoda o
  compacta, gráficos con cursor de teclado y «Ver como tabla», y letra algo más grande en toda la aplicación.
- **Correcciones:** el impacto de una propuesta sobre el escenario muy malo se leía al revés; los indicadores de «Mercados»
  mostraban la fecha del informe en vez de la del dato; las tarjetas de S&P 500 y Nasdaq 100 ahora dicen que son el precio
  de su ETF en dólares.

## 3.3.0 · 18/12/2026

- **Estudio económico profesional (pestaña nueva en el Observatorio):** un economista estudia ocho temas —actividad y empleo,
  precios, tasas, tipo de cambio y frente externo, deuda soberana, el mundo, sectores e instrumentos— con los datos del día, y un
  economista jefe los integra en una tesis, escenarios (siempre un solo «más probable»), cómo se afectan los temas entre sí y qué
  favorece o perjudica a cada tipo de activo a 3, 6 y 12 meses. Un comité crítico lo revisa y controles automáticos cuentan las
  cifras citadas, avisan si algo contradice las series y no dejan pasar probabilidades inventadas. Se hace bajo demanda y cada
  estudio queda guardado sin pisar al anterior.
- **Podés elegir el motor, incluido el modelo local:** «Actualizar lectura IA», «Rehacer escenarios», «Preguntale a la IA» y el
  estudio tienen un selector de motor (automático, Gemini, Claude, OpenAI, OpenRouter o el modelo local). Se recuerda la elección por
  pantalla y, con el modelo local, nunca se gasta en la nube salvo que lo permitas.
- **Datos macro que se bajan solos:** el IPC de EE. UU. (BLS), la actividad (EMAE), el IPC y la desocupación (INDEC, por
  datos.gob.ar). La inflación de EE. UU. que usan los planes sale de ahí: ya no hace falta cargarla a mano.
- **Arreglos de lo que se veía mal:** «Favorable» y «Base» ya no aparecen los dos como «Más probable», los escenarios salen siempre
  en el mismo orden (base, favorable, adverso), «posible» se traduce y la estimación de la consulta dice qué motor responderá de
  verdad y cuánto cuesta (o «costo s/d» si no hay precio).

## 3.2.0 · 18/12/2026

- **Los planes se eligen y se miden contra la inflación, en pesos:** "Decidir hoy" y "Planes" muestran cuánto rinde cada reparto
  por encima de la inflación esperada, la chance de quedar por debajo y el rango, todo en pesos reales: la misma moneda en que el
  sistema elige el reparto y respeta el tope de pérdida. Un plan nunca se recomienda si espera perderle a la inflación o rendir
  menos que quedarse en lo más seguro; si ninguno alcanza, dice "hoy no hay una inversión que lo justifique". Cada perfil tiene una
  chance máxima de perderle a la inflación (valores propuestos: pueden cambiarse en `config/planes.json`) y los dólares quietos ya
  no se usan como refugio del optimizador.
- **Los bonos CER entran solos:** se descargan junto con las letras y compiten con ellas en la clase "Letras y bonos CER". No hace
  falta cargar cronogramas a mano.
- **"Mi plan":** al aprobar una decisión en "Decidir hoy" (o con "Seguir este plan" en "Planes") queda el plan que seguís, uno por
  plazo. Cada mes se mide contra la inflación publicada por el INDEC, se compara con lo previsto y se te dice qué revisar. Nada se
  borra: el plan anterior queda guardado como reemplazado.
- **Se corrigieron causas de rendimientos absurdos:** la tasa de caución se leía 100 veces más chica, el dólar a 3 meses se
  devaluaba el doble de la inflación, los cupones no se reinvertían, las acciones no tenían prima de riesgo con fuente, las letras
  quedaban afuera por un volumen mal leído, y una crisis de 2018 se convertía a pesos con el período equivocado. Las letras y la
  banda cambiaria del BCRA vuelven a actualizarse. El rango de la prueba histórica se calibra y se mide en pesos reales.
  El detalle y lo que queda pendiente está en `instrucciones/planes/avance_v5.md`.
- **Nueva arquitectura de 5 espacios (`Decidir hoy`, `Mi cartera`, `Mercados`, `Estrategia y futuro`, `Observatorio y sistema`):** reemplaza las 18 pantallas separadas por hubs con pestañas, barra superior de `48 px` con selector de moneda (`ARS` / `USD` / `ARS reales`) y semáforo de frescura de datos, tema oscuro por defecto y redirecciones automáticas desde rutas v3.
- **Rediseño visual unificado (E31) y componentes financieros:** elevación estrictamente plana en tarjetas de primer nivel (`--sombra-1: none`), tipografía tabular global, `KpiCard`, `Tabla` financiera exportable a CSV, gráficos D3 con crosshair y tabla accesible alternativa, esqueletos reales y foco visible en modos de alto contraste (`forced-colors`).
- **Línea de tiempo de la IA (E32):** estimación previa en rango (`P50`–`P85`) calibrada por hardware y telemetría (`GET /api/v1/ia/estimacion`), avance ponderado y tiempo restante humano en vivo sin congelarse en cero (`LineaTiempoIA`), timeout adaptativo para modelos locales y persistencia de la línea de tiempo en el detalle de cada trabajo.
- **Decidir hoy en 3 pasos + motor local sin red:** ajuste instantáneo en el navegador (`interfaz/src/motor/` sobre `BigInt` con `3.000` vectores de paridad exacta contra Python en `< 50 ms p95`), tarjetas de propuestas con citas verificadas, barras de bandas de riesgo y aprobación final validada autoritativamente por Python (`POST /api/v1/decidir/aprobaciones`).
- **Preguntale a la IA y tablero de presupuesto/calidad:** preguntas rápidas en `%` sobre la cartera con saneamiento estricto que rechaza en navegador y servidor cualquier mensaje con montos o tenencias personales, más métricas de citas válidas, marcas reemplazadas y gasto por rol/proveedor.
- **Mi cartera y órdenes manuales:** 3 modos de **Aporte inteligente** (`Aporte nuevo`, `Aporte con tope de venta` y `Rebalanceo completo`), comparación de costos por broker sin tratar aranceles faltantes como cero (`"Sin dato"`), checklist manual de carga de órdenes con límites por orden/mensual/tolerancia y sin conexión automática a brokers.
- **Renta fija ampliada, estrategias nuevas y seguimiento real:** soporte para bonos CER, TAMAR/BADLAR, duales, dollar-linked, ON y BOPREAL sin inventar cronogramas (cuando falta prospecto verificado figura `"sin_cronograma"`), estrategias `Carry en pesos`, `Valor en bonos` y `Reparto igual (1/N)` con parámetros fijados de antemano y evaluación de recomendaciones pasadas a `1`, `3`, `6` y `12` meses en US$ CCL con flujos.
- **Arreglos de la IA:** con Ollama, los pedidos largos ya no llegan recortados (se usa su API nativa, que respeta el contexto configurado), hay un tope contra respuestas que se repiten sin fin y un corte aislado se reintenta. La sección de propuesta ya no queda fallida cuando la IA propone ajustes, y el avance en vivo no pierde pasos.

## 3.1.0 · 11/12/2026

- **Observatorio económico:** nueva pantalla que lee noticias de 15 fuentes RSS verificadas (BCRA, Fed, bancos
  centrales, agencias y medios económicos) y arma, sin inventar datos, una tesis explícita del mes: panorama,
  lectura por eje (dólar, tasas, inflación, actividad) con convicción, hechos citados de una fuente real y
  autocrítica contra la lectura del mes anterior. Incluye escenarios con señales medibles y vencimiento, que el
  código mide sin IA al mes siguiente y alimentan un tablero de aciertos. Corre aparte del informe determinista
  (que sigue calculando el reparto, las proyecciones y los planes 100% por código): la Visión de la IA solo
  informa al estratega y al revisor de riesgo, nunca decide un peso de cartera por sí sola.
- **Aviso legal dentro de la app:** antes de usar cualquier pantalla, hay que marcar "Leí y entendí este aviso"
  y aceptar. La aceptación queda guardada y versionada; si la consulta de preferencias falla, la app no se
  bloquea (el aviso es informativo, no un control de seguridad).
- **Modelo local de IA adaptativo, en 1 clic y sin fuga a terceros:** además de Claude, OpenAI, Gemini y OpenRouter, detecta tu hardware (GPU NVIDIA y VRAM, o CPU + RAM), recomienda el Top 3 gratuito óptimo, instala Ollama silenciosamente si falta, descarga el modelo con barra por etapas y aísla estrictamente la ejecución local cuando elegís `Local` (nunca salta automáticamente a Gemini ni a APIs pagas de terceros).
- **Protocolo agéntico financiero v2.0:** prompts especializados de analista bursátil (`instrucciones/16_protocolo_invocacion_ia.md`) que evalúan rendimiento real positivo por encima de la inflación en horizontes corto/bajo riesgo, mediano/moderado y largo/crecimiento, con parseo tolerante a bloques `<think>` y respaldo JSON en Ollama.
- **Rediseño visual Fintech (Fey × Mercury × Copilot Money):** nueva paleta oscura y clara de alto contraste (`#07090f` / `#0f131c`), tipografía numérica tabular de alto impacto, tabla de compras unificada y reemplazo del bloque naranja de avisos sobre los datos por una barra compacta desplegable (`BandaAvisosDatos`) con resúmenes humanos por fuente.
- **Catálogo de fuentes depurado:** se sacaron 7 fuentes oficiales sin una dirección RSS verificable (no se
  dejan feeds fantasma con el botón de activar deshabilitado para siempre).
- **Progreso en vivo al actualizar noticias:** "Actualizar noticias" ahora muestra fuente por fuente a medida
  que las procesa, igual que "Generar informe" y "Actualizar datos".
- Documentación y textos ajustados: el sistema siempre se pudo correr cuando se quisiera, no solo una vez al
  mes; se aclaró esa idea en el manual, la ayuda de la línea de comandos y la descripción del proyecto.

## 3.0.8 · 09/12/2026

- **Análisis completo con Gemini sin cortes por `MAX_TOKENS`:**
  - `AdaptadorGemini` ahora reserva al menos `16.384` tokens de salida (`24.576` en esfuerzo alto) para series Gemini `2.5` / `3.x` / `4.x` porque Google comparte `max_output_tokens` entre pensamientos internos y JSON final, y mapea el esfuerzo medio a `thinking_level="LOW"` (y alto a `"MEDIUM"`) para acelerar respuestas y evitar consumo excesivo de créditos pensando.
  - Cuando aun así ocurre un corte `MAX_TOKENS`, `AdaptadorGemini` registra el desglose exacto (`entrada`, `salida`, `pensamiento`, `tope`) en `inversor.ia` (**Sistema → Registros**) y `PasarelaUnificada` duplica automáticamente el `max_tokens_salida` en el reintento.
- **Motivo real y acceso directo a Registros desde Actividad:**
  - Los eventos de sección fallida en `analisis_ia` incluyen `nivel="error"`, el motivo del fallo y texto descriptivo visible en **Actividad**, junto con un botón directo **Ver registros técnicos** (`/registros`).

## 3.0.7 · 09/12/2026

- **Corrección de `Probar generación` y excepciones tipadas en todos los proveedores IA:**
  - Resuelve el error `"exceptions must derive from BaseException"` encapsulando `ErrorLLM` en `ExcepcionLLM(Exception)` en Gemini, Claude, OpenAI, OpenRouter y Ollama/Local ante cortes por `MAX_TOKENS`/`length`/`incomplete`, `SAFETY`/`refusal`, respuesta vacía o JSON inválido.
  - `PasarelaUnificada.probar(generar=True)` ahora usa `esfuerzo="bajo"` y `max_tokens_salida=256` (considerando tokens internos de razonamiento) para evitar cortes falsos al probar generación.
- **Descubrimiento y actualización automática de modelos vigentes:**
  - Nuevo ordenamiento dinámico por versión y estabilidad (`modelos_orden.py`, priorizando series vigentes sobre versiones previas y `-preview`), resolución de precios para snapshots versionados (`buscar_modelo_config`) y precios oficiales citados (`ai.google.dev/gemini-api/docs/pricing`) en `codigo/config/ia.json` para series Gemini `2.5-flash-lite`, `3-flash-preview`, `3.5-flash`, `3.6-flash`, `3.8-flash` y `gemini-4-*`.
  - Cuando el modelo configurado no está disponible o falla por deprecación/retiro (`404` / `400 deprecated` / `no longer available`), el sistema elige el modelo vigente más reciente, lo persiste automáticamente en `ia_usuario.json`, deja auditoría (`ia.modelo_actualizado_auto`) y muestra el aviso junto al botón **Actualizar modelos** en **Sistema → Configuración → IA**.
- **Captura integral de errores en `Sistema → Registros`:**
  - `api/errores.py`, `PasarelaUnificada.probar()` y `rutas/ia.py` registran todos los fallos `4xx`/`5xx`, errores de validación y fallos de prueba de conexión/generación/listado con redacción automática.
  - Nuevo endpoint autenticado `POST /api/v1/sistema/registros/cliente` conectado a `LimiteErrores`, `window.onerror`, `unhandledrejection` y `avisar.error()`, más corrección del orden cronológico en `leer_registros_recientes()` para mostrar siempre los eventos más nuevos arriba.

## 3.0.6 · 09/12/2026

- **Listado completo de modelos IA al abrir Configuración:**
  - `IaTab` ahora consulta `GET /api/v1/ia/proveedores/{proveedor}/modelos` automáticamente al entrar a **Sistema → Configuración → IA**, mostrando en el selector todos los modelos del catálogo con precios (`gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`, `gemini-flash-latest`, `gemini-pro-latest`) además de los modelos devueltos en vivo.
  - `listar_modelos_proveedor` combina los modelos vivos con los del catálogo (`ia.json`) y usa los del catálogo como respaldo si la consulta en vivo falla por red.

## 3.0.5 · 09/12/2026

- **Gemini en nivel Pago y selección automática de modelo:**
  - `codigo/config/ia.json` incorpora los precios oficiales verificados de Google AI (`ai.google.dev/gemini-api/docs/pricing`) para `gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`, `gemini-flash-latest` y `gemini-pro-latest`, evitando que los destinos de Gemini en nivel Pago (`paid_tier`) sean descartados por `sin_precio` en `0.0 s`.
  - `AdaptadorGemini.listar_modelos()` prioriza modelos recomendados (`gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.0-flash`) por encima de alias legados y amplía `probar_conexion()` a `modelos[:30]` para no recortar `gemini-2.5-flash`.
- **Respeto del proveedor seleccionado y registro de descartes:**
  - `crear_pasarela_ia(proveedor=...)` antepone el proveedor pedido en rutas y respaldo para que corra en primer lugar.
  - `PasarelaUnificada` pasa `motivos_descarte` a `seleccionar_candidatos()`, registra en `inversor.ia` (`ERROR`) el motivo legible cuando no queda ningún candidato y lo incluye en `ErrorIA`; `analisis_ia.py` propaga el modelo efectivo real a `Sesion`.

## 3.0.4 · 09/12/2026

- **Análisis con IA en Gemini y recuperación automática de modelo:**
  - `AdaptadorGemini` evita enviar simultáneamente `tools=[GoogleSearch()]` y `response_mime_type="application/json"` / `response_json_schema` (que la API de Gemini rechaza con `400 INVALID_ARGUMENT`), aplicando esquema por instrucción del sistema cuando hay búsqueda web y reservando `ThinkingConfig(thinking_level=...)` para series Gemini 3/4.
  - Al guardar clave o probar conexión (`PUT /api/v1/ia/claves/{proveedor}` y `POST /api/v1/ia/claves/{proveedor}/prueba`), si el `modelo_principal` configurado (`gemini-4-hydrogen`) no figura en `listar_modelos()`, se selecciona y guarda automáticamente un modelo real disponible (por ej. `gemini-2.5-flash`) y `IaTab` actualiza la lista desplegable en vivo.
  - Ante un `404` en caliente de modelo inexistente, `PasarelaUnificada` consulta los modelos disponibles, reintenta con el mejor modelo generativo real y registra paso a paso en `inversor.ia` (visible en **Sistema → Registros**) con el motivo real en caso de error, acotando cada llamada HTTP a `60 s`.
- **Pasos interactivos sin falso indicador de carga:** `AsistenteImportarCsv` y `Bienvenida` usan el nuevo estado `"actual"` (`CircleDot`, **Paso actual**) en lugar de mostrar un spinner giratorio infinito cuando esperan que el usuario elija un archivo o complete datos, reservando `"en_curso"` para cuando la acción está procesándose.

## 3.0.3 · 09/12/2026

- **Estados vacíos reales en lugar de `Error interno` en las pantallas:** cuando todavía no hay informes o paquetes de planes guardados (`404 no_encontrado` / `sin_informe`), `useUltimoInforme()`, **Resumen actual** y **Planes 3 y 6 meses** devuelven el estado vacío correspondiente en **Resumen actual**, **Informe completo**, **Argentina**, **Mundo**, **Acciones y CEDEARs**, **Bonos soberanos**, **Pesos y tasas**, **Fondos**, **Planes 3 y 6 meses**, **Proyecciones** y **Reglas y pruebas**, evitando alertas de error falsas.
- **Blindaje del backend restante:** `ErrorConfiguracion` (por ejemplo un `perfil_usuario.json` o `ia_usuario.json` inválido) ahora responde `422` de validación y no `500`, `comisiones_repo.migrar_desde_perfil` tolera BOM/JSON malformado sin frenar el arranque, `listar_informes` y `analisis` normalizan fechas legadas con `a_fecha_segura`, y `obtener_paquete` tolera paquetes sin clave `huella`.
- **Orientación directa ante errores `500`:** `EstadoError` indica abrir **Sistema → Registros** cuando se produce un error interno inesperado.

## 3.0.2 · 09/12/2026

- **Tolerancia al cargar corridas incompletas o legadas:** `GET /api/v1/informes/ultimo` saltea filas vacías (`json='{}'`), completa columnas faltantes, normaliza fechas legadas y sanea valores `NaN`/`Inf` o listas nulas antes de serializar JSON, evitando errores `500 Error interno`. Si aun así falla la carga en **Resumen actual**, se muestran acciones directas para generar un nuevo informe o abrir los registros.
- **Capa de registros técnicos en vivo (`Sistema → Registros`):** nueva pantalla conectada a `GET /api/v1/sistema/registros` (con filtro por nivel, búsqueda de texto, actualización automática cada 3 segundos y copiado al portapapeles) alimentada por `registro/inversor.log` y buffer en memoria con redacción automática de claves API, tokens y rutas de usuario.
- **Flujo a demanda:** toda la interfaz y navegación pasan de terminología mensual ("Este mes", "Informe del mes", "Aporte del mes") a flujo a demanda (**Resumen actual**, **Informe completo**, **Generar informe a demanda** y **Aporte a invertir**), conservando las unidades financieras reales (inflación mensual, TEM y plazos).

## 3.0.1 · 09/12/2026

- **Corrección crítica al generar informes:** la tarjeta de progreso flotante (`TarjetaProgreso`) dejó de romper el árbol de navegación al iniciarse una corrida o análisis con IA, evitando la pantalla negra.
- **Seguimiento en vivo mejorado:** al pedir informe completo con IA, el panel pasa automáticamente al progreso por secciones de la IA (`ia_avance` y `seccion_lista`) y reconecta si abrís la aplicación con una tarea ya en curso.
- **"Solo el análisis con IA":** ahora respeta correctamente el proveedor seleccionado desde el panel lateral y suma un límite de errores (`LimiteErrores`) para mostrar avisos claros en lugar de cerrar la vista.

## 3.0.0 · 08/12/2026

- **Interfaz completamente renovada:** diseño claro y oscuro, tablas con procedencia de cada cifra, gráficos interactivos con "Ver como tabla", exportación a CSV en español, hoja lista para imprimir y paleta validada para daltonismo.
- **Mi cartera y aporte inteligente:** cargá tus tenencias a mano o importá el CSV de tu broker en tres pasos con mapeo reutilizable (sin guardar datos personales ni enviarlos nunca a la IA), mirá el desvío por clase y calculá en qué comprar con el aporte del mes.
- **Costos y brokers:** elegí tus brokers habituales, calculá comisiones, derechos e IVA reales y corregí tus tarifas propias desde la app.
- **Motor financiero e IA multiproveedor paralela:** simulaciones vectorizadas más rápidas, pruebas históricas con control estadístico, análisis por secciones en paralelo con respaldo automático entre Gemini, Claude, OpenAI, OpenRouter y modelos locales, y claves guardadas en Windows.
- **Instalación y actualizaciones automáticas:** aplicación de escritorio en una ventana propia con instalador por usuario y actualizaciones diferenciales con respaldo previo.

## 2.8.1 · 08/12/2026

- El análisis con IA ahora corre en paralelo desde el segundo cero (explicación de planes y los cuatro analistas juntos, y redacción por secciones verificadas de a una).
- Cada sección validada se muestra ni bien termina, y un fallo aislado ya no frena al resto del informe.
- Suma la séptima sección automática **Costos**, reutilización instantánea sin llamadas si los datos no cambiaron, y opción para regenerar solo la redacción reutilizando búsquedas.
- Nuevo comando `inversor evaluar-ia --simulada` para medir calidad y reglas sobre diez casos fijos.

## 2.8.0 · 08/12/2026

- Tus claves de IA ahora se guardan directamente en el Administrador de credenciales de Windows cifradas con DPAPI.
- Podés migrar tus claves guardadas con el sistema anterior usando tu PIN o las dos preguntas de recuperación.
- Pasarela unificada para Gemini, Claude, OpenAI, OpenRouter y modelos locales (Ollama / LM Studio) con límites por nivel, reintentos, respaldo automático, caché y tope mensual en dólares.
- Panel de Sistema → IA con prueba de conexión liviana, selector de modelos, telemetría de pedidos y protección del PIN de la aplicación.

## 2.7.0 · 08/12/2026

- Inversor ahora se instala por usuario sin permisos de administrador y con su propio ícono en el Escritorio y el menú Inicio.
- Al iniciar desde la versión instalada podés importar tus datos anteriores sin modificar ni mover la carpeta original.
- Incorpora búsqueda, descarga y actualización automática desde la carpeta de publicaciones con respaldo previo automático.
- Protección de datos ante versiones nuevas: si abrís una base creada por una versión posterior, el sistema la protege y te avisa qué versión necesitás.
- Opción en Sistema → Datos para borrar por completo tus datos y claves locales tras guardar un respaldo opcional.
