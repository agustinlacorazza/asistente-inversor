# 09 · Seguridad

## 1. Qué se protege

| Activo | Por qué importa |
|---|---|
| Claves de API de IA | Se pueden usar para gastar a nombre de la persona |
| Claves del broker (PPI) | Permiten operar con su dinero |
| Órdenes | Un error o un ataque mueve dinero real |
| Datos financieros personales (aporte, tenencias, perfil) | Privacidad |
| Integridad de las recomendaciones | Un dato envenenado o una IA manipulada pueden empujar una mala decisión |
| Historia (corridas, planes, auditoría) | Es la memoria del sistema y la base del seguimiento |

## 2. Quién podría atacar y por dónde

| Actor | Vía | ¿En alcance? |
|---|---|---|
| Una página web maliciosa abierta en el navegador de la persona | Pedidos a `127.0.0.1` (CSRF), revinculación de DNS | Sí |
| Otro usuario de Windows en la misma computadora | Conexión al puerto local | Sí |
| Una fuente de datos comprometida o con errores | Precios o tasas falsos | Sí (se limita el daño) |
| Contenido web leído por la IA | Inyección de instrucciones | Sí |
| Una dependencia comprometida | Código malicioso al instalar o ejecutar | Sí (se reduce el riesgo) |
| Programa malicioso que ya corre con el usuario de Windows | Todo | No (fuera de alcance: puede leer lo mismo que la persona). Se reduce lo que encuentra: secretos fuera de archivos, registro sin secretos |
| Acceso físico con la sesión abierta | Usar la app | Parcial: el PIN protege las órdenes reales |

## 3. Supuestos y límites de confianza

- La computadora y la sesión de Windows de la persona son de confianza.
- Todo lo que llega de internet (fuentes, IA, broker) es no confiable hasta validarse.
- La interfaz web corre en una vista web controlada por la app, pero se diseña como si fuera un navegador
  cualquiera (no se confía en que "nadie más puede llamar a la API").

## 4. Amenazas y controles (STRIDE)

