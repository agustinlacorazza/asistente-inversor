# 07 · Manual de uso de Inversor 3

Inversor es una aplicación de escritorio local para ordenar tu decisión de inversión desde Argentina, cuando vos quieras: no hace falta esperar a fin de mes, cada corrida actualiza el sistema con los datos del momento. Todo corre en tu computadora: calcula el reparto recomendado, arma planes a 3 y 6 meses, valúa tus tenencias reales, estima comisiones por broker y, si querés, pide a una IA una explicación con contexto actual sin mandarle nunca tus montos ni tus tenencias.

> No es asesoramiento financiero ni envía órdenes a ningún broker. Las proyecciones muestran escenarios posibles, no promesas.

---

## 1. Instalar Inversor

1. Ejecutá `Inversor-estable-Setup.exe`. No pide permisos de administrador y no instala cosas fuera de tu usuario.
2. El instalador copia la aplicación en tu carpeta local de Windows y crea los accesos en el **Escritorio** y el **Menú Inicio**:
   - **Inversor**: abre la aplicación en su propia ventana, sin terminal ni barra del navegador.
   - **Inversor · Generar informe**: abre la ventana e inicia una corrida del mes (sin usar IA paga).
3. Al abrirlo por primera vez aparece la **Bienvenida**:
   - Si ya usabas una versión anterior en esta PC, te ofrece **Importar mis datos** por copia segura sin tocar la carpeta original.
   - Si empezás de cero, elegís tus **brokers** habituales, tu **aporte mensual** en pesos, un reparto inicial de referencia y, de forma opcional, tu proveedor de IA.

## 2. Cómo se actualiza

1. Cada vez que abrís Inversor (y también desde **Configuración → Actualizaciones**), revisa si hay una versión nueva en tu carpeta de publicaciones configurada.
2. Si hay una versión nueva, aparece una franja discreta arriba de la pantalla con el aviso y tres botones: **Reiniciar y actualizar**, **Novedades** y **Después**.
3. Antes de aplicar cualquier actualización, Inversor guarda automáticamente una copia de seguridad verificada de tu base de datos (`antes-de-actualizar-a-<versión>`) y recién después instala la nueva versión. Nunca actualiza mientras hay un informe generándose ni si cerraste mal la aplicación.

---

## 3. La rutina de cada mes

1. Hacé clic en **Generar informe** (arriba a la derecha), preferentemente en un día hábil entre las 11 y las 17. Podés marcar:
   - **Descargar datos nuevos** para traer precios, dólar CCL, bonos, letras y fondos.
   - **Sumar análisis con IA** para que redacte el contexto del mes usando un proveedor conectado.
2. Si querés ver el avance paso a paso, abrí **Actividad**: ahí ves en vivo cada etapa y cada sección redactada.
3. En **Este mes** (referencia visual: [`este-mes-1280x820-claro`](../interfaz/e2e/visual.spec.ts-snapshots/este-mes-1280x820-claro-visual-win32.png)):
   - Revisá los **avisos** amarillos si alguna fuente no respondió (el sistema usa los últimos datos guardados e indica su fecha) o alertas rojas si faltó un dato indispensable.
   - Probá montos en **Tu aporte** para recalcular las cantidades sugeridas al instante.
   - Cambiá entre **Largo plazo**, **Moderado** y **Alto** para comparar la recomendación de esta corrida con los planes a 3 y 6 meses.
   - Revisá **Qué comprar este mes**, el **Reparto por clase**, los **Límites que actuaron** y **Por qué esta cartera**.
4. Cuando estés conforme, tocá **Aprobar corrida** para dejar registrada tu decisión del mes y usá **Copiar lista** o **Exportar CSV** para cargar tus compras en tu broker.

---

## 4. Pantallas principales

- **Informe del mes**: vista completa para leer de punta a punta y listas para imprimir o guardar como PDF (`Ctrl+P` en tema claro automático).
- **Mercados (Argentina, Mundo, Acciones y CEDEARs, Bonos soberanos, Pesos y tasas, Fondos)**: tablas ordenables y gráficos con botón **Ver como tabla** y descarga CSV compatible con Excel en español.
- **Costos y brokers**: compará cuánto te cobra cada broker según el monto y el tipo de instrumento, y sobrescribí tus comisiones reales si tenés un plan bonificado.
- **Planes 3 y 6 meses** (referencia en modo oscuro: [`planes-1280x820-oscuro`](../interfaz/e2e/visual.spec.ts-snapshots/planes-1280x820-oscuro-visual-win32.png)): compará niveles de pérdida tolerables (CVaR), guardá un plan y seguí sus vencimientos.
- **Proyecciones**: abanico a 10 años (percentiles P10–P90) y prueba bajo escenarios históricos de estrés.
- **Reglas y pruebas**: muestra exactamente qué reglas aprobaron la validación estadística histórica y cuáles quedaron apagadas.
- **Historial**: consultá corridas anteriores aprobadas o pendientes.

---

## 5. Mi cartera (Tenencias reales y rebalanceo)

1. Entrá a **Mi cartera → Tenencias** en la barra lateral.
2. Podés cargar posiciones una por una arriba o usar **Importar CSV desde tu broker** en tres pasos:
   1. Elegí tu archivo `.csv` (separado por `,` o `;`) y tu broker por defecto.
   2. Confirmá qué columna corresponde a `ticker`, `cantidad`, `moneda`, `fecha`, `broker` y `precio promedio`. Columnas personales como titular, cuenta o CUIT se descartan automáticamente antes de guardar.
   3. Revisá la vista previa y confirmá. Opcionalmente podés guardar ese mapeo para la próxima vez.
