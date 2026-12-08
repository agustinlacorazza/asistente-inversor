# Etapa 10 · Aplicación de escritorio e iconos — plan

Especificación: [doc 10 §1](../10_v2_escritorio_y_experiencia.md). Rama: `etapa-10`.
Método: prueba primero, ver que falla, código mínimo, suite en verde, commit.

## Correcciones a la especificación

1. **`navigator.sendBeacon` no puede mandar el encabezado `X-Inversor`**, y desde la etapa 9 todo POST lo
   exige. Se usa `fetch(..., {keepalive: true})` en `pagehide`, que sobrevive al cierre de la página.
2. **40 s sin latidos es muy poco.** Chromium frena los temporizadores de las ventanas ocultas o
   minimizadas (hasta uno por minuto) y Edge puede suspenderlas: el programa se apagaría solo con la
   ventana abierta. El apagado rápido lo da `adios` (5 s). El silencio queda como respaldo: 5 minutos, o
   30 si el proceso del navegador sigue vivo. Si la PC estuvo suspendida, se vuelve a contar desde cero.
3. **Rasterizado:** una captura `--screenshot` no baja de cierto ancho de ventana. Se dibuja el SVG en un
   `canvas` del tamaño exacto y se lee el PNG con `--dump-dom`.

## Tareas

### 1. Iconos
- `software/web/iconos/inversor.svg` y `generar.svg`, con variantes `-chico` (≤ 24 px, menos detalle).
- `herramientas/iconos.py`: `armar_ico(pngs)` y rasterizado con Edge o Chrome sin cabeza.
- Salida: PNG 16–256, 192 y 512; `inversor.ico` y `generar.ico`.
- `software/web/manifest.webmanifest`; tipos `.png`, `.ico`, `.webmanifest` en el servidor.
- Pruebas: `tests/test_iconos.py` (formato ICO, tamaños de los archivos subidos, manifiesto servido).

### 2. Latidos y apagado
- `inversor/vigia.py`: clase `Vigia` con reloj inyectable.
- `POST /api/latido`, `/api/adios`, `/api/abrir`; el panel manda latidos y `adios`.
- Errores del servidor con `logging` (sin consola no hay `stderr`).
- Solo el acceso de escritorio se apaga solo; `python software/iniciar.py app` sigue igual que antes.

### 3. Ventana e instancia única
- `inversor/escritorio.py`: buscar Edge/Chrome, `--app` con perfil propio, `instancia.lock` +
  `instancia.json`, `/api/salud`, `--generar`, registro rotativo, cuadro de error.
- `software/Inversor.pyw`.
- Pruebas: rutas simuladas, servidor falso, reloj falso, segundo arranque.

### 4. Accesos directos
- `inversor/acceso_directo.ps1` (fijo, rutas como argumentos), `--instalar` / `--quitar`.
- `software/Instalar accesos directos.bat`.
- Prueba real en una carpeta temporal (solo Windows).

### 5. Cierre
- Prueba de la aplicación real con datos de copia: abrir, abrir de nuevo, cerrar, error forzado.
- `LEEME.txt`, manual 07, doc 08, `ESTADO.md`; revisión del código; commit.

## Fuera de alcance
La pantalla de carga (§2, etapa 11) y el botón "Crear accesos directos" de Configuración (etapa 12).
`--generar` abre la ventana con el recuadro de progreso actual.
