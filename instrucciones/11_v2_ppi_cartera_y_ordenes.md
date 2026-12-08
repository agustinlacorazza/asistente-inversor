# 11 · Versión 2: PPI, cartera real y órdenes

Parte de la [versión 2](09_v2_plan_y_prompts.md). Orden obligatorio: primero **lectura** (datos de mercado,
saldo y tenencias), después **cartera real**, y recién al final **órdenes en el entorno de prueba**. Las
órdenes reales no se implementan en esta versión: quedan para una sesión aparte, solo si el usuario lo pide.

---

## 1. Lo que se sabe de la API de PPI

Fuente: documentación oficial publicada por PPI en <https://itatppi.github.io/ppi-official-api-docs/>
(páginas "Documentación REST", "Documentación Python", "Ejemplo Python" y "Credenciales"), leída el
08/12/2026.

**Credenciales.** Hay cuatro valores:

| Valor | Qué es | Dónde se obtiene |
|---|---|---|
| `ApiKey` (clave pública) | Identifica al usuario | Cuenta PPI → pestaña **Gestiones** → **Gestión de servicio API** → activar el servicio y generar las claves |
| `ApiSecret` (clave privada) | Secreto del usuario | Mismo lugar; se muestra al generarla |
| `AuthorizedClient` | Identifica a la aplicación | Producción: en Gestión de servicio API. Prueba (sandbox): PPI lo envía por correo |
| `ClientKey` | Clave de la aplicación | Igual que `AuthorizedClient` |

**Autenticación.**
- `POST /api/{v}/Account/LoginApi` con encabezados `AuthorizedClient`, `ClientKey`, `ApiKey`, `ApiSecret`.
  Devuelve `accessToken`, `refreshToken`, `expires`, `expirationDate`, `tokenType`.
- `POST /api/{v}/Account/RefreshToken` con `AuthorizedClient`, `ClientKey` y cuerpo `{"refreshToken": "…"}`.
- Los demás pedidos llevan `AuthorizedClient`, `ClientKey` y el token.

**Cuenta** (`GET`, parámetro `accountNumber`): `Account/Accounts`, `Account/AvailableBalance`,
`Account/BalancesAndPositions`, `Account/Movements` (`dateFrom`, `dateTo`, `ticker`).

**Configuración** (`GET`): `Configuration/InstrumentTypes` (`BONOS`, `LETRAS`, `ON`, `FCI`, `CAUCIONES`,
`ACCIONES`, `ETF`, `CEDEARS`, …), `Configuration/Settlements` (`INMEDIATA`, `A-24HS`, `A-48HS`, `A-72HS`),
`Configuration/Holidays`, `Configuration/IsLocalHoliday`, `Configuration/OperationTypes`,
`Configuration/OperationTerms`, `Configuration/QuantityTypes`, `Configuration/Operations`.

**Mercado** (`GET`): `MarketData/SearchInstrument` (`Ticker`, `Name`, `Market`, `Type`),
`MarketData/Current` (`Ticker`, `Type`, `Settlement` → `date`, `price`, `volume`, `openingPrice`, `max`,
`min`), `MarketData/Book`, `MarketData/Intraday`, `MarketData/Search` (historia: `Ticker`, `Type`,
`DateFrom`, `DateTo`, `Settlement`), `MarketData/Bonds/Estimate` (flujos, `tir`, `md`, `parity`,
`sensitivity`, `law`, `isin`…).

**Órdenes**: `Order/Budget` (presupuesto: devuelve montos y `disclaimers` a aceptar), `Order/Confirm`,
`Order/ActiveOrders`, `Order/Orders`, `Order/Detail`, `Order/Cancel`, `Order/MassCancel`.
Valores: `operation` `COMPRA`/`VENTA`, `operationType` `PRECIO-LIMITE`/`PRECIO-DE-MERCADO`,
`operationTerm` `POR-EL-DÍA`/`HASTA-SU-EJECUCIÓN`/…, `quantityType` `DINERO`/`PAPELES`, más `externalID`
propio.

