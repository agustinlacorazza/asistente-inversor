# 10 · Versión 2: aplicación de escritorio y experiencia de uso

Parte de la [versión 2](09_v2_plan_y_prompts.md). Cubre cómo se abre el programa, la pantalla de carga del
informe, la bienvenida, el aporte editable, la configuración y el pulido del panel. La conexión con PPI, la
cartera real y las órdenes están en [11](11_v2_ppi_cartera_y_ordenes.md).

Restricciones que siguen valiendo: motor en Python con **solo biblioteca estándar**, panel sin librerías ni
CDN, todo local, textos escapados con `esc`, SQL solo en `db.py`.

---

## 1. Abrir como aplicación, no como página ni consola

### Qué ve el usuario

- En el escritorio y en el menú Inicio, dos accesos con icono propio:
  - **Inversor**: abre el panel en su propia ventana (sin barra de direcciones, sin pestañas, sin consola).
  - **Inversor · Generar informe**: abre la misma ventana directamente en la pantalla de carga y genera el
    informe del mes.
- Se pueden anclar a la barra de tareas.
- Si el programa ya está abierto, el acceso trae la ventana existente (o abre otra ventana del mismo
  servidor); nunca levanta un segundo servidor.
- Al cerrar la ventana, el programa se apaga solo (salvo que esté generando un informe: termina y después
  se apaga).
- Si algo falla al arrancar, aparece un cuadro de Windows con el mensaje y la ruta del registro, no una
  consola que se cierra.

### Archivos nuevos

| Archivo | Qué hace |
|---|---|
| `software/Inversor.pyw` | Punto de entrada sin consola. Acepta `--generar`. Llama a `inversor.escritorio.abrir()` |
| `codigo/inversor/escritorio.py` | Instancia única, arranque del servidor, ventana, apagado, accesos directos, avisos de error |
| `software/Instalar accesos directos.bat` | Se ejecuta **una sola vez**: busca Python y llama a `escritorio.py --instalar` |
| `software/web/iconos/inversor.svg` | Icono fuente (finanzas) |
| `software/web/iconos/generar.svg` | Variante para el generador (mismo icono + insignia de documento o rayo) |
| `software/web/iconos/*.png`, `*.ico` | Rasterizados (16, 24, 32, 48, 64, 128, 256 px). Se suben a git |
| `herramientas/iconos.py` | Regenera PNG e ICO desde los SVG (solo para desarrollo) |
| `software/web/manifest.webmanifest` | Nombre, colores e iconos de la app (la ventana toma de acá su icono) |

Los `.bat` actuales quedan como respaldo (documentarlo en `LEEME.txt`).

### Icono

- Estilo: cuadrado con esquinas redondeadas, fondo en degradé del azul principal de la paleta (`--s1` claro
  a uno más oscuro), y encima en blanco un **gráfico de línea ascendente con flecha** sobre 3 barras cortas.
  Debe leerse bien a 16 px: trazos gruesos (≥ 2 px a 32 px), sin texto, máximo 3 elementos.
- Variante **generar**: el mismo icono con una insignia circular abajo a la derecha (color de acento) con un
  rayo o una hoja con líneas.
- Rasterizado: `herramientas/iconos.py` usa Edge o Chrome en modo `--headless --screenshot` con un HTML
  que contiene el SVG al tamaño pedido (fondo transparente con `--default-background-color=00000000`), y
  arma el `.ico` con `struct` (formato ICO con imágenes PNG embebidas). No agregar dependencias.
- Revisar a ojo los PNG de 16 y 32 px antes de dar por terminado.

### Instancia única y servidor

1. `Inversor.pyw` lee `software/datos/instancia.json` (`{"puerto", "pid", "iniciado"}`).
2. Si existe, pide `GET /api/salud` a ese puerto (tiempo máximo 1 s). Si responde `{"app": "inversor"}`:
   abre una ventana nueva apuntando a ese servidor y termina.
