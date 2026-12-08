# 10 · Aplicación de escritorio: instalación, actualizaciones y ventana

Este documento define cómo Inversor se instala, se abre, se actualiza y se desinstala como cualquier programa
de primera línea de Windows. Lo construyen las etapas **E7a** (ventana) y **E7b** (instalador y
actualizaciones). Desde E7b, cada etapa siguiente le llega a la persona como una actualización.

## 1. Experiencia buscada

| Momento | Qué vive la persona | Qué no ve nunca |
|---|---|---|
| Instalar | Doble clic en `InversorSetup.exe` → imagen de Inversor con una barra de avance → en menos de 30 s queda instalado, sin pedir permisos de administrador ni hacer preguntas, y se abre solo. Aparece en el menú Inicio, en el escritorio y en Configuración → Aplicaciones → Aplicaciones instaladas, con ícono, versión y "Desinstalar". | Terminal, Python, Node, `uv`, carpetas del repositorio |
| Abrir | Ícono → ventana propia en ≤ 2,5 s. Se puede anclar a la barra de tareas. Si ya estaba abierta, se trae al frente. | Navegador, "servidor", puertos, consola |
| Cerrar | Se cierra la ventana y termina todo. Si hay un informe generándose, pregunta antes. | Procesos que quedan andando |
| Actualizar | Aviso discreto: "Hay una versión nueva de Inversor (2.9.0). [Reiniciar y actualizar] [Novedades] [Después]". Con "Después", se instala sola al cerrar Inversor. Después de actualizar, muestra una vez las novedades. | Descargas manuales, reinstalar, perder datos |
| Desinstalar | Desde Configuración de Windows, como cualquier programa. Sus datos quedan guardados por si reinstala; si quiere borrarlos, lo hace desde Inversor. | Restos en carpetas del programa |

## 2. "El servidor": qué es y por qué nadie lo ve

Inversor es **un solo programa** (`Inversor.exe`) sin consola. Adentro tiene tres piezas: el motor de cálculo,
una API local y la ventana. La ventana muestra la interfaz (React) y le pide los datos a la API **dentro del
mismo programa**, por la red interna de la computadora (`127.0.0.1`, un puerto libre elegido al azar,
protegido con un secreto de sesión; ver `09` §5). Es el mismo esquema que usan muchos programas de escritorio.

Reglas:

- **Ningún camino de uso abre una terminal**: ni instalar, ni abrir, ni actualizar, ni generar el informe, ni
  desinstalar. El ejecutable se construye como aplicación de ventana (`console=False`) y todo subproceso se
  lanza con `CREATE_NO_WINDOW`.
- **La API vive y muere con la ventana.** Corre en un hilo del mismo proceso. Cerrar la ventana termina el
  proceso. No hay latidos, vigía ni procesos huérfanos.
- La terminal existe solo para quien desarrolla (modo desarrollo, §13).
- Por qué no se reemplaza la API por un puente directo entre la ventana y Python (`js_api` de pywebview): se
  perderían el contrato OpenAPI con tipos generados, las pruebas de la API, el desarrollo de la interfaz en un
  navegador común y las pruebas de punta a punta con Playwright. La seguridad del puerto local ya está resuelta
  (`09` T1 a T3). Ver ADR-020 en `02`.

## 3. Modos de ejecución