3. Vas a ver el **valor total en pesos y en dólares**, el gráfico divergente de **desvío contra tu objetivo** (barras azules por arriba, rojas por debajo) y las sugerencias de **Aporte inteligente**:
   - Por defecto el interruptor **Rebalancear también vendiendo** está apagado: el aporte nuevo compra únicamente lo que quedó por debajo del objetivo.
   - Si lo encendés, también te muestra qué vender para acelerar el rebalanceo junto con su costo estimado.
4. Ninguna tenencia, cantidad ni monto personal se envía a la IA ni se escribe en los archivos de registro.

---

## 6. Configuración, claves de IA y datos

Entrá a **Sistema → Configuración**:
- **IA** (referencia visual: [`sistema-ia-1280x820-claro`](../interfaz/e2e/visual.spec.ts-snapshots/sistema-ia-1280x820-claro-visual-win32.png)): cargá tu clave de Gemini, Claude, OpenAI, OpenRouter o una dirección local de Ollama/LM Studio, probá la conexión con **Probar conexión**, definí el orden de respaldo y fijá un tope mensual de gasto en dólares. Tus claves se guardan cifradas en el **Administrador de credenciales de Windows**.
- **Perfil y brokers**: editá tu aporte mensual, tus porcentajes de reparto objetivo y qué brokers usás.
- **Apariencia**: tema claro/oscuro, densidad y opciones de lectura.
- **Fuentes, Diagnóstico y Respaldos**: revisá qué descargó cada fuente y generá una copia de seguridad con un clic desde **Hacer copia ahora**.
- **Datos**: abrí la carpeta donde viven tus datos o usá **Borrar datos y claves** (exige escribir `BORRAR`) si querés desinstalar dejando todo limpio.

Atajos útiles: `Ctrl+K` abre la paleta rápida para ir a cualquier pantalla o ejecutar acciones; `Esc` cierra paneles y diálogos.

Lámina de íconos verificados en [`instrucciones/planes/iconos-revision.png`](planes/iconos-revision.png).

---

## 7. Observatorio económico

El Observatorio lee noticias y comunicados oficiales de fuentes públicas (BCRA, Fed, BLS, BEA, EIA, BCE,
Banco Central de Brasil y, si vos agregás una, cualquier otro RSS público que cumpla el chequeo de
seguridad), los agrupa por 17 ejes económicos y, con IA, arma una lectura propia de la situación: qué
está pasando, por qué, y qué escenarios y señales conviene vigilar. Vive en la pantalla **Observatorio**
de la barra lateral, con 6 pestañas:

- **Hoy**: estado de la última actualización (cuántas fuentes activas, cuántos documentos del período) y
  las historias más recientes agrupadas. El botón **Actualizar noticias** dispara una nueva descarga.
- **Visión de la IA**: el panorama nacional e internacional, una lectura por eje (con su estado y
  convicción), los hechos citados que la sostienen —tocá uno para ver la cita textual y su fuente, con un
  enlace que abre afuera de la app— y la autocrítica de la IA sobre su lectura anterior.
- **Escenarios y señales**: los tres escenarios (base, favorable, adverso) con lo que implican para cada
  clase de activo, y las señales numéricas concretas que la IA propuso vigilar (por ejemplo, "el dólar CCL
  sube más de lo esperado en 30 días").
- **Agenda**: próximos eventos relevantes (vencimientos de bonos, decisiones de tasas, publicaciones de
  datos oficiales).
- **Historial**: las lecturas de meses anteriores, para ver cómo cambió la Visión con el tiempo.
- **Fuentes**: qué fuentes están activas, y un formulario para agregar una fuente propia (solo RSS
  público por https; una dirección privada o insegura se rechaza con un mensaje claro).

### Qué significa el tablero de aciertos

Cada señal que la IA propuso tiene una fecha de vencimiento. Cuando se cumple, el código (sin IA)
compara lo que pasó realmente contra lo que la señal esperaba y la marca `cumplida`, `no_cumplida` o
`sin_datos` (si faltó el dato de mercado para evaluarla). El tablero muestra, por escenario, cuántas
señales se cumplieron sobre cuántas se evaluaron. Con menos de 20 señales evaluadas el tablero avisa
"pocas observaciones": todavía no hay suficiente historia para sacar conclusiones confiables sobre qué
tan bien acierta la IA.

### Cómo activar el modelo local para el lector

Si tenés una placa de video con 16 GB de VRAM o más, podés correr el lector de noticias (y el resto del
Observatorio) sin costo con un modelo local vía [Ollama](https://ollama.com):

1. Instalá Ollama y bajá un modelo de 12 a 20 mil millones de parámetros (por ejemplo `qwen3:14b`).
2. **Importante:** Ollama arranca por defecto con un contexto corto. Para el Observatorio necesitás más
   espacio: configurá la variable de entorno `OLLAMA_CONTEXT_LENGTH` en `16384` o más y reiniciá Ollama.
   Si te olvidás de este paso, Sistema → IA → Local te lo recuerda con un aviso fijo mientras el proveedor
   local esté activo.
3. En **Sistema → Configuración → IA**, activá el proveedor **Local**, dejá la URL por defecto (o la que
   uses) y probá la conexión.
4. Con el local activo y configurado, el Observatorio funciona completo y sin costo; la calidad de la
   lectura depende del modelo que elijas, y puede ser más floja que con un proveedor pago. Podés dejar el
   lector de noticias en local y el resto (pensador, crítico) en un proveedor pago, o todo en local.