3. Si no, levanta el servidor en un hilo del mismo proceso (`servidor.servir(..., abrir_navegador=False)`
   refactorizado para devolver el objeto servidor), escribe `instancia.json` y abre la ventana.
4. Al apagarse, borra `instancia.json`.

### Ventana propia

- Buscar Edge (primero) o Chrome: rutas habituales en `Program Files`, `Program Files (x86)`,
  `%LOCALAPPDATA%` y la clave de registro `App Paths` (`winreg`).
- Lanzar con `subprocess.Popen([navegador, f"--app={url}", f"--user-data-dir={DATOS / 'ventana'}",
  "--window-size=1440,920", "--no-first-run", "--no-default-browser-check"])`. Lista de argumentos, nunca
  `shell=True`.
- El perfil propio (`--user-data-dir`) separa la ventana del navegador personal del usuario: otras
  pestañas, extensiones y sesiones no se mezclan.
- Si no hay Edge ni Chrome: `webbrowser.open(url)` y seguir funcionando.

### Apagado al cerrar la ventana

- El panel envía `POST /api/latido` cada 10 s y, al cerrarse, `navigator.sendBeacon("/api/adios", new
  Blob(["{}"], {type: "application/json"}))`.
- El servidor se apaga si pasaron 40 s sin latidos **y** no hay ninguna corrida ni orden en curso.
  Después de un `adios`, espera 5 s por si fue una recarga de la página.
- Varias ventanas abiertas: cada una manda su propio latido con un id; el servidor cuenta ventanas vivas.

### Errores y registro

- Sin consola, todo va a `software/datos/registro.log` con `logging` y `RotatingFileHandler` (1 MB × 3).
  Nunca registrar secretos, tokens ni números de cuenta completos (ver doc 11).
- Error al arrancar: `ctypes.windll.user32.MessageBoxW` con un texto corto ("No se pudo abrir Inversor: …
  Detalle en software/datos/registro.log").
- No hay Python: el instalador `.bat` lo detecta y muestra cómo instalarlo.

### Accesos directos

- `escritorio.py --instalar` crea los `.lnk` en el Escritorio y en el menú Inicio
  (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Inversor\`).
- Se crean con PowerShell y el objeto COM `WScript.Shell`, ejecutando un script fijo y pasando rutas como
  argumentos (`subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
  script, destino, objetivo, argumentos, icono, carpeta])`). Nada de texto armado con concatenación.
- Objetivo: `pythonw.exe` del `.venv` si existe; si no, `pyw.exe`; si no, el `pythonw.exe` que está junto
  al `python.exe` que corrió el instalador. Argumentos: la ruta de `Inversor.pyw` (y `--generar`).
- `escritorio.py --quitar` los borra. La página Configuración tiene un botón "Crear accesos directos"
  que llama a lo mismo.

### Aceptación

- Doble clic en el acceso: en menos de 4 s aparece la ventana sin barra de direcciones y con el icono.
- Doble clic de nuevo: no se abre un segundo servidor (verificar con `instancia.json` y el puerto).
- Cerrar la ventana: el proceso `pythonw` termina en menos de 1 minuto.
- Con un error forzado al arrancar (por ejemplo, base de datos bloqueada) aparece el cuadro de Windows.
- Pruebas unitarias para: búsqueda del navegador (rutas simuladas), lógica de latidos y apagado (reloj
  inyectado), instancia única (servidor falso).

---

## 2. Generar el informe con pantalla de carga

### Qué ve el usuario

Al abrir **Inversor · Generar informe** (o el botón "Actualizar informe" del panel):

1. Pantalla completa `#generar` con el título "Generando el informe de diciembre de 2026".
2. Barra de progreso con porcentaje real y lista de pasos con su estado (pendiente, en curso con animación,
   listo ✓, con avisos ⚠, falló ✕):
   - Descargar datos (con contador: "41 de 75 fuentes" y el nombre de la fuente actual)
   - Revisar la calidad
   - Calcular métricas
   - Probar las reglas contra la historia
   - Armar la cartera
   - Análisis con IA (si está activado; subpasos: 4 analistas, estratega, revisor de riesgo, redactor,
     verificador)
   - Proyectar escenarios
   - Guardar el informe