| Modo | Cómo se abre | Carpeta de datos | Actualizaciones |
|---|---|---|---|
| **Instalado** (el de todos los días) | Menú Inicio, escritorio o barra de tareas → `Inversor.exe` | `%APPDATA%\Inversor\` | Sí, desde el canal (§7) |
| **Desarrollo** | `uv run inversor app` o `scripts/abrir_desarrollo.ps1` (sin consola) | `software/datos/` del repositorio, o `INVERSOR_DATOS` | No: corre el código del repositorio |
| **Prueba de empaquetado** | Lo instalan los scripts de prueba (`11` §10) con otro identificador (`InversorPrueba`) | Carpeta temporal | Desde un canal temporal |

`inversor.escritorio.modo.detectar()` decide el modo: instalado si el ejecutable corre congelado (`sys.frozen`)
y Velopack informa una instalación; si no, desarrollo. El modo se muestra en Sistema → Diagnóstico.

## 4. Carpetas (`inversor.nucleo.rutas`)

Un único objeto `Rutas` resuelve todas las carpetas. Ningún otro módulo arma rutas a mano.

| Nombre | Instalado | Desarrollo | Contenido | Sobrevive a una actualización | Sobrevive a desinstalar |
|---|---|---|---|---|---|
| `programa` | `%LOCALAPPDATA%\Inversor\current\` | el repositorio | Ejecutable, Python incluido, `web/`, configuración de ejemplo, íconos, `NOVEDADES.md`, `TERCEROS.txt` | No (se reemplaza entera) | No |
| `local` | `%LOCALAPPDATA%\Inversor\` (un nivel arriba de `current`) | `software/datos/local/` | Perfil de WebView2 (`vista/`), `instancia.json` | Sí | No |
| `datos` | `%APPDATA%\Inversor\` | `software/datos/` | `inversor.sqlite`, `respaldos/`, `informes/`, `registro/`, configuración de la persona (`*_usuario.json`), `secretos/` (solo hasta la migración de E8a) | Sí | **Sí** |
| `descargas` | `%USERPROFILE%\Downloads\Inversor\` | igual | Exportaciones (CSV, informe HTML) | Sí | Sí |

- **El programa nunca escribe en `programa`.** Velopack la reemplaza en cada actualización.
- `INVERSOR_DATOS` reemplaza la carpeta `datos` (pruebas, prueba de empaquetado, revisión de una rama con una
  copia de los datos). Ningún script ni prueba del agente apunta a la carpeta `datos` real del modo instalado.
- Por qué `%APPDATA%` para los datos: Velopack borra `%LOCALAPPDATA%\Inversor` al desinstalar y su documentación
  recomienda `%APPDATA%\{packId}` para lo que tiene que sobrevivir. Es la misma convención de otros programas
  que se actualizan solos (programa en `Local`, datos en `Roaming`). No se usa `Documentos`: suele estar
  sincronizada con OneDrive, y sincronizar una base SQLite abierta la puede dañar.
- `informes/` pasa a vivir dentro de `datos`. En modo desarrollo se conserva `software/informes/` para no romper
  nada antes de E7b.

## 5. Empaquetado: cómo se construye `Inversor.exe`

**Herramienta:** PyInstaller en modo carpeta (`onedir`). Velopack empaqueta y actualiza una carpeta de archivos y
su documentación pide `--onedir`. No se usa `--onefile`: arranca más lento (se descomprime en cada apertura) y
los antivirus lo marcan más seguido.

**Archivos en git:**

```text
empaquetado/
├── inversor.spec              # especificación de PyInstaller
├── entrada.py                 # punto de entrada del ejecutable
├── version_info.plantilla     # recurso de versión de Windows (se completa al construir)
├── instalador.png             # imagen del instalador (08 §4.2)
└── actualizaciones.json       # origen por defecto de las actualizaciones (§7.1)
.config/dotnet-tools.json      # fija la versión de vpk (§6)
NOVEDADES.md                   # novedades por versión, para la persona (§7.5)
```

**Punto de entrada** (esquema; la API exacta se verifica contra la documentación de la versión fijada de
`velopack`):

```python
# empaquetado/entrada.py
import sys
import velopack

def main() -> int:
    app = velopack.App()
    app.on_first_run(marcar_primer_uso)          # solo deja una marca; nada de interfaz acá
    app.on_restarted(marcar_recien_actualizado)
    app.run()                                    # SIEMPRE lo primero: atiende instalación y desinstalación
    from inversor.escritorio.principal import arrancar   # recién ahora se importa todo lo demás
    return arrancar(sys.argv[1:])

if __name__ == "__main__":
    raise SystemExit(main())