| # | Amenaza | Control | Prueba |
|---|---|---|---|
| T1 | Una página externa llama a la API local (CSRF) | Cookie de sesión `SameSite=Strict`; cabecera obligatoria `X-Inversor: 1` en todo pedido a `/api` que no sea `GET` (fuerza verificación previa CORS, que nunca se aprueba; los `GET` no cambian nada y `EventSource` no puede mandar cabeceras); `Origin` debe ser el propio si viene; `Sec-Fetch-Site` debe ser `same-origin` o `none` | `tests/seguridad/test_csrf.py` |
| T2 | Revinculación de DNS (un dominio externo que apunta a 127.0.0.1) | `Host` debe ser exactamente `127.0.0.1:<puerto>`; cualquier otro → 403 | `test_host.py` |
| T3 | Otro usuario local se conecta al puerto | Sin cookie válida → 401; la cookie solo se obtiene canjeando el secreto de arranque de un solo uso que recibe la ventana | `test_sesion.py` |
| T4 | Robo de la cookie desde JavaScript | `HttpOnly`; sin XSS (T5) | `test_sesion.py` |
| T5 | XSS por texto de fuentes o de IA | React escapa; prohibido `dangerouslySetInnerHTML`/`innerHTML` (lint); CSP estricta con Trusted Types | lint + `test_cabeceras.py` + e2e con texto malicioso |
| T6 | Lectura de archivos fuera de la carpeta web | Resolución de ruta y verificación `is_relative_to`; nombres de archivos de informes validados | `test_estaticos.py` |
| T7 | Inyección SQL | Solo consultas parametrizadas; prohibido formatear SQL con valores (regla de ruff `S608`) | `test_repositorios.py` con valores maliciosos |
| T8 | Claves en el registro, en respuestas, en errores | Filtro de redacción por valor y por patrón; las respuestas de `/ia` nunca incluyen claves; mensajes de error limpios | `test_redaccion.py` (busca claves de ejemplo en registro y respuestas) |
| T9 | Inyección de instrucciones a la IA | `06_ia.md` §6 | `test_ia_inyeccion.py` |
| T10 | Fuga de datos personales a la IA o a fuentes | Minimización (`06` §5); agente de usuario genérico; URLs sin datos personales | `test_ia_minimizacion.py`, `test_http_cabeceras.py` |
| T11 | Datos envenenados de una fuente | Validación de esquema, rangos imposibles, controles cruzados, saltos señalados (`04` §7); límites duros acotan el daño; la persona aprueba | `test_calidad.py` |
| T12 | Orden no deseada, duplicada o enorme | `§8`: interruptor apagado, confirmación por orden, PIN en real, límites, idempotencia, sin reintento automático de envío | `test_ordenes.py` |
| T13 | Fuerza bruta del PIN | `scrypt`; espera creciente persistente (no se reinicia cerrando la app) | `test_pin.py` |
| T14 | Borrado o alteración de la historia | Disparadores de la base (`03` §7.2); auditoría encadenada con hash | `test_historia_protegida.py`, `test_auditoria.py` |
| T15 | Dependencia comprometida | §10 | `pip-audit`, `npm audit` en `verificar.ps1` |
| T16 | La vista web navega a un sitio externo dentro de la app | Navegación externa abre el navegador del sistema; la ventana solo muestra el origen propio | e2e |
| T17 | Denegación local (pedidos enormes, muchos SSE) | Límite de cuerpo 100 KB; máximo 5 conexiones SSE; tiempo máximo por pedido | `test_limites.py` |
| T18 | Pérdida de datos por corrupción | WAL, respaldos con verificación de integridad, copia antes de migrar y de restaurar | `test_respaldos.py` |
| T19 | Actualización alterada o desde un origen falso | Canal por defecto en una carpeta local del usuario (mismo límite de confianza que el código fuente); origen solo ruta local absoluta o `https://` (nunca `http://`), validado al guardar; Velopack verifica el hash de cada paquete contra el índice; canal remoto prohibido sin ADR y firma de código (`10` §12) | `test_origen_actualizaciones.py` |
| T20 | Una actualización rompe o pierde datos | Respaldo verificado antes de aplicar; nunca se aplica con un trabajo o una confirmación de orden en curso; migraciones con copia previa; protección de esquema (una versión vieja no abre una base nueva); nunca se pisa una versión publicada | `test_actualizaciones.py`, `scripts/probar_actualizacion.ps1` |
| T21 | Bajar a una versión vieja con fallas conocidas | La interfaz no ofrece bajar de versión; Velopack no baja de versión por sí solo; la protección de esquema impide abrir datos nuevos con un programa viejo | `test_esquema_futuro.py` |
| T22 | Restos de datos o claves tras desinstalar sin que la persona lo sepa | El manual y la bienvenida dicen qué queda; "Borrar mis datos y claves" borra datos y entradas del Administrador de credenciales, con confirmación escrita | `test_borrado_total.py` |
| T23 | El respaldo de IA manda datos a un proveedor que la persona no eligió, o gasta sin querer | El respaldo solo usa proveedores activos en el orden que configuró la persona; un pago solo entra desde un gratuito con `respaldo_puede_gastar`; tope mensual común (`15` §5) | `test_pasarela_respaldo.py` |
| T24 | La dirección del modelo local apunta afuera (fuga de datos o pedidos a otro servidor) | `url_base` de `local` solo `127.0.0.1`, `::1` o `localhost`; OpenRouter solo `https://`; validado al guardar y al usar | `test_config_ia.py` |
| T25 | Comisiones alteradas para cambiar recomendaciones | Catálogo en git con fuente por valor; comisiones propias solo por la API con sesión, validadas (0% a 10%, mínimos ≥ 0) y de solo agregar, con auditoría | `test_comisiones.py` |
| T26 | Ejecutable modificado dentro de la carpeta del programa | Instalación por usuario: solo ese usuario de Windows puede escribirla, así que quien la modifique ya corre como la persona (fuera de alcance, §2); el programa nunca escribe en su carpeta; firma de código antes de distribuir | revisión de `10` §4 y §12 |

## 5. Servidor local

- Escucha solo en `127.0.0.1`, en un puerto libre elegido al arrancar (puerto 0).
- **Arranque de sesión:**
  1. El proceso genera un secreto de arranque (32 bytes, `secrets.token_urlsafe`), válido 60 s y una sola vez.
  2. La ventana abre `http://127.0.0.1:<puerto>/#k=<secreto>` (el fragmento no viaja al servidor ni queda en
     registros).
  3. La interfaz manda `POST /api/v1/sesion {k}`; el servidor compara en tiempo constante, invalida el secreto y
     responde con `Set-Cookie: inversor_sesion_<puerto>=<32 bytes>; HttpOnly; SameSite=Strict; Path=/` (el
     puerto en el nombre, porque las cookies de `127.0.0.1` no se separan por puerto: `16` D-36).
  4. La interfaz borra el fragmento con `history.replaceState`.
  5. Si la página se recarga, la cookie sigue valiendo mientras viva el proceso.
