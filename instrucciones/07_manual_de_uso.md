# 07 · Manual de uso de Inversor 4

Inversor es una aplicación de escritorio local para ordenar tu decisión de inversión desde Argentina, cuando vos quieras: no hace falta esperar a fin de mes, cada corrida actualiza el sistema con los datos del momento. Todo corre en tu computadora: calcula el reparto recomendado con paridad exacta en Python y en el navegador, arma planes a 3 y 6 meses, valúa tus tenencias reales, estima comisiones por broker, genera propuestas explicables de la IA dentro de bandas de riesgo y, si querés, responde preguntas sin mandarle nunca tus montos ni tus tenencias.

> No es asesoramiento financiero ni envía órdenes automáticas a ningún broker. Las proyecciones muestran escenarios posibles, no promesas.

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

## 3. Decidir hoy (la rutina a demanda en 3 pasos)

La aplicación se organiza en **5 espacios** en la barra lateral (`Decidir hoy`, `Mi cartera`, `Mercados`, `Estrategia y futuro` y `Observatorio y sistema`), con selector de moneda arriba (`ARS`, `USD`, `ARS reales`), semáforo de frescura de datos y paleta de comandos (`Ctrl+K`) más atajo `N` para abrir **Generar informe**.

1. Hacé clic en **Generar informe** (arriba a la derecha o tecla `N`), preferentemente en un día hábil entre las 11 y las 17.
   - Antes de lanzar: ves la **estimación de duración** en rango (`P50`–`P85`), cuántas llamadas quedan pendientes o cacheadas y de dónde sale el cálculo según tu hardware (`GPU` o `CPU`).
   - Podés marcar **Descargar datos nuevos** y/o **Sumar análisis con IA** (con proveedor remoto o **IA local adaptativa** vía Ollama sin fuga a terceros).
2. Mientras corre, la tarjeta flotante muestra la **línea de tiempo de la IA**: barra ponderada, tiempo restante humano (sin congelarse en cero ni dar segundos falsos cuando falta mucho) y cada etapa como hecha, en curso o pendiente; luego queda guardada en **Observatorio y sistema → Salud → Trabajos**.
3. En **Decidir hoy** (referencia visual: [`este-mes-1280x820-claro`](../interfaz/e2e/visual.spec.ts-snapshots/este-mes-1280x820-claro-visual-win32.png)) completás la decisión en **3 pasos**:
   - **Paso 1 · Tu aporte y objetivo**: ajustá tu monto, el interruptor **Tener en cuenta lo que ya tengo**, el objetivo (**Crecer a largo plazo**, **Rendir en 6 meses** o **Rendir en 3 meses**) y tu broker. Todo recálculo en el navegador es **instantáneo sin ir al servidor**.
   - **Paso 2 · Propuestas de la IA y Preguntale a la IA**: cada sugerencia aparece como una tarjeta para **Aplicar** o **Ignorar**, con barra de impacto dentro de las bandas de riesgo y panel de evidencia con citas reales; si alguna propuesta supera los límites, se acota al máximo permitido. En la columna lateral podés usar **Preguntale a la IA** con chips o preguntas breves (hasta 280 caracteres, bloqueando cualquier texto que incluya montos en plata antes de salir).
   - **Paso 3 · Qué comprar ahora y aprobación**: revisá la tabla unificada, las métricas esperadas/riesgo y tocá **Aprobar esta compra** (Python vuelve a calcular y confirma con la versión vigente). Desde ahí podés **Copiar lista**, **Exportar CSV** o **Pasar a órdenes**.

---

## 4. Espacios principales

- **Mercados (`Argentina`, `Mundo`, `Acciones y CEDEARs`, `Bonos en dólares`, `Pesos, CER y ON`, `Fondos`)**: tablas ordenables y gráficos con botón **Ver como tabla**, crosshair y descarga CSV. En **Pesos, CER y ON** filtrás por tipo (CER, TAMAR, Dual, Dollar-linked, ON, BOPREAL, Letras) y abrís el **flujo de fondos proyectado** de cada bono; los instrumentos sin prospecto verificado figuran con aviso explícito y nunca se muestran cupones inventados.
- **Estrategia y futuro (`Planes`, `Proyecciones`, `Reglas`, `Seguimiento`)**:
  - **Planes** (referencia oscura: [`planes-1280x820-oscuro`](../interfaz/e2e/visual.spec.ts-snapshots/planes-1280x820-oscuro-visual-win32.png)): compará niveles de pérdida tolerables (CVaR), guardá un plan y seguí su estado.
  - **Proyecciones**: abanico a 10 años (`P10`–`P90`) y escenarios históricos de estrés.
  - **Reglas**: muestra qué estrategias aprobaron la prueba histórica (incluidas `Carry en pesos`, `Valor en bonos` y `Reparto igual (1/N)` sin sobreajustar parámetros) y cuáles quedaron informativas.
  - **Seguimiento**: evalúa recomendaciones pasadas aprobadas a `1`, `3`, `6` y `12` meses en dólares CCL incluyendo flujos cobrados (siempre sin sesgo de futuro).