```

- Las funciones que Velopack llama al instalar, actualizar o desinstalar (las "rápidas") tienen un tiempo máximo
  (15 a 30 s) y no pueden mostrar ventanas: solo dejan marcas o escriben una línea de registro.
- **Contenido del paquete:** la interfaz construida (`software/web/`), `codigo/config/` (ejemplos y esquemas),
  `software/iconos/`, `NOVEDADES.md`, `TERCEROS.txt` (licencias de terceros generadas al construir), datos de
  `tzdata`, certificados de `certifi`, las DLL de WebView2 que trae pywebview y los módulos de `keyring` para
  Windows (importaciones ocultas). Una prueba del ejecutable construido verifica cada uno (`--autoprueba`, `11`
  §10).
- **Recurso de versión** de Windows con nombre del producto "Inversor", descripción, versión y nombre de archivo
  original. Ícono `software/iconos/inversor.ico`. Sin UPX.
- **Argumentos del ejecutable:** `--generar` (abre y arranca el informe del mes), `--autoprueba RUTA` (arranca
  sin ventana con datos temporales, verifica, escribe el resultado en `RUTA` y sale). No hay otros.
- **Arranque rápido:** la ventana se crea enseguida con una pantalla de carga mínima incluida en el programa
  (fondo del tema, logo, "Abriendo Inversor…"), mientras la API arranca; cuando la API responde `/salud`, la
  ventana carga la interfaz. `scipy` y los SDKs de IA se importan solo cuando se usan.
- **WebView2:** viene con Windows 11. Al arrancar se verifica que esté; si falta, un cuadro explica cómo
  instalarlo desde el sitio de Microsoft y el programa sale. Si la versión fijada de Velopack permite declararlo
  como requisito del instalador, se declara.
- **Alternativa registrada:** Nuitka (compila a C; arranca más rápido pero tarda mucho más en construir). Solo
  se cambia con un ADR si PyInstaller no cumple el presupuesto de arranque o el antivirus lo marca.

## 6. Instalador (Velopack)

`vpk pack` arma el instalador, los paquetes completos, los paquetes de diferencias y el índice de versiones.

| Opción de `vpk pack` | Valor |
|---|---|
| `--packId` | `Inversor` (el de prueba: `InversorPrueba`) |
| `--packTitle` | `Inversor` (nombre de los accesos y de Aplicaciones instaladas) |
| `--packAuthors` | `Inversor` (nunca el nombre de la persona) |
| `--packVersion` | la versión de `inversor.__version__` (§7.5) |
| `--packDir` | la carpeta que genera PyInstaller (`dist\Inversor`) |
| `--mainExe` | `Inversor.exe` |
| `--icon` | `software\iconos\inversor.ico` |
| `--splashImage` | `empaquetado\instalador.png` |
| `--shortcuts` | `Desktop,StartMenuRoot` |
| `--aumid` | `Inversor.Aplicacion` (el mismo que fija el proceso, §8) |
| `--releaseNotes` | la sección de esa versión de `NOVEDADES.md` |
| `--channel` | `estable` (el de prueba: `prueba`) |
| `--outputDir` | el canal (§7.1) |
| `--noPortable` | sí (no se usa la versión portátil) |

Resultado para la persona:

- Instalación por usuario, sin permisos de administrador, en `%LOCALAPPDATA%\Inversor`.
- Accesos "Inversor" en el escritorio y en el menú Inicio, con el mismo `AppUserModelID` que la ventana: anclar
  el acceso o la ventana es lo mismo.
- Entrada en Aplicaciones instaladas con ícono y versión.
- Al terminar, Inversor se abre solo.

**Herramienta `vpk`:** es una herramienta de .NET, así que la computadora que construye necesita el **SDK de
.NET 8 o posterior** (el usuario final no). Verificado el 08/12/2026: esta computadora tiene el runtime de .NET
8.0.21 pero ningún SDK. La versión de `vpk` se fija en `.config/dotnet-tools.json` (`dotnet tool restore`) y
DEBE ser la misma que la del paquete `velopack` de Python. Instalar el SDK lo decide la persona (E7b para y lo
pide).

## 7. Actualizaciones

### 7.1 Canal

- **Canal por defecto: una carpeta local**, `D:\trading\publicaciones\` (fuera de git). `scripts/publicar.ps1`
  deja ahí cada versión nueva; Inversor instalado la busca ahí. No hace falta internet ni un servidor.
- La ruta por defecto sale de `empaquetado/actualizaciones.json` al construir. Se puede cambiar en Sistema →
  Actualizaciones: solo se acepta una ruta absoluta local o una dirección `https://`. Nunca `http://`.