- Todo `/api/v1/*` exige la cookie, salvo `GET /api/v1/salud` (devuelve solo nombre, versión y huella).
- **Las rutas de compatibilidad (`/api/*` sin `v1`) también exigen la cookie desde E6.** Hoy `GET /api/sesion`
  entrega el token a cualquier proceso local que mande la cabecera `Host` correcta, y `GET /api/ia/preguntas` y
  `GET /api/estado` responden sin token (`16` S-01 a S-03). En E6 la interfaz vieja canjea `#k=` por la cookie
  antes de cualquier otro pedido.
- `POST /api/v1/app/mostrar` y `POST /api/v1/app/cierre` (control entre instancias) exigen además el **token de
  control** guardado en `instancia.json` de la carpeta `local` (`10` §4, permisos solo del usuario). Las demás
  rutas de `/api/v1/app/` usan la sesión normal.
- **Cabeceras en todas las respuestas:**

```text
Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:;
  font-src 'self'; connect-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'self';
  frame-ancestors 'none'; object-src 'none'; require-trusted-types-for 'script'
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Resource-Policy: same-origin
Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=()
Cache-Control: no-store            (en /api; estáticos según 03 §9.4)
```

- **Trusted Types y estilos**: la política se aplica primero en modo informe (`Content-Security-Policy-Report-Only`
  con un punto local `POST /api/v1/csp` que registra las violaciones) durante las etapas E9 y E10; se pasa a obligatoria (E11)
  cuando la batería e2e corre sin violaciones. Si una librería necesita estilos en línea en atributos, se permite
  solo `style-src-attr 'unsafe-inline'` con un ADR; **nunca** `unsafe-inline` ni `unsafe-eval` en `script-src`.
- Errores sin trazas hacia afuera; con traza en el registro.
- Sin CORS: no se envían cabeceras `Access-Control-Allow-*` nunca.

## 6. Ventana (pywebview)

- `debug=False` siempre, salvo con la variable `INVERSOR_DEPURAR=1` (herramientas de desarrollo).
- Sin `js_api`: la interfaz no puede llamar funciones de Python directamente; todo pasa por la API con sus
  controles.
- Enlaces externos: se abren en el navegador del sistema (opción de pywebview para enlaces externos activada) y
  solo con `https:`.
- Carpeta de datos de la vista web en `vista/` de la carpeta `local` (`10` §4), nunca en la carpeta del
  programa.
- Menú contextual del navegador desactivado en producción (salvo en campos de texto, para copiar y pegar).

## 7. Secretos

### 7.1 Almacén

- `keyring` con el Administrador de credenciales de Windows. Servicio `Inversor`. Nombres:
  `ia.claude`, `ia.openai`, `ia.gemini`, `ia.openrouter`, `ppi.prueba.publica`, `ppi.prueba.privada`,
  `ppi.real.publica`, `ppi.real.privada`, `app.pin` (el **hash** del PIN, nunca el PIN).
- **Backend explícito**: `keyring.set_keyring(WinVaultKeyring())` al arrancar. Si la clase activa no es esa, la
  app no guarda ningún secreto y lo dice (nunca cae en un backend de texto plano). `--autoprueba` lo verifica
  (`16` D-38).
- Valores de 8 a 1.000 caracteres, sin espacios: el Administrador de credenciales tiene un tope de tamaño por
  valor (`16` S-09).
- Un secreto entra por la API una sola vez, se prueba, se guarda y no vuelve a salir. Lo único que se puede saber
  es si existe y de dónde vino.
- En memoria: se lee del almacén justo antes de usarlo y no se guarda en variables globales ni en caches.
- **Tokens de sesión del broker** (los que devuelve PPI al autenticarse): solo en memoria, nunca en el almacén,
  en la base ni en el registro. Ante un `401` se vuelve a autenticar una vez; un envío de orden nunca se
  reintenta.

### 7.2 Migración de la bóveda actual (`secretos/ia.bin` de la carpeta de datos)