- **Ver informe**: dentro de `Decidir hoy`, vista completa lista para imprimir o guardar como PDF (`Ctrl+P` en tema claro automático).

---

## 5. Mi cartera (`Tenencias`, `Rebalanceo`, `Costos y brokers` y `Órdenes`)

1. Entrá a **Mi cartera** en la barra lateral.
2. En **Tenencias** cargás posiciones una por una o con **Importar CSV desde tu broker** en tres pasos (descartando columnas personales como titular, cuenta o CUIT).
3. En **Rebalanceo** ves el **valor total**, el **desvío contra tu objetivo** y los 3 modos de **Aporte inteligente** (`Aporte nuevo`, `Aporte con tope de venta` y `Rebalanceo completo`), calculados con las comisiones reales de tu broker.
4. En **Costos y brokers** comparás aranceles vigentes; cuando falta un dato de arancel figura explícitamente `"Sin dato"` (nunca `0`).
5. En **Órdenes** administrás tu **lista de carga manual**: lotes creados desde **Pasar a órdenes**, estados (`Pendiente`, `Cargada`, `Ejecutada`, `Parcial`, `Cancelada`) para marcar cada orden a medida que operás en tu broker y tus topes configurados en Configuración. Ninguna tenencia, cantidad ni monto personal se envía a la IA ni se escribe en los registros técnicos.

---

## 6. Configuración, claves de IA y datos

Entrá a **Observatorio y sistema → Configuración** (o desde el acceso directo inferior **Configuración**):
- **Perfil y brokers**: editá tu aporte mensual, reparto objetivo, brokers elegidos y **Límites de órdenes** (máximo por orden, máximo mensual y tolerancia).
- **IA y claves** (referencia visual: [`sistema-ia-1280x820-claro`](../interfaz/e2e/visual.spec.ts-snapshots/sistema-ia-1280x820-claro-visual-win32.png)): cargá claves en el **Administrador de credenciales de Windows**, probá la conexión con tilde verde, usá el botón **Modelos locales gratis** para detectar GPU/CPU y descargar Ollama, configurá rutas de respaldo y revisá el tablero de **Presupuesto del mes y calidad** (citas válidas, marcas reemplazadas, gasto proyectado).
- **Fuentes, Apariencia, Diagnóstico y respaldos, Actualizaciones y datos**: administrá fuentes, tema claro/oscuro, copias de seguridad y borrado total (`BORRAR`).

Atajos útiles: `Ctrl+K` abre la paleta rápida; `N` abre **Generar informe**; `Esc` cierra paneles y diálogos.

---

## 7. Observatorio y sistema

En **Observatorio y sistema** convivís con las 7 pestañas (`Hoy`, `Visión`, `Señales`, `Agenda`, `Fuentes`, `Salud` y `Configuración`):

- **Hoy**: estado de la última actualización (cuántas fuentes activas, documentos del período), botón **Actualizar noticias** con progreso en vivo e historias agrupadas.
- **Visión**: panorama nacional e internacional, lectura por eje (estado y convicción), hechos citados tocables para abrir la cita textual con enlace externo seguro y autocrítica.
- **Señales**: escenarios (`Base`, `Favorable`, `Adverso`), señales numéricas a seguir y **Tablero de aciertos**.
- **Agenda**: vencimientos de bonos y eventos oficiales.
- **Fuentes**: fuentes activas y alta segura de RSS propios (`https` público validado).
- **Salud (`Trabajos` y `Registros`)**: línea de tiempo completa de trabajos de IA (etapas y duraciones reales vs estimadas) y visor de registros técnicos con redacción de secretos.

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
