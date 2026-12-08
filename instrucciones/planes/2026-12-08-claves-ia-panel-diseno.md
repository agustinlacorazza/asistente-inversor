# Diseño: carga, prueba y protección de claves de IA desde el panel

**Fecha:** 08/12/2026 · **Alcance:** cambio chico/mediano (solo biblioteca estándar).

## Intención y motivo
Inversor ya tiene adaptadores reales para Claude, OpenAI y Gemini (`proveedores.py`), pero exige definir variables de entorno y reiniciar la app. El usuario quiere elegir el proveedor en el diálogo **Actualizar informe**, ingresar su API key, probar la conexión, ver un **tilde verde (`✓`)** y seguir a **Generar**, protegiendo las claves en disco frente a un malware (infostealer) corriendo bajo su mismo usuario de Windows, y contando con **2 preguntas de seguridad escritas y respondidas por el usuario** al configurar por primera vez para poder recuperar el acceso a la bóveda si olvida su contraseña/PIN.

## Objetivos, no-objetivos y anti-objetivos
- **Objetivos:**
  - Seleccionar proveedor (`claude`, `openai`, `gemini`), ingresar/cambiar/quitar su API key desde **Actualizar informe**.
  - Probar la conexión contra la API real **sin gastar tokens** (`GET` al endpoint de modelos) y mostrar `✓ Conectado` en verde o el error en rojo.
  - Guardar las claves cifradas en `software/datos/secretos/ia.bin` con **doble sobre DPAPI + PBKDF2-SHA256**:
    - Una llave interna aleatoria de 32 bytes (`llave_boveda`) cifra el diccionario de API keys con DPAPI.
    - Sobre 1: `llave_boveda` envuelta con DPAPI + entropía PBKDF2 de la **contraseña/PIN**.
    - Sobre 2: `llave_boveda` envuelta con DPAPI + entropía PBKDF2 de las **2 respuestas de seguridad** (normalizadas); los textos de las 2 preguntas también se guardan cifrados con DPAPI en `ia.bin`, y las respuestas nunca se guardan.
  - Permitir **recuperar la llave de la bóveda** respondiendo correctamente ambas preguntas y definiendo una nueva contraseña/PIN, conservando todas las API keys guardadas (y mantener el borrado total como último recurso).
  - Corregir **Claude** para pasar `api_key=clave` al cliente y no marcarlo como "listo" cuando falta clave.
- **No-objetivos:**
  - Autenticación con Google / sincronización en la nube.
  - Selector de modelos personalizados desde la UI (siguen en el perfil).
  - Credenciales de PPI (aunque `secretos.py` queda listo para reutilizarlo en v2).
- **Anti-objetivos:**
  - Nunca devolver API keys (ni fragmentos), la contraseña ni las respuestas al navegador, `localStorage`, informes, SQLite ni logs.
  - No guardar la contraseña ni las respuestas en disco (ni siquiera cifradas: solo derivan entropía).
  - No permitir lanzar **Generar** con IA tildada si el proveedor elegido no está listo.
  - No hacer llamadas reales a APIs desde pruebas unitarias ni al abrir el diálogo.

## Restricciones
- Python 3.10+ solo biblioteca estándar (`ctypes` + `crypt32.dll` + `hashlib.pbkdf2_hmac` + `os.urandom`). Fuera de Windows, no guarda en disco y cae a variables de entorno.
- Frontend vanilla HTML/CSS/JS en `software/web/`, todo texto escapado (`esc`), inputs `type="password"` y `autocomplete="off"`.
- Todos los `POST` exigen `X-Inversor`, origen local y `application/json`.
- Pruebas 100% offline con cifrado inyectable y `INVERSOR_DATOS` temporal.

## Enfoques considerados
1. **Doble sobre DPAPI + contraseña/PIN + 2 preguntas de recuperación + prueba gratuita `/models` (elegido):**
   Combina cifrado por usuario de Windows con una contraseña que nunca toca el disco y recuperación criptográfica sin guardar respuestas ni contraseñas. Frena copias/backups/git e infostealers que escanean el disco con permisos del usuario.
