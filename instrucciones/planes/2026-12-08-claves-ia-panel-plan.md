# Claves de IA, prueba de conexión y bóveda con recuperación — Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Permitir ingresar, probar sin costo (`✓ Conectado`) y guardar claves de Claude, OpenAI y Gemini desde el diálogo **Actualizar informe**, protegidas en disco con DPAPI de Windows + contraseña/PIN y 2 preguntas de recuperación escritas y respondidas por el usuario.

**Architecture:** Un módulo nuevo (`secretos.py`) encapsula DPAPI vía `ctypes` + derivación PBKDF2-SHA256 en un esquema de doble sobre (`sobre_clave` + `sobre_recuperacion` + `preguntas` cifradas) junto a una bóveda en RAM por sesión (`BovedaIA`). `proveedores.py` resuelve claves (bóveda → entorno), corrige Claude y expone `probar()` gratuito contra `/models`; `servidor.py` publica los endpoints locales autenticados con `X-Inversor`; y el diálogo `#dialogo` en `software/web/` maneja alta inicial, desbloqueo, recuperación, prueba con tilde verde y habilitación de **Generar**.

**Architecture Diagram:**

```mermaid
graph TD
    subgraph "Panel Web (software/web)"
        UI[index.html + estilo.css + app.js]
    end
    subgraph "Backend Local (127.0.0.1)"
        SRV[servidor.py · /api/ia/*]
        PROV[proveedores.py · estado / probar / crear]
        SEC[secretos.py · DPAPI + PBKDF2 + BovedaIA]
    end
    subgraph "Disco (fuera de git)"
        BIN[software/datos/secretos/ia.bin]
    end
    subgraph "APIs Externas"
        EXT[OpenAI / Gemini / Claude · GET /models]
    end

    UI -->|GET/POST + X-Inversor| SRV
    SRV --> PROV
    SRV --> SEC
    PROV -->|lee clave en RAM| SEC
    PROV -->|GET gratuito 0 tokens| EXT
    SEC <-->|DPAPI + sal + doble sobre| BIN
```

**Tech Stack:** Python 3.10+ (solo biblioteca estándar: `ctypes`, `hashlib`, `os`, `json`, `urllib`, `unittest`), Windows DPAPI (`crypt32.dll`), HTML/CSS/JS vanilla.

