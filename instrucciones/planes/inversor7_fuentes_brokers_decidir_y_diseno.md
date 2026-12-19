# Inversor 7 · Fuentes, brokers, «Decidir hoy» por plazo y design system

Fecha: 19/12/2026. Estado: diseño cerrado, sin código. Lo desarrolla Sonnet siguiendo
`handoff_sonnet_inversor7.md`. Base: `main` en el commit de este documento (versión 3.3.0 publicada, con el arreglo de
la pestaña «Estudio» ya en `main` pero fuera del instalador).

Este documento responde a cinco pedidos de la persona, hechos sobre capturas de la app instalada:

1. Ámbito Financiero tendría que venir por defecto. La fuente propia que agregó no se puede activar, y otras fuentes
   aparecen desactivadas sin poder activarse.
2. Los costos de todos los brokers se tendrían que actualizar solos al generar el informe, y elegir el broker tendría que
   ser un paso previo.
3. Falta una tarjeta con la ganancia esperada promedio.
4. En «Decidir hoy», lo que hay que comprar no cambia al elegir 3 meses, 6 meses o largo plazo. ¿Es a propósito o es una
   falla?
5. El aspecto visual no convence. Hay que repasar el design system contra lo que se hace hoy y mejorarlo.
6. (Agregado el 19/12) El broker tiene que elegirse con un multiselector: todos los brokers o solo los que la persona
   quiera.
7. (Agregado el 19/12) La ventana de progreso de búsquedas y análisis de IA, abajo a la derecha, no se puede cerrar cuando
   termina. Necesita un botón de cierre.

Cada hallazgo de abajo dice cómo se comprobó. Lo que no se pudo comprobar está marcado como hipótesis.

---

## 1. Hallazgos

### H1. Una fuente propia activada vuelve a quedar inactiva (falla, comprobada)

`config/carga.py::cargar_fuentes_noticias` aplica el mapa `usuario["activas"]` solo a las fuentes de fábrica (línea ~296).
Las fuentes propias se agregan después con `FuenteNoticias.model_validate(cruda)`, que conserva el `"activa": False` con el
que se crearon. `activar_fuente_usuario` sí guarda la preferencia, y el `PATCH` responde `activa: true`, pero la próxima
lectura del catálogo la pierde.

Comprobado con una prueba aislada sobre el fixture `entorno_api` de `tests/integracion/api/test_api_observatorio.py`:
`POST` 201 → `PATCH` 200 con `activa: true` → `GET` lista `('propia_www_ambito_com', False)`.

En la pantalla se ve como un botón «Activar» que no hace nada.

### H2. Fuentes del catálogo sin dirección: el botón está apagado sin explicar por qué (comprobado)

En `config/fuentes_noticias.json` hay cinco fuentes con `"url": null` que nunca se verificaron: `cronista`,
`infobae_economia`, `lanacion_economia`, `bloomberg_linea` y `ap_economia`. La interfaz deshabilita «Activar» cuando
`url === null` (`Observatorio.tsx`, `TabFuentes`) y el servidor responde 409 `observatorio_fuente_sin_url`. Nada en la
pantalla lo dice, y el botón deshabilitado se parece al primario.

Feeds comprobados el 19/12/2026 con WebFetch (HTTP 200, raíz `rss`, ítems del día):

| Medio | Feed | Ítems | Notas |
|---|---|---|---|
| Ámbito · Economía | `https://www.ambito.com/rss/pages/economia.xml` | 20 | El catálogo ya usa `/rss/economia.xml`, que sirve lo mismo. **Ámbito ya viene por defecto y activo** |
| Ámbito · Finanzas | `https://www.ambito.com/rss/pages/finanzas.xml` | 20 | Nueva. Es la sección de mercados |
| Infobae · Economía | `https://www.infobae.com/arc/outboundfeeds/rss/category/economia/` | ≥4 | Feed grande (830 KB): respetar `max_items` |
| La Nación · Economía | `https://www.lanacion.com.ar/arc/outboundfeeds/rss/category/economia/` | ≥4 | Feed grande (760 KB) |
| El Economista · Economía | `https://eleconomista.com.ar/economia/feed/` | 20 | Nueva. También tiene `/finanzas/feed/` (no verificado) |
| Página/12 · Economía | `https://www.pagina12.com.ar/arc/outboundfeeds/rss/secciones/economia/notas` | 25 | Nueva. Trajo un ítem con fecha futura: descartar ítems con fecha posterior a ahora + 1 h |
| MercoPress (inglés) | `https://en.mercopress.com/rss/` | 10 | Nueva, internacional sobre la región |