2. **Solo en memoria (sin disco):** cero huella en reposo, pero obliga a re-pegar las API keys en cada reinicio.
3. **DPAPI sin contraseña:** cómodo, pero vulnerable a un infostealer en la misma sesión de Windows.
4. *(Descartados)* Login con Google (no protege frente a malware local y exige OAuth/internet) y texto plano.

## Diseño acordado

### 1. `codigo/inversor/secretos.py`
- Primitivas DPAPI en Windows: `CryptProtectData` / `CryptUnprotectData` (`crypt32.dll` vía `ctypes`, `CRYPTPROTECT_UI_FORBIDDEN`, liberación con `LocalFree`), con funciones inyectables para pruebas.
- Derivación de entropía: `hashlib.pbkdf2_hmac("sha256", prefijo + texto.encode("utf-8"), sal, 310_000, dklen=32)` con sal aleatoria de 16 bytes por sobre.
- Normalización de respuestas: `re.sub(r"\s+", " ", texto.strip()).casefold()` (evita bloqueos por mayúsculas o espacios de más).
- Formato de `software/datos/secretos/ia.bin` (JSON con escritura atómica `.tmp` → `replace`, borrando `.tmp` si falla):
  - `v`: `1`, `iteraciones`: `310000`
  - `sobre_clave`: `{sal, datos}` → `llave_boveda` (32 B) cifrada con DPAPI + entropía de la contraseña/PIN.
  - `preguntas`: base64 de `CryptProtectData(json([p1, p2]), ENTROPIA_APP)` → los textos de las 2 preguntas cifrados en disco, legibles solo por la app en la sesión de Windows para mostrarlos al recuperar.
  - `sobre_recuperacion`: `{sal, datos}` → `llave_boveda` (32 B) cifrada con DPAPI + entropía derivada de `resp1 + "\0" + resp2` normalizadas.
  - `datos`: base64 de `CryptProtectData(json(claves_ia), llave_boveda)`.
- **Bóveda en memoria (`BovedaIA` con `threading.Lock`):**
  - `estado()` → `{existe, desbloqueada, disponible, tiene_recuperacion}`.
  - `crear(datos, contrasena, preguntas, respuestas)` (valida contraseña >= 4 chars, 2 preguntas no vacías y 2 respuestas no vacías).
  - `desbloquear(contrasena)` → descifra `sobre_clave` → `llave_boveda` → `datos`, guarda `llave_boveda` y `datos` en RAM (nunca guarda la contraseña en RAM más allá del paso de creación/cambio).
  - `preguntas()` → descifra y devuelve `[p1, p2]` cuando existe bóveda con recuperación.
  - `recuperar(respuestas, nueva_contrasena)` → descifra `sobre_recuperacion` → `llave_boveda` → verifica descifrando `datos` → re-envuelve `sobre_clave` con nueva sal y `nueva_contrasena`, mantiene `sobre_recuperacion` intacto y deja la bóveda desbloqueada en RAM.
  - `actualizar(datos)` → estando desbloqueada, re-cifra solo `datos` con `llave_boveda` conservando `sobre_clave`, `preguntas` y `sobre_recuperacion`.
  - `borrar()` → borra `ia.bin` y limpia RAM.

