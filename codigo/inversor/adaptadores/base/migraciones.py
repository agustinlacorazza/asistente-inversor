"""Migraciones numeradas del esquema SQLite (nunca destructivas)."""

from datetime import datetime, timezone


def _triggers_inmutable(tabla: str, titulo: str) -> list[str]:
    return [
        f"CREATE TRIGGER trg_{tabla}_no_borrar BEFORE DELETE ON {tabla} "
        f"BEGIN SELECT RAISE(ABORT, 'No se pueden borrar {titulo}.'); END",
        f"CREATE TRIGGER trg_{tabla}_no_modificar BEFORE UPDATE ON {tabla} "
        f"BEGIN SELECT RAISE(ABORT, 'No se pueden modificar {titulo}.'); END",
    ]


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
    (
        6,
        [
            """CREATE TABLE trabajos (id TEXT PRIMARY KEY, tipo TEXT NOT NULL
            CHECK (tipo IN ('informe_mensual','planes','actualizar_datos','analisis_ia')),
            estado TEXT NOT NULL CHECK (estado IN ('en_cola','corriendo','terminado','fallido','cancelado',
                                                   'interrumpido','colgado')),
            carril TEXT NOT NULL CHECK (carril IN ('calculo','ia')), padre_id TEXT REFERENCES trabajos(id),
            opciones_json TEXT NOT NULL, creado TEXT NOT NULL, iniciado TEXT, terminado TEXT, error TEXT,
            corrida_id INTEGER, analisis_id INTEGER) STRICT""",
            "CREATE INDEX trabajos_por_carril ON trabajos (carril, creado)",
            """CREATE TABLE eventos_trabajo (trabajo_id TEXT NOT NULL REFERENCES trabajos(id), orden INTEGER NOT NULL,
            momento TEXT NOT NULL, tipo TEXT NOT NULL CHECK (tipo IN ('paso','detalle','aviso','seccion_lista','fin')),
            paso TEXT NOT NULL, datos_json TEXT NOT NULL, PRIMARY KEY (trabajo_id, orden)) STRICT""",
            """CREATE TABLE comisiones_persona (id INTEGER PRIMARY KEY,
            broker TEXT NOT NULL CHECK (broker IN ('balanz','cocos','iol','bull','ppi','ieb','otro')),
            plan TEXT NOT NULL, clase TEXT NOT NULL, campo TEXT NOT NULL, valor TEXT, desde TEXT NOT NULL,
            nota TEXT NOT NULL DEFAULT '', creado TEXT NOT NULL) STRICT""",
            """CREATE TABLE auditoria (id INTEGER PRIMARY KEY, momento TEXT NOT NULL, accion TEXT NOT NULL,
            objeto TEXT, detalle_json TEXT NOT NULL, hash_anterior TEXT NOT NULL, hash TEXT NOT NULL) STRICT""",
            "CREATE TABLE preferencias "
            "(clave TEXT PRIMARY KEY, valor_json TEXT NOT NULL, actualizado TEXT NOT NULL) STRICT",
            """CREATE TABLE analisis_ia (id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            version INTEGER NOT NULL, trabajo_id TEXT, proveedor TEXT, modelo TEXT,
            estado TEXT NOT NULL CHECK (
                estado IN ('en_curso','completo','parcial','fallido','cancelado','reutilizado')
            ),
            creado TEXT NOT NULL, terminado TEXT, costo_usd TEXT, reutilizado_de INTEGER REFERENCES analisis_ia(id),
            variante_json TEXT, UNIQUE (corrida_id, version)) STRICT""",
            """CREATE TABLE secciones_ia (
            id INTEGER PRIMARY KEY, analisis_id INTEGER NOT NULL REFERENCES analisis_ia(id),
            seccion TEXT NOT NULL CHECK (seccion IN ('planes','resumen','argentina','mundo','que_vigilar','costos',
                                                     'propuesta')),
            intento INTEGER NOT NULL, estado TEXT NOT NULL CHECK (estado IN ('lista','fallida','no_disponible')),
            contenido_json TEXT, fuentes_json TEXT NOT NULL DEFAULT '{}', proveedor TEXT, modelo TEXT, respaldo_de TEXT,
            motivo TEXT, duracion_ms INTEGER, tokens_entrada INTEGER, tokens_salida INTEGER, costo_usd TEXT,
            quitadas INTEGER NOT NULL DEFAULT 0, creado TEXT NOT NULL,
            UNIQUE (analisis_id, seccion, intento)) STRICT""",
            """CREATE TABLE elecciones_variante (
            id INTEGER PRIMARY KEY, corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            variante TEXT NOT NULL CHECK (variante IN ('reglas','con_ajustes_ia')), analisis_version INTEGER,
            momento TEXT NOT NULL) STRICT""",
            """CREATE TABLE contadores_seguridad (clave TEXT PRIMARY KEY, fallos INTEGER NOT NULL,
            bloqueado_hasta TEXT, actualizado TEXT NOT NULL) STRICT""",
        ],
    ),
    (
        7,
        [
            """CREATE TRIGGER trg_corridas_no_borrar BEFORE DELETE ON corridas
            BEGIN SELECT RAISE(ABORT, 'No se pueden borrar corridas históricas.'); END""",
            """CREATE TRIGGER trg_corridas_no_modificar BEFORE UPDATE OF json, fecha, estado, creado ON corridas
            WHEN OLD.json <> '{}'
            BEGIN SELECT RAISE(ABORT, 'Una corrida guardada no se puede modificar.'); END""",
            """CREATE TRIGGER trg_corridas_aprobada_una_vez BEFORE UPDATE OF aprobada ON corridas
            WHEN OLD.aprobada IS NOT NULL
            BEGIN SELECT RAISE(ABORT, 'La corrida ya fue aprobada previamente.'); END""",
            *[
                stmt
                for tabla, titulo in (
                    ("recomendaciones", "recomendaciones"),
                    ("paquetes_plan", "paquetes de planes"),
                    ("plan_posiciones", "posiciones de planes"),
                    ("plan_resultados", "resultados de planes"),
                    ("validaciones_plan", "validaciones de planes"),
                    ("aportes", "aportes"),
                    ("perfiles", "perfiles"),
                    ("operaciones", "operaciones"),
                    ("auditoria", "registros de auditoría"),
                    ("llamadas_ia", "registros de llamadas de IA"),
                    ("comisiones_persona", "comisiones declaradas"),
                    ("secciones_ia", "secciones de análisis de IA"),
                    ("elecciones_variante", "elecciones de variante"),
                )
                for stmt in _triggers_inmutable(tabla, titulo)
            ],
            """CREATE TRIGGER trg_planes_no_borrar BEFORE DELETE ON planes
            BEGIN SELECT RAISE(ABORT, 'No se pueden borrar planes históricos.'); END""",
            """CREATE TRIGGER trg_planes_solo_estado BEFORE UPDATE ON planes
            WHEN OLD.corrida_id IS NOT NEW.corrida_id OR OLD.fecha IS NOT NEW.fecha
                 OR OLD.perfil_riesgo IS NOT NEW.perfil_riesgo
                 OR OLD.horizonte_meses IS NOT NEW.horizonte_meses
                 OR OLD.monto_ars IS NOT NEW.monto_ars OR OLD.origen IS NOT NEW.origen
                 OR OLD.tope_cvar IS NOT NEW.tope_cvar OR OLD.huella IS NOT NEW.huella
                 OR OLD.version_motor IS NOT NEW.version_motor OR OLD.json IS NOT NEW.json
                 OR OLD.creado IS NOT NEW.creado
            BEGIN SELECT RAISE(ABORT, 'En un plan guardado solo se puede actualizar su estado.'); END""",
            """CREATE TRIGGER trg_ordenes_no_borrar BEFORE DELETE ON ordenes
            BEGIN SELECT RAISE(ABORT, 'No se pueden borrar órdenes históricas.'); END""",
            """CREATE TRIGGER trg_ordenes_campos_inmutables BEFORE UPDATE ON ordenes
            WHEN OLD.creado IS NOT NEW.creado OR OLD.entorno IS NOT NEW.entorno
                 OR OLD.corrida_id IS NOT NEW.corrida_id OR OLD.ticker IS NOT NEW.ticker
                 OR OLD.cantidad IS NOT NEW.cantidad OR OLD.precio IS NOT NEW.precio
                 OR OLD.monto IS NOT NEW.monto OR OLD.presupuesto_json IS NOT NEW.presupuesto_json
            BEGIN SELECT RAISE(ABORT, 'No se pueden alterar los datos originales de una orden.'); END""",
            """CREATE TRIGGER trg_analisis_ia_no_borrar BEFORE DELETE ON analisis_ia
            BEGIN SELECT RAISE(ABORT, 'No se pueden borrar análisis de IA.'); END""",
            """CREATE TRIGGER trg_analisis_ia_estado BEFORE UPDATE OF estado ON analisis_ia
            WHEN OLD.estado NOT IN ('en_curso','parcial')
            BEGIN SELECT RAISE(ABORT, 'No se puede cambiar el estado de un análisis ya cerrado.'); END""",
            """CREATE TRIGGER trg_analisis_ia_variante BEFORE UPDATE OF variante_json ON analisis_ia
            WHEN OLD.variante_json IS NOT NULL
            BEGIN SELECT RAISE(ABORT, 'La variante de un análisis no se puede sobrescribir.'); END""",
            """CREATE TRIGGER trg_analisis_ia_inmutable BEFORE UPDATE ON analisis_ia
            WHEN OLD.corrida_id IS NOT NEW.corrida_id OR OLD.version IS NOT NEW.version
                 OR OLD.trabajo_id IS NOT NEW.trabajo_id OR OLD.proveedor IS NOT NEW.proveedor
                 OR OLD.modelo IS NOT NEW.modelo OR OLD.creado IS NOT NEW.creado
                 OR OLD.reutilizado_de IS NOT NEW.reutilizado_de
            BEGIN SELECT RAISE(ABORT, 'No se pueden alterar los metadatos de origen de un análisis de IA.'); END""",
        ],
    ),
    (
        8,
        [
            "ALTER TABLE llamadas_ia ADD COLUMN momento TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN trabajo_id TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN proveedor TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN modelo TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN nivel TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN tarea TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN seccion TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN estado TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN tipo_error TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN http_estado INTEGER",
            "ALTER TABLE llamadas_ia ADD COLUMN intento INTEGER",
            "ALTER TABLE llamadas_ia ADD COLUMN respaldo_de TEXT",
            "ALTER TABLE llamadas_ia ADD COLUMN desde_cache INTEGER",
            "ALTER TABLE llamadas_ia ADD COLUMN latencia_ms INTEGER",
            "ALTER TABLE llamadas_ia ADD COLUMN primer_token_ms INTEGER",
            "ALTER TABLE llamadas_ia ADD COLUMN entrada_cacheada INTEGER",
            "ALTER TABLE llamadas_ia ADD COLUMN busquedas INTEGER",
            "CREATE INDEX IF NOT EXISTS llamadas_ia_por_momento ON llamadas_ia (momento)",
            """CREATE TABLE IF NOT EXISTS cuota_ia (
            proveedor TEXT NOT NULL, clave_huella TEXT NOT NULL, modelo TEXT NOT NULL,
            dia TEXT NOT NULL, pedidos INTEGER NOT NULL, tokens INTEGER NOT NULL,
            PRIMARY KEY (proveedor, clave_huella, modelo, dia)) STRICT""",
            """CREATE TABLE IF NOT EXISTS cache_ia (
            clave TEXT PRIMARY KEY, respuesta_json TEXT NOT NULL, creado TEXT NOT NULL,
            expira TEXT NOT NULL) STRICT""",
        ],
    ),
    (
        9,
        [
            "ALTER TABLE analisis_ia ADD COLUMN huella_foto TEXT",
            "ALTER TABLE analisis_ia ADD COLUMN huella_config TEXT",
            "ALTER TABLE analisis_ia ADD COLUMN huella_textos TEXT",
            "ALTER TABLE analisis_ia ADD COLUMN analistas_de INTEGER",
            (
                "CREATE INDEX IF NOT EXISTS analisis_ia_por_huella "
                "ON analisis_ia (huella_foto, huella_config, huella_textos)"
            ),
            """CREATE TABLE IF NOT EXISTS resultados_analistas (
            id INTEGER PRIMARY KEY, analisis_id INTEGER NOT NULL REFERENCES analisis_ia(id),
            tarea TEXT NOT NULL, contenido_json TEXT NOT NULL, fuentes_json TEXT NOT NULL,
            creado TEXT NOT NULL, UNIQUE (analisis_id, tarea)) STRICT""",
            *_triggers_inmutable("resultados_analistas", "resultados de analistas"),
        ],
    ),
    (
        10,
        [
            "ALTER TABLE tenencias ADD COLUMN importacion_id INTEGER",
            "ALTER TABLE tenencias ADD COLUMN fila_origen INTEGER",
            "ALTER TABLE tenencias ADD COLUMN precio_promedio TEXT",
            """CREATE TABLE IF NOT EXISTS importaciones_tenencias (
            id INTEGER PRIMARY KEY, momento TEXT NOT NULL, archivo_huella TEXT NOT NULL,
            filas INTEGER NOT NULL, mapeo_id INTEGER, estado TEXT NOT NULL) STRICT""",
            """CREATE TABLE IF NOT EXISTS mapeos_importacion (
            id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, broker TEXT,
            columnas_json TEXT NOT NULL, creado TEXT NOT NULL) STRICT""",
        ],
    ),
    (
        12,
        [
            """CREATE TABLE documentos (
            id INTEGER PRIMARY KEY,
            fuente TEXT NOT NULL,
            origen TEXT NOT NULL CHECK (origen IN ('feed','pagina_oficial','busqueda_ia')),
            url TEXT NOT NULL,
            url_segura INTEGER NOT NULL CHECK (url_segura IN (0,1)),
            huella_url TEXT NOT NULL,
            titulo TEXT NOT NULL,
            resumen TEXT,
            texto TEXT,
            texto_purgado TEXT,
            idioma TEXT NOT NULL,
            ambito TEXT NOT NULL CHECK (ambito IN ('nacional','internacional')),
            oficial INTEGER NOT NULL CHECK (oficial IN (0,1)),
            publicado TEXT,
            obtenido TEXT NOT NULL,
            marcas_json TEXT NOT NULL DEFAULT '[]',
            huella_contenido TEXT NOT NULL,
            reemplaza_a INTEGER REFERENCES documentos(id),
            UNIQUE (huella_url, huella_contenido)) STRICT""",
            "CREATE INDEX documentos_por_obtenido ON documentos (obtenido)",
            "CREATE INDEX documentos_por_fuente ON documentos (fuente, obtenido)",
            "CREATE INDEX documentos_por_url ON documentos (huella_url, id)",
            """CREATE TRIGGER trg_documentos_no_borrar BEFORE DELETE ON documentos
            BEGIN SELECT RAISE(ABORT, 'documentos: solo agregar'); END""",
            """CREATE TRIGGER trg_documentos_solo_purga BEFORE UPDATE ON documentos
            WHEN NOT (OLD.texto IS NOT NULL AND NEW.texto IS NULL AND OLD.texto_purgado IS NULL
                      AND NEW.texto_purgado IS NOT NULL
                      AND NEW.id IS OLD.id AND NEW.fuente IS OLD.fuente AND NEW.url IS OLD.url
                      AND NEW.titulo IS OLD.titulo AND NEW.resumen IS OLD.resumen
                      AND NEW.publicado IS OLD.publicado AND NEW.obtenido IS OLD.obtenido
                      AND NEW.huella_url IS OLD.huella_url AND NEW.huella_contenido IS OLD.huella_contenido
                      AND NEW.marcas_json IS OLD.marcas_json AND NEW.reemplaza_a IS OLD.reemplaza_a
                      AND NEW.origen IS OLD.origen AND NEW.url_segura IS OLD.url_segura
                      AND NEW.idioma IS OLD.idioma AND NEW.ambito IS OLD.ambito AND NEW.oficial IS OLD.oficial)
            BEGIN SELECT RAISE(ABORT, 'documentos: solo se puede purgar el texto'); END""",
            """CREATE TABLE clasificaciones (
            documento_id INTEGER NOT NULL REFERENCES documentos(id),
            version_clasificador TEXT NOT NULL,
            ejes_json TEXT NOT NULL,
            instrumentos_json TEXT NOT NULL,
            entidades_json TEXT NOT NULL,
            creado TEXT NOT NULL,
            PRIMARY KEY (documento_id, version_clasificador)) STRICT""",
            """CREATE TABLE trabajos_m12 (
            id TEXT PRIMARY KEY,
            tipo TEXT NOT NULL CHECK (
                tipo IN ('informe_mensual','planes','actualizar_datos','analisis_ia','ingesta_noticias')
            ),
            estado TEXT NOT NULL CHECK (
                estado IN ('en_cola','corriendo','terminado','fallido','cancelado','interrumpido','colgado')
            ),
            carril TEXT NOT NULL CHECK (carril IN ('calculo','ia')),
            padre_id TEXT REFERENCES trabajos_m12(id),
            opciones_json TEXT NOT NULL,
            creado TEXT NOT NULL,
            iniciado TEXT,
            terminado TEXT,
            error TEXT,
            corrida_id INTEGER,
            analisis_id INTEGER) STRICT""",
            """INSERT INTO trabajos_m12 (
                id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado,
                error, corrida_id, analisis_id
            ) SELECT
                id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado,
                error, corrida_id, analisis_id
            FROM trabajos""",
            "DROP TABLE trabajos",
            "ALTER TABLE trabajos_m12 RENAME TO trabajos",
            "CREATE INDEX trabajos_por_carril ON trabajos (carril, creado)",
        ],
    ),
    (
        13,
        [
            """CREATE TABLE dossiers (
            id INTEGER PRIMARY KEY,
            corrida_id INTEGER REFERENCES corridas(id),
            desde TEXT NOT NULL,
            hasta TEXT NOT NULL,
            version_clasificador TEXT NOT NULL,
            version_dossier TEXT NOT NULL,
            perfil TEXT NOT NULL CHECK (perfil IN ('normal','compacto')),
            contenido_json TEXT NOT NULL,
            documentos INTEGER NOT NULL,
            fuentes INTEGER NOT NULL,
            huella TEXT NOT NULL,
            creado TEXT NOT NULL,
            UNIQUE (corrida_id, perfil, huella)) STRICT""",
            "CREATE INDEX dossiers_por_corrida ON dossiers (corrida_id, perfil, id DESC)",
            *_triggers_inmutable("dossiers", "dossiers"),
        ],
    ),
    (
        14,
        [
            """CREATE TABLE hechos (
            id INTEGER PRIMARY KEY,
            analisis_id INTEGER NOT NULL REFERENCES analisis_ia(id),
            dossier_id INTEGER NOT NULL REFERENCES dossiers(id),
            eje TEXT NOT NULL,
            codigo TEXT,
            estado TEXT NOT NULL CHECK (estado IN ('valido','descartado')),
            motivo TEXT,
            contenido_json TEXT NOT NULL,
            huella_bloque TEXT NOT NULL,
            huella_textos TEXT NOT NULL,
            proveedor TEXT,
            modelo TEXT,
            reutilizado_de INTEGER REFERENCES hechos(id),
            creado TEXT NOT NULL,
            UNIQUE (analisis_id, codigo)) STRICT""",
            "CREATE INDEX hechos_por_bloque ON hechos (huella_bloque, modelo, huella_textos)",
            "CREATE INDEX hechos_por_analisis ON hechos (analisis_id, eje, id)",
            *_triggers_inmutable("hechos", "hechos"),
        ],
    ),
    (
        15,
        [
            """CREATE TABLE tesis (
            id INTEGER PRIMARY KEY,
            analisis_id INTEGER NOT NULL UNIQUE REFERENCES analisis_ia(id),
            corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            dossier_id INTEGER REFERENCES dossiers(id),
            tesis_anterior_id INTEGER REFERENCES tesis(id),
            fecha TEXT NOT NULL,
            estado TEXT NOT NULL CHECK (estado IN ('lista','parcial')),
            contenido_json TEXT NOT NULL,
            revision_json TEXT,
            quitadas INTEGER NOT NULL DEFAULT 0,
            proveedor TEXT,
            modelo TEXT,
            huella TEXT NOT NULL,
            creado TEXT NOT NULL) STRICT""",
            "CREATE INDEX tesis_por_corrida ON tesis (corrida_id, id DESC)",
            *_triggers_inmutable("tesis", "tesis"),
            """CREATE TABLE secciones_ia_m15 (
            id INTEGER PRIMARY KEY, analisis_id INTEGER NOT NULL REFERENCES analisis_ia(id),
            seccion TEXT NOT NULL CHECK (seccion IN ('planes','resumen','argentina','mundo','que_vigilar','costos',
                                                     'propuesta','vision')),
            intento INTEGER NOT NULL,
            estado TEXT NOT NULL CHECK (estado IN ('lista','fallida','no_disponible','parcial')),
            contenido_json TEXT, fuentes_json TEXT NOT NULL DEFAULT '{}', proveedor TEXT, modelo TEXT, respaldo_de TEXT,
            motivo TEXT, duracion_ms INTEGER, tokens_entrada INTEGER, tokens_salida INTEGER, costo_usd TEXT,
            quitadas INTEGER NOT NULL DEFAULT 0, creado TEXT NOT NULL,
            UNIQUE (analisis_id, seccion, intento)) STRICT""",
            """INSERT INTO secciones_ia_m15 (
                id, analisis_id, seccion, intento, estado, contenido_json, fuentes_json, proveedor, modelo,
                respaldo_de, motivo, duracion_ms, tokens_entrada, tokens_salida, costo_usd, quitadas, creado
            ) SELECT
                id, analisis_id, seccion, intento, estado, contenido_json, fuentes_json, proveedor, modelo,
                respaldo_de, motivo, duracion_ms, tokens_entrada, tokens_salida, costo_usd, quitadas, creado
            FROM secciones_ia""",
            "DROP TABLE secciones_ia",
            "ALTER TABLE secciones_ia_m15 RENAME TO secciones_ia",
            *_triggers_inmutable("secciones_ia", "secciones de análisis de IA"),
        ],
    ),
    (
        16,
        [
            """CREATE TABLE senales (
            id INTEGER PRIMARY KEY,
            tesis_id INTEGER NOT NULL REFERENCES tesis(id),
            codigo TEXT NOT NULL,
            serie TEXT NOT NULL,
            condicion TEXT NOT NULL CHECK (condicion IN ('sube','baja')),
            magnitud TEXT NOT NULL CHECK (magnitud IN ('leve','moderada','fuerte')),
            plazo_dias INTEGER NOT NULL,
            escenario TEXT NOT NULL CHECK (escenario IN ('base','favorable','adverso')),
            descripcion TEXT NOT NULL,
            vence TEXT NOT NULL,
            creado TEXT NOT NULL,
            UNIQUE (tesis_id, codigo)) STRICT""",
            "CREATE INDEX senales_por_vencimiento ON senales (vence)",
            *_triggers_inmutable("senales", "señales"),
            """CREATE TABLE evaluaciones_senal (
            id INTEGER PRIMARY KEY,
            senal_id INTEGER NOT NULL REFERENCES senales(id),
            corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            version_metodo TEXT NOT NULL,
            valor_inicio TEXT, valor_fin TEXT, cambio TEXT, sigma TEXT, cambio_en_sigmas TEXT,
            ventanas INTEGER,
            resultado TEXT NOT NULL CHECK (resultado IN ('cumplida','no_cumplida','sin_datos')),
            procedencia_json TEXT NOT NULL,
            creado TEXT NOT NULL,
            UNIQUE (senal_id, version_metodo)) STRICT""",
            *_triggers_inmutable("evaluaciones_senal", "evaluaciones de señales"),
        ],
    ),
    (
        17,
        [
            """CREATE TABLE propuestas_ia (
            id INTEGER PRIMARY KEY,
            corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            analisis_version INTEGER NOT NULL,
            origen TEXT NOT NULL CHECK (origen IN ('analisis','consulta')),
            consulta_id INTEGER,
            grupo TEXT NOT NULL DEFAULT '',
            objetivo TEXT NOT NULL,
            tipo_objetivo TEXT NOT NULL CHECK (tipo_objetivo IN ('clase','instrumento','desconocido')),
            pedido_pp REAL NOT NULL,
            aplicable_pp REAL NOT NULL,
            motivo TEXT NOT NULL,
            evidencia_json TEXT NOT NULL,
            estado TEXT NOT NULL CHECK (
                estado IN ('aplicable','acotada','contradice_tesis','sin_respaldo','fuera_de_cartera')
            ),
            limite_json TEXT,
            creado TEXT NOT NULL) STRICT""",
            "CREATE INDEX idx_propuestas_ia_corrida ON propuestas_ia (corrida_id, analisis_version, id)",
            *_triggers_inmutable("propuestas_ia", "propuestas de IA"),
            """CREATE TABLE consultas_ia (
            id INTEGER PRIMARY KEY,
            corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            analisis_version INTEGER,
            chip TEXT,
            pregunta_saneada TEXT,
            estado TEXT NOT NULL CHECK (estado IN ('en_curso','lista','fallida','cancelada')),
            respuesta_json TEXT,
            proveedor TEXT,
            costo_usd TEXT,
            creado TEXT NOT NULL,
            cerrado TEXT) STRICT""",
            "CREATE INDEX idx_consultas_ia_corrida ON consultas_ia (corrida_id, id)",
            "CREATE TRIGGER trg_consultas_ia_no_borrar BEFORE DELETE ON consultas_ia "
            "BEGIN SELECT RAISE(ABORT, 'No se pueden borrar consultas de IA.'); END",
            """CREATE TRIGGER trg_consultas_ia_solo_cierre BEFORE UPDATE ON consultas_ia
            WHEN NEW.id IS NOT OLD.id
              OR NEW.corrida_id IS NOT OLD.corrida_id
              OR NEW.analisis_version IS NOT OLD.analisis_version
              OR NEW.chip IS NOT OLD.chip
              OR NEW.pregunta_saneada IS NOT OLD.pregunta_saneada
              OR NEW.creado IS NOT OLD.creado
            BEGIN SELECT RAISE(ABORT, 'Solo se puede actualizar el resultado de consultas de IA.'); END""",
            """CREATE TABLE aprobaciones_decision (
            id INTEGER PRIMARY KEY,
            corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            huella_contexto TEXT NOT NULL,
            entrada_json TEXT NOT NULL,
            resultado_json TEXT NOT NULL,
            coincide INTEGER NOT NULL CHECK (coincide IN (0,1)),
            momento TEXT NOT NULL) STRICT""",
            "CREATE INDEX idx_aprobaciones_decision_corrida ON aprobaciones_decision (corrida_id, id)",
            *_triggers_inmutable("aprobaciones_decision", "aprobaciones de decisión"),
        ],
    ),
    (
        18,
        [
            """CREATE TABLE trabajos_m18 (
            id TEXT PRIMARY KEY,
            tipo TEXT NOT NULL CHECK (
                tipo IN (
                    'informe_mensual','planes','actualizar_datos','analisis_ia','ingesta_noticias','consulta_ia'
                )
            ),
            estado TEXT NOT NULL CHECK (
                estado IN ('en_cola','corriendo','terminado','fallido','cancelado','interrumpido','colgado')
            ),
            carril TEXT NOT NULL CHECK (carril IN ('calculo','ia')),
            padre_id TEXT REFERENCES trabajos_m18(id),
            opciones_json TEXT NOT NULL,
            creado TEXT NOT NULL,
            iniciado TEXT,
            terminado TEXT,
            error TEXT,
            corrida_id INTEGER,
            analisis_id INTEGER) STRICT""",
            """INSERT INTO trabajos_m18 (
                id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado,
                error, corrida_id, analisis_id
            ) SELECT
                id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado,
                error, corrida_id, analisis_id
            FROM trabajos""",
            "DROP TABLE trabajos",
            "ALTER TABLE trabajos_m18 RENAME TO trabajos",
            "CREATE INDEX trabajos_por_carril ON trabajos (carril, creado)",
        ],
    ),
    (
        19,
        [
            """CREATE TABLE lotes_orden (
            id INTEGER PRIMARY KEY,
            corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            aprobacion_id INTEGER NOT NULL,
            broker TEXT NOT NULL,
            entorno TEXT NOT NULL CHECK (entorno IN ('manual','ppi_prueba','ppi_real')),
            creado TEXT NOT NULL) STRICT""",
            *_triggers_inmutable("lotes_orden", "lotes de órdenes"),
            """CREATE TABLE ordenes_v4 (
            id INTEGER PRIMARY KEY,
            lote_id INTEGER NOT NULL REFERENCES lotes_orden(id),
            ticker TEXT NOT NULL,
            lado TEXT NOT NULL CHECK (lado IN ('compra','venta')),
            cantidad INTEGER NOT NULL CHECK (cantidad > 0),
            precio_limite TEXT NOT NULL,
            tolerancia_pct TEXT NOT NULL,
            monto_estimado TEXT NOT NULL,
            costo_estimado TEXT,
            creado TEXT NOT NULL) STRICT""",
            *_triggers_inmutable("ordenes_v4", "órdenes"),
            """CREATE TABLE eventos_orden (
            id INTEGER PRIMARY KEY,
            orden_id INTEGER NOT NULL REFERENCES ordenes_v4(id),
            estado TEXT NOT NULL CHECK (
                estado IN (
                    'borrador','confirmada','enviada','aceptada','rechazada',
                    'ejecutada','ejecutada_manual','cancelada','vencida'
                )
            ),
            detalle_json TEXT NOT NULL,
            momento TEXT NOT NULL) STRICT""",
            "CREATE INDEX idx_eventos_orden_orden ON eventos_orden (orden_id, id)",
            *_triggers_inmutable("eventos_orden", "eventos de órdenes"),
        ],
    ),
    (
        20,
        [
            """CREATE TABLE instrumentos (
            ticker TEXT PRIMARY KEY,
            tipo TEXT NOT NULL CHECK (
                tipo IN (
                    'bono_usd','bono_cer','bono_tamar','bono_dual','bono_dl','on','bopreal',
                    'letra','cedear','accion_ar','fci'
                )
            ),
            emisor TEXT NOT NULL,
            ley TEXT CHECK (ley IN ('ny','ar') OR ley IS NULL),
            moneda_emision TEXT NOT NULL CHECK (moneda_emision IN ('ARS','USD')),
            moneda_pago TEXT NOT NULL CHECK (moneda_pago IN ('ARS','USD','USD_MEP','USD_CCL')),
            indexacion TEXT NOT NULL CHECK (
                indexacion IN ('ninguna','cer','tamar','badlar','a3500','dual_tamar_fija')
            ),
            vencimiento TEXT,
            lamina_minima TEXT,
            estado TEXT NOT NULL CHECK (estado IN ('analizado','sin_cronograma','sin_precio')),
            fuente_prospecto TEXT,
            actualizado TEXT NOT NULL) STRICT""",
            """CREATE TABLE verificaciones_cronograma (
            id INTEGER PRIMARY KEY,
            ticker TEXT NOT NULL,
            fecha TEXT NOT NULL,
            tipo TEXT NOT NULL CHECK (tipo IN ('prospecto','broker')),
            referencia TEXT NOT NULL,
            campo TEXT NOT NULL CHECK (campo IN ('flujos','tir','paridad','valor_tecnico')),
            esperado TEXT,
            obtenido TEXT,
            tolerancia TEXT,
            resultado TEXT NOT NULL CHECK (resultado IN ('ok','difiere','sin_dato')),
            creado TEXT NOT NULL) STRICT""",
            "CREATE INDEX idx_verificaciones_cronograma_ticker ON verificaciones_cronograma (ticker, fecha)",
            *_triggers_inmutable("verificaciones_cronograma", "verificaciones de cronograma"),
        ],
    ),
    (
        21,
        [
            """CREATE TABLE seguimiento_recomendaciones (
            id INTEGER PRIMARY KEY,
            corrida_id INTEGER NOT NULL REFERENCES corridas(id),
            horizonte_meses INTEGER NOT NULL CHECK (horizonte_meses IN (1,3,6,12)),
            fecha_evaluacion TEXT NOT NULL,
            rend_recomendada TEXT,
            rend_fija TEXT,
            rend_sp500 TEXT,
            incluye_flujos INTEGER NOT NULL CHECK (incluye_flujos IN (0,1)),
            procedencia_json TEXT NOT NULL,
            version_metodo INTEGER NOT NULL,
            creado TEXT NOT NULL,
            UNIQUE (corrida_id, horizonte_meses, version_metodo)) STRICT""",
            """CREATE INDEX idx_seguimiento_rec_horizonte
            ON seguimiento_recomendaciones (horizonte_meses, fecha_evaluacion)""",
            *_triggers_inmutable("seguimiento_recomendaciones", "seguimiento de recomendaciones"),
        ],
    ),
    (
        22,
        [
            """CREATE TABLE seguimiento_mensual (
            id INTEGER PRIMARY KEY,
            plan_id INTEGER NOT NULL REFERENCES planes(id),
            mes TEXT NOT NULL,
            r_pesos REAL NOT NULL,
            inflacion REAL NOT NULL,
            fuente_inflacion TEXT NOT NULL CHECK (fuente_inflacion IN ('indec','estimada')),
            real REAL NOT NULL,
            creado TEXT NOT NULL,
            UNIQUE (plan_id, mes, fuente_inflacion)) STRICT""",
            "CREATE INDEX idx_seguimiento_mensual_plan ON seguimiento_mensual (plan_id, mes)",
            *_triggers_inmutable("seguimiento_mensual", "meses de seguimiento de planes"),
            """CREATE TABLE planes_reemplazados (
            plan_id INTEGER PRIMARY KEY REFERENCES planes(id),
            reemplazado_por INTEGER NOT NULL REFERENCES planes(id),
            fecha TEXT NOT NULL,
            creado TEXT NOT NULL) STRICT""",
            *_triggers_inmutable("planes_reemplazados", "planes reemplazados"),
        ],
    ),
    (
        23,
        [
            """CREATE TABLE trabajos_m23 (
            id TEXT PRIMARY KEY,
            tipo TEXT NOT NULL CHECK (
                tipo IN (
                    'informe_mensual','planes','actualizar_datos','analisis_ia','ingesta_noticias','consulta_ia',
                    'lectura_observatorio','estudio_economico'
                )
            ),
            estado TEXT NOT NULL CHECK (
                estado IN ('en_cola','corriendo','terminado','fallido','cancelado','interrumpido','colgado')
            ),
            carril TEXT NOT NULL CHECK (carril IN ('calculo','ia')),
            padre_id TEXT REFERENCES trabajos_m23(id),
            opciones_json TEXT NOT NULL,
            creado TEXT NOT NULL,
            iniciado TEXT,
            terminado TEXT,
            error TEXT,
            corrida_id INTEGER,
            analisis_id INTEGER) STRICT""",
            """INSERT INTO trabajos_m23 (
                id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado,
                error, corrida_id, analisis_id
            ) SELECT
                id, tipo, estado, carril, padre_id, opciones_json, creado, iniciado, terminado,
                error, corrida_id, analisis_id
            FROM trabajos""",
            "DROP TABLE trabajos",
            "ALTER TABLE trabajos_m23 RENAME TO trabajos",
            "CREATE INDEX trabajos_por_carril ON trabajos (carril, creado)",
        ],
    ),
    (
        24,
        [
            """CREATE TABLE estudios_economicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            corrida_id INTEGER,
            fecha TEXT NOT NULL,
            estado TEXT NOT NULL CHECK (estado IN ('ok','parcial','fallido','cancelado','no_disponible')),
            version_estudio TEXT NOT NULL,
            contenido_json TEXT NOT NULL,
            proveedores_json TEXT NOT NULL,
            costo_usd TEXT NOT NULL,
            creado TEXT NOT NULL) STRICT""",
            "CREATE INDEX idx_estudios_fecha ON estudios_economicos (fecha, id)",
            *_triggers_inmutable("estudios_economicos", "estudios económicos"),
        ],
    ),
    (
        25,
        [
            """CREATE TABLE tarifas_broker (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            broker TEXT NOT NULL,
            plan TEXT NOT NULL,
            fecha_lectura TEXT NOT NULL,
            descargado_en TEXT NOT NULL,
            url TEXT NOT NULL,
            hash_fragmento TEXT,
            vigente_desde TEXT,
            orientativo INTEGER NOT NULL CHECK (orientativo IN (0,1)),
            estado_extraccion TEXT NOT NULL CHECK (estado_extraccion IN ('ok','sin_dato','error')),
            motivo TEXT,
            tarifas_json TEXT NOT NULL,
            validacion TEXT NOT NULL CHECK (
                validacion IN ('valida','confirmada','retenida_cambio','retenida_escala','rechazada','sin_dato','error')
            ),
            hallazgos_json TEXT NOT NULL,
            confirma_a INTEGER REFERENCES tarifas_broker(id),
            creado TEXT NOT NULL) STRICT""",
            "CREATE INDEX idx_tarifas_broker ON tarifas_broker (broker, plan, id)",
            *_triggers_inmutable("tarifas_broker", "tarifas de brokers"),
        ],
    ),
]


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def version(base):
    return base.execute("SELECT COALESCE(MAX(version), 0) FROM version_esquema").fetchone()[0]
