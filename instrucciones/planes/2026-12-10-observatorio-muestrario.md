# Muestrario del Observatorio económico (post-E30)

Capturas tomadas el 10/12/2026 contra el servidor de pruebas sembrado (`interfaz/e2e/servidor_prueba.py
--sembrado`), con datos 100% sintéticos y aislados en una carpeta temporal — nunca contra datos reales de la
persona. Sirven para mostrar, de un vistazo, qué construyó la ampliación "Observatorio económico" (`E24` a
`E30`) y los dos arreglos de hoy (catálogo de fuentes sin feeds fantasma, progreso en vivo de "Actualizar
noticias").

Las imágenes están en [`capturas_observatorio/`](capturas_observatorio/).

## 1. Resumen actual, con el Observatorio ya integrado

![Resumen actual](capturas_observatorio/1_resumen_actual.jpg)

La pantalla de siempre (cartera sugerida, reparto por clase, límites que actuaron) no cambió: el Observatorio
se sumó como una fuente más de contexto, nunca como otro número que calcular. En el menú lateral aparece la
nueva sección **Observatorio**, separada de "Mercados" y "Estrategia" — deja claro que es lectura de la IA
sobre noticias, no otro cálculo del motor determinista.

## 2. Observatorio · Hoy

![Observatorio, pestaña Hoy](capturas_observatorio/2_observatorio_hoy.jpg)

Panel de estado: cuántas fuentes están activas (7 en este ejemplo sembrado, 15 en el catálogo real de
producción), cuántos documentos entraron en el período y cuánto ocupan guardados. Abajo, las "Historias
recientes" — cada noticia procesada, con su eje temático (`dolar`) y una marca `oficial` cuando viene de una
fuente primaria (BCRA, Fed, INDEC, etc.) en vez de un medio. El botón **Actualizar noticias** es el que hoy se
arregló: antes solo mostraba un aviso fijo de "en curso"; ahora engancha el mismo widget flotante de progreso
que ya usan "Generar informe" y "Actualizar datos", y va mostrando fuente por fuente a medida que las procesa.

## 3. Observatorio · Visión de la IA

![Observatorio, pestaña Visión de la IA](capturas_observatorio/3_observatorio_vision_ia.jpg)

Esta es la pieza central de toda la ampliación, y la que responde al pedido original: **no un resumen de lo
que pasó, sino el pensamiento de la IA sobre la situación económica**, con una estructura fija que el código
valida antes de mostrarla:

- **Panorama** — una lectura corta de la Argentina y del mundo, con fecha.
- **Lectura por eje** — por cada eje temático (acá `dolar`), un estado (`mejora`/`empeora`/`sin cambios`), una
  convicción (`alta`/`media`/`baja`) y el razonamiento en una frase.
- **Hechos citados** — cada afirmación de la IA linkeada a un hecho concreto extraído de una fuente real
  (`[H1] El BCRA compró reservas en el mercado oficial`), nunca una opinión suelta.
- **Autocrítica** — la IA compara su lectura de este mes contra la del mes anterior y dice en qué se
  equivocó ("La lectura anterior subestimó el ritmo de acumulación de reservas"). Esto es lo que en
  `15_observatorio_economico` se pedía como "memoria": la tesis de hoy sabe qué dijo la tesis de ayer.

Todo esto corre en un grafo aparte de los analistas del informe mensual (que siguen siendo 100% deterministas
en sus números); la Visión de la IA solo *informa* al estratega y al revisor de riesgo, nunca decide un peso
de cartera por sí sola.

## 4. Observatorio · Escenarios y señales

![Observatorio, pestaña Escenarios y señales](capturas_observatorio/4_observatorio_escenarios_senales.jpg)

Acá la tesis se vuelve verificable. Un escenario (`Base`, con su verosimilitud) y, debajo, **señales a
seguir**: afirmaciones medibles con un vencimiter ("Salto del dólar CCL por encima de lo esperado",
`ar.dolar_ccl sube (moderada) · vence 9 ene 2027`, estado `pendiente`). Al mes siguiente, el código mide sin
IA si la señal se cumplió o no, y el resultado alimenta el **Tablero de aciertos** (en este ejemplo todavía
vacío, porque hace falta más de una corrida para tener historial) — así la IA queda sujeta a un registro
público de qué tan bien le pegó, no solo a lo que dice que acertó.

## 5. Observatorio · Fuentes

![Observatorio, pestaña Fuentes](capturas_observatorio/5_observatorio_fuentes.jpg)

El catálogo después de la limpieza de hoy: 15 fuentes, todas con una URL de RSS verificada de verdad (un
`GET` real a cada una). Se sacaron las 7 que no tenían una dirección confirmable — `bcra_prensa`,
`indec_informes`, `mecon_finanzas`, `boletin_oficial`, `cnv`, `byma` y `fmi` — en vez de dejarlas en el
catálogo con el botón de activar deshabilitado para siempre. El detalle completo de qué se probó y por qué
quedó en [`decisiones_autonomas.md`](decisiones_autonomas.md#post-e30--pedido-directo-en-el-chat-10122026).

## 6. Argentina · dólar y variables clave

![Gráfico Argentina](capturas_observatorio/6_grafico_argentina.jpg)

El gráfico macro local que el Observatorio lee como una fuente más (junto con las noticias): CCL, MEP, oficial
y riesgo país, con selector de plazo (`1m`/`3m`/`6m`/`1a`/`5a`) y alternativa en tabla. Es la misma serie que
usa la "Visión de la IA" para contrastar lo que dice una noticia contra lo que ya se movió el precio.

## 7. Mundo · índices y activos internacionales

![Gráfico Mundo](capturas_observatorio/7_grafico_mundo.jpg)

El equivalente internacional: S&P 500, Nasdaq 100, IWM, SMH y compañía, con la misma mecánica de
plazos/series/tabla. Junto con el de Argentina, son los dos gráficos de mercado más relevantes del sistema —
todo lo demás (Acciones, Bonos, Pesos, Fondos) usa la misma librería (`GraficoBarras`/`MarcoGrafico`, sobre
`d3-scale`/`d3-shape`) con la misma mecánica.

## Cómo se tomaron

```powershell
uv run python interfaz/e2e/servidor_prueba.py --sembrado
```

Este script es el mismo que usan las pruebas Playwright de accesibilidad (`capturas_e9/`, `capturas_e10/`):
levanta la API en una carpeta temporal, con `INVERSOR_FUENTES=simuladas` e `INVERSOR_IA=simulada`, y siembra
una corrida + una tesis de ejemplo (`_sembrar_observatorio` en `servidor_prueba.py`). Nunca toca
`software/datos/`, `software/informes/` ni `%APPDATA%\Inversor\`.