- **Pendiente de verificar en E7b:** la documentación de Velopack muestra una carpeta local como origen en C#,
  pero la referencia de Python no lo dice. Lo primero que hace E7b es probarlo. Si no funciona, para y pregunta
  (no inventa un servidor local).
- **Canal remoto** (por ejemplo, GitHub Releases), para instalar en otra computadora: fuera de alcance. Exige un
  ADR y firma de código (§12) antes de activarse.
- Dos canales: `estable` (el de la persona) y `prueba` (solo para la prueba de empaquetado, en carpetas
  temporales; nunca se publica `prueba` en el canal real).

### 7.2 Cuándo busca

- 10 s después de que se muestra la ventana, en segundo plano (nunca demora la apertura); después, cada 6 horas
  mientras esté abierta; y cuando la persona toca "Buscar ahora".
- Preferencia "Buscar actualizaciones automáticamente" (activada por defecto). Desactivada, solo busca con
  "Buscar ahora".
- Un error al buscar se registra y no molesta, salvo que la persona haya tocado "Buscar ahora" (ahí se le dice
  qué pasó).
- Si hay versión nueva, la descarga en segundo plano (Velopack usa el paquete de diferencias si existe) y recién
  ahí avisa.

### 7.3 Cómo se aplica

1. Aviso en la parte superior del contenido (`08` §7.16): "Inversor 2.9.0 está lista para instalar.
   [Reiniciar y actualizar] [Novedades] [Después]".
2. **"Reiniciar y actualizar"**, solo si se cumplen las condiciones (abajo): respaldo de la base con el nombre
   `antes-de-actualizar-a-2.9.0`, punto de control del WAL, cierre ordenado de la API y
   `apply_updates_and_restart`.
3. **"Después"**: la actualización se instala sola **al cerrar Inversor** (respaldo y luego
   `apply_updates_and_exit`), sin volver a abrirlo. Si por algo no se aplicó, se aplica al abrir la vez
   siguiente.
4. **Condiciones que el código verifica** antes de aplicar: ningún trabajo corriendo ni en cola; ninguna
   confirmación de orden en curso (E13); respaldo hecho y verificado (`PRAGMA integrity_check`). Si alguna
   falla, el botón explica por qué y espera.
5. **Nunca se fuerza** una actualización ni se interrumpe un informe para actualizar.

### 7.4 Después de actualizar

- La primera apertura de la versión nueva (marca de `on_restarted` o versión distinta de
  `preferencias.version_anterior`): aplica las migraciones de la base (con su copia previa, `03` §7.4), registra
  `app.actualizada` (de → a) en la auditoría y muestra una vez el diálogo "Novedades de la versión 2.9.0", sacado
  del `NOVEDADES.md` incluido en el programa.
- **Protección de esquema:** si la base tiene una migración más nueva que las que el programa conoce, no la
  abre: "Tus datos fueron actualizados por una versión más nueva de Inversor (2.11). Instalá esa versión o una
  posterior." Nunca se intenta bajar el esquema.
- **Sin vuelta atrás automática:** Velopack no la ofrece. Si una versión sale mal, se publica una corrección
  (versión siguiente) y, si una migración dañó datos, se restaura el respaldo `antes-de-actualizar-a-…` desde
  Sistema → Respaldos. Bajar de versión no se ofrece en la interfaz.

### 7.5 Versiones y novedades

- **Fuente única:** `inversor.__version__` (SemVer). El ejecutable, el instalador y `/api/v1/salud` la toman de
  ahí.
- **Durante la construcción de la versión 3:** cada etapa unida publica `2.<etapa>.<n>` (E7b → `2.7.0`, E8a →
  `2.8.0`, E8b → `2.8.1`, E10a → `2.10.0`, E10b → `2.10.1`, una corrección entre etapas sube el último número).
  E14 publica `3.0.0`.