En modo instalado, `ia.bin` llega con la importación de la bienvenida (`10` §11.2). Sigue sirviendo porque DPAPI
lo ató al mismo usuario de Windows.

1. Si existe `ia.bin`, la pantalla Sistema → IA muestra: "Tus claves están guardadas con el sistema anterior.
   Ingresá tu PIN para pasarlas al almacén de Windows."
2. Antes de pedir el PIN se comprueba que Windows todavía puede abrir el archivo (se descifran las preguntas, que
   solo dependen de DPAPI). Si no puede (por ejemplo, porque se restableció la contraseña de Windows), se dice
   eso y no se cuenta ningún intento fallido (`16` S-05).
3. Con el PIN (o con las 2 respuestas de recuperación) se descifra **sin reescribir** `ia.bin` (no se usa
   `recuperar()`, que cambia la contraseña: `16` S-04), se guardan las claves en `keyring` y se vuelven a leer
   para verificar. Si algo no coincide, se borra lo escrito en `keyring` y `ia.bin` queda intacto. Los fallos
   cuentan en `contadores_seguridad` con la misma espera que el PIN.
4. Si todo coincide, se pide confirmación (`BORRAR`) y se borra `ia.bin`. Si algo falla, no se borra nada.
5. Si la persona no recuerda ni el PIN ni las respuestas: "Borrar claves anteriores" (con confirmación) y volver
   a pegarlas (se generan de nuevo en la consola de cada proveedor).
6. Después de la migración, el código de la bóveda vieja queda solo para este paso; las preguntas de seguridad
   dejan de existir. La contraseña de la bóveda vieja **no** es el PIN de la aplicación (§7.3): solo sirve para
   migrar.

### 7.3 PIN de la aplicación

- Se pide solo para: activar el entorno real del broker, confirmar una orden real, cambiar límites de órdenes,
  borrar claves del broker. **Desactivar** las órdenes nunca pide PIN (el freno tiene que ser fácil).
- Mínimo 6 caracteres; `hashlib.scrypt(n=2**15, r=8, p=1)`, sal de 16 bytes; comparación en tiempo constante.
- Intentos fallidos: tras 5, espera de 30 s que se duplica en cada fallo siguiente hasta 15 min; el contador se
  guarda en la tabla `contadores_seguridad`, que ninguna ruta de la API escribe (no en `preferencias`, que se
  edita con `PUT /preferencias/{clave}`: `16` S-06). No se reinicia cerrando la app.
- Si se olvida: se borra el PIN junto con las claves del broker (requiere confirmar escribiendo "BORRAR"), se
  apagan las órdenes, se deshabilita el entorno real y hace falta otra orden completa en prueba antes de volver a
  habilitarlo (`16` S-07). Queda en la auditoría.

## 8. Órdenes al broker (E13)

### 8.1 Principios

1. **Apagado por defecto**: `ordenes.habilitadas = false`.
2. **Prueba primero**: el entorno real se habilita solo después de al menos una orden completa en el entorno de
   prueba, y lo habilita la persona con su PIN. El agente **nunca** habilita ni usa el entorno real.
3. **Una confirmación por orden.** No existe "enviar todas".
4. **Solo órdenes con precio límite.** Sin órdenes a mercado.
5. **Límites**: `max_por_orden_ars`, `max_por_dia_ars`, `max_ordenes_por_dia`, `desvio_precio_max_pct` (el precio
   límite no puede alejarse más de ese % del último precio con procedencia de hoy), horario de mercado según
   calendario y feriados.
6. **Idempotencia**: cada orden tiene un identificador propio (UUID) creado al previsualizar.
7. **Sin reintento automático del envío.** Si el envío no tiene respuesta clara, se consulta el estado por el
   identificador antes de cualquier otra acción.
8. **Auditoría** encadenada de cada paso.

### 8.2 Antes de construir

El agente DEBE leer la documentación oficial vigente de la API de PPI y de su entorno de prueba y escribir un ADR
con: autenticación, endpoints de cotización, previsualización (si existe), envío, consulta y cancelación de
órdenes, plazos de liquidación, si acepta un identificador propio de la orden, límites de uso y códigos de
error. Este protocolo define el **comportamiento**; los endpoints salen de esa documentación. Si algo de este
protocolo no se puede cumplir con la API real, se pregunta.