3. Tiempo transcurrido y **tiempo restante estimado** a partir de la duración de cada paso en las corridas
   anteriores (la primera vez: "calculando…").
4. Botón **Cancelar** (se detiene al terminar el paso en curso; no queda corrida a medias).
5. Al terminar: marca de éxito, resumen en una línea ("Listo: 9 instrumentos, 2 avisos") y pasa solo a
   **Este mes** a los 2 s, con botón "Ver ahora".
6. Si falla: mensaje claro, "Ver detalle técnico" (desplegable con el error) y "Reintentar". El último
   informe bueno sigue visible.
7. Si se cierra la ventana a mitad, la corrida sigue y queda guardada; al volver a abrir, si sigue
   corriendo, se muestra otra vez la pantalla de carga.

Opciones de la corrida (descargar datos, usar IA) salen de Configuración; el botón del panel sigue
mostrando el diálogo actual para cambiarlas en el momento.

### Cambios en el motor

- Reemplazar `log(texto)` por un objeto `Avance` en `codigo/inversor/avance.py`:
  - `avance.paso(clave, titulo)`, `avance.detalle(texto, hecho=None, total=None)`, `avance.aviso(texto)`,
    `avance.cancelado()` (lanza `Cancelado` si se pidió cancelar).
  - Implementación para la consola (imprime como hoy) y para el servidor (guarda el estado en memoria con
    un cerrojo).
  - `pipeline.mensual` llama a `avance.cancelado()` entre pasos; `ingesta.actualizar` informa cada fuente.
- Tabla nueva `tiempos (corrida_id, paso, segundos)`; la estimación usa la mediana de las últimas 5
  corridas con las mismas opciones.
- `GET /api/progreso` devuelve `{"corriendo", "pasos": [{clave, titulo, estado, detalle, hecho, total}],
  "porcentaje", "transcurrido", "restante", "error", "terminado", "corrida"}`.
- `POST /api/cancelar`.
- El porcentaje se pondera por la duración esperada de cada paso (no por cantidad de pasos).

### Aceptación

- La barra nunca retrocede y llega a 100 % solo cuando el informe está guardado.
- Cancelar durante la descarga deja la base como estaba antes de la corrida (sin corrida nueva).
- Pruebas: `Avance` con pasos simulados, cancelación, estimación de tiempo con historia falsa.

---

## 3. Bienvenida (primera vez)

Se muestra si no existe `software/datos/perfil_usuario.json`. Cuatro pasos, con "Atrás" y "Omitir por
ahora" (salvo el aporte):

1. **Tu aporte mensual** (en pesos, con su equivalente en dólares al CCL del último dato) y el día del mes
   en que sueles invertir.
2. **Tu perfil**: cuestionario corto (horizonte, cuánto tolerás ver caer la cartera, si vas a necesitar
   el dinero antes, experiencia). El resultado propone una de tres **plantillas** (conservadora, moderada,
   de crecimiento) definidas en `codigo/config/plantillas_perfil.json`. Se muestra como plantilla editable,
   con el texto "Es un punto de partida según tus respuestas, no una recomendación personalizada".
   Después se puede ajustar cada clase con deslizadores (siempre suma 100 %, respetando los límites).
3. **¿Tenés una API de tu cuenta comitente?**
   - "No" (Balanz y Cocos no ofrecen API a clientes minoristas): se sigue con carga manual o archivo.
   - "Sí, PPI": abre el formulario de conexión del doc 11 (sección 2). Se puede dejar para después.
   - La lista está pensada para crecer (otros brokers como opciones deshabilitadas con "próximamente"
     solo si alguna vez se implementan; hoy solo PPI).