- **`NOVEDADES.md`** en español, para la persona, una sección por versión (`## 2.9.0 · 15/01/2027`) con viñetas
  en lenguaje común ("Ahora podés editar tu perfil desde Sistema → Perfil"), nunca jerga técnica. Una prueba
  verifica que la primera sección coincide con `__version__`.
- La interfaz muestra las novedades como texto (títulos y viñetas convertidos a elementos de React), nunca como
  HTML.

### 7.6 Publicar una versión

`scripts/publicar.ps1` (lo corre la persona después de unir una rama, o el agente solo si la persona se lo
pide):

```powershell
scripts/publicar.ps1                           # publica main en el canal estable
scripts/publicar.ps1 -Rama v3/e09-interfaz     # une la rama (--ff-only) y publica
```

Pasos, deteniéndose en el primer fallo:

1. Rama `main`, árbol limpio, versión nueva (que no exista ya en el canal: **nunca se pisa una versión
   publicada**) y `NOVEDADES.md` con su sección.
2. `scripts/verificar.ps1` en verde.
3. Construir la interfaz (si existe `interfaz/`) y generar `TERCEROS.txt`.
4. PyInstaller con `empaquetado/inversor.spec` en una carpeta limpia.
5. `dist\Inversor\Inversor.exe --autoprueba` en verde.
6. Análisis de la carpeta construida con Microsoft Defender (`Start-MpScan -ScanType CustomScan`): sin
   hallazgos.
7. `vpk pack` al canal.
8. Resumen: versión, tamaño del instalador, tamaño del paquete de diferencias, ruta del instalador.

`scripts/empaquetar.ps1` hace los pasos 3 a 6 sin publicar (para probar el empaquetado en una rama).

## 8. Ventana (pywebview + WebView2)

```python
webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
ventana = webview.create_window(
    title="Inversor", html=PANTALLA_DE_CARGA,       # se muestra enseguida (§5)
    width=ancho, height=alto, x=x, y=y,            # recordados en preferencias; por defecto 1280 × 820 centrada
    min_size=(1024, 680),
    background_color=fondo_del_tema,                # evita el destello blanco en tema oscuro
    text_select=True,
)
ventana.events.closing += al_cerrar                 # confirma si hay un trabajo corriendo
ventana.events.shown += al_mostrar                  # ícono de la ventana y barra de título oscura
# cuando la API responde /salud: ventana.load_url(f"http://127.0.0.1:{puerto}/#k={secreto}")
webview.start(gui="edgechromium", debug=depurar, private_mode=False,
              storage_path=str(rutas.local / "vista"))
```

- **Identidad en la barra de tareas**: antes de crear la ventana,
  `ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Inversor.Aplicacion")`, el mismo valor que
  `--aumid` del instalador. Así no se agrupa con Python ni con Edge, y el acceso anclado es la misma app.
- **Ícono de la ventana**: al mostrarse, se asigna el `.ico` a la ventana nativa (API de WinForms que expone
  pywebview o `WM_SETICON` vía `ctypes`). Se verifica con capturas de la barra de tareas y de Alt+Tab, tanto en
  modo desarrollo como instalado.
- **Barra de título oscura** cuando el tema es oscuro: `DwmSetWindowAttribute(hwnd,
  DWMWA_USE_IMMERSIVE_DARK_MODE=20, 1)`; se actualiza al cambiar el tema (la interfaz avisa por la API).
- **Cerrar con un trabajo corriendo**: diálogo nativo "Hay un informe generándose. Si cerrás, se interrumpe y
  vas a tener que generarlo de nuevo." con "Seguir esperando" (por defecto) y "Cerrar igual".
- **Sin herramientas de desarrollo** salvo `INVERSOR_DEPURAR=1` en modo desarrollo. Sin `js_api`.
- **Tamaño y posición** se guardan al cerrar; si la posición quedó fuera de las pantallas actuales, se centra.

## 9. Proceso y API interna

- Uvicorn corre en un hilo del mismo proceso, sobre un socket creado por la app en `127.0.0.1:0` (puerto libre)
  y pasado a Uvicorn (`server.run(sockets=[sock])`).
- La ventana pasa de la pantalla de carga a la interfaz cuando la API responde `/api/v1/salud` (espera máxima
  10 s; si no, cuadro de error con la ruta del registro).
