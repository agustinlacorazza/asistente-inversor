# 02 · Arquitectura y datos

## Vista general

```
           ┌────────────── fuentes externas ──────────────┐
           │ BCRA · ArgentinaDatos · data912 · BYMA ·     │
           │ DolarApi · Yahoo · (opcional) FRED · web     │
           └──────────────────────┬───────────────────────┘
                                  ▼
  1. INGESTA (código)      fuentes/*.py → validación → calidad/ → SQLite
                                  ▼
  2. ANALÍTICA (código)    métricas · curvas · motor de bonos · backtests ·
                           proyecciones · cartera modelo → tablas en SQLite
                                  ▼
  3. AGENTES (IA)          analistas → estratega → riesgo → verificador → redactor
                           (leen solo vía herramientas; escriben JSON validado)
                                  ▼
  4. SALIDAS               informe mensual (JSON + Markdown/HTML) · panel Streamlit
                                  ▼
  5. EJECUCIÓN (opcional)  órdenes propuestas → tu aprobación → PPI sandbox / real
```

Cada capa solo depende de la anterior. Los agentes nunca llaman a fuentes de precios directamente: consultan la base mediante herramientas. La única salida a internet de los agentes es la búsqueda web para contexto y noticias, siempre con cita.

## Estructura del proyecto

```
inversor/
├── CLAUDE.md
├── pyproject.toml              # uv; dependencias fijadas
├── .env.example                # ANTHROPIC_API_KEY (o `ant auth login`), FRED_API_KEY, PPI_*
├── config/
│   ├── perfil.yaml             # horizonte, tolerancia a caídas, aporte mensual, moneda objetivo
│   ├── estrategia.yaml         # asignación estratégica, bandas tácticas, límites
│   ├── universo.yaml           # instrumentos por clase, con fecha de alta y motivo
│   ├── bonos/                  # un YAML por familia con cronograma y fuente (URL + página)
│   └── fuentes.yaml            # URLs, timeouts, reintentos, TTL de caché
├── src/inversor/
│   ├── cli.py                  # typer: actualizar | analizar | recomendar | mensual | app | backtest
│   ├── config.py               # carga y valida YAML con pydantic
│   ├── fuentes/                # un módulo por proveedor (ver tabla de fuentes)
│   │   ├── http.py             # cliente común: reintentos con backoff, caché en disco, timeouts
│   │   ├── bcra.py  argentinadatos.py  data912.py  byma.py  dolarapi.py  yahoo.py  fred.py
│   ├── db/
│   │   ├── esquema.sql
│   │   ├── migraciones/        # 001_inicial.sql, 002_...sql
│   │   └── repo.py             # funciones de lectura/escritura; único lugar con SQL
│   ├── calidad/chequeos.py     # datos viejos, saltos, faltantes, rangos imposibles
│   ├── analitica/
│   │   ├── rendimientos.py     # retornos, volatilidad, caídas, correlaciones
│   │   ├── renta_fija.py       # flujos, TIR, duración, convexidad, paridad, curvas
│   │   ├── pesos.py            # letras, caución, tasa real esperada, breakeven cambiario
│   │   ├── fci.py              # rendimiento de fondos por categoría
│   │   ├── macro.py            # tablero macro AR y mundo, mensual y anual
│   │   ├── backtest.py         # motor genérico walk-forward
│   │   ├── estrategias.py      # reglas candidatas (cada una testeable)
│   │   ├── cartera.py          # cartera modelo + bandas + límites
│   │   └── proyecciones.py     # bootstrap, escenarios de bonos y pesos, simulador de aportes
│   ├── agentes/
│   │   ├── herramientas.py     # funciones expuestas a los agentes (solo lectura)
│   │   ├── esquemas.py         # modelos pydantic de cada salida
│   │   ├── prompts/            # un .md por rol
│   │   ├── orquestador.py      # flujo mensual controlado por código
│   │   ├── marcadores.py       # renderiza {{m:...}} con valores de la base
│   │   └── verificador.py
│   ├── informe/                # plantillas Jinja2 → Markdown/HTML; exportación
│   ├── ejecucion/              # etapa opcional: PPI (sandbox primero)
│   └── mi_cartera/             # opcional: el análisis de tenencias propio (legado)
├── app/
│   ├── Inicio.py               # streamlit run app/Inicio.py
│   └── pages/                  # una página por tema (ver 05_frontend.md)
├── datos/                      # inversor.db, caché HTTP, exportaciones (fuera de git)
├── informes/                   # AAAA-MM/ informe.json, informe.md, informe.html
└── tests/
    ├── fixtures/               # respuestas grabadas de cada fuente
    └── test_*.py
```

## Fuentes de datos

Verificadas el 08/12/2026 salvo donde se indica.