4. **Análisis con IA**: activado o no, modelo y tope de gasto mensual en dólares (ver sección 5).

Al terminar se genera el primer informe con la pantalla de carga.

---

## 4. El aporte del mes lo decidís vos

Hoy "Tu aporte de diciembre" muestra `perfil["aporte_mensual_ars"]` del archivo de ejemplo. Cambia a:

- La cifra grande del encabezado de **Este mes** es **editable**: un lápiz al lado (y clic en la cifra)
  la convierte en un campo con formato argentino (`1.234.567`), botones Guardar y Cancelar, y Enter /
  Escape.
- Al guardar, **no** se vuelve a correr todo: `POST /api/aporte {"mes": "2026-12", "monto": 750000}`
  recalcula solo las compras con `cartera.compras(filas, monto, precios)` usando las filas y precios de
  la corrida mostrada, y devuelve la tabla nueva. La tabla "Qué comprar este mes" y el equivalente en
  dólares se actualizan al instante.
- Se guarda en una tabla nueva `aportes (mes, monto_ars, creado)`; se usa la fila más reciente del mes.
  Nunca se modifica la corrida guardada: la corrida conserva el aporte con el que se generó y el panel
  muestra el aporte vigente del mes. "Marcar como revisada" guarda el aporte con el que se aprobó.
- Si un mes no tiene aporte cargado, se usa el aporte habitual de Configuración.
- Validación: número > 0 y < 10.000 millones; si el aporte no alcanza para una unidad de ningún
  instrumento, se avisa como hoy.
- Opcional en el mismo campo: elegir "en dólares" y convertir al CCL del día (se guarda en pesos).
- El simulador de Proyecciones toma el aporte vigente como valor inicial.
- Prueba: cambiar el aporte cambia las cantidades y respeta el redondeo y la liquidez.

> **Ampliado en el doc 12 §9**: el encabezado pasa a ser interactivo (monto, plan de largo plazo, moderado o
> alto, horizonte de 3 o 6 meses, riesgo que aceptás y ajuste a mano), con el reparto, el riesgo y las
> compras recalculados al instante en el navegador y verificados por el servidor al guardar.

---

## 5. Configuración (página nueva)

Reemplaza "Datos y perfil" por dos páginas: **Configuración** y **Datos y fuentes**.

Secciones de Configuración (cada una con su botón Guardar y mensaje de confirmación):

| Sección | Campos |
|---|---|
| Aporte | Aporte habitual (ARS), día del mes en que invertís |
| Perfil | Reparto por clase (deslizadores), instrumentos por clase, volver a hacer el cuestionario |
| Límites | Los de `limites` con explicación de cada uno; no se pueden poner valores fuera de rangos seguros (por ejemplo, deuda del Tesoro ≤ 60 %) |
| Brokers | Estado de la conexión PPI (doc 11); comisión estimada por broker (%) para calcular montos netos |
| IA | Activada, modelo (Opus 5.5 / Sonnet 5.5, con su precio), tope mensual en US$, gasto del mes y del año |
| Generación | Descargar datos siempre, usar IA por defecto |
| Aplicación | Tema, moneda por defecto (ver 6), crear o quitar accesos directos, carpeta de datos, copias de seguridad |

### Perfil del usuario fuera de git

- `codigo/config/perfil.json` queda como **ejemplo** (no se toca desde la app).
- La app guarda el perfil del usuario en `software/datos/perfil_usuario.json` (ya ignorado por git).
- `comun.perfil()` reemplaza a `comun.config("perfil")`: toma el ejemplo y le superpone el del usuario
  (fusión por claves). Las pruebas siguen usando el ejemplo.
- Cada guardado también se registra en una tabla `perfiles (id, creado, json)`; nunca se borra. Cada corrida
  ya guarda el perfil usado.
- Con perfil de usuario guardado, desaparece el aviso "Estás viendo un perfil de ejemplo".
- Validación en el servidor (`perfil.validar(dict) -> lista de errores`): reparto suma 100, vehículos de
  cada clase suman su clase, límites dentro de rango, tickers dentro del universo.