- Al cerrar la ventana: se marca el trabajo en curso como `interrumpido` (si se eligió cerrar igual), se aplica
  la actualización pendiente si corresponde (§7.3), se pide a la API que termine (`should_exit`), se espera
  hasta 5 s y el proceso sale. `vigia.py`, `/api/latido` y `/api/adios` se eliminan en E7a.

## 10. Instancia única

- Mutex con nombre `Local\Inversor.Instancia.<huella corta de la carpeta datos>` (`CreateMutexW`): el modo
  instalado y el de desarrollo pueden convivir porque usan datos distintos; dos instancias sobre los mismos
  datos, nunca.
- Archivo `rutas.local / "instancia.json"` con `{pid, puerto, version, huella, token_control}` (permisos del
  usuario).
- Al abrir:

| Situación | Qué pasa |
|---|---|
| No hay otra | Arranca normal |
| Hay otra con la **misma huella** | Le pide `POST /api/v1/app/mostrar` (trae la ventana al frente, la restaura si estaba minimizada) y sale |
| Hay otra con **otra huella** y sin trabajo | Le pide `POST /api/v1/app/cierre`, espera que libere el mutex (máx. 10 s) y arranca la nueva |
| Hay otra con otra huella **generando un informe** | Muestra "Hay un informe generándose con la versión anterior. Inversor se va a actualizar cuando termine." y espera (consultando `/salud`, máx. 15 min); después reemplaza |
| El archivo existe pero el proceso no | Lo ignora y lo reescribe |

- La **huella** es la versión en modo instalado; en modo desarrollo combina el código Python (`huella_codigo()`,
  recursiva) y la interfaz construida.
- Esta lógica existe hoy en `escritorio.py` y `test_reemplazo.py`: se conserva su comportamiento y sus pruebas,
  adaptadas al mutex y al token de control.

## 11. Accesos, primera vez y desinstalación

### 11.1 Accesos

- Velopack crea "Inversor" en el escritorio y en el menú Inicio (§6). En modo instalado no hay comando para
  recrearlos: los repara reinstalar.
- **"Generar informe del mes"** pasa a ser una tarea de la lista de saltos (clic derecho sobre el ícono anclado o
  en Inicio → "Generar informe del mes", que abre `Inversor.exe --generar`). Se arma con `ctypes`
  (`ICustomDestinationList`); si exige una dependencia (`comtypes`), se propone en un ADR. Ya no hay un segundo
  acceso en el escritorio.

### 11.2 Primera vez (bienvenida)

`on_first_run` deja una marca y la interfaz muestra la bienvenida (`08` §7.14):

1. **Importar datos existentes.** Si existe la carpeta de datos del modo desarrollo (`D:\trading\software\datos`,
   ruta grabada al construir), muestra qué encontró (cantidad de informes, fecha del último, si hay claves
   guardadas) y ofrece "Importar". Importar **copia** (nunca mueve ni borra el original) a `%APPDATA%\Inversor`,
   incluido `software/informes/`; verifica la integridad de la copia y aplica las migraciones sobre la copia.
   También se puede elegir otra carpeta (diálogo nativo de carpetas de pywebview) o "Empezar de cero".
2. Si empieza de cero: el asistente de primer uso (aporte, reparto, IA opcional).
3. Listo: "Generar el primer informe" o ir al inicio.

Sistema → Datos → "Importar datos" repite el paso 1 (si ya hay datos, primero hace un respaldo y pide
confirmación).

Las claves guardadas con la bóveda actual (`secretos/ia.bin`) se copian tal cual: están cifradas con DPAPI para
el mismo usuario de Windows, así que siguen sirviendo, y E8a las migra al Administrador de credenciales.

### 11.3 Desinstalación

- Configuración → Aplicaciones → Inversor → Desinstalar. Velopack borra `%LOCALAPPDATA%\Inversor`, los accesos y
  la entrada de Aplicaciones instaladas.
- **Quedan** `%APPDATA%\Inversor` (datos) y las claves del Administrador de credenciales: si reinstala, todo
  vuelve.