Sin feed encontrado: El Cronista (`/rss/` devuelve la portada), Bloomberg Línea (404), Perfil (404), AP (dominio no
accesible para la herramienta), FMI (404), Banco Mundial (no es feed), INDEC (sin feed). Clarín, Reuters y FT no se pudieron
comprobar.

### H3. La dirección que cargó la persona no es un feed (comprobado)

`https://www.ambito.com/contenidos/rss.html` es la página índice que lista los feeds de Ámbito. Es HTML. Hoy
`agregar_fuente_usuario` solo valida que sea https y pública (SSRF). No descarga ni comprueba que haya un RSS, así que acepta
páginas que después fallan siempre.

### H4. BEA y EIA marcan «Error» en la app, pero sus feeds responden bien (hipótesis)

Los dos devolvieron 200 con RSS válido a WebFetch el 19/12/2026. EIA declara `encoding="ISO-8859-1"` y trae una
instrucción `<?xml-stylesheet?>`. Causas posibles, en orden de probabilidad:

1. `xml_seguro.py` rechaza la instrucción de procesamiento o maneja mal la codificación declarada.
2. El servidor rechaza el `User-Agent` del cliente (`adaptadores/fuentes/http.py`), algo común detrás de Akamai (BEA).
3. `robots.txt` bloquea la ruta.

No se miró la base de la persona. Primer paso de la etapa: leer el mensaje de error guardado en la salud de la fuente
(«Salud → Registros») en una corrida de desarrollo y reproducir con una respuesta grabada.

### H5. Los costos de todos los brokers están vacíos (comprobado)

En `config/comisiones.json` todos los campos de los seis brokers (Balanz, Cocos, IOL, Bull, PPI, IEB) están en `null`, a
propósito («ningún valor se inventa»). Por eso «Costo estimado» dice «Sin dato» con cualquier broker. Las únicas cifras que
se usan son las `comisiones_propias` que la persona carga a mano en el perfil.

Qué publica cada broker (WebFetch, 19/12/2026):

| Broker | Página | Formato | Cifras leídas |
|---|---|---|---|
| IOL | `https://www.invertironline.com/tarifas` | HTML, cifras en el marcado | Acciones, bonos, CEDEARs, ON y ETF: 0,5 % (hasta $ 7,5 M/mes), 0,3 %, 0,1 %. Letras: 0,20/0,15/0,10 %. Caución colocadora: 0,15 % mensual. Derechos de mercado: acciones y CEDEARs 0,05 % + IVA, bonos 0,01 %, letras 0,001 %. Sin fecha de vigencia |
| PPI | `https://portfoliopersonal.com/Contenido/comisiones` | HTML, tablas | Acciones y CEDEARs 0,6 % + IVA. Títulos públicos 0,60 %. ON 0,60 %. Letras en pesos 0,20 %. Caución colocadora 2 % + IVA anual. Custodia sin cargo. «Vigentes desde el 1ro de Julio de 2026» |
| Bull Market | `https://bullmarket.com.ar/aranceles/` (redirige desde bullmarketbrokers.com) | HTML resumido; tabla oficial en PDF | 0,5 % acciones, CEDEARs, bonos, ON. Letras 0,25 %. Sin IVA ni derechos. La página dice que son «orientativos» |
| IEB | PDF enlazado desde invertirenbolsa.com.ar | PDF | No se pudo leer |
| Balanz | No se encontró página de tarifas | Probable JS | — |
| Cocos | `cocos.capital` | 403 a clientes automáticos | — |
| BYMA (derechos) | `/productos/derechos-de-mercado/` | 404 | — (IOL los publica y sirven de control cruzado) |
| CNV | No se buscó | — | Pendiente: averiguar si hay un listado regulatorio de aranceles de ALyC |

Leer PDF exige una dependencia que no está en la lista cerrada (`03_backend.md` §2). Sin ADR aprobado, IEB y el PDF de Bull
quedan en «s/d».

### H6. El broker se elige tarde, de a uno, y no toma el del perfil (comprobado)

En «Decidir hoy» el selector es simple y arranca vacío («Elegí una opción»), aunque el perfil ya guarde una lista
(`perfil.brokers.seleccionados`) y un principal (`perfil.brokers.principal`) (`DecidirHoy.tsx`, `brokerSel` inicia en `""`).
No se ve cuánto costaría el mismo aporte en cada broker, y no hay forma de decir «considerá todos» o «solo estos dos».
El servidor ya sabe elegir el más barato entre varios (`aplicacion/corrida_mensual.py::_armar_costos_ia`, `mejor_b`), pero
la pantalla no lo usa.

### H10. La ventana de progreso no se puede cerrar (comprobado)