### IA

- La credencial de Claude sigue fuera de la app (`ant auth login` o `ANTHROPIC_API_KEY`); la página solo
  muestra si está disponible (`¿se puede crear el cliente?`) y cómo configurarla. Si el usuario prefiere
  guardar una clave, va al almacén cifrado del doc 11 (sección 2) y se pasa al cliente en memoria.
- **Tope de gasto**: antes de cada llamada, `agentes.py` suma el costo del mes (`llamadas_ia`) y, si la
  corrida podría superar el tope (estimación por llamada), no llama y avisa. Prueba con cliente simulado.

---

## 6. Pulido profesional del panel

Prioridad alta:

- **Moneda**: selector global "Pesos / Dólares (CCL) / Pesos de hoy (ajustados por inflación)" en la
  cabecera. Aplica a montos, no a porcentajes. Lo pedía el plan original.
- **Modo privado**: un botón con un ojo oculta todos los montos (los reemplaza por `•••`) para compartir
  pantalla. Se recuerda en `localStorage`.
- **Frescura de datos**: cada tarjeta con fuente muestra la fecha del último dato y un ⚠ si tiene más de
  3 días hábiles (más de 40 días para datos mensuales).
- **Descargar CSV** en cada tabla (separador `;`, decimales con coma, UTF-8 con BOM para que Excel lo abra
  bien).
- **Avisos breves** (toasts) para guardar, copiar y errores, en lugar de `alert()`.
- **Estados vacíos y de carga**: esqueletos grises mientras carga; textos que dicen qué hacer.
- **Copiar orden**: en "Qué comprar este mes", un botón por fila copia "COMPRA GD30 — 150 nominales —
  límite US$ 61,20 — 24 hs" para pegar en Balanz o Cocos.

Prioridad media:

- Tono rioplatense unificado (voseo) en toda la interfaz: el usuario es argentino. Revisar textos de
  `app.js`, `index.html`, `informe.py` y `LEEME.txt`.
- Atajos: `G` generar, `1`–`9` páginas, `/` buscar instrumento.
- Buscador de instrumentos en la cabecera (ticker o nombre) que lleva a su ficha: precio, gráfico, métricas
  y, si es bono, flujos y TIR.
- Historia de la TIR de cada bono (pedido en el 08).
- Página **Historial** con barras apiladas del reparto por mes y resultado a 1, 3, 6 y 12 meses contra la
  asignación fija y el S&P 500 (pedido en el 05 y el 08).
- Costo de IA acumulado por mes en Datos y fuentes.
- Versión y novedades: `CHANGELOG.md` y "Acerca de" con versión, ruta de datos y registro.

### Base de datos y copias

- Tabla `version_esquema` y migraciones numeradas en `db.py` (`MIGRACIONES = [(1, "..."), (2, "...")]`),
  aplicadas al abrir. Nunca borrar columnas ni datos.
- Copia automática de `inversor.db` antes de cada corrida a `software/datos/copias/` con la API de
  respaldo de `sqlite3` (`base.backup(...)`), guardando las últimas 12.

### Seguridad del servidor (necesaria antes de guardar secretos)

- Token de sesión aleatorio por arranque (`secrets.token_urlsafe(32)`), entregado al panel por
  `GET /api/sesion` (sujeto al chequeo de `Host`) y exigido en el encabezado `X-Inversor` en **todos** los
  `POST`. Una página de otro sitio no puede leerlo porque el servidor no envía encabezados CORS.
- Mantener el chequeo de `Host` y `Origin`, el límite de tamaño y `Content-Type: application/json`.
- Agregar `Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self'
  'unsafe-inline'; script-src 'self'` en el HTML (mover el script de tema de `index.html` a un archivo).
- Pruebas: `POST` sin token → 403; con `Host` ajeno → 403.