**Spec:** [2026-12-08-claves-ia-panel-diseno.md](file:///d:/trading/instrucciones/planes/2026-12-08-claves-ia-panel-diseno.md)

## Global Constraints
- Python 3.10+ solo biblioteca estándar (`dependencies = []` en `pyproject.toml`); `anthropic` sigue opcional solo para ejecutar Claude.
- Todo el texto de interfaz, errores y documentación va en español.
- Ninguna API key (ni fragmentos), contraseña ni respuesta puede volver al navegador, guardarse en `localStorage`, informes, SQLite ni logs.
- Todos los `POST` en `servidor.py` requieren `X-Inversor`, origen local (`127.0.0.1`/`localhost`) y `Content-Type: application/json`.
- Inputs sensibles en HTML usan `type="password"` y `autocomplete="off"`; todo contenido dinámico en JS se escapa con `esc()`.
- Pruebas 100% sin red ni llamadas pagas, usando `INVERSOR_DATOS` temporal y transporte/cifrado simulado.

## Review Focus
1. **Respuestas de recuperación con espacios o mayúsculas distintas** (`"  Perro   Fido "` vs `"perro fido"`): deben recuperar el acceso; si una sola respuesta es incorrecta debe fallar con `ClaveIncorrecta` sin indicar cuál (cubierto en Task 1).
2. **Alta inicial con contraseña < 4 caracteres o preguntas/respuestas vacías**: debe rechazarse con `ValueError`/`400` en español sin crear `ia.bin` ni dejar `.tmp` (cubierto en Tasks 1 y 3).
3. **Archivo `ia.bin` corrupto/truncado o fallo al escribir**: nunca deja `.tmp` huérfano; `desbloquear`/`preguntas` devuelve error controlado (`400`/`401`, nunca `500`) y `POST /api/ia/borrar` con `{"todas": true}` permite reiniciar (cubierto en Tasks 1 y 3).
4. **Error HTTP con eco de clave o redirección en `probar()`**: la clave viaja en `unredirected_hdrs`, los mensajes de error se sanean y si `probar()` falla no se guarda nada en bóveda ni en disco (cubierto en Tasks 2 y 3).
5. **Claude sin clave o sin paquete `anthropic`**: `probar("claude", clave)` valida la clave por HTTPS contra `/v1/models`, pero `estado()` deja `listo: False` con aviso claro si falta `anthropic` o si falta clave; en la UI, **Generar** permanece deshabilitado mientras "Sumar análisis con IA" esté tildado y el proveedor elegido tenga `!listo` (cubierto en Tasks 2 y 4).

---

### Task 1: Módulo `secretos.py` (DPAPI + doble sobre PBKDF2 + `BovedaIA`)

**Files:**
- Create: `codigo/inversor/secretos.py`
- Create: `codigo/tests/test_secretos.py`

**Interfaces:**
- Consumes: `comun.DATOS` (`Path` en [comun.py](file:///d:/trading/codigo/inversor/comun.py))
- Produces:
  - Excepciones: `ErrorSecretos(Exception)`, `ClaveIncorrecta(ErrorSecretos)`, `BovedaBloqueada(ErrorSecretos)`
  - Constantes: `ITERACIONES = 310_000`, `MIN_CONTRASENA = 4`
  - Funciones: `disponible() -> bool`, `normalizar_respuesta(texto: str) -> str`, `proteger_dpapi(datos: bytes, entropia: bytes | None = None) -> bytes`, `desproteger_dpapi(blob: bytes, entropia: bytes | None = None) -> bytes`
  - Clase `Boveda(nombre="ia", carpeta=None, proteger=None, desproteger=None, iteraciones=ITERACIONES)`:
    - `disponible() -> bool`, `existe() -> bool`, `desbloqueada() -> bool`
    - `estado() -> dict` (`{"existe": bool, "desbloqueada": bool, "disponible": bool, "tiene_recuperacion": bool}`)
    - `crear(datos: dict[str, str], contrasena: str, preguntas: list[str], respuestas: list[str]) -> None`
    - `desbloquear(contrasena: str) -> dict[str, str]`
    - `preguntas() -> list[str]`
    - `recuperar(respuestas: list[str], nueva_contrasena: str) -> dict[str, str]`
    - `obtener() -> dict[str, str]` (devuelve copia del dict en RAM o `{}` si bloqueada)
    - `actualizar(datos: dict[str, str]) -> None` (requiere desbloqueada; re-cifra solo `datos` con `llave_boveda`)
    - `bloquear() -> None`
    - `borrar() -> None`
  - Instancia global: `BOVEDA_IA = Boveda("ia")`

- [ ] **Step 1: Escribir pruebas unitarias en `codigo/tests/test_secretos.py`**

Cubrir con un cifrador simulado inyectable (XOR/HMAC determinista dependiente de `entropia` para que falle si `entropia` no coincide) y carpeta temporal:
- `test_crear_bloquear_y_desbloquear_con_contrasena`: crea bóveda con `{"openai": "sk-1"}`, verifica que ni `"sk-1"`, ni la contraseña, ni las preguntas ni las respuestas aparezcan en el archivo en disco; bloquea; falla `desbloquear("otra")` con `ClaveIncorrecta`; desbloquea con contraseña correcta y recupera `{"openai": "sk-1"}`.
- `test_recuperacion_con_dos_preguntas_y_normalizacion`: bloquea bóveda, lee `preguntas()` (devuelve las 2 preguntas), falla si una respuesta está mal (`ClaveIncorrecta`), recupera con mayúsculas/espacios extra y nueva contraseña, verifica que la vieja ya no sirve, la nueva sí, y las API keys siguen intactas.
- `test_actualizar_conserva_sobres_y_preguntas`: desbloqueada agrega `"gemini"`, vuelve a bloquear y verifica que tanto la contraseña como las 2 preguntas siguen abriendo y devuelven ambas claves.
- `test_validaciones_de_alta_y_archivo_corrupto`: rechaza contraseña < 4 chars, preguntas vacías, respuestas vacías; si `ia.bin` contiene basura/JSON truncado, `desbloquear` y `preguntas` lanzan `ErrorSecretos` limpio y `borrar()` limpia el archivo; si `proteger` falla a mitad no deja `.tmp`.
- `test_dpapi_real_en_windows`: en `sys.platform == "win32"`, ida y vuelta real de `proteger_dpapi`/`desproteger_dpapi` con y sin `entropia`, y falla al cambiar un byte de `entropia`.

- [ ] **Step 2: Ejecutar las pruebas y confirmar que fallan**

Run: `python -m unittest discover -s tests -t . -p test_secretos.py` (desde `codigo/`)
Expected: FAIL (`ModuleNotFoundError: No module named 'inversor.secretos'`).

- [ ] **Step 3: Implementar `codigo/inversor/secretos.py`**

Implementar:
- `DATA_BLOB` con `ctypes.Structure`, `CryptProtectData` / `CryptUnprotectData` de `ctypes.windll.crypt32` con `CRYPTPROTECT_UI_FORBIDDEN = 0x01` y liberación con `ctypes.windll.kernel32.LocalFree`.
- Derivación PBKDF2-SHA256 (`hashlib.pbkdf2_hmac("sha256", prefijo + texto.encode("utf-8"), sal, iteraciones, dklen=32)`), sal aleatoria de 16 bytes (`os.urandom(16)`), `llave_boveda = os.urandom(32)`.
- Escritura atómica en `carpeta / f"{nombre}.bin"` pasando por `.tmp` y eliminando `.tmp` en `except`.
- `Boveda` protegida con `threading.Lock`, resolviendo `carpeta` dinámicamente desde `comun.DATOS / "secretos"` cuando `carpeta is None` (para respetar los `mock.patch.object(comun, "DATOS", ...)` en tests).

- [ ] **Step 4: Ejecutar pruebas de `test_secretos.py`**

Run: `python -m unittest discover -s tests -t . -p test_secretos.py -v` (desde `codigo/`)
Expected: PASS en todas las pruebas (incluida DPAPI real en Windows).

- [ ] **Step 5: Commit**

```powershell
git add codigo/inversor/secretos.py codigo/tests/test_secretos.py
git commit -m "Agrega bóveda DPAPI con contraseña y recuperación por preguntas"
```

---

### Task 2: Integración en `proveedores.py` (bóveda + prueba gratuita `/models` + fix Claude)

**Files:**
- Modify: `codigo/inversor/proveedores.py:260-311`
- Modify: `codigo/tests/test_proveedores.py`

**Interfaces:**
- Consumes: `secretos.BOVEDA_IA` (de Task 1)
- Produces:
  - `proveedores.probar(nombre: str, clave: str, ia: dict, abrir=None) -> dict` → devuelve `{"ok": True, "aviso": str}` o lanza `ErrorIA` (sin filtrar la clave).
  - `proveedores.estado(ia: dict) -> dict` → devuelve:
    ```python
    {
        "proveedor": str,
        "boveda": {"existe": bool, "desbloqueada": bool, "disponible": bool, "tiene_recuperacion": bool},
        "opciones": [
            {"id": str, "nombre": str, "modelo": str, "listo": bool, "aviso": str, "origen": "guardada" | "entorno" | None}
        ],
    }
    ```
  - `proveedores.clave_activa(nombre: str) -> str | None` (bóveda desbloqueada primero, luego variable de entorno).

- [ ] **Step 1: Agregar pruebas en `codigo/tests/test_proveedores.py`**

Agregar una clase `PruebaConexionYBoveda(unittest.TestCase)` (y actualizar `Eleccion` si corresponde) cubriendo:
- `test_probar_openai_gemini_y_claude_sin_filtrar_clave`: simula `urlopen` devolviendo listas de modelos (`{"data": [{"id": ...}]}`, `{"models": [{"name": "models/..."}]}`); verifica URLs (`/v1/models`, `/v1beta/models`), cabeceras en `unredirected_hdrs` (incluyendo `anthropic-version: 2023-06-01` para Claude), y que cuando el modelo configurado no está en la lista devuelve `ok: True` con aviso claro.
- `test_probar_rechaza_401_y_sanea_errores_con_clave`: simula `HTTPError` 401 y 500 que repiten la clave en el cuerpo; verifica `ErrorIA` sin la clave.
- `test_claude_usa_clave_explicita_y_sin_clave_no_figura_listo`: sin `ANTHROPIC_API_KEY` ni bóveda, `estado()` marca `claude` con `listo=False` y `origen=None`; con clave en bóveda (o env), `crear("claude")` pasa `api_key=clave` a `anthropic.Anthropic(api_key=clave)`. Si falta el paquete `anthropic` pero hay clave en bóveda, `estado()` deja `listo=False` con aviso de instalar `anthropic` y `probar("claude", clave)` igualmente valida la clave avisando que falta el paquete.
- `test_boveda_tiene_prioridad_sobre_entorno_y_no_filtra_en_estado`: con clave distinta en bóveda y env, `clave_activa()` devuelve la de bóveda, `estado()` reporta `origen="guardada"`, incluye `boveda`, y nunca contiene la clave.

- [ ] **Step 2: Ejecutar pruebas y confirmar que fallan**

Run: `python -m unittest discover -s tests -t . -p test_proveedores.py` (desde `codigo/`)
Expected: FAIL (`AttributeError: module 'inversor.proveedores' has no attribute 'probar'`).

- [ ] **Step 3: Actualizar `codigo/inversor/proveedores.py`**

- Agregar `_clave_entorno(clase)` y `clave_activa(nombre)` (mira `secretos.BOVEDA_IA.obtener().get(nombre)` primero, luego `_clave_entorno`).
- En `crear(nombre, cliente=None)`: para `claude`, exigir `clave = clave_activa("claude")` (lanzar `ErrorIA` claro si falta) y construir `Claude(anthropic.Anthropic(api_key=clave))`. Para `openai`/`gemini`, usar `clave_activa(nombre)`.
- Agregar `_pedir_get(url, cabeceras, abrir=None)` (timeout 15 s, `add_unredirected_header`, manejo de `401`/`403`/red con `_limpio`) y `probar(nombre, clave, ia, abrir=None)`:
  - `openai`: `GET https://api.openai.com/v1/models` (`Authorization: Bearer {clave}`), extrae `m["id"]` de `r.get("data")`.
  - `gemini`: `GET https://generativelanguage.googleapis.com/v1beta/models` (`x-goog-api-key: {clave}`), extrae `m["name"].removeprefix("models/")` de `r.get("models")`.
  - `claude`: `GET https://api.anthropic.com/v1/models` (`x-api-key: {clave}`, `anthropic-version: 2023-06-01`), extrae `m["id"]` de `r.get("data")`.
- Actualizar `estado(ia)` para incluir `boveda: secretos.BOVEDA_IA.estado()` y `origen` por proveedor (`"guardada"`, `"entorno"` o `None`), con avisos claros cuando la bóveda está bloqueada o falta clave / paquete `anthropic`.

- [ ] **Step 4: Ejecutar pruebas de `test_proveedores.py` y `test_agentes.py`**

Run: `python -m unittest discover -s tests -t . -p "test_proveedores.py" -v` (desde `codigo/`)
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add codigo/inversor/proveedores.py codigo/tests/test_proveedores.py
git commit -m "Integra bóveda y prueba de conexión gratuita en proveedores de IA"
```

---

### Task 3: Endpoints en `servidor.py` (`/api/ia/*`)

**Files:**
- Modify: `codigo/inversor/servidor.py:160-260`
- Modify: `codigo/tests/test_sistema.py`

**Interfaces:**
- Consumes: `secretos.BOVEDA_IA`, `secretos.ClaveIncorrecta`, `secretos.ErrorSecretos`, `proveedores.estado`, `proveedores.probar`, `proveedores.clave_activa`, `proveedores.CLASES`
- Produces (todos los `POST` exigen `X-Inversor`, origen local y JSON):
  - `GET /api/ia` → `200` `proveedores.estado(comun.perfil()["ia"])`
  - `GET /api/ia/preguntas` → `200 {"preguntas": [p1, p2]}` o `404`/`400`
  - `POST /api/ia/desbloquear` (`{"contrasena": str}`) → `200 {"ok": True, "ia": ...}` o `401 {"ok": False, "error": str}`
  - `POST /api/ia/recuperar` (`{"respuestas": [str, str], "nueva_contrasena": str}`) → `200 {"ok": True, "ia": ...}` o `401`/`400`
  - `POST /api/ia/probar` (`{"proveedor": str, "clave"?: str, "contrasena"?: str, "preguntas"?: [str, str], "respuestas"?: [str, str]}`) → `200 {"ok": True, "aviso": str, "ia": ...}` o `400 {"ok": False, "error": str}`
  - `POST /api/ia/borrar` (`{"proveedor": str}` o `{"todas": True}`) → `200 {"ok": True, "ia": ...}` o `400`/`409`

- [ ] **Step 1: Agregar pruebas de integración HTTP en `codigo/tests/test_sistema.py`**

Agregar tests en `Sistema` (parcheando `secretos.BOVEDA_IA` con una bóveda en la carpeta temporal del test y `proveedores.probar` simulado):
- `test_endpoints_ia_exigen_token`: `POST /api/ia/probar`, `/api/ia/desbloquear`, `/api/ia/recuperar`, `/api/ia/borrar` devuelven `403` sin `X-Inversor`.
- `test_flujo_completo_claves_ia_desbloqueo_y_recuperacion`:
  1. `POST /api/ia/probar` sin clave o con contraseña < 4 chars → `400` y no crea archivo.
  2. `POST /api/ia/probar` cuando `proveedores.probar` falla con `ErrorIA` → `400` y no guarda nada.
  3. `POST /api/ia/probar` válido (OpenAI + contraseña + 2 preguntas/respuestas) → `200`, `ia.opciones` marca OpenAI `listo=True, origen="guardada"`, ninguna clave/contraseña/respuesta aparece en la respuesta ni en `GET /api/ia` ni en `GET /api/estado`.
  4. Bloquear bóveda → `GET /api/ia` muestra `boveda.existe=True, boveda.desbloqueada=False`; `POST /api/ia/desbloquear` con mala contraseña → `401`; `GET /api/ia/preguntas` devuelve las 2 preguntas; `POST /api/ia/recuperar` con respuestas mal → `401`; `POST /api/ia/recuperar` con respuestas bien + nueva contraseña → `200` y OpenAI vuelve `listo=True`.
  5. `POST /api/ia/borrar {"proveedor": "openai"}` quita solo OpenAI; `POST /api/ia/borrar {"todas": true}` borra el archivo completo (también funciona si `ia.bin` estaba corrupto).

- [ ] **Step 2: Ejecutar `test_sistema.py` y confirmar que las nuevas pruebas fallan**

Run: `python -m unittest discover -s tests -t . -p test_sistema.py` (desde `codigo/`)
Expected: FAIL (`404` en `/api/ia/probar` y `/api/ia/preguntas`).

- [ ] **Step 3: Implementar los endpoints en `codigo/inversor/servidor.py`**

Agregar helpers limpios (`_probar_ia(pedido)`, `_desbloquear_ia(pedido)`, `_recuperar_ia(pedido)`, `_borrar_ia(pedido)`) y rutearlos en `do_GET` y `do_POST`:
- Validar `isinstance(pedido, dict)` antes de leer campos en todos los `POST` (subir el chequeo al inicio del bloque `POST` para evitar `AttributeError` con JSON no-objeto).
- En `_probar_ia`:
  - Validar `proveedor in proveedores.CLASES`.
  - Si `clave` viene vacía: usar `proveedores.clave_activa(proveedor)` (si no hay, `400 "Ingresa tu clave de API."`), llamar `proveedores.probar(...)` y devolver `200 {"ok": True, "aviso": r["aviso"], "ia": proveedores.estado(...)}`.
  - Si viene `clave` nueva: validar primero los requisitos de bóveda (si `BOVEDA_IA.disponible()`: si existe y está bloqueada → `409 "Desbloquea tus claves guardadas antes de agregar una nueva."`; si no existe → validar `contrasena`, `preguntas` y `respuestas` antes de llamar a la red para no gastar una petición inútil), luego llamar `proveedores.probar(...)`, y solo si pasa guardar vía `crear(...)` o `actualizar(...)` y devolver `200 {"ok": True, "aviso": r["aviso"], "ia": ...}`.
- Capturar `secretos.ClaveIncorrecta` → `401`, `secretos.BovedaBloqueada` → `409`, `proveedores.ErrorIA` / `secretos.ErrorSecretos` → `400`.

- [ ] **Step 4: Ejecutar `test_sistema.py`**

Run: `python -m unittest discover -s tests -t . -p test_sistema.py -v` (desde `codigo/`)
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add codigo/inversor/servidor.py codigo/tests/test_sistema.py
git commit -m "Agrega endpoints locales para probar, desbloquear y recuperar claves de IA"
```

---

### Task 4: Interfaz en el diálogo **Actualizar informe** (`index.html`, `estilo.css`, `app.js`)

**Files:**
- Modify: `software/web/index.html:43-65`
- Modify: `software/web/estilo.css:151-162`
- Modify: `software/web/app.js:543-620`

**Interfaces:**
- Consumes: `GET /api/ia`, `GET /api/ia/preguntas`, `POST /api/ia/desbloquear`, `POST /api/ia/recuperar`, `POST /api/ia/probar`, `POST /api/ia/borrar` (de Task 3)
- Produces: Interfaz interactiva dentro de `#dialogo` con:
  - Selector `#op-proveedor`
  - Bloque dinámico `#ia-panel` (renderizado en JS con `esc()`, inputs `type="password"` y `autocomplete="off"`):
    - Estado bloqueado: desbloquear con contraseña/PIN + enlace *"Olvidé mi contraseña"* → vista de recuperación con las 2 preguntas + nueva contraseña + botón de reinicio total con confirmación.
    - Estado sin clave / cambiando: input de API key + (si primera vez sin bóveda) campos de contraseña/PIN + 2 preguntas (texto) + 2 respuestas (`password`) + botón **Probar conexión**.
    - Estado listo/conectado: indicador verde **`✓ Conectado`** (o `✓ Clave guardada` / `✓ Variable de entorno`) + acciones discretas **Probar**, **Cambiar**, **Quitar**.
  - Botón `#op-generar` (`value="ok"`) deshabilitado automáticamente cuando `#op-ia` está tildado y la opción elegida tiene `!listo`.

- [ ] **Step 1: Actualizar `software/web/index.html` y `software/web/estilo.css`**

- En [index.html](file:///d:/trading/software/web/index.html#L43-L64):
  - Agregar `id="ia-panel"` dentro de `#eleccion-ia` y `id="op-generar"` en el botón `Generar`.
  - Mantener `<script>` externos únicamente (sin inline scripts, preservando `test_el_html_no_tiene_scripts_adentro`).
- En [estilo.css](file:///d:/trading/software/web/estilo.css#L151-L162):
  - Estilos para `input[type="password"], input[type="text"]` dentro del diálogo, `.ia-caja`, `.ia-fila`, `.ia-ok` (color `var(--bueno)` con tilde `✓`), `.ia-acciones` (botones discretos), `.ia-boveda` (bloque de contraseña + 2 preguntas) y `.boton:disabled`.
  - Ajustar `dialog` a `max-height: 90vh; overflow: auto;` para que en pantallas chicas con las 2 preguntas siempre scrollee cómodo sin cortarse.

- [ ] **Step 2: Implementar la lógica en `software/web/app.js`**

- Guardar estado de UI del modal en un objeto local `estadoIA` (sin guardar nunca claves ni contraseñas en `localStorage`; limpiar valores del DOM inmediatamente tras éxito y al cerrar el diálogo).
- Al abrir `#dialogo`, llamar `GET /api/ia`, poblar `#op-proveedor`, resetear modos temporales (`editando`, `recuperando`, `verificado`, `mensaje`), y renderizar `#ia-panel`.
- Al cambiar `#op-proveedor`, limpiar `verificado`/`editando`/`mensaje` y re-renderizar.
- Conectar botones dentro de `#ia-panel`:
  - **Probar conexión**: `POST /api/ia/probar` → estado `"Probando…"`, si `ok`: muestra `✓ Conectado` en verde (+ aviso si lo hay), refresca `estadoIA` con `r.ia`, limpia inputs, actualiza `#op-proveedor` y habilita `#op-generar`. Si falla: muestra error en rojo (`var(--malo)`) sin cerrar el diálogo.
  - **Desbloquear**: `POST /api/ia/desbloquear` → refresca `estadoIA` y muestra estado listo.
  - **Olvidé mi contraseña**: `GET /api/ia/preguntas` → muestra las 2 preguntas escapadas con `esc()` + 2 campos respuesta + nueva contraseña + **Recuperar acceso** (`POST /api/ia/recuperar`).
  - **Borrar claves guardadas** (con `confirm()`): `POST /api/ia/borrar {"todas": true}` → vuelve al alta inicial.
  - **Cambiar / Quitar / Probar**: acciones sobre el proveedor seleccionado.
- Asegurar que presionar `Enter` dentro de los inputs de clave/contraseña dispare el botón de prueba/desbloqueo en vez de enviar el `<form method="dialog">` y cerrar el diálogo.

- [ ] **Step 3: Verificar sintaxis JS y toda la suite de pruebas**

Run:
- `node --check software/web/app.js`
- `node software/web/pruebas/motor.prueba.js`
- `python -m unittest discover -s tests -t .` (desde `codigo/`)

Expected: `0` errores de sintaxis JS, 7/7 pruebas JS y 100% de pruebas Python pasando.

- [ ] **Step 4: Verificación visual en navegador (claro, oscuro, celular)**

Usar el flujo visual sobre el servidor local temporal para comprobar el diálogo **Actualizar informe** en los estados: alta inicial (con 2 preguntas), conectado con `✓` verde, bloqueado (desbloquear) y recuperación (2 preguntas).

- [ ] **Step 5: Actualizar documentación breve y hacer commit**

Actualizar [instrucciones/08_como_quedo_construido.md](file:///d:/trading/instrucciones/08_como_quedo_construido.md) (sección IA) y [ESTADO.md](file:///d:/trading/ESTADO.md) reflejando la carga/prueba de claves con DPAPI + preguntas de recuperación.

```powershell
git add software/web/index.html software/web/estilo.css software/web/app.js instrucciones/08_como_quedo_construido.md ESTADO.md
git commit -m "Permite cargar, probar y proteger claves de IA desde el panel"
```
