# 09 · Versión 2: plan, prioridades y prompts para Sonnet

La versión 1 (documentos 00 a 08) funciona: genera un informe mensual con datos reales, un panel web y
una IA opcional. La versión 2 la convierte en un programa de uso diario cómodo y conectado a tu broker.

| Documento | Contenido |
|---|---|
| Este (09) | Qué se agrega, por qué, en qué orden, criterios de aceptación y prompts listos para pegar |
| [10](10_v2_escritorio_y_experiencia.md) | Aplicación de escritorio, pantalla de carga, bienvenida, aporte editable, configuración, pulido |
| [11](11_v2_ppi_cartera_y_ordenes.md) | API de PPI, credenciales cifradas, cartera real, rebalanceo con aportes, órdenes en prueba |

Donde estos documentos y el código actual difieran, manda el código; donde difieran del 00–06, mandan
estos.

---

## 1. Lo que pediste

1. **Abrir como aplicación**: icono de finanzas en el escritorio que abre una ventana propia, sin `.bat`
   ni consola (doc 10, sección 1).
2. **Generar informe con pantalla de carga**: su propio icono y una ventana con progreso real (doc 10,
   sección 2).
3. **Conexión a la API del broker**: preguntar "¿Tenés API de tu cuenta comitente?", elegir PPI, cargar
   las claves y usarlas para datos de mercado (doc 10 sección 3 y doc 11).
4. **El aporte lo decidís vos**: la cifra grande "Tu aporte de diciembre" pasa a ser editable y
   recalcula las compras al instante (doc 10, sección 4).

## 2. Lo que se agrega porque aporta valor (análisis)

Ordenado por cuánto cambia la calidad de la decisión mensual, no por lo vistoso.

| # | Mejora | Por qué importa | Dónde |
|---|---|---|---|
| 1 | **Cartera real y rebalanceo con el aporte** | Hoy el sistema reparte el aporte como si empezaras de cero. Sabiendo qué tenés, el aporte compra lo que quedó atrasado y la cartera se mantiene en su objetivo sin vender (sin impuestos ni comisiones de venta) | 11 §4 |
| 2 | **PPI verifica los bonos** | `Bonds/Estimate` devuelve flujos y TIR del broker: resuelve los cronogramas sin verificar (2038, 2041, 2046) y la comparación de TIR pendiente, y permite sumar bonos nuevos | 11 §3 |
| 3 | **Perfil propio desde la app** | Hoy el reparto es de ejemplo y se cambia editando JSON. Un cuestionario + editor con validación evita errores y separa tus datos del código | 10 §3, §5 |
| 4 | **Registro de lo que compraste** | Separa "qué tan buena fue la recomendación" de "qué tan bien te fue a vos", que es lo que importa | 11 §5 |
| 5 | **Rendimiento real** (ponderado por tiempo y TIR de tus aportes, en dólares) | Única forma honesta de saber si el sistema te sirve frente a comprar solo S&P 500 (que en la prueba histórica rindió más que el reparto de ejemplo) | 11 §4 |
| 6 | **Órdenes por PPI en prueba**, una por una, con controles en el servidor | Ahorra cargar a mano cada orden sin ceder el control | 11 §6 |
| 7 | **Moneda seleccionable** y frescura de cada dato | Evita leer mal montos en pesos con inflación y decidir con datos viejos | 10 §6 |
| 8 | **Seguridad**: token de sesión, cifrado DPAPI, registro sin secretos | Obligatorio antes de guardar claves de un broker en la PC | 10 §6, 11 §2 |
| 9 | **Tope de gasto de IA** | La IA tiene costo por uso; un tope mensual evita sorpresas | 10 §5 |
| 10 | **Copias de seguridad y migraciones** | La base es tu historia: no puede perderse por un error o una actualización | 10 §6 |
| 11 | **Copiar orden** para Balanz y Cocos | Ninguno de los dos tiene API para clientes: copiar la orden ya armada reduce errores de tipeo | 10 §6 |
| 12 | **Modo privado** | Ocultar montos para compartir pantalla | 10 §6 |

### Para después de la versión 2 (etapa 17, opcional)