Alcance cerrado de la versión 3 (`16` §2.12): solo compras, solo con precio límite, solo liquidadas en pesos.
Casos borde obligatorios (previsualización que vence a los 120 s, transiciones atómicas, órdenes `desconocida`
sin identificador propio, cierre a lo seguro sin precio del día o sin calendario, límites fuera de
`preferencias`, direcciones de PPI fijas por entorno): `16` S-18 a S-24.

### 8.3 Estados

```text
borrador → previsualizada → confirmada → enviada → aceptada → ejecutada
                                  │           │          ├──→ parcial → ejecutada | cancelada
                                  │           │          └──→ cancelada | vencida
                                  │           └──→ rechazada
                                  └──→ descartada
desconocida  (envío sin respuesta clara; se resuelve consultando por el identificador)
```

Cada transición se guarda en `ordenes` (estado, actualizado, respuesta) y en `auditoria`.

### 8.4 Confirmación (interfaz)

Diálogo propio, sin atajos de teclado para confirmar:

```text
┌ Confirmar orden ──────────────────────────────────── [ PRUEBA ] ┐
│ Compra de AL30 (Bono en dólares, ley local)                     │
│ Cantidad: 120 nominales                                          │
│ Precio límite: $ 865,50 por nominal (último: $ 862,00 · 14:02)  │
│ Monto estimado: $ 103.860 · Comisión estimada: $ 519            │
│ Cuenta: Mi cuenta PPI (alias)                                    │
│                                                                  │
│ ☐ Revisé instrumento, cantidad y precio                          │
│ PIN: [______]   (solo en entorno real)                           │
│                                                                  │
│ Cada orden se envía solo cuando la confirmás. Revisá             │
│ instrumento, cantidad y precio antes de hacerlo.                 │
│                               [Cancelar]  [Enviar orden de compra]│
└──────────────────────────────────────────────────────────────────┘
```

- Insignia de entorno: "PRUEBA" (ámbar, ícono `flask-conical`) o "REAL" (rojo, ícono `triangle-alert`), con
  texto, nunca solo color.
- El botón de envío se habilita solo con la casilla marcada (y el PIN en real) y queda deshabilitado tras un clic.
- Después: aviso con el estado y enlace a la orden.

### 8.5 Pruebas

Adaptador simulado del broker que reproduce: aceptación, rechazo, ejecución parcial, demora, respuesta sin
cuerpo, error de red después de enviar (para probar `desconocida`), límite de uso. Pruebas de: límites, horario,
desvío de precio, idempotencia, PIN, interruptor, que no exista ningún camino de "enviar todas". Llamadas al
entorno de prueba real: solo con permiso escrito de la persona.

## 9. Registro sin secretos

- Filtro en el manejador raíz que reemplaza por `[oculto]`:
  - **por valor**: cada secreto leído del almacén se agrega a un conjunto en memoria y se reemplaza donde
    aparezca;
  - **por patrón**: `sk-ant-[A-Za-z0-9_\-]{20,}`, `sk-(proj-)?[A-Za-z0-9_\-]{20,}`, `sk-or-v1-[A-Za-z0-9]{20,}`,
    `AIza[0-9A-Za-z_\-]{35}`, `ya29\.[\w\-]+`, `Bearer\s+\S+`, `x-api-key:\s*\S+`, `x-goog-api-key:\s*\S+`,
    `[?&]key=[^&\s]+`, `"(api_key|apiKey|token)"\s*:\s*"[^"]+"`, `inversor_sesion(_\d+)?=\S+`, `#k=\S+`.
- Los registradores de bibliotecas que escriben la URL o las cabeceras del pedido (`httpx*`, `httpcore*`,
  `anthropic`, `openai`, `google_genai`, `urllib3`, `uvicorn.access`) van en `WARNING`. Gemini se llama siempre
  con la cabecera `x-goog-api-key`, nunca con `?key=` (`16` S-11).
- Los mensajes de error que ve la persona se arman desde la clasificación del error, nunca con `str(excepcion)`;
  nunca se registran `locals()`, tampoco al volcar las pilas de un trabajo colgado (`16` S-12).
- No se registran cuerpos de `/ia/claves`, `/perfil`, `/cartera`, `/ordenes`, `/seguridad`.
- El diagnóstico exportable excluye: perfil, aportes, tenencias, órdenes, rutas con el nombre de usuario de
  Windows (se reemplaza por `%USERPROFILE%`).