| Dato | Fuente | Endpoint | Estado |
|---|---|---|---|
| Reservas, tipo de cambio oficial, BADLAR, TAMAR, plazo fijo, base monetaria, M2, inflación mensual e interanual, **expectativa de inflación REM (serie 29)**, CER (30), UVA (31), **bandas cambiarias (1187/1188)** | BCRA API v4 (oficial) | `https://api.bcra.gob.ar/estadisticas/v4.0/monetarias` y `/monetarias/{id}?desde=&hasta=` | OK (la v3 ya devuelve 410) |
| Inflación mensual e interanual (histórico largo) | ArgentinaDatos | `/v1/finanzas/indices/inflacion`, `/inflacionInteranual` | OK |
| Riesgo país (diario desde 1999) | ArgentinaDatos | `/v1/finanzas/indices/riesgo-pais` | OK |
| Dólares (oficial, MEP, CCL, blue) actual e histórico | DolarApi / ArgentinaDatos | `dolarapi.com/v1/dolares`, `/v1/cotizaciones/dolares/{casa}` | OK |
| Letras y capitalizables con TNA/TEA/TEM | ArgentinaDatos | `/v1/finanzas/letras` | OK (se actualiza con 1 día de atraso) |
| FCI: valor de cuotaparte por categoría y fecha | ArgentinaDatos | `/v1/finanzas/fci/{categoria}/{ultimo\|AAAA/MM/DD}` | OK; hay días incompletos |
| Cuentas remuneradas y plazo fijo por banco | ArgentinaDatos | `/v1/finanzas/fci/otros/ultimo`, `/v1/finanzas/tasas/plazoFijo` | OK |
| Precios en vivo: acciones, CEDEARs, bonos, letras, ONs, opciones | data912 | `/live/arg_stocks`, `arg_cedears`, `arg_bonds`, `arg_notes`, `arg_corp`, `arg_options`, `/live/mep`, `/live/ccl` | OK (terceros, gratuito) |
| Historial diario local | data912 | `/historical/stocks/{t}`, `/historical/cedears/{t}`, `/historical/bonds/{t}` | OK; bonos con errores de carga en 2021 |
| Vencimientos, días al vencimiento, cauciones | BYMA datos abiertos | `open.bymadata.com.ar/.../free/lebacs`, `public-bonds`, `cauciones` (POST JSON) | Responde; cauciones sin probar con mercado abierto |
| Índices, ETFs, sectores, crudo (`CL=F`, `BZ=F`), oro, bitcoin, tasas EE.UU. (`^IRX`, `^FVX`, `^TNX`), dólar global (`DX-Y.NYB`) | Yahoo Finance | `query1.finance.yahoo.com/v8/finance/chart/{t}` | OK (no oficial; puede cambiar) |
| Inflación y tasas de EE.UU. oficiales | FRED (opcional) | API con clave gratuita | No probado (requiere clave) |
| CAFCI (fondos, oficial) | CAFCI | `api.cafci.org.ar` | Bloqueado (403) desde aquí: usar ArgentinaDatos |
| Cronogramas de bonos | Prospectos oficiales | SEC 424B5 del canje 2020, decretos y resoluciones de Finanzas | Cargar a mano en `config/bonos/` con URL y página |
| Noticias y contexto | Búsqueda web de los agentes | Dominios permitidos (ver 04_agentes.md) | Con cita obligatoria |

Reglas para todas las fuentes:

- Cliente HTTP único con reintentos (3, backoff exponencial), timeout 30 s, `User-Agent` genérico (sin datos personales) y caché en disco con TTL configurable.
- Validar cada respuesta con un modelo pydantic; si el formato cambió, registrar el error y seguir con las demás fuentes.
- Si una fuente falla, usar el último dato guardado marcándolo como **viejo** con su fecha; el informe debe mostrarlo.
- Guardar siempre `fuente` y `ingestado_en` en cada fila.

## Esquema de base de datos (SQLite)