### 2. `codigo/inversor/proveedores.py`
- **Resolución de clave (`_clave`):** 1) bóveda en RAM (si está desbloqueada), 2) variable de entorno (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`/`GOOGLE_API_KEY`).
- **Claude:** pasa `api_key=clave` a `anthropic.Anthropic(api_key=clave)`; en `estado()` solo es `listo: True` si está instalado `anthropic` **y** hay clave disponible.
- **Prueba gratuita (`probar(nombre, clave, ia, abrir=...)`):** `GET` (timeout 15 s, `add_unredirected_header`, errores saneados con `_limpio`) a `/v1/models` (OpenAI, Claude) o `/v1beta/models` (Gemini). Devuelve `{ok: True, aviso: ...}` (avisa si el modelo configurado no apareció en la lista o si falta el paquete `anthropic` para Claude).
- **`estado(ia)`:** devuelve `proveedor`, `boveda: {existe, desbloqueada, disponible, tiene_recuperacion}` y `opciones` (por proveedor: `id`, `nombre`, `modelo`, `listo`, `aviso`, `origen: "guardada" | "entorno" | null`). Nunca devuelve claves ni fragmentos.

### 3. `codigo/inversor/servidor.py`
- `GET /api/ia`: devuelve `proveedores.estado(comun.perfil()["ia"])`.
- `GET /api/ia/preguntas`: devuelve `{"preguntas": [p1, p2]}` si la bóveda tiene recuperación (o `404` si no existe).
- `POST /api/ia/desbloquear`: `{"contrasena": "..."}` → `200 {"ok": true, "ia": ...}` o `401 {"ok": false, "error": "..."}`.
- `POST /api/ia/recuperar`: `{"respuestas": [r1, r2], "nueva_contrasena": "..."}` → `200 {"ok": true, "ia": ...}` o `401`/`400`.
- `POST /api/ia/probar`: `{"proveedor": "...", "clave": "...", "contrasena": "...", "preguntas": [p1, p2], "respuestas": [r1, r2]}`.
  - Si `clave` viene vacía y ya hay clave activa, prueba la existente.
  - Si viene `clave` nueva: prueba primero contra la API real; solo si responde OK guarda en bóveda (creándola con `contrasena` + 2 preguntas/respuestas si es la primera vez, o actualizando si ya está desbloqueada).
- `POST /api/ia/borrar`: `{"proveedor": "..."}` (quita esa clave estando desbloqueada) o `{"todas": true}` (borra `ia.bin` completo).

### 4. Interfaz (`software/web/index.html`, `estilo.css`, `app.js`)
Dentro de `#eleccion-ia` en el diálogo **Actualizar informe**:
- **Si existe bóveda y está bloqueada:**
  - Vista **Desbloquear**: campo contraseña/PIN + botón **Desbloquear** + enlace *"Olvidé mi contraseña"*.
  - Vista **Recuperar** (al tocar el enlace): muestra las 2 preguntas cifradas del usuario, 2 campos de respuesta (`type="password"`), campo **Nueva contraseña / PIN** y botón **Recuperar acceso** (+ enlace de último recurso *"Borrar todas las claves guardadas"* con confirmación).
- **Primera vez (sin bóveda) al ingresar la primera API key:**
  - Selector **IA a usar** + campo **Clave de API** + sección compacta **"Protegé tus claves en esta PC"**:
    - Contraseña o PIN (mín. 4 caracteres)
    - Pregunta de seguridad 1 (escrita por el usuario) + Respuesta 1 (`type="password"`)
    - Pregunta de seguridad 2 (escrita por el usuario) + Respuesta 2 (`type="password"`)
  - Botón **Probar conexión** → al conectar, muestra **`✓ Conectado · clave guardada`** en verde, limpia todos los campos sensibles y habilita **Generar**.
- **Cuando ya está desbloqueada:**
  - Elegís proveedor: si tiene clave muestra `✓ Clave guardada` (o `✓ Variable de entorno`) con **Probar**, **Cambiar**, **Quitar**; si no tiene clave, solo pide la nueva **Clave de API** + **Probar conexión** (ya no vuelve a pedir contraseña ni preguntas).
- **Generar** queda deshabilitado mientras "Sumar análisis con IA" esté tildado y el proveedor elegido tenga `!listo`.

## Qué queda a criterio de la implementación
- Redacción exacta de mensajes y estilos finos en claro/oscuro/celular.
- Pruebas unitarias en `test_secretos.py`, `test_proveedores.py` y `test_sistema.py` (incluyendo fugas de secretos, recuperación correcta/incorrecta y cambio de contraseña).
