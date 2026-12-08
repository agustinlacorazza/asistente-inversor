# 04 · Datos y fuentes

## 1. Principios

1. **Cada fuente es un adaptador aislado**: si cambia de formato, falla ese adaptador y nada más.
2. **Lo que llega de afuera se valida** con un modelo Pydantic antes de tocar la base. Un campo inesperado es
   un error de esa fuente, no una excepción que tumba la corrida.
3. **Toda respuesta guardada sabe de cuándo es.** Si se usa una copia, el informe dice de qué fecha.
4. **Se baja solo lo que falta** (descarga incremental), salvo una relectura completa programada.
5. **Los datos se controlan entre sí** (dos fuentes del mismo dato deben coincidir dentro de una tolerancia).
6. **Sin mirar el futuro**: cada serie declara con qué rezago se publica.

## 2. Catálogo de fuentes

| Fuente | Datos | Oficial | Frecuencia | Viejo si pasan | Crítica | Respaldo |
|---|---|---|---|---|---|---|
| BCRA API v4 (`api.bcra.gob.ar/estadisticas/v4.0`) | Reservas, mayorista, BADLAR, tasa de depósitos, base monetaria, inflación mensual e interanual, REM, bandas | Sí | Diaria / mensual | 12 días (diarias), 75 días (mensuales) | No | Copia fechada |
| ArgentinaDatos (`api.argentinadatos.com/v1`) | Dólar histórico (CCL, MEP, oficial), riesgo país, letras, plazos fijos, FCI, feriados | No (comunitaria, datos oficiales) | Diaria | 7 días (dólar), 10 (riesgo país) | CCL sí | Copia fechada |
| DolarApi (`dolarapi.com/v1`) | Dólar del día | No | Intradiaria | 3 días | No | ArgentinaDatos |
| data912 (`data912.com`) | Precios locales en vivo (acciones, CEDEARs, bonos, letras, ON), CCL implícito, historia de bonos | No | Intradiaria | 5 días | Bonos sí | Copia fechada |
| BYMA datos abiertos | Cauciones | Sí (gratuita, sin garantía) | Intradiaria | 3 días hábiles | No | Tasa de plazo fijo con aviso |
| Yahoo Finance (`query1.finance.yahoo.com/v8/finance/chart`) | Historia diaria ajustada de ETF, índices, ADR, acciones `.BA`, tasas EE.UU. | No (no documentada) | Diaria | 7 días | SPY sí | Copia fechada |

Futuras, **solo con decisión de la persona** (requieren registrarse o una cuenta):

- **PPI (datos de mercado de su API)**: precios locales oficiales e historia; reemplazaría a data912 como fuente
  principal cuando exista la cuenta (E13).
- **FRED** (Reserva Federal de St. Louis, clave gratuita): tasas del Tesoro de EE.UU. oficiales, para
  contrastar `^IRX`, `^FVX`, `^TNX` de Yahoo.

## 3. Contrato de un adaptador

```python
class AdaptadorFuente(Protocol):
    nombre: str                       # "BCRA", "data912", ...
    def descargar(self, pedido: PedidoFuente, http: ClienteHttp) -> ResultadoFuente: ...

@dataclass(frozen=True)
class ResultadoFuente:
    series: dict[str, list[tuple[date, float]]]   # series nuevas o actualizadas
    fotos: dict[str, object]                       # paneles del día (validados)
    procedencia: Procedencia                       # incluye si vino de copia y de cuándo
```

- Un archivo por fuente en `adaptadores/fuentes/`, con su modelo Pydantic de respuesta.
- `ingesta.py` orquesta: decide qué pedir (incremental), llama en paralelo con un límite por fuente, guarda en
  la base en una transacción por fuente, registra la salud y emite eventos de progreso (`N de M`).

## 4. Cliente HTTP común (`http.py`)

- `httpx.Client(http2=False, verify=True, timeout=httpx.Timeout(10, read=30), follow_redirects=True,
  max_redirects=3)`.
- `User-Agent: Inversor/3 (uso personal)`. Sin datos personales en cabeceras ni en URLs.
- Reintentos: hasta 3, solo para errores de red, 429 y 5xx; espera exponencial con variación aleatoria
  (1 s, 2 s, 4 s ± 30%); respeta `Retry-After` hasta 60 s. 4xx (salvo 429) no se reintenta.
- Concurrencia: máximo 4 pedidos simultáneos por servidor y 8 en total.
- Tamaño máximo de respuesta: 20 MB (corta y falla si se supera).
- Pedidos condicionales: manda `If-None-Match` / `If-Modified-Since` si la copia tiene `etag` o
  `ultima_modificacion`; un `304` cuenta como éxito con la copia.
- Cada pedido mide su duración para la salud de la fuente.

## 5. Caché con metadatos

- Tabla `respuestas_fuente` (ver `03_backend.md` §7.2). Clave: SHA-256 de `método + URL + cuerpo`.
- Se guarda **solo** una respuesta válida (que pasó la validación del modelo).
- Si la fuente falla, se usa la copia y la procedencia queda `metodo="copia_local"` con su `obtenido`. El
  informe dice: **"Yahoo: se usó la copia del 03/12/2026 (la fuente no respondió)."**