```sql
-- catálogo
CREATE TABLE instrumentos (
  ticker TEXT PRIMARY KEY,         -- ticker base, p. ej. AL30, SPY, S31Y7
  clase TEXT NOT NULL,             -- accion_ar | cedear | etf_ext | indice | bono_usd | bono_cer | bono_tamar
                                   -- | dollar_linked | letra | on | fci | caucion | commodity | tasa | macro
  nombre TEXT, emisor TEXT, ley TEXT,          -- ley: local | ny | NULL
  moneda_pago TEXT, vencimiento DATE,
  tema TEXT,                       -- tecnologia_ia | energia | finanzas | amplio | refugio ...
  alta DATE NOT NULL, baja DATE,   -- para evitar sesgo de supervivencia
  fuente_cronograma TEXT           -- URL + página del prospecto
);
CREATE TABLE especies (            -- variantes de cotización de un mismo instrumento
  especie TEXT PRIMARY KEY,        -- AL30, AL30D, AL30C
  ticker TEXT REFERENCES instrumentos, moneda TEXT NOT NULL  -- ARS | USD_MEP | USD_CCL
);

-- datos
CREATE TABLE precios (
  fecha DATE, especie TEXT, cierre REAL, apertura REAL, maximo REAL, minimo REAL,
  volumen REAL, fuente TEXT, ingestado_en TIMESTAMP,
  PRIMARY KEY (fecha, especie)
);
CREATE TABLE series_macro (
  serie TEXT, fecha DATE, valor REAL, unidad TEXT, fuente TEXT, ingestado_en TIMESTAMP,
  PRIMARY KEY (serie, fecha)       -- serie: bcra_29_rem, riesgo_pais, ccl, ust_10y, wti ...
);
CREATE TABLE flujos_bonos (
  ticker TEXT, fecha_pago DATE, interes REAL, amortizacion REAL, residual_antes REAL,
  PRIMARY KEY (ticker, fecha_pago) -- por 100 nominales originales
);
CREATE TABLE tasas_pesos (
  fecha DATE, ticker TEXT, dias INTEGER, tna REAL, tea REAL, tem REAL, volumen REAL, fuente TEXT,
  PRIMARY KEY (fecha, ticker)      -- letras, caución por plazo, plazo fijo, cuentas remuneradas
);
CREATE TABLE fci_valores (
  fecha DATE, fondo TEXT, categoria TEXT, moneda TEXT, vcp REAL, patrimonio REAL, fuente TEXT,
  PRIMARY KEY (fecha, fondo)
);

-- resultados de cada corrida
CREATE TABLE corridas (
  id INTEGER PRIMARY KEY, fecha DATE, tipo TEXT,          -- mensual | diaria | backtest
  hash_config TEXT, version_codigo TEXT, estado TEXT,     -- ok | parcial | error
  avisos_json TEXT, costo_ia_usd REAL, iniciado TIMESTAMP, terminado TIMESTAMP
);
CREATE TABLE metricas (
  corrida_id INTEGER, ticker TEXT, metrica TEXT, valor REAL,
  PRIMARY KEY (corrida_id, ticker, metrica)  -- r1m, r12m, vol, tir, duracion, tem_real_esperada ...
);
CREATE TABLE backtests (
  corrida_id INTEGER, estrategia TEXT, ventana TEXT, cagr REAL, vol REAL, max_caida REAL,
  sharpe REAL, vs_referencia REAL, aprobada INTEGER, detalle_json TEXT
);
CREATE TABLE proyecciones (
  corrida_id INTEGER, escenario TEXT, mes INTEGER, p10 REAL, p50 REAL, p90 REAL,
  PRIMARY KEY (corrida_id, escenario, mes)
);
CREATE TABLE recomendaciones (
  corrida_id INTEGER, clase TEXT, ticker TEXT, peso REAL,       -- 0..1, número, nunca texto
  peso_estrategico REAL, precio_ref REAL, moneda TEXT, ccl_ref REAL, motivo_id TEXT,
  PRIMARY KEY (corrida_id, ticker)
);
CREATE TABLE narrativas (
  corrida_id INTEGER, seccion TEXT, texto TEXT, fuentes_json TEXT, verificada INTEGER,
  PRIMARY KEY (corrida_id, seccion)
);
CREATE TABLE resultados (            -- seguimiento de recomendaciones pasadas, con cupones
  corrida_id INTEGER, ticker TEXT, horizonte TEXT, retorno_usd REAL, vs_referencia REAL,
  PRIMARY KEY (corrida_id, ticker, horizonte)
);
CREATE TABLE fuentes_web (
  corrida_id INTEGER, url TEXT, titulo TEXT, fecha_publicacion DATE, usada_en TEXT
);
```

Reglas: el historial se inserta de forma **incremental** (solo fechas nuevas); los pesos y tasas se guardan como números; las fechas en UTC convertidas a fecha de Buenos Aires; nunca se borra una corrida anterior.

## Calidad de datos (se ejecuta después de cada ingesta)

| Chequeo | Regla | Acción |
|---|---|---|
| Dato viejo | Última fecha más antigua que el TTL de la serie (diaria: 4 días hábiles; mensual: 45 días) | Aviso visible en informe y panel |
| Salto sospechoso | Cambio diario > 30% en acciones/bonos o > 3x en cualquier serie | Marcar; si es split confirmado, ajustar historia y registrar |
| Faltantes | Huecos > 5 días hábiles | Aviso; no interpolar en backtests |
| Rango imposible | TIR < -20% o > 100%, TEM < 0, precios ≤ 0 | Descartar el dato |
| Coherencia | CCL implícito de CEDEARs vs CCL de referencia > 5% | Aviso |
| Coherencia | AL30 en pesos / AL30D ≈ MEP (±3%) | Aviso |

El informe mensual no se genera si falla un chequeo **crítico** (por ejemplo, sin CCL o sin precios de bonos); se genera con avisos si fallan los demás.
