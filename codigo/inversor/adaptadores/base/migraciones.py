"""Migraciones numeradas del esquema SQLite (nunca destructivas)."""

from datetime import datetime, timezone

MIGRACIONES = [
    (
        1,
        [
            """CREATE TABLE IF NOT EXISTS series (
            serie TEXT, fecha TEXT, valor REAL, fuente TEXT, ingestado TEXT, PRIMARY KEY (serie, fecha))""",
            """CREATE TABLE IF NOT EXISTS fotos (            -- paneles del día (bonos, letras, fondos, ...)
            nombre TEXT, fecha TEXT, json TEXT, ingestado TEXT, PRIMARY KEY (nombre, fecha))""",
            """CREATE TABLE IF NOT EXISTS corridas (
            id INTEGER PRIMARY KEY, fecha TEXT, creado TEXT, estado TEXT, json TEXT, aprobada TEXT)""",
            """CREATE TABLE IF NOT EXISTS recomendaciones (
            corrida_id INTEGER, fecha TEXT, ticker TEXT, clase TEXT, peso REAL, precio REAL, moneda TEXT,
            ccl REAL, PRIMARY KEY (corrida_id, ticker))""",
            """CREATE TABLE IF NOT EXISTS llamadas_ia (
            corrida_id INTEGER, rol TEXT, respuesta TEXT, tokens_entrada INTEGER, tokens_salida INTEGER,
            costo_usd REAL)""",
        ],
    ),
    (
        2,
        [
            "CREATE TABLE aportes (id INTEGER PRIMARY KEY, mes TEXT, monto_ars REAL, creado TEXT)",
            "CREATE TABLE perfiles (id INTEGER PRIMARY KEY, creado TEXT, json TEXT)",
            "CREATE TABLE tiempos (corrida_id INTEGER, paso TEXT, segundos REAL)",
            """CREATE TABLE tenencias (id INTEGER PRIMARY KEY, fecha TEXT, broker TEXT, ticker TEXT, tipo TEXT,
            cantidad REAL, moneda TEXT, origen TEXT, creado TEXT)""",
            "CREATE TABLE mapa_instrumentos (ticker TEXT PRIMARY KEY, clase TEXT, ticker_universo TEXT)",
            """CREATE TABLE operaciones (id INTEGER PRIMARY KEY, fecha TEXT, broker TEXT, ticker TEXT,
            operacion TEXT, cantidad REAL, precio REAL, moneda TEXT, comision REAL, origen TEXT,
            corrida_id INTEGER, creado TEXT)""",
            """CREATE TABLE ordenes (id INTEGER PRIMARY KEY, creado TEXT, entorno TEXT, corrida_id INTEGER,
            ticker TEXT, cantidad REAL, precio REAL, monto REAL, external_id TEXT, presupuesto_json TEXT,
            respuesta_json TEXT, estado TEXT, actualizado TEXT)""",
            """CREATE TABLE verificaciones (id INTEGER PRIMARY KEY, fecha TEXT, ticker TEXT, fuente TEXT,
            resultado TEXT, detalle_json TEXT, creado TEXT)""",
        ],
    ),
    (
        3,
        [
            """CREATE TABLE paquetes_plan (id INTEGER PRIMARY KEY, corrida_id INTEGER, huella TEXT,
            version_motor TEXT, json TEXT, creado TEXT)""",
            """CREATE TABLE planes (id INTEGER PRIMARY KEY, corrida_id INTEGER, fecha TEXT, perfil_riesgo TEXT,
            horizonte_meses INTEGER, monto_ars REAL, origen TEXT, tope_cvar REAL, huella TEXT,
            version_motor TEXT, estado TEXT, json TEXT, creado TEXT)""",
            """CREATE TABLE plan_posiciones (plan_id INTEGER, ticker TEXT, clase TEXT, peso REAL, precio REAL,
            moneda TEXT, ccl REAL, PRIMARY KEY (plan_id, ticker))""",
            """CREATE TABLE plan_resultados (plan_id INTEGER PRIMARY KEY, fecha_cierre TEXT, resultado_usd REAL,
            esperado_usd REAL, p10 REAL, p90 REAL, var REAL, dentro_del_rango INTEGER, supero_var INTEGER,
            creado TEXT)""",
            """CREATE TABLE validaciones_plan (id INTEGER PRIMARY KEY, fecha TEXT, version_motor TEXT,
            horizonte INTEGER, perfil_riesgo TEXT, json TEXT, creado TEXT)""",
        ],
    ),
    (
        4,
        [
            """CREATE TABLE respuestas_fuente (clave TEXT PRIMARY KEY, fuente TEXT NOT NULL, url TEXT NOT NULL,
            obtenido TEXT NOT NULL, estado_http INTEGER NOT NULL, etag TEXT, ultima_modificacion TEXT,
            cuerpo BLOB NOT NULL, bytes INTEGER NOT NULL) STRICT""",
            """CREATE TABLE salud_fuentes (id INTEGER PRIMARY KEY, momento TEXT NOT NULL, fuente TEXT NOT NULL,
            ok INTEGER NOT NULL, desde_copia INTEGER NOT NULL, antiguedad_dias REAL, duracion_ms INTEGER,
            detalle TEXT) STRICT""",
            "CREATE TABLE feriados (fecha TEXT PRIMARY KEY, motivo TEXT, fuente TEXT NOT NULL) STRICT",
        ],
    ),
    (
        5,
        [
            """CREATE TABLE pruebas_reglas (id INTEGER PRIMARY KEY, momento TEXT NOT NULL, corrida_id INTEGER,
            regla TEXT NOT NULL, parametros_json TEXT NOT NULL, huella_regla TEXT NOT NULL,
            ventanas_ganadas_pct REAL, cond_ventanas INTEGER NOT NULL, p_valor REAL, p_valor_holm REAL,
            cond_confianza INTEGER NOT NULL, caida_regla_pct REAL, caida_referencia_pct REAL,
            cond_riesgo INTEGER NOT NULL, exceso_primera_mitad REAL, exceso_segunda_mitad REAL,
            cond_estabilidad INTEGER NOT NULL, aprueba INTEGER NOT NULL, semilla INTEGER NOT NULL,
            version_motor TEXT NOT NULL) STRICT""",
        ],
    ),
]


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def version(base):
    return base.execute("SELECT COALESCE(MAX(version), 0) FROM version_esquema").fetchone()[0]