**Lo que la documentación NO dice y hay que confirmar antes de escribir el cliente** (no adivinar):
1. URL base de producción y de prueba. Solo figura el Swagger de prueba:
   `https://clientapisbx.portfoliopersonal.com/swagger/index.html`.
2. Valor de `{v}` (versión de la API).
3. Cómo se envía el token (probablemente `Authorization: Bearer …`).
4. Duración del token y límites de pedidos por minuto.
5. Forma exacta de la respuesta de `BalancesAndPositions` (el ejemplo Python y la tabla REST no coinciden:
   `groupedAvailability`/`groupedInstruments` y `symbol` contra `simbol`).

Cómo confirmarlo sin riesgo: descargar el paquete oficial `ppi-client` **sin instalarlo ni ejecutarlo** en
una carpeta temporal vacía (`pip download ppi-client --no-deps -d <carpeta>`), descomprimir la rueda y
**leer** sus constantes de URL y cómo arma los encabezados. Anotar lo encontrado en
`instrucciones/12_ppi_notas.md` con la versión del paquete. Para la forma de las respuestas: abrir el
Swagger de prueba y, con permiso del usuario y sus credenciales de prueba, guardar respuestas reales como
casos de prueba en `codigo/tests/datos_ppi/`, **reemplazando números de cuenta, nombres, CUIT y montos por
valores ficticios** antes de guardarlos.

**Decisión**: cliente propio con `urllib` (biblioteca estándar), no el SDK. Mantiene la regla de cero
dependencias, se prueba con un servidor falso y no hace falta tiempo real para un uso mensual.

---

## 2. Credenciales: dónde se cargan y cómo se guardan

### En la interfaz

Configuración → Brokers → **Conectar PPI** (también desde la bienvenida):

1. Pregunta "¿Tenés API de tu cuenta comitente?" → "Sí, PPI".
2. Elegir entorno: **Prueba (sandbox)** (por defecto) o **Real**. El modo real solo habilita lectura en esta
   versión: saldo, tenencias y precios.
3. Campos: clave pública (`ApiKey`), clave privada (`ApiSecret`) y, en un desplegable "Datos de la
   aplicación", `AuthorizedClient` y `ClientKey`. Si al leer `ppi-client` se ve que estos dos son fijos de
   la librería, no pedirlos y usar los mismos valores fijos.
4. Texto de ayuda con los pasos para obtenerlas (tabla de la sección 1) y un enlace a
   <https://www.portfoliopersonal.com/>.
5. **Probar conexión**: hace login, lista las cuentas y muestra "Conectado · cuenta ••••1234 · entorno de
   prueba". Si hay varias cuentas, elegir una.
6. Guardar. Después, la página solo muestra el estado y la terminación de la cuenta; nunca vuelve a mostrar
   las claves. Botones: **Probar otra vez**, **Cambiar claves**, **Desconectar** (borra las credenciales).

Campos `type="password"`, `autocomplete="off"`, sin guardar nada en `localStorage`.

### En el disco: cifrado de Windows (DPAPI)

- Módulo `codigo/inversor/secretos.py` con `guardar(nombre, dict)`, `leer(nombre) -> dict | None`,
  `borrar(nombre)`, `hay(nombre) -> bool`.
- En Windows, cifrar con `CryptProtectData` / `CryptUnprotectData` de `crypt32.dll` vía `ctypes`
  (estructura `DATA_BLOB`, bandera `CRYPTPROTECT_UI_FORBIDDEN`, entropía fija propia de la app, liberar con
  `LocalFree`). Solo el mismo usuario de Windows en la misma PC puede descifrarlo.
- Archivo: `software/datos/secretos/ppi.bin` (carpeta ya ignorada por git).
- Fuera de Windows: no guardar en disco; leer variables de entorno `PPI_API_KEY`, `PPI_API_SECRET`,
  `PPI_AUTHORIZED_CLIENT`, `PPI_CLIENT_KEY`, `PPI_ENTORNO`, y avisarlo en la interfaz.