`dominio/TarjetaProgreso.tsx` es la tarjeta flotante de abajo a la derecha que muestra búsquedas, actualización de noticias,
informes y análisis de IA. Solo tiene «Minimizar» y, mientras corre, «Cancelar». Cuando el trabajo termina, el estado queda
en `enCurso: false` dentro de `funciones/trabajos.tsx` y nadie lo limpia: la tarjeta (o su versión minimizada) se queda en
pantalla hasta que empiece otro trabajo, tapando contenido.

### H7. «Qué comprar ahora» no depende del plazo: es una falla de diseño, no algo buscado (comprobado)

En `interfaz/src/motor/index.ts::recalcular`, el reparto y la lista de compras salen siempre de
`construirDetallado(ctx.perfil, …)`, es decir, de la asignación estratégica del perfil. El plazo elegido solo cambia:

- con qué escenarios se mide el riesgo (`ctx.planes[horizonte].escenarios`),
- y contra qué límites se marcan infracciones.

Además, «Rendir en 3 meses» y «Rendir en 6 meses» van al mismo plan: `horizonteMotor` solo distingue `largo`, `moderado` y
`alto` (`DecidirHoy.tsx` ~199), y el servidor arma esos planes con la clave `"6"` (`_PLAN_A_CLAVE` en
`aplicacion/contexto_decision.py`).

Consecuencia: «Planes» muestra repartos optimizados distintos por plazo (por ejemplo, el moderado a 3 meses queda casi todo en
liquidez), pero «Decidir hoy» recomienda comprar lo mismo para cualquier plazo. Eso contradice la premisa del sistema: lo
que se compra tiene que ser lo que maximiza el rendimiento real para el plazo elegido.

### H8. No hay una «ganancia esperada» en pesos (comprobado)

La tarjeta «Rinde esperado sobre la inflación» muestra un porcentaje («2,5 %, estimado a 12 meses»). No hay un monto en pesos
ni un promedio con su rango. La persona piensa en «cuánto voy a ganar».

### H9. Problemas visuales que se ven en las capturas (observado)

- **Todo pesa lo mismo.** En oscuro, tarjetas, bordes y fondos casi no se distinguen. No hay una jerarquía que diga qué
  mirar primero.
- **Cajas dentro de cajas.** «Decidir hoy» encadena tarjetas con borde dentro de secciones con borde.
- **Cifras que se cortan.** «−$ 1.124.444» parte en dos líneas dentro de la tarjeta.
- **Un botón deshabilitado parece primario.** En Fuentes, «Activar» deshabilitado es azul apagado, al lado de uno
  habilitado azul brillante.
- **Estado solo por color.** Los chips «OK» y «Error» dependen del verde y el rojo. La forma más común de daltonismo los
  confunde.
- **Progreso de IA en primer plano.** La columna «Propuestas de la IA» muestra seis pasos con tiempos. Es información de
  proceso que ocupa el lugar de la decisión.
- **Listas planas.** Fuentes muestra 17 filas iguales sin agrupar por ámbito ni por estado.
- **Tipografía de respaldo.** Las fuentes autoalojadas (DS11, ADR-002) siguen faltando y se usa Segoe UI.
- **Pendientes del design system anterior** (`inversor5_documento_estructural.md`, tabla DS): DS6 a DS10 y DS12 a DS13
  siguen abiertos.

---

## 2. Qué cambia y cómo

### A. Fuentes de noticias

**A1. Activación de fuentes propias.** En `cargar_fuentes_noticias`, aplicar `activas` también a las propias:
`FuenteNoticias.model_validate({**cruda, "activa": activas.get(cruda["id"], cruda.get("activa", False))})`.
Prueba primero: el escenario de H1 tiene que terminar con la fuente activa en el `GET`.

**A2. Validar que sea un feed al agregar.** `agregar_fuente_usuario` recibe, inyectado desde la API (la capa `config` no
puede importar `adaptadores`), un `sondear_feed(url) -> ResultadoSondeo`. El sondeo vive en
`adaptadores/fuentes/noticias/` y reutiliza el cliente con límites, `xml_seguro` y `robots`:

- Si la respuesta es RSS o Atom válido: se acepta, con `url_verificada` = hoy y la cantidad de ítems.
- Si es HTML: buscar `<link rel="alternate" type="application/rss+xml|atom+xml">` y enlaces que terminen en `.xml`,
  `/feed/`, `/rss` del mismo host. Responder 422 `observatorio_fuente_no_es_feed` con hasta 10 candidatos.
- Si falla la red: 422 con el motivo. Nunca se guarda una fuente que no se pudo leer.

La interfaz muestra los candidatos como botones «Usar este» (para Ámbito aparecerían economía, finanzas, negocios…).
Las pruebas usan respuestas grabadas (HTML índice sintético, RSS sintético), sin red.