## 10. Cadena de suministro

- Python: `uv.lock` con hashes; `uv sync --frozen` en verificación; `pip-audit` sin hallazgos altos o críticos.
- JavaScript: `package-lock.json`; `npm ci --ignore-scripts`; `npm audit --omit=dev --audit-level=high` sin
  hallazgos.
- Licencias permitidas: MIT, BSD, Apache-2.0, ISC, MPL-2.0, PSF, OFL (fuentes). Otra licencia: ADR.
- Antes de agregar un paquete: que sea conocido y mantenido (actividad reciente, más de un mantenedor o respaldo
  institucional), sin scripts de instalación, y que no exista una alternativa ya incluida.
- Actualización de dependencias: una vez por mes como tarea propia (rama `deps/AAAA-MM`), con verificación
  completa.
- El programa instalado trae su propio Python y sus librerías: un arreglo de seguridad en cualquiera de ellos
  llega a la persona solo si se publica una versión nueva. Si `pip-audit` o `npm audit` encuentran algo alto o
  crítico en lo que va dentro del ejecutable, se publica una versión de corrección sin esperar a la siguiente
  etapa.
- `pyinstaller`, `velopack` y `vpk` con versión fija; `vpk` desde NuGet oficial con la versión de
  `.config/dotnet-tools.json`. La construcción usa un entorno limpio (`uv sync --frozen --group empaquetado`).
- Cada versión publicada se analiza con Microsoft Defender antes de empaquetarse (`10` §7.6). Nunca se agregan
  exclusiones de antivirus.

## 11. Respuesta a incidentes (para el manual)

| Situación | Qué hacer |
|---|---|
| Una clave de IA pudo filtrarse | Revocarla en la consola del proveedor, borrarla en Sistema → IA, generar otra |
| Gasto de IA inesperado | Bajar el tope mensual a 0 (desactiva la IA), revisar Sistema → IA → gasto por mes |
| Orden que no reconocés | Apagar órdenes (un clic, sin PIN), revocar las claves de PPI desde su sitio, revisar la auditoría |
| Base dañada | Sistema → Respaldos → Restaurar la última copia íntegra |
| Una actualización dejó algo mal | Seguir usando la versión instalada si abre; restaurar el respaldo `antes-de-actualizar-a-…` si los datos quedaron mal; publicar una corrección (versión siguiente) |
| Inversor no abre después de actualizar | Se abre solo en modo seguro a la cuarta vez (`10` §15); si tampoco, reinstalar desde el último instalador del canal: los datos están en `%APPDATA%\Inversor` y no se pierden |

## 12. Revisión de seguridad por etapa (copiar al informe)

- [ ] ¿Se agregó algún punto de la API? ¿Exige sesión? ¿Valida el cuerpo con Pydantic y límites?
- [ ] ¿Algún dato nuevo de afuera se muestra? ¿Pasa por validación y se muestra como texto?
- [ ] ¿Algún secreto nuevo? ¿Va al almacén, no sale nunca, se redacta en el registro?
- [ ] ¿Algún dato nuevo sale hacia la IA o una fuente? ¿Está en la lista de permitidos de `06` §5?
- [ ] ¿Alguna tabla nueva histórica? ¿Tiene disparadores contra borrado y modificación?
- [ ] ¿Alguna dependencia nueva? ¿Tiene ADR, licencia permitida, sin scripts de instalación?
- [ ] ¿Algún cambio en cabeceras, CSP o sesión? ¿Siguen pasando las pruebas de `tests/seguridad/`?
- [ ] ¿Alguna acción que mueva dinero o borre datos? ¿Confirmación explícita y auditoría?
- [ ] ¿Cambió algo que va dentro del ejecutable (dependencias, archivos incluidos, rutas)? ¿Pasa `--autoprueba`
      y el análisis de Defender? ¿Sigue sin escribir en la carpeta `programa`?
- [ ] ¿Alguna migración nueva? ¿Funciona sobre una copia de la base publicada anterior (actualización real) y
      respeta la protección de esquema?
- [ ] ¿Algún evento, fila de telemetría o exportación de Actividad nuevo? ¿Sin secretos, sin montos de la persona
      y sin contenido de pedidos a la IA?
- [ ] ¿Algún proveedor o ruta de IA nueva? ¿Pasa por la pasarela (limitador, tope, minimización)?