- El token de acceso vive solo en memoria; se renueva con `RefreshToken` y, si falla, con un login nuevo.

### Reglas que no se negocian

- Las claves y tokens **nunca** se devuelven al navegador, ni se escriben en el registro, los informes, la
  base, los mensajes de error ni las llamadas a la IA. Un filtro en el `logging` reemplaza cualquier valor
  conocido por `***`.
- Los números de cuenta se muestran y registran solo con los últimos 4 dígitos.
- A la IA nunca se le envían tenencias con montos absolutos, número de cuenta ni nombre: solo pesos
  relativos (porcentajes) de la cartera.
- Durante el desarrollo, nadie pide ni pega claves en el chat: el usuario las carga en la app.
- Prueba: `secretos` con una función de cifrado falsa; prueba que recorre registro, respuesta de
  `/api/estado` e informe buscando un valor secreto conocido y falla si aparece.

---

## 3. Cliente PPI de solo lectura

Módulo `codigo/inversor/broker_ppi.py`:

```python
class ClientePPI:
    def __init__(self, credenciales, entorno="prueba", abrir_url=urllib.request.urlopen, reloj=time.monotonic): ...
    def cuentas(self) -> list[dict]
    def saldo(self, cuenta) -> list[dict]            # por moneda y plazo de liquidación
    def posiciones(self, cuenta) -> list[dict]       # ticker, tipo, cantidad, precio, moneda
    def movimientos(self, cuenta, desde, hasta) -> list[dict]
    def precio(self, ticker, tipo, plazo="A-24HS") -> dict | None
    def historia(self, ticker, tipo, desde, hasta, plazo="A-24HS") -> list[tuple]
    def estimar_bono(self, ticker, fecha, precio) -> dict | None
    def feriados(self, desde, hasta) -> list[date]
```

- HTTPS con verificación TLS normal (nunca desactivarla). Tiempo máximo 15 s, 2 reintentos con espera
  solo para errores de red y 5xx; ritmo máximo de 4 pedidos por segundo.
- `User-Agent` genérico (`Inversor/2.0`), sin datos personales.
- Errores tipados: `CredencialesInvalidas`, `SinPermiso`, `LimiteDePedidos`, `PPICaido`. Un fallo de PPI no
  detiene la corrida: se registra como fuente con problemas (regla del proyecto).
- Las respuestas se normalizan a diccionarios propios (`ticker`, `cantidad`, `precio`, `moneda`…) en un
  solo lugar, para que un cambio de la API toque una sola función.
- Pruebas con un servidor HTTP falso en `127.0.0.1` (`codigo/tests/ppi_falso.py`) que responde con los
  casos guardados: login, token vencido y renovación, 401, 429, 500, respuesta incompleta.

### PPI como fuente de datos de mercado

Si hay conexión configurada, `ingesta.actualizar` suma la fuente "PPI":

- **Precios locales** de bonos, letras, CEDEARs y acciones del universo con `MarketData/Current`
  (plazo de liquidación `A-24HS`; confirmar con `Configuration/Settlements`). Se guardan como series
  `ppi:{ticker}`.
- **Cauciones** (`CAUCIONES`, `INMEDIATA`): soluciona la tabla de cauciones vacía cuando BYMA no responde.
- **Control cruzado**: si el precio de PPI difiere más de 2 % del de data912 el mismo día, aviso con ambos
  valores. Para calcular se usa el de PPI cuando existe (configurable).
- **Verificación de bonos**: para cada bono de `bonos.json`, `MarketData/Bonds/Estimate` con 100 nominales
  al precio del día. Se compara:
  - TIR propia contra la de PPI: diferencia mayor a 0,5 puntos → aviso "Revisar cronograma de X".
  - Fechas y montos de flujos contra `bonos.json`: si coinciden todos (tolerancia 0,01 por 100 nominales),
    el bono queda **verificado por PPI** (se guarda en la base, tabla `verificaciones`; no se modifica
    `bonos.json` automáticamente). Resuelve el pendiente de 2038, 2041 y 2046 y el de comparar la TIR
    con un broker.
  - Bonos que cotizan sin cronograma cargado (AO27, BOPREAL…): se muestran los flujos de PPI como
    "según PPI, sin verificar" y se ofrece un botón para **agregarlos** a `bonos.json` con confirmación.