**A3. Catálogo.**

- Completar `url` y `url_verificada: "2026-12-19"` en `infobae_economia` y `lanacion_economia` con los feeds de H2, y
  dejarlas activas por defecto.
- Agregar `ambito_finanzas`, `eleconomista_economia`, `pagina12_economia` (nacionales) y `mercopress` (internacional),
  activas.
- Sacar del catálogo `cronista`, `bloomberg_linea` y `ap_economia`. Una fuente que nunca puede activarse no ayuda. Si la
  persona las tenía en su archivo de usuario, el cargador ignora ids desconocidos sin fallar.
- `ambito` puede quedar con su URL actual.
- Descartar ítems con fecha futura (H2, Página/12) en `feeds.py`.

**A4. BEA y EIA (H4).** Reproducir con respuestas grabadas que tengan `encoding="ISO-8859-1"` y `<?xml-stylesheet?>`.
Si `xml_seguro` las rechaza, permitir instrucciones de procesamiento inofensivas (`xml-stylesheet`), manteniendo prohibidos
`DOCTYPE` y entidades. Si la causa es el `User-Agent` o `robots.txt`, registrarlo en decisiones y mostrar el motivo en la
pantalla, sin falsear el agente.

**A5. Pantalla de fuentes.**

- Agrupar por ámbito (Nacional, Internacional, Propias) y, dentro, primero las activas.
- Estado con ícono y texto: ✓ «Leída hoy», ⚠ «Error: <motivo corto>» con el detalle en un globo, — «Sin leer todavía».
- Botón «Probar ahora» por fuente, que corre el sondeo de A2 y actualiza la salud.
- Una fuente sin dirección no muestra «Activar»: muestra el texto «Sin dirección verificada». Esto se vuelve raro después de
  A3, pero queda para las propias rotas.
- El formulario de alta explica en una línea que hace falta la dirección del feed, no la de la página.

### B. Brokers y costos

**B1. Tarifarios que se bajan solos.** Adaptador nuevo `adaptadores/fuentes/tarifarios.py` con un extractor por broker. Solo
HTML: IOL, PPI y el resumen de Bull. Balanz, Cocos e IEB quedan en «s/d» con su motivo (JS, 403, PDF). Cada extractor:

- descarga con el cliente HTTP común (TLS activo, límites, sin datos personales),
- extrae con expresiones acotadas a la estructura de la página y devuelve `TarifaBroker` (Pydantic): por tipo de
  instrumento, porcentaje, mínimo, si incluye IVA, si incluye derechos, tramo, y fecha de vigencia si la publica,
- guarda la URL, la fecha de descarga y un hash del fragmento leído.

**B2. Guardado.** Migración 25 con la tabla `tarifas_broker`: append-only con triggers, como `estudios_economicos`. Repo en
`adaptadores/base/`.

**B3. Cuándo se actualiza.** Un paso nuevo de la corrida, «Tarifas de brokers», después de los datos de mercado. Un fallo no
detiene la corrida: se usa la última tarifa guardada con su fecha («costos al 19 dic»). También se puede correr a mano desde
Configuración → Perfil y brokers («Actualizar tarifas»).

**B4. Validación.** Porcentajes entre 0 y 3 %. Si una cifra cambia más de 50 % contra la anterior, se guarda pero no se usa:
se conserva la anterior y aparece un aviso para que la persona confirme. Con un tramo por volumen, se usa el primer tramo,
el de menor volumen, que es lo conservador para una persona.

**B5. Precedencia** (`aplicacion/contexto_decision.py` y `dominio/costos`):

1. `comisiones_propias` cargadas por la persona,
2. la última tarifa bajada y validada,
3. `comisiones.json`, que sigue en `null`.

Cada costo dice de dónde salió («tarifario de IOL al 19/12/2026», «cargado por vos»).

**B6. Los brokers primero, con multiselector.** En «Decidir hoy», el paso 1 queda en este orden: brokers, aporte y
objetivo.

- **Control:** un multiselector (`ui/MultiSelector.tsx`, nuevo, sobre el `Popover` y `Checkbox` de Radix que ya están en la
  lista cerrada) con la lista de los seis brokers del catálogo, una opción «Todos» arriba y un buscador. Se muestra cerrado
  como chips («IOL», «PPI», «+2») o «Todos los brokers».
- **Valor inicial:** `perfil.brokers.seleccionados`; si está vacío, «Todos». La selección se recuerda en la preferencia
  `decidir_brokers` (lista de ids o `"todos"`). No modifica el perfil: en Configuración → Perfil y brokers se agrega el mismo
  multiselector para cambiar la lista guardada.
