# G22: revisión del Economista (punto de control)

Rama `v5/g22-fuentes`, commits `f0df4b2` y `3336d96`. Revisé `codigo/config/fuentes_noticias.json` (diff contra `main`), `feeds.py`,
`robots.py`, los tests de BEA/EIA grabados y las reglas de relevancia y confianza (`historias.py`, `citas.py`, `clasificacion.py`).
Sin pedidos de red: todo lo que digo de la web sale de lo ya escrito en el repo (H2/H4 y las notas del catálogo).

## Veredicto

**Aprobado con 1 objeción que bloquea la unión a main (O1, de evidencia) y 6 objeciones que no bloquean.**
Si O1 se resuelve con una línea de evidencia, G22 puede unirse. Lo demás se puede hacer en G22 o en el punto de control siguiente.

## Respuestas a las preguntas del punto de control

| Pregunta | Respuesta |
|---|---|
| ¿Las nuevas son de economía o finanzas? | Sí, con una salvedad: `mercopress` usa el feed general `/rss/` (toda la región: política, pesca, Malvinas), no una sección económica. Ver O4. Las otras cinco son secciones de Economía o Finanzas. |
| ¿Cada una tiene feed comprobado (`url_verificada`)? | Las seis nuevas tienen `url` y `url_verificada: 2026-12-19`, que coincide con la tabla H2 (HTTP 200, raíz `rss`, ítems del día). Pero esa comprobación fue con WebFetch, no con el cliente real (`Inversor/3`). Ver O1. |
| ¿Alguna se activa sin dirección verificada? | No. Las fuentes con `url: null` (`cronista`, `bloomberg_linea`, `ap_economia`) salieron del catálogo, como pedía A3. Todas las activas tienen `url` y `url_verificada`. `iprofesional` (verificada 09/12) y `cnbc` quedan inactivas. |
| ¿Ámbito e idioma correctos? | Sí. Las cinco argentinas son `nacional`/`es`. `mercopress` es `internacional`/`en`, correcto (es de Montevideo, publica en inglés sobre la región). `bcb_brasil` es `pt`, correcto. |
| ¿Tiene sentido descartar fechas futuras (ahora + 1 h)? | Sí como regla conservadora: una nota con fecha futura no se puede ubicar en el tiempo y, si entrara, distorsionaría la recencia (`recencia_max` con vida media de 10 días) y la ventana de 72 h de historias. Quedan dos ajustes, ver O5. |
| ¿Perder BEA y EIA pierde cobertura de ejes? | Parcialmente. Ver O2 y O3. |
| ¿Algún sesgo a declarar? | Sí. Ver O6. |

## Objeciones

### O1. Las notas afirman «robots.txt permite la ruta» sin evidencia en el repo. **BLOQUEA la unión.**

Las seis `nota_terminos` nuevas dicen «HTTP 200, robots.txt permite la ruta». La tabla H2 sólo registra HTTP 200 por WebFetch. Lo
que sí se probó con el cliente real y el agente honesto fue BEA y EIA (por eso cayeron). La misma comprobación hecha con WebFetch
para BEA y EIA el 09/12 y el 19/12 daba «200 y RSS válido» y estaba equivocada para el sistema. No hay razón para suponer que con
las seis nuevas sea distinto, pero tampoco hay evidencia escrita. Una nota que afirma una comprobación que no consta es un dato
sin procedencia, y la regla del proyecto es que todo viaja con su procedencia.

**Cambio pedido (una de las dos):**
1. Dejar en `instrucciones/planes/decisiones_autonomas.md` (o en el informe de G22) la salida de `robots.evaluar` y del sondeo para
   cada uno de los 6 hosts nuevos (`www.ambito.com`, `www.infobae.com`, `www.lanacion.com.ar`, `eleconomista.com.ar`,
   `www.pagina12.com.ar`, `en.mercopress.com`) con la fecha, **o**
2. Reescribir las notas como «Feed RSS público leído el 19/12/2026 (HTTP 200 por WebFetch). El sistema comprueba robots.txt en cada
   lectura.» y no afirmar que robots lo permite.

Mismo criterio para `bls`, `fed_prensa`, `bce` y `bcb_brasil` (verificadas el 09/12 por la misma vía que BEA/EIA): que el primer
sondeo real de desarrollo confirme que no caen por robots/403, y si caen, desactivarlas con nota igual que BEA/EIA. No bloquea,
pero si alguna cae hay que dejarlo escrito.

### O2. BEA y EIA desactivadas: la decisión es correcta; la cobertura que se pierde hay que decirla. No bloquea.