- **Recordatorio mensual**: tarea del Programador de tareas de Windows (`schtasks`) creada desde
  Configuración (con confirmación) que abre "Generar informe" el día que elegiste.
- **Alertas entre meses**: actualización diaria liviana opcional y avisos al abrir (dólar cerca del techo
  de la banda, riesgo país +15 % en el mes, caída fuerte de un bono que tenés, desvío de tu cartera fuera
  de banda). Notificación de Windows solo si se puede hacer con PowerShell sin módulos externos.
- **Preguntarle al informe**: chat sobre el informe del mes ("¿por qué bajó bonos?") con la IA, usando
  solo los datos del informe con marcas `{{id}}` y el verificador actual. Opcional, con el tope de gasto.
- **Más instrumentos**: bonos CER, TAMAR, duales, dollar linked, obligaciones negociables y BOPREAL,
  usando los flujos de PPI como fuente y su verificación.
- **Metas**: guardar metas (por ejemplo, US$ 50.000 en 10 años) y mostrar avance y probabilidad con el
  simulador existente.

### Lo que NO conviene hacer

- **Órdenes automáticas o recurrentes**: contradicen el principio "nada se ejecuta solo".
- **Agregar Electron, PyInstaller o frameworks**: más peso, más mantenimiento y avisos del antivirus, sin
  beneficio para un usuario y una PC.
- **Publicar el panel en internet**: expone datos financieros; todo sigue en `127.0.0.1`.
- **Que la IA decida pesos fuera de bandas** o que se active una regla sin pasar el backtest.
- **Scraping de Balanz o Cocos** con tu usuario y clave: frágil y riesgoso para la cuenta.

---

## 3. Reglas para esta versión (además de `CLAUDE.md`)

1. Las claves del broker se guardan solo cifradas (DPAPI) y nunca vuelven al navegador, al registro, a
   los informes ni a la IA.
2. Ninguna orden se envía sin confirmación explícita **por orden**. En esta versión, solo entorno de
   prueba; el modo real no se implementa.
3. Durante el desarrollo no se llama a PPI real ni a la API de Claude con costo sin permiso del usuario en
   el chat. Las pruebas usan servidores y clientes falsos.
4. Lo que el usuario carga (perfil, aportes, tenencias, operaciones, órdenes) vive en `software/datos/` y
   no se sube a git.
5. Ninguna tabla se pisa: perfiles, aportes, tenencias, operaciones y órdenes se registran con fecha.
6. Cada etapa termina con: pruebas en verde, `node --check` de cada JS, el panel probado en el navegador
   (claro, oscuro y celular), `ESTADO.md` y el 08 actualizados, y un commit.

---

## 4. Etapas

Cada etapa es una sesión (o más) de Sonnet. No pasar a la siguiente sin cumplir la aceptación.

| Etapa | Contenido | Depende de |
|---|---|---|
| 9 | Base: limpieza, perfil de usuario, migraciones, copias, token de sesión | — |
| 10 | Aplicación de escritorio e iconos | 9 |
| 11 | Pantalla de carga y avance estructurado | 9 |
| 12 | Bienvenida, aporte editable y Configuración | 9, 11 |
| 13 | PPI lectura: credenciales cifradas, cliente, datos de mercado y verificación de bonos | 9, 12 |
| 14 | Cartera real, rebalanceo con aportes y registro de compras | 12 (13 opcional) |
| 15 | Órdenes PPI en entorno de prueba | 13, 14 |
| 16 | Pulido profesional del panel | 12 |
| 17 | Opcionales (recordatorio, alertas, preguntas a la IA, instrumentos, metas) | a elección |
| P1–P9 | Planes a 3 y 6 meses (riesgo moderado y alto) e inicio interactivo: **doc 12 §16** | 9 (P8 usa 11 y 12 si existen) |

10 y 11 pueden hacerse en paralelo (tocan archivos distintos salvo `servidor.py`: hacer primero el
refactor del servidor en la 9).

---

### Etapa 9 · Base