- **Qué hace con varios:** calcula el costo del aporte completo en cada broker elegido (mismo motor de costos, Python y
  TypeScript) y usa el más barato para «Costo estimado» y para la lista de compras, con el texto «Conviene operar en
  <broker>: $ X (Y % del aporte)». Si el principal del perfil está entre los elegidos y no es el más barato, se dice cuánto
  más cuesta. Un broker con costo «s/d» no puede ganar: se lista al final con su motivo.
- **Comparación:** debajo, «Comparar brokers», una tabla chica con los elegidos: costo total, porcentaje del aporte,
  procedencia de la tarifa y fecha, ordenada de menor a mayor. Con un solo broker elegido, la tabla no aparece.
- **Repartir la compra entre brokers** (cada instrumento donde sea más barato) queda fuera: implica varias cuentas y mínimos
  por orden. Anotarlo como posible etapa futura.
- **Contrato:** `EntradaDecision.broker: string | null` pasa a `brokers: string[]` (vacío = todos) y el resultado suma
  `costosPorBroker` y `brokerElegido`. Regenerar vectores de paridad. La aprobación guarda el broker elegido.
- **Pruebas:** con dos brokers con tarifa y uno «s/d», gana el más barato con tarifa; «Todos» equivale a la lista completa;
  la preferencia se restaura al volver a la pantalla.

Los valores leídos el 19/12/2026 (tabla de H5) pueden sembrar las pruebas como respuestas grabadas mínimas: solo el
fragmento necesario, no la página entera.

### C. «Decidir hoy» según el plazo (H7)

**Regla:** lo que se compra es el reparto del plan elegido para ese plazo y ese riesgo, el mismo que muestra «Planes». Si
ningún plan pasa el piso (G9), «Decidir hoy» lo dice y propone liquidez y pesos, igual que «Planes».

**C1. Contrato.** El servidor arma `ctx.planes` con una entrada por combinación real:
`largo` (12 meses), `moderado_3`, `moderado_6`, `alto_3`, `alto_6`, usando las claves `"3"`, `"6"` y `"12"` que ya existen
en el paquete de planes. Cada entrada suma `pesos_clase` (el reparto elegido por `p_max` y el piso) y `justificado`
(booleano, con el motivo si es falso).

**C2. Motor (Python y TypeScript, mismo orden de clases).** `recalcular` usa `planCtx.pesos_clase` como objetivo por clase
cuando el horizonte no es `largo`, y reparte dentro de cada clase con los vehículos del perfil (la lógica que ya tiene
`construirDetallado`). Con `largo` sigue la asignación estratégica, que es la que «Planes» usa a 12 meses. Si no es así hoy,
alinearla y documentarlo. Las propuestas de la IA se aplican encima con las mismas bandas.

**C3. Interfaz.** `horizonteMotor` pasa a ser `largo | moderado_3 | moderado_6 | alto_3 | alto_6` y `plazoMeses` sale del
plan (3, 6 o 12). La aprobación (`POST /api/v1/decidir/aprobaciones`) recalcula en Python con la misma clave.

**C4. Pruebas.**

- Con un paquete sintético donde los planes a 3 y a 6 meses difieren, las compras para 3 y 6 meses difieren.
- Para cada clave, el reparto de «Decidir hoy» es igual al de la tarjeta correspondiente de «Planes».
- Con el piso sin cumplir, «Decidir hoy» no propone renta variable.
- Paridad: regenerar los 3.000 vectores (`scripts\exportar_vectores_motor.py`) y `npx vitest run src/motor`.
- Golden: solo si cambia algún resultado, con `--actualizar-golden`, revisando `diferencias_golden.md` y anotando en
  decisiones.

### D. Tarjeta «Ganancia esperada» (H8)

Primera tarjeta de la fila de resultados:

- **Título:** «Ganancia esperada».
- **Cifra principal:** monto en pesos por encima de la inflación al final del plazo = aporte × rendimiento real esperado
  (promedio ponderado de los escenarios, el `esperado` que ya calcula `evaluarContraInflacion`).
- **Línea secundaria:** «en N meses, por encima de la inflación · promedio de los escenarios».
- **Detalle en un globo:** el rango del 80 % (p10 a p90) en pesos, el equivalente nominal con la inflación esperada usada y su
  fuente.

La tarjeta «Rinde esperado sobre la inflación» pasa a llamarse «Rendimiento real esperado» y queda al lado.
Verde o rojo no se usan para un esperado (DS15): el color queda neutro y el signo dice si es ganancia o pérdida.

Fila de resultados, en orden: Ganancia esperada · Rendimiento real esperado · Chance de perderle a la inflación ·
Escenario muy malo · Costo con <broker> · Queda en liquidez.