Respeto robots.txt y no falsear el agente es la única salida legítima. Ni un `User-Agent` de navegador ni saltear robots son
aceptables. La nota del catálogo ya explica el motivo, bien.

Qué se pierde, por eje:

- **MU-FED** (tasas e inflación EE.UU.): poco. Siguen `fed_prensa` y `bls` (IPC y empleo), que son los datos que más mueven la
  expectativa de tasas. El PCE es la medida de inflación que mira la Fed, y llega a través de BEA; la cobertura de PCE ahora
  depende de lo que repita la prensa.
- **MU-CRE** (crecimiento global): se pierde el PBI de EE.UU. (la cifra principal del eje). Quedan `bls`, `bce` y `bcb_brasil`. `bls`
  no mide crecimiento, así que el eje queda sin dato oficial de actividad de EE.UU.
- **MU-COM** (materias primas): se queda sin ninguna fuente oficial. Ninguna otra fuente activa trae `MU-COM` en `ejes_sugeridos`.
  Queda cubierto sólo por texto de medios (Ámbito Finanzas, Infobae, La Nación, MercoPress).

Atenúa: `bonus_eje_sugerido` es sólo +2 con umbral 4, así que el clasificador igual asigna `MU-COM`/`MU-CRE` por palabras. Lo que
se pierde es el dato primario (cifra oficial), no la capacidad de clasificar.

**Cambio pedido:** en la pantalla de Fuentes (o en el resumen de salud de la ingesta) mostrar una línea «Ejes sin fuente oficial
activa: MU-COM, ...» calculada desde el catálogo (ejes con `ejes_sugeridos` en alguna fuente oficial activa). Los ejes `MU-CHI`,
`MU-GEO` y `MU-TEC` ya estaban sin oficial desde antes. No se trata de ocultarlo: la persona tiene que saber que «petróleo» se lee
sólo en prensa. Y los textos de informe/IA no deben llamar «dato oficial» a nada de MU-COM mientras no haya fuente oficial
(`citas.py` ya degrada `dato_oficial` a `analisis_de_terceros` sin cita oficial; confirmar con un test que cubra MU-COM).

### O3. Alternativas sin clave y sin falsear el agente. No bloquea; son candidatos a verificar, no fuentes confirmadas.

No tengo red ni puedo afirmar que existan o permitan. Lo que propongo es **candidatos que el sondeo de A2 + `robots.evaluar` tiene
que aprobar** antes de entrar al catálogo con `url_verificada`. Si no pasan, no se agregan (ni se inventa una dirección).

1. **BEA:** el feed apunta a `www.bea.gov/news/...` pero el `Disallow: /` está en `apps.bea.gov`. Sondear si `www.bea.gov` (otro host,
   otro robots.txt) publica un feed de novedades (por ejemplo, de comunicados de prensa «News Release»). Hay que poner el host nuevo en
   `host_permitidos` y verificarlo; no asumirlo.
2. **MU-FED y MU-CRE:** sondear otros feeds de la propia Reserva Federal (`federalreserve.gov/feeds/`), por ejemplo política
   monetaria/FOMC, que cubren tasas, y feeds de estadísticas de la Fed. El host ya está probado como accesible (`fed_prensa`).
3. **MU-COM:** sondear en el mismo orden que 1 y 2 (oficial sin clave): comunicados de agencias de energía o de la OPEP, y prensa
   económica internacional. Un candidato ya en el catálogo es **`cnbc`** (Economía y mercados, `internacional`/`en`, inactiva desde
   el 09/12 por la regla DO-07 de no activar medios privados): ahora la persona pidió medios privados activos, y CNBC trae petróleo y
   PBI de EE.UU. como titulares. Que se sondee con el cliente real y, si pasa robots, se active. Si no pasa, queda inactiva con nota.
4. **EIA con clave** (API gratuita pero con clave): no. Las claves van sólo al Administrador de credenciales, hace falta un adaptador
   nuevo y un ADR. No lo pido ahora; lo dejo anotado como mejora futura para MU-COM.

Regla de hierro: nada de cambiar el `User-Agent` a uno de navegador, nada de proxies, nada de ignorar robots.txt.

### O4. `mercopress` trae el feed general y no uno económico. No bloquea.

`https://en.mercopress.com/rss/` es el feed de todo el sitio, y buena parte es política, pesca y Malvinas. Como se descarta por
clasificación (`sin_eje` y umbral 4), no contamina los ejes, pero ocupa `max_items` (200) con ruido y baja la señal por unidad de
carga. Además el nombre dice «Región» y la persona puede creer que es economía.