- Para borrar todo: Sistema → Datos → "Borrar mis datos y claves". Primero ofrece guardar un respaldo en
  Descargas; pide escribir `BORRAR`; borra las claves de Inversor del Administrador de credenciales y la carpeta
  de datos, y cierra el programa.
- La función rápida de desinstalación solo borra la lista de saltos y escribe una línea de registro.

## 12. Firma de código, SmartScreen y antivirus

- **Estado verificado el 08/12/2026:** Control inteligente de aplicaciones (Smart App Control) apagado en esta
  computadora (`VerifiedAndReputablePolicyState = 0`).
- Los archivos construidos en la misma computadora no llevan la marca de "descargado de internet", así que
  SmartScreen no advierte al instalar ni al actualizar desde la carpeta local. **Para uso en esta computadora,
  la firma no hace falta.**
- La firma **sí hace falta** antes de: instalar en otra computadora a partir de una descarga, o activar un canal
  remoto. `scripts/publicar.ps1` acepta firmar si la persona consigue un certificado (`--signParams`) o una
  cuenta de Azure Artifact Signing (`--azureTrustedSignFile`; antes, verificar si está disponible para su país).
  Los datos de firma nunca van a git.
- **Prohibido** apagar Defender, Smart App Control o SmartScreen, o agregar exclusiones de antivirus, para que el
  programa funcione. Si Defender marca la construcción: no se excluye; se informa, se revisa que no haya UPX ni
  `onefile`, y se evalúa firma o Nuitka con un ADR.

## 13. Modo desarrollo

- `software/Inversor.pyw` pasa a ser el **lanzador de desarrollo** (solo biblioteca estándar, corre con
  `pythonw`, sin consola): si cambió `uv.lock`, corre `uv sync --frozen`; si cambió la interfaz, la construye
  (con una ventana de espera chica de Tkinter); después lanza `pythonw -m inversor app` del `.venv`. Deja de ser
  el acceso del escritorio.
- `scripts/abrir_desarrollo.ps1 [-ConCopiaDeMisDatos]` lo llama desde la terminal de quien revisa una rama y
  vuelve enseguida. `-ConCopiaDeMisDatos` copia la carpeta `datos` del modo instalado a una carpeta temporal y
  la usa (`INVERSOR_DATOS`), para probar una rama con datos reales sin arriesgarlos. **Solo la persona usa esta
  opción**; el agente nunca.
- El modo desarrollo no busca actualizaciones y lo dice en Sistema → Actualizaciones.
- **Accesos viejos:** los accesos que creó el sistema actual (`inversor accesos`, apuntan a `pythonw.exe` con
  `software\Inversor.pyw`) se detectan en la bienvenida (§11.2), que pregunta "Encontramos accesos de la
  versión anterior. ¿Los reemplazamos por los de la versión instalada?". Nunca se borra un acceso que no apunte
  a ese lanzador.

## 14. Archivos que la persona guarda

Exportaciones (CSV, informe HTML) se escriben desde el servidor en `rutas.descargas` con un nombre claro
(`compras-2026-12.csv`). La interfaz muestra un aviso "Guardado en Descargas\Inversor" con el botón "Abrir
carpeta" (`POST /api/v1/app/abrir-descargas`, que solo puede abrir esa carpeta fija). Sistema → Datos tiene
"Abrir carpeta de datos" (`POST /api/v1/app/abrir-datos`, misma regla).

## 15. Registro y fallos

- Registro de `03_backend.md` §10, en `rutas.datos / "registro"`. `faulthandler` escribe las caídas graves en
  `registro/fallos.log`.
- Excepción no atrapada en cualquier hilo: se registra con traza y se muestra un cuadro "Inversor encontró un
  error y se va a cerrar. El detalle quedó en el registro." con "Abrir carpeta del registro".
- Si la base está dañada al abrir: cuadro que ofrece "Restaurar la última copia" (con la lista de copias
  íntegras) o "Salir".
- Si el programa se cae tres veces seguidas antes de mostrar la ventana, la cuarta abre en **modo seguro**: sin
  buscar actualizaciones ni arrancar trabajos, con Sistema → Diagnóstico y Respaldos a mano.