**Prompt**
> Etapa 9 de la versión 2. Leé `CLAUDE.md` y los documentos 09, 10 y 11 de `instrucciones/`. Hacé la base:
> (1) En la raíz hay archivos del prototipo sin seguimiento en git (`analisis.py`, `mercado.py`,
> `reglas.json`, `FUENTES.md`, `datos.db`, `cartera.csv`, `historial.csv`, `objetivos.csv`,
> `informe*.html`, `especificacion/`). No los abras: preguntame si los movés a `software/datos/legado/`.
> (2) `comun.perfil()` que superpone `software/datos/perfil_usuario.json` al ejemplo, y `perfil.validar()`;
> reemplazá los usos de `config("perfil")`. (3) Migraciones numeradas en `db.py` con tabla
> `version_esquema` y las tablas nuevas de los docs 10 y 11 (`aportes`, `perfiles`, `tiempos`,
> `tenencias`, `mapa_instrumentos`, `operaciones`, `ordenes`, `verificaciones`). (4) Copia automática de
> la base antes de cada corrida (últimas 12). (5) Token de sesión `X-Inversor` para todos los POST,
> `GET /api/sesion`, `GET /api/salud`, CSP y el script de tema en archivo aparte (doc 10 §6).
> (6) Refactor de `servidor.servir` para que devuelva el servidor y se pueda apagar desde otro hilo.
> Pruebas para todo; corré la suite y probá el panel en el navegador.

**Aceptación**: las 22 pruebas actuales siguen pasando más las nuevas; una base de la versión 1 se migra
sin perder corridas; un POST sin token devuelve 403; el panel funciona igual que antes.

### Etapa 10 · Aplicación de escritorio

**Prompt**
> Etapa 10. Implementá el doc 10 §1 completo: iconos SVG de finanzas (y su variante "generar"),
> rasterizado a PNG e ICO con `herramientas/iconos.py` usando Edge o Chrome sin cabeza (sin
> dependencias), `manifest.webmanifest`, `software/Inversor.pyw`, `codigo/inversor/escritorio.py`
> (instancia única, ventana `--app` con perfil propio, latidos y apagado, registro rotativo, cuadro de
> error de Windows, crear y quitar accesos directos con PowerShell y `WScript.Shell` pasando rutas como
> argumentos) y `software/Instalar accesos directos.bat`. Mostrame los iconos de 16, 32 y 256 px antes de
> seguir. Pruebas con reloj y servidor falsos. Actualizá `LEEME.txt` y el manual 07.

**Aceptación**: la del doc 10 §1.

### Etapa 11 · Pantalla de carga

**Prompt**
> Etapa 11. Implementá el doc 10 §2: `avance.py` con pasos, detalle, avisos y cancelación;
> `pipeline` e `ingesta` informando cada paso y cada fuente; tabla `tiempos` y estimación del tiempo
> restante; `/api/progreso` con la forma nueva y `/api/cancelar`; la página `#generar` (barra, lista de
> pasos con estados, tiempo transcurrido y restante, cancelar, éxito con paso automático a "Este mes",
> error con detalle y reintento). El acceso "Generar informe" abre directo esa página. La CLI sigue
> mostrando el avance en texto.

**Aceptación**: la del doc 10 §2, probada con una corrida real con descarga y otra con `--sin-bajar`.

### Etapa 12 · Bienvenida, aporte y Configuración

**Prompt**
> Etapa 12. Implementá el doc 10 §3, §4 y §5: bienvenida de 4 pasos con plantillas de perfil en
> `codigo/config/plantillas_perfil.json` (texto: punto de partida, no recomendación), la pregunta
> "¿Tenés API de tu cuenta comitente?" (No / PPI; el formulario de PPI todavía solo guarda la elección),
> aporte del mes editable en la cifra grande con `POST /api/aporte` que recalcula solo las compras, tabla
> `aportes`, página Configuración (aporte, perfil, límites con rangos seguros, IA con tope mensual,
> generación, aplicación) y separación de "Datos y fuentes". Validación en el servidor. El tope de gasto
> de IA se aplica en `agentes.py` y se prueba con el cliente simulado.

**Aceptación**: cambiar el aporte de 500.000 a 750.000 actualiza cantidades y dólares sin generar una
corrida nueva; al recargar se mantiene; el mes siguiente arranca con el aporte habitual; un perfil que no
suma 100 % no se guarda y muestra el error.