**Cambio pedido:** (a) dejar `max_items` en 100, igual que Infobae y La Nación; (b) anotar en `nota_terminos` que es el feed general
del sitio; (c) si el sondeo encuentra un feed sólo económico (`/rss/` de sección «Economy»), preferirlo. No inventar la dirección.

### O5. Fecha futura: la regla está bien, pero hay que verla y acotar el riesgo de huso horario. No bloquea.

Descartar es lo conservador. Dos riesgos:

1. Un feed que declara hora local como UTC («Z» o «+0000») sale 3 h adelantada al convertir a Buenos Aires. Con tolerancia de 1 h se
   perdería, sin aviso útil, **todo lo publicado en las últimas 3 horas** de esa fuente. Hoy cada descarte genera un aviso por ítem,
   pero un patrón sistemático no se distingue de un caso aislado.
2. Un `sin_fecha` entra con la fecha en que se obtuvo (`obtenido`), lo que es razonable, pero no deja rastro del motivo en la pantalla.

**Cambio pedido:** que la salud de la fuente guarde el **conteo** de ítems descartados por fecha futura en cada lectura (ya hay
avisos; agregar un contador) y que la pantalla de Fuentes lo muestre en el detalle («3 de 100 notas descartadas por fecha
futura»). Si en una fuente se descarta más del 20 % de los ítems en una lectura, mostrarlo como aviso y **no** subir la tolerancia
a mano (eso sería ajustar un parámetro para que pase). Con eso Página/12 queda visible y no se pierde información en silencio.

### O6. Sesgo y independencia de fuentes. No bloquea, pero se hace en G22 o en G23 sin cerrar la tanda.

Dos efectos distintos:

**a) Línea editorial.** Los medios privados activos no son neutrales y la persona va a leer un resumen de ellos. Pido una nota corta
en `nota_terminos` (o campo nuevo `linea_editorial` si el esquema lo admite sin romper) que lo diga con descripción factual, sin
adjetivos:

- `pagina12_economia`: medio con línea editorial de centroizquierda, cercano al peronismo; las notas de la sección incluyen columnas
  de opinión.
- `lanacion_economia`: línea editorial liberal-conservadora; la sección mezcla información y opinión.
- `infobae_economia`: medio generalista, de línea más cercana al mercado; feed muy grande.
- `ambito`, `ambito_finanzas`, `eleconomista_economia`: prensa económica y financiera; Ámbito Finanzas es de mercados (más
  corto plazo, más tono operativo que análisis).
- `mercopress`: medio de inglés con foco en el Atlántico Sur y el Mercosur.

La idea no es ponderar por ideología (eso sería inventar un parámetro). Es que el usuario lea la nota y que la IA reciba en el
dossier `oficial="no"` y la fuente, como ya hace `dossier.py`. Pido además que las notas con `/opinion/` en la URL se marquen
(`marcas: ["opinion"]`) y que el dossier no las cite como hecho; si el costo de código es alto, queda anotado para después.

**b) Independencia.** `calcular_relevancia` suma +1 por cada fuente distinta (hasta `fuentes_tope` = 4) y `citas.py` sube la
confianza a «media» si hay más de una fuente. Pasar de 1 a 6 medios nacionales sube ese número, pero los seis suelen replicar la
misma agencia, el mismo comunicado del BCRA o el mismo dato de INDEC. Eso es **corroboración aparente, no independiente**: un rumor
repetido por tres diarios parece mejor probado que uno por uno.

**Cambio pedido (mínimo):** documentar la limitación en `decisiones_autonomas.md` y en la ayuda de «Fuentes»; y que `calcular_relevancia`
siga contando fuentes distintas pero la confianza «media» de `citas.py` **no** suba por la sola cantidad de medios privados cuando
ninguno es oficial (hoy ya sube a «baja» sólo si hay una; con dos o más medios privados sube a «media»). Eso toca una regla de
confianza, así que lo dejo como pedido para el punto de control siguiente, no para G22, y con prueba nueva (no se aflojan
existentes).

## Resumen de bloqueos

| Id | Bloquea main | Motivo |
|---|---|---|
| O1 | **Sí** | Notas con afirmación de robots.txt sin evidencia; arreglo de una línea |
| O2 | No | Mostrar «ejes sin fuente oficial activa» |
| O3 | No | Candidatos a verificar para MU-FED/MU-CRE/MU-COM, incluida `cnbc`; nada sin sondeo |
| O4 | No | `mercopress` feed general: `max_items` 100 y nota |
| O5 | No | Contador y aviso de ítems descartados por fecha futura |
| O6 | No | Línea editorial en notas; independencia de fuentes en confianza |
