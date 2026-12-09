# 07 · Manual de uso de Inversor 3

Inversor es una aplicación de escritorio local para ordenar tu decisión mensual de inversión desde Argentina. Todo corre en tu computadora: calcula el reparto recomendado, arma planes a 3 y 6 meses, valúa tus tenencias reales, estima comisiones por broker y, si querés, pide a una IA una explicación con contexto actual sin mandarle nunca tus montos ni tus tenencias.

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
   - Cambiá entre **Largo plazo**, **Moderado** y **Alto** para comparar la recomendación mensual con los planes a 3 y 6 meses.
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