### Etapa 13 · PPI lectura

**Prompt**
> Etapa 13. Leé el doc 11 §1 a §3. Primero confirmá lo que la documentación de PPI no dice: descargá
> `ppi-client` con `pip download --no-deps` a una carpeta temporal vacía, no lo instales ni lo ejecutes,
> leé su código y anotá en `instrucciones/13_ppi_notas.md` URL base de prueba y real, versión `{v}`,
> encabezado del token y nombres de campos. Después: `secretos.py` con DPAPI por `ctypes`;
> `broker_ppi.py` de solo lectura con `urllib`, reintentos, ritmo máximo y errores tipados; servidor
> PPI falso para las pruebas; formulario de conexión con "Probar conexión" (claves nunca devueltas al
> navegador); PPI como fuente en la ingesta (precios, cauciones, control cruzado con data912, feriados) y
> verificación de bonos con `Bonds/Estimate`. Agregá la prueba que busca un secreto conocido en registro,
> respuestas e informe. No uses credenciales reales: cuando esté listo, avisame para que cargue las de
> prueba en la app y pedime permiso antes del primer pedido al sandbox.

**Aceptación**: con el servidor falso, conexión, datos y verificación funcionan y quedan en el informe;
sin conexión, todo sigue como antes; la prueba de secretos pasa; con las credenciales de prueba del
usuario, "Probar conexión" muestra la cuenta enmascarada.

### Etapa 14 · Cartera real

**Prompt**
> Etapa 14. Implementá el doc 11 §4 y §5: tenencias desde PPI, carga manual y CSV con mapeo de columnas;
> página "Mi cartera" (valor, reparto actual contra objetivo, tabla, próximos cobros, rendimiento por
> tiempo y TIR de aportes en dólares); `cartera.compras_con_cartera` con rebalanceo por faltantes, sin
> ventas por defecto y límites sobre la cartera resultante; "Registrar compras" y doble resultado en
> Historial. Antes de importar `cartera.csv` u otros archivos del prototipo, preguntame.

**Aceptación**: las pruebas del rebalanceo del doc 11 §4; con una cartera cargada, "Qué comprar este
mes" cambia y explica por qué (por ejemplo, "Bonos está 6 puntos por debajo del objetivo").

### Etapa 15 · Órdenes PPI en prueba

**Prompt**
> Etapa 15. Implementá el doc 11 §6 solo para el entorno de prueba: pantalla "Órdenes del mes",
> presupuesto, aceptación de avisos, confirmación individual, estado y cancelación; todos los controles
> en el servidor, tabla `ordenes` como auditoría y las pruebas que intentan violar cada control. El
> entorno real debe quedar bloqueado para órdenes. Pedime permiso antes de enviar la primera orden al
> sandbox de PPI.

**Aceptación**: la del doc 11 §6.

### Etapa 16 · Pulido profesional

**Prompt**
> Etapa 16. Implementá el doc 10 §6: selector de moneda, modo privado, frescura de datos, CSV en cada
> tabla, avisos breves, esqueletos de carga, copiar orden, voseo en toda la interfaz, atajos, buscador de
> instrumentos con ficha, historia de TIR, historial con barras apiladas y resultado a 1, 3, 6 y 12 meses,
> costo de IA por mes, `CHANGELOG.md` y "Acerca de". Usá la skill `dataviz` para los gráficos nuevos y
> validá la paleta en claro y oscuro. Revisá el panel en escritorio y celular.

**Aceptación**: ningún monto se muestra en modo privado; el CSV abre bien en Excel; cada gráfico nuevo
tiene leyenda, tabla y tooltip; sin errores en la consola.

### Etapa 17 · Opcionales

Elegir de la lista "Para después de la versión 2" y pedir cada una en su propia sesión.

### Etapas P1 a P9 · Planes a 3 y 6 meses e inicio interactivo

Carril propio, con sus prompts y aceptación en el doc 12 §16. Si la etapa 12 todavía no se hizo cuando
llegue la P8, la P8 incluye el aporte editable; si ya se hizo, lo amplía.