- **Historia** con `MarketData/Search` para tener la TIR histórica de cada bono (pedido en el 08).
- **Feriados** con `Configuration/Holidays` para los chequeos de días hábiles.

Sin conexión PPI, todo sigue funcionando como hoy.

---

## 4. Cartera real

Hoy el sistema reparte el aporte según el objetivo sin saber qué tenés. Con la cartera real, el aporte
compra lo que quedó por debajo del objetivo.

### Fuentes de tenencias

1. **PPI** (automático): `posiciones` y `saldo` al generar el informe y con un botón "Actualizar".
2. **Carga manual** (Balanz, Cocos u otros): tabla editable en la página **Mi cartera** con broker,
   ticker, cantidad y, si es efectivo, moneda y monto.
3. **Archivo CSV** exportado del broker: asistente que muestra las primeras filas y deja elegir qué columna
   es ticker, cantidad y moneda; recuerda el mapeo por broker. No depender de un formato fijo de Balanz o
   Cocos (no está documentado y cambia).

### Datos

- Tabla `tenencias (id, fecha, broker, ticker, tipo, cantidad, moneda, origen, creado)`, una "foto" por
  broker y fecha. Nunca se pisa: la cartera vigente es la última foto de cada broker.
- Tabla `mapa_instrumentos (ticker, clase, ticker_universo)` para clasificar lo que no está en el universo
  (por ejemplo `GGAL` → acciones argentinas). Lo que no se puede clasificar queda en "Otros" y no cuenta
  para el objetivo, pero se muestra.
- **Antes de usar** los archivos del prototipo en `software/datos/legado/` (`cartera.csv`, `historial.csv`,
  `objetivos.csv`):
  preguntarle al usuario si son tenencias reales y si quiere importarlos. No leerlos sin permiso.

### Página "Mi cartera"

- Valor total en pesos y dólares (CCL), con fecha y origen de cada precio ("s/d" si falta).
- Reparto actual contra objetivo por clase: barras horizontales de "actual" y una marca del objetivo, con
  la diferencia en puntos. Desvíos fuera de banda en color de estado con ícono.
- Tabla por instrumento: cantidad, precio, valor, peso, objetivo, diferencia, broker.
- Próximos cobros de cupones y amortizaciones de tus bonos (12 meses), en dólares.
- Resultado: ganancia en dólares desde que hay registros, con **rendimiento ponderado por tiempo** (para
  comparar con el S&P 500) y **TIR de tus aportes** (lo que ganó tu plata). Requiere movimientos (PPI) o
  registrar compras (ver 5).

### Rebalanceo con el aporte (en `cartera.py`)

Función nueva `compras_con_cartera(objetivo, actual, aporte, precios, limites) -> (compras, notas)`:

1. Total después del aporte: `T = valor_actual + aporte`.
2. Objetivo en dinero por instrumento: `d_i = peso_i × T`. Faltante: `f_i = max(0, d_i − actual_i)`.
3. Si `Σ f_i ≥ aporte`: repartir el aporte en proporción a los faltantes. Si no: cubrir todos los faltantes
   y repartir el resto según los pesos objetivo.
4. Redondear a unidades o nominales como hoy, redistribuyendo sobrantes; lo que no alcanza queda en
   liquidez.
5. **Sin ventas** por defecto. Si un instrumento queda más de la banda por encima del objetivo, mostrar
   "Sobreponderado: no compres más hasta que se equilibre". Vender es una sugerencia aparte, nunca una
   orden, y solo si el usuario activa "Permitir sugerencias de venta".
6. Los límites duros se aplican sobre la cartera **resultante**, no solo sobre la compra.
7. Sin cartera cargada, se usa `cartera.compras` como hoy.