- Si la copia es más vieja que el umbral "viejo" del §2, el dato pasa a `s/d` para los cálculos que lo
  requieren al día (precios para compras) y se conserva para la historia.

## 6. Descarga incremental

- Para cada serie se lee la última fecha guardada y se pide desde `última − 10 días` (para captar correcciones
  de la fuente). Yahoo: `period1` = esa fecha; nunca más `period1=0` salvo en la primera descarga.
- Una vez por mes (o con `inversor actualizar --completo`) se relee la historia completa y se comparan los
  solapamientos: si un valor viejo cambió más de 0,5%, se guarda el nuevo y se registra en la salud de la
  fuente (puede ser un ajuste por dividendos o splits).
- `ajustar_splits` y `sin_picos` se conservan, con sus pruebas, y se aplican sobre la serie completa resultante.

## 7. Calidad de datos (`calidad.py`)

Cada chequeo devuelve `Hallazgo(severidad, serie, mensaje, efecto)`. Severidades: `critico` (no hay
recomendación), `aviso` (se informa), `info`.

| Chequeo | Severidad | Efecto |
|---|---|---|
| Falta CCL, o es más viejo de 7 días | crítico | Sin recomendación (como hoy) |
| Falta S&P 500 (`SPY`) o es más viejo de 7 días | crítico | Sin recomendación |
| No hay precios de bonos del día ni de los últimos 5 días | crítico | Sin recomendación |
| Serie no crítica vieja (umbrales del §2) | aviso | Se informa con la fecha |
| Salto diario mayor a 25% en renta variable | aviso | "Puede ser real, un split o un error de la fuente" |
| MEP implícito AL30/AL30D lejos (> 5%) del publicado | aviso | Se informa |
| CCL de ArgentinaDatos vs CCL implícito de data912 difieren más de 3% | aviso | Se usa ArgentinaDatos y se informa |
| Fechas desordenadas, repetidas o futuras | crítico para esa serie | La serie se descarta en la corrida |
| Valores imposibles (precio ≤ 0, tasa > 1000% TNA, riesgo país < 0) | crítico para ese valor | El valor se descarta |
| Huecos de más de 10 días hábiles en una serie diaria | aviso | Se informa |
| Bono sin operaciones hoy (volumen 0 en todos) | aviso | Se usan los precios del último cierre (como hoy) |
| Cronograma de bono no verificado contra prospecto | aviso | Se informa |

Todos los hallazgos se guardan con la corrida y se muestran en "Datos y perfil" con su procedencia.

## 8. Procedencia de punta a punta

1. El adaptador crea la `Procedencia` (fuente, URL sin parámetros sensibles, fecha del dato, obtenido).
2. El repositorio la guarda (columnas `fuente` e `ingestado` existentes; `fecha` es la fecha del dato).
3. El dominio la propaga: un valor calculado lleva `metodo="calculado"`, `referencia` con la fórmula
   (`"05 §3.1 TIR"`) e `insumos` con las procedencias usadas.
4. La API la devuelve junto a la cifra.
5. La interfaz la muestra con el componente `Procedencia` (ver `08_diseno_visual.md` §6.3).

Para no inflar las respuestas, la API manda un diccionario `procedencias` por respuesta y cada cifra lleva solo
su clave (`"p": "bcra:reservas@2026-12-05"`).

## 9. Rezago de publicación (sin mirar el futuro)

`universo.json` agrega, por serie, `publicacion`: cuántos días después de la fecha del dato se conoce.

| Serie | Rezago típico | Valor para pruebas históricas |
|---|---|---|
| Precios diarios (Yahoo, data912) | Mismo día al cierre | 1 día hábil |
| Dólar CCL, MEP, oficial | Mismo día | 1 día hábil |
| Reservas, mayorista, tasas BCRA | 1 a 2 días hábiles | 2 días hábiles |
| Inflación mensual (INDEC vía BCRA) | ~14 días después de fin de mes | 15 días después de fin de mes |
| REM | Primeros días hábiles del mes siguiente | 7 días después de fin de mes |
| Riesgo país | Mismo día | 1 día hábil |

Toda función de prueba histórica recibe `disponible_en(fecha_decision)` y solo puede leer puntos con
`fecha_dato + rezago <= fecha_decision`. Hay una prueba que lo verifica con una serie trampa (un valor que solo
"se ve" si se mira el futuro).

## 10. Calendario de mercado

- Feriados nacionales desde ArgentinaDatos (`/v1/feriados/{año}`), guardados en la tabla `feriados`, más los
  `feriados_fijos` que ya están en `bonos.json` como respaldo.
- Días hábiles para: vencimientos de letras, flujo de bonos, rezagos y "datos viejos" (un fin de semana largo no
  dispara avisos).

## 11. Pruebas de contrato

- Por cada fuente, en `tests/contratos/`: respuestas de ejemplo **sintéticas o recortadas a mano** (sin datos de
  la persona) que cubren: respuesta normal, vacía, con un campo faltante, con un tipo inesperado, error 429,
  error 500 y redirección.
- Se usa `respx` para simular `httpx`. Ninguna prueba sale a internet.
- Prueba opcional, marcada `@pytest.mark.red` y **excluida** de `verificar.ps1`, que la persona puede correr a
  mano para confirmar que cada fuente sigue respondiendo con el formato esperado:
  `uv run pytest -m red`.