### F. Ventana de progreso que se puede cerrar (H10)

**F1. Cerrar.** `TarjetaProgreso` suma un botón de cierre (`BotonIcono` con ícono `X`, etiqueta «Cerrar») en la cabecera,
en la versión expandida y en la minimizada.

- Con el trabajo **terminado** (bien, con error o cancelado), cerrar quita la tarjeta: llama a `descartar()`, una función
  nueva del contexto de `funciones/trabajos.tsx` que pone el estado en `null`.
- Con el trabajo **en curso**, cerrar oculta la tarjeta sin cancelar nada. El trabajo sigue y aparece un indicador chico en
  la barra superior («1 tarea en curso»), que la vuelve a abrir. Cancelar sigue siendo un botón aparte, para que cerrar nunca
  detenga un análisis por accidente.
- `Escape` con el foco dentro de la tarjeta hace lo mismo que el botón.

**F2. Cierre solo.** Cuando un trabajo termina bien, la tarjeta pasa a «Listo» y se cierra sola a los 8 segundos, salvo que
el mouse o el foco estén encima. Si terminó con error, no se cierra sola: queda hasta que la persona la cierre o abra el
detalle.

**F3. Estado final claro.** Terminado bien: ícono ✓ y «Listo», con el enlace «Ver detalle». Con error: ícono ✕, «No se
pudo completar» y el motivo corto. Cancelado: ícono — y «Cancelado».

**F4. Pruebas** (`dominio/TarjetaProgreso.test.tsx` y `funciones/trabajos.test.tsx`): el botón de cierre existe en los dos
tamaños; cerrar un trabajo terminado deja la tarjeta fuera del DOM; cerrar uno en curso no llama a cancelar y muestra el
indicador; el cierre a los 8 s usa temporizadores falsos y no ocurre con error. En Playwright, un recorrido que espera el fin
de un análisis simulado y cierra la tarjeta.

### E. Design system v6

#### Qué se tomó de afuera

Lo que sigue sale de guías y sistemas públicos, con el peso que merece cada uno:

- **Escalas de color de 12 pasos con roles fijos** (Radix Colors). Pasos 1 y 2 para fondos, 3 a 5 para componentes, 6 a 8
  para bordes, 9 y 10 para sólidos, 11 y 12 para texto. Los mismos números sirven en claro y en oscuro. Es la referencia más
  sólida de esta lista: [radix-ui.com/colors](https://www.radix-ui.com/colors),
  [composición de paleta](https://www.radix-ui.com/colors/docs/palette-composition/composing-a-palette).
- **Tabla financiera:** cifras alineadas a la derecha y con dígitos de ancho fijo
  ([Tableau](https://www.tableau.com/es-es/about/blog/2016/4/if-you-must-use-text-table-follow-these-5-design-tips-53766)).
- **Tarjeta de métrica con contexto:** una cifra sola no dice nada sin comparación, variación o tendencia, y el contexto va
  más chico al lado ([Tabular Editor](https://tabulareditor.com/blog/kpi-card-best-practices-dashboard-design),
  [Qlik](https://help.qlik.com/en-us/cloud-services/Subsystems/Hub/Content/Sense_Hub/Visualizations/create-viz-best-practices.htm)).
- **Rojo y verde nunca solos**, por el daltonismo rojo-verde (Qlik, mismo enlace).
- **En oscuro**, la legibilidad de las cifras manda, las capas necesitan contraste entre sí y los verdes y rojos se ajustan
  por modo. Esto viene de blogs de agencias y vendedores de plantillas: se toma como opinión informada, no como norma
  ([Lollypop](https://lollypop.design/blog/2026/may/investment-dashboard-ux-design-guide/),
  [pixel-show](https://pixel-show.com/blog/designing-data-dense-dashboards),
  [Eleken](https://eleken.co/blog-posts/modern-fintech-design-guide)).
- **Densidad elegible y procedencia visible** en cada métrica (mismas fuentes).

#### Decisiones

**E1. Color.** `estilos/tokens.css` pasa a dos capas:

- **Primitivas:** escalas de 12 pasos en OKLCH para `gris` (con un leve tinte azul), `azul` (acción), `verde`, `ambar`,
  `rojo` y las 8 series de gráficos. Valores propios, sin dependencia nueva: se generan con un script en `scripts/` y quedan
  escritos en el CSS.
- **Semánticas:** las que ya usan los componentes (`--plano`, `--superficie`, `--borde`, `--texto`, `--positivo`…), ahora
  apuntando a pasos.

Ningún componente usa una primitiva directo. Una regla de ESLint o de `validar_paleta.py` lo impide.

**E2. Superficies en oscuro.** Tres niveles que se distinguen sin bordes: fondo (gris 1), superficie (gris 2) y elevado
(gris 3). Bordes con gris 6 solo donde separan contenido. Se elimina la tarjeta dentro de tarjeta: una sección es una sola
superficie, y adentro se separa con espacio y divisores.

**E3. Contraste.** `scripts/validar_paleta.py` suma estas comprobaciones en los dos temas:

- cifras principales (tarjetas de métrica, totales) con contraste ≥ 7:1,
- texto común ≥ 4,5:1,
- texto secundario ≥ 4,5:1 sobre superficie y elevado.

Positivo y negativo se ajustan por modo.

**E4. Tipografía.**

- Agregar Inter Variable y JetBrains Mono Variable en `interfaz/public/fuentes/` con su OFL (DS11, ADR-002). Son archivos de
  fuente, no paquetes. Si la sesión no puede bajarlos, queda como pendiente de la persona, como ya estaba.
- `font-variant-numeric: tabular-nums` en toda cifra (ya global, verificar).
- Escala: display 32, métrica 28, título de página 22, sección 16, cuerpo 14, etiqueta 12. Pesos 400, 500 y 600.

**E5. Cifras que no se cortan.** `Cifra` gana un modo compacto («$ 1,12 M», «−$ 1,12 M») que se activa cuando el ancho de
la tarjeta no alcanza (contenedor CSS), con el valor completo en un globo y en `aria-label`. `white-space: nowrap` en toda
cifra.

**E6. Estados.**

- `Chip` con ícono obligatorio para estados (✓, ⚠, ✕, —) y texto. El color acompaña, no informa solo.
- `Boton` deshabilitado: sin relleno, borde punteado gris y texto gris 11, nunca un azul apagado. Si está deshabilitado
  por una razón, lleva un globo con el motivo (prop `motivoDeshabilitado`).

**E7. «Decidir hoy» en tres zonas.**

1. **Barra de decisión**, fija arriba al hacer scroll: broker, aporte, objetivo y riesgo en una sola línea en escritorio.
2. **Resultado**, al centro: fila de métricas (D), reparto por clase y «Qué comprar ahora».
3. **IA**, en un panel lateral colapsable. Su progreso pasa a una línea de estado («Análisis de IA: listo · 8 propuestas,
   2 aplicadas · Ver») y el detalle de pasos va dentro del panel. «Preguntale a la IA» vive en ese panel.

El «Mi plan» que hoy encabeza la página baja a una franja compacta con enlace a Seguimiento.

**E8. Densidad.** Preferencia «Cómoda / Compacta» en Apariencia, que ajusta `--esp-celda-y`, `--esp-tarjeta` y el alto de
fila de tablas y listas.

**E9. Procedencia.** Cada tarjeta de métrica muestra, debajo y en texto de etiqueta, de dónde sale («BCRA · 18 dic»,
«tarifario de IOL · 19 dic», «cálculo propio»). Ya existe la procedencia en los datos: es mostrarla de forma uniforme.

**E10. Lo pendiente de DS6 a DS13.** Se cierra en esta tanda: grilla de 4 px con regla de ESLint, chip «Sin dato»
uniforme, un solo diccionario de etiquetas, crosshair y «Ver como tabla» en todos los gráficos, claves estables, métricas
traducidas.

**E11. Referencia viva.** «Muestrario UI» se actualiza con cada componente y estado nuevo. Es la página que se mira antes de
tocar una pantalla. Las capturas visuales de Playwright y axe en claro y oscuro siguen siendo la red.

---

## 3. Arquitectura y archivos

| Cambio | Capa | Archivos principales |
|---|---|---|
| A1 activación | config | `config/carga.py` |
| A2 sondeo de feed | adaptadores + config + api | `adaptadores/fuentes/noticias/sondeo.py` (nuevo), `config/carga.py`, `api/rutas/observatorio.py`, `api/dependencias.py` |
| A3 catálogo | config | `config/fuentes_noticias.json` |
| A4 BEA/EIA | adaptadores | `adaptadores/fuentes/noticias/xml_seguro.py`, `feeds.py` |
| A5 pantalla | interfaz | `pantallas/observatorio/Fuentes.tsx` (extraer de `Observatorio.tsx`, que ya es largo) |
| B1–B3 tarifarios | adaptadores + aplicación | `adaptadores/fuentes/tarifarios.py` (nuevo), `adaptadores/base/migraciones.py` (25), `adaptadores/base/tarifas_repo.py` (nuevo), `aplicacion/corrida_mensual.py` |
| B4–B5 validación y precedencia | dominio + aplicación | `dominio/costos/tarifas.py` (nuevo, puro), `aplicacion/contexto_decision.py` |
| B6 selector y comparación | interfaz + api | `pantallas/DecidirHoy.tsx` → partir en `pantallas/decidir/*` |
| C contrato por plazo | aplicación + motor TS + motor Python | `aplicacion/contexto_decision.py`, `aplicacion/aprobacion_decision.py`, `interfaz/src/motor/index.ts`, `asignacion.ts`, `scripts/exportar_vectores_motor.py` |
| B6 multiselector | interfaz + motor TS + motor Python | `ui/MultiSelector.tsx` (nuevo), `pantallas/decidir/PasoBrokers.tsx` (nuevo), `motor/index.ts`, `motor/costos.ts`, `dominio/costos`, `aplicacion/aprobacion_decision.py`, Configuración → Perfil y brokers |
| F ventana de progreso | interfaz | `dominio/TarjetaProgreso.tsx`, `funciones/trabajos.tsx`, `rutas/__raiz.tsx` (indicador en la barra superior) |
| D ganancia esperada | interfaz | `pantallas/decidir/FilaMetricas.tsx` (nuevo), `textos/metricas.ts` |
| E design system | interfaz + scripts | `estilos/tokens.css`, `estilos/base.css`, `componentes/*` (Chip, Boton, Cifra, Tarjeta), `scripts/validar_paleta.py`, `scripts/generar_escalas.py` (nuevo), regla ESLint |

Límites que no se mueven: el dominio no hace entrada ni salida, la capa `config` no importa `adaptadores`, todo el SQL en
`adaptadores/base/`, nada borra ni pisa (tarifas y fuentes append-only o con preferencia del usuario), y a la IA no va ningún
monto. La ganancia en pesos es solo de pantalla.

---

## 4. Etapas

Cada etapa en su rama `v5/gNN-nombre`, con pruebas primero, `scripts\verificar.ps1` en verde, informe en `avance_v5.md` y
decisiones en `decisiones_autonomas.md`. Se une a `main` con `--ff-only`.

| Etapa | Contenido | Criterio de cierre |
|---|---|---|
| **G22 · Fuentes** | A1 a A5 | El escenario de H1 queda activo. Agregar `contenidos/rss.html` devuelve candidatos. El catálogo no tiene fuentes sin dirección. BEA/EIA reproducidos con respuesta grabada y resueltos o explicados |
| **G23 · Decidir por plazo** | C | Las cuatro pruebas de C4 en verde, con vectores de paridad regenerados |
| **G24 · Ganancia esperada, brokers y progreso** | D, B6 (con los costos que haya), F | Tarjeta visible y correcta en las cinco claves. Multiselector con «Todos», valor inicial del perfil y preferencia recordada. Gana el broker más barato con tarifa. La tarjeta de progreso se cierra a mano y sola al terminar bien |
| **G25 · Tarifarios automáticos** | B1 a B5 | IOL, PPI y Bull extraídos de respuestas grabadas. Migración 25 append-only. Corrida con tarifario caído usa el último y lo avisa. «Costo estimado» deja de decir «Sin dato» para esos tres |
| **G26 · Tokens y componentes** | E1 a E6, E8 | `validar_paleta.py` con las reglas nuevas en verde. Muestrario actualizado. Capturas visuales regeneradas a propósito |
| **G27 · Pantallas** | E7, E9, E10, A5 si quedó | «Decidir hoy» en tres zonas. DS6 a DS13 cerrados con reglas automáticas. axe sin violaciones en claro y oscuro |
| **G28 · Cierre y publicación** | Versión 3.4.0, `NOVEDADES.md`, README y capturas del README regeneradas (`CAPTURAS_README=1 npx playwright test --project=readme`). Publicar con `scripts\publicar.ps1`, dejar `publicaciones\` solo con la 3.4.0, copiar el instalador a `instalador\`, subir `main` y el tag a GitHub y crear el release con el instalador | Verificación completa en verde. Publicación, push y release según `autorizacion_inversor7.md`, que es la autorización escrita de la persona |

---

## 5. Lo que decide la persona

- Publicar la 3.4.0, subirla a GitHub y crear su release: **autorizado** el 19/12/2026 para esta tanda (ver
  `autorizacion_inversor7.md`). Fuera de eso, publicar sigue siendo de la persona.
- Qué hacer con el borrador del release 3.3.0 en GitHub (la sesión de desarrollo no lo toca).
- Aprobar o no un ADR para leer PDF (IEB y la tabla completa de Bull). Sin eso, quedan en «s/d».
- Agregar el archivo `LICENSE`, que `AVISO_LEGAL.md` menciona y no existe.
- Bajar las fuentes `.woff2` si la sesión de desarrollo no puede (DS11).