Pruebas: cartera vacía = comportamiento actual; cartera equilibrada = compra según pesos; cartera con una
clase muy baja = el aporte va primero ahí; nunca se supera un límite; la suma de compras + liquidez es el
aporte exacto.

---

## 5. Registro de lo que compraste

- Botón **Registrar compras** en Este mes: precarga la tabla de compras sugeridas, el usuario corrige
  cantidad y precio reales y el broker. Tabla `operaciones (id, fecha, broker, ticker, operacion, cantidad,
  precio, moneda, comision, origen, corrida_id, creado)`.
- Con PPI, las operaciones se leen de `movimientos` y se emparejan con la recomendación del mes.
- El **Historial** pasa a mostrar dos resultados: el de la recomendación (como hoy) y el de lo que
  realmente hiciste.

---

## 6. Órdenes por PPI (solo entorno de prueba en esta versión)

### Flujo

1. En **Este mes**, con PPI conectado en entorno de prueba y el plan marcado como revisado, aparece
   **Preparar órdenes en PPI**.
2. Pantalla **Órdenes del mes**: una fila por compra del plan, con instrumento, cantidad, precio límite
   propuesto, monto, plazo de liquidación y saldo disponible.
3. Por cada fila, **Pedir presupuesto** (`Order/Budget`): muestra monto final, comisiones, aranceles y los
   avisos legales de PPI (`disclaimers`), que el usuario debe aceptar uno por uno si son obligatorios.
4. **Confirmar esta orden**: un diálogo que repite instrumento, cantidad, precio límite, monto total y
   entorno (con una franja de color "ENTORNO DE PRUEBA"). Recién ahí se envía `Order/Confirm`.
5. Estado de cada orden con `Order/Detail` y `ActiveOrders` (enviada, parcial, ejecutada, rechazada,
   cancelada) y botón **Cancelar orden**.
6. No existe "enviar todas": cada orden se confirma sola.

### Controles en el servidor (no en la página)

- Solo `COMPRA`, solo `PRECIO-LIMITE`. Nada de `VENTA`, precio de mercado, transferencias ni cambios de
  cuenta.
- Solo tickers del plan revisado del mes; cantidad y monto ≤ lo planificado + 2 %.
- Precio límite ≤ último precio × 1,01 (tolerancia configurable hasta 3 %).
- Suma de órdenes del mes ≤ aporte vigente del mes y ≤ saldo disponible.
- Horario de mercado (días hábiles según `Configuration/Holidays`, 11:00 a 17:00 de Buenos Aires).
- La confirmación debe citar un **presupuesto** creado por el servidor hace menos de 2 minutos (id
  aleatorio guardado en memoria); la página no puede mandar parámetros sueltos a `Confirm`.
- `externalID` = `inv-{corrida}-{ticker}-{n}`: si ya hay una orden viva con ese id, no se envía otra.
- Interruptor de entorno en el servidor: **por defecto prueba**. En esta versión, si el entorno es real,
  los endpoints de órdenes devuelven 403 aunque la página insista.
- Tabla `ordenes (id, creado, entorno, corrida_id, ticker, cantidad, precio, monto, external_id,
  presupuesto_json, respuesta_json, estado, actualizado)`. Nunca se borra: es la auditoría.

### Pruebas obligatorias

- Con el servidor PPI falso: flujo completo presupuesto → confirmación → estado.
- Cada control de arriba tiene una prueba que intenta violarlo y espera el rechazo con un mensaje claro.
- Una prueba garantiza que, sin cambiar el código, el entorno real no puede confirmar órdenes.
- Antes de probar contra el sandbox real de PPI, pedirle permiso al usuario en el chat y usar solo sus
  credenciales de prueba cargadas en la app.

### Órdenes reales (fuera de esta versión)

Solo en una sesión aparte y si el usuario lo pide explícitamente: habilitar el entorno real requiere un
interruptor en Configuración con texto escrito ("ACTIVAR REAL"), tope por orden y por mes, doble
confirmación en la primera orden de cada sesión y la misma auditoría.
