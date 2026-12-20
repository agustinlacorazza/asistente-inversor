"""Repositorio SQLite que implementa el puerto de persistencia."""

from pathlib import Path

from inversor.adaptadores.base import (
    analisis_repo,
    aprobaciones_repo,
    auditoria,
    cartera_repo,
    comisiones_repo,
    conexion,
    consultas_repo,
    estudio_repo,
    migraciones,
    observatorio_repo,
    ordenes_repo,
    preferencias,
    propuestas_repo,
    renta_fija_repo,
    repositorios,
    respaldos,
    seguimiento_planes_repo,
    seguimiento_repo,
    tarifas_repo,
    telemetria_repo,
    trabajos_repo,
)


class RepositorioSQLite:
    """Envuelve una conexión SQLite y expone las operaciones de persistencia."""

    def __init__(self, conn):
        self.conexion = conn

    @classmethod
    def abrir(cls, ruta=None):
        return cls(conexion.abrir(ruta))

    def cerrar(self):
        self.conexion.close()

    def commit(self):
        self.conexion.commit()

    def respaldo(self, conservar=12):
        return respaldos.respaldar(self.conexion, conservar=conservar)

    def copia_en(self, carpeta, prefijo):
        return respaldos.copiar(self.conexion, carpeta, prefijo)

    def respaldo_para_actualizacion(self, version_destino):
        archivo = self.conexion.execute("PRAGMA database_list").fetchone()[2]
        if not archivo:
            return None
        self.conexion.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        carpeta = Path(archivo).parent / "copias"
        destino = respaldos.copiar(self.conexion, carpeta, f"antes-de-actualizar-a-{version_destino}")
        if not self.verificar_integridad(destino):
            raise RuntimeError(f"El respaldo {destino.name} no superó integrity_check.")
        return destino

    def verificar_integridad(self, ruta_archivo=None):
        import sqlite3

        if ruta_archivo is None:
            fila = self.conexion.execute("PRAGMA integrity_check").fetchone()
            return bool(fila and str(fila[0]).lower() == "ok")
        con = sqlite3.connect(ruta_archivo, timeout=10)
        try:
            fila = con.execute("PRAGMA integrity_check").fetchone()
            return bool(fila and str(fila[0]).lower() == "ok")
        finally:
            con.close()

    def version_esquema(self):
        return migraciones.version(self.conexion)

    def guardar_serie(self, serie, puntos, fuente, reemplazar=True):
        repositorios.guardar_serie(self.conexion, serie, puntos, fuente, reemplazar=reemplazar)

    def leer_serie(self, serie, desde=None, hasta=None):
        return repositorios.leer_serie(self.conexion, serie, desde=desde, hasta=hasta)

    def guardar_foto(self, nombre, datos):
        repositorios.guardar_foto(self.conexion, nombre, datos)

    def leer_foto(self, nombre):
        return repositorios.leer_foto(self.conexion, nombre)

    def fotos_anteriores(self, nombre, antes_de):
        return repositorios.fotos_anteriores(self.conexion, nombre, antes_de)

    def ultimas_fotos(self, nombre, cuantas=20):
        return repositorios.ultimas_fotos(self.conexion, nombre, cuantas)

    def guardar_corrida(self, estado, filas):
        return repositorios.guardar_corrida(self.conexion, estado, filas)

    def ultima_corrida(self):
        return repositorios.ultima_corrida(self.conexion)

    def aprobar(self, corrida):
        return repositorios.aprobar(self.conexion, corrida)

    def recomendaciones_por_mes(self, antes_de=None):
        return repositorios.recomendaciones_por_mes(self.conexion, antes_de=antes_de)

    def guardar_llamada_ia(self, corrida, rol, respuesta, entrada, salida, costo):
        repositorios.guardar_llamada_ia(self.conexion, corrida, rol, respuesta, entrada, salida, costo)

    def guardar_aporte(self, mes, monto):
        repositorios.guardar_aporte(self.conexion, mes, monto)

    def aporte_del_mes(self, mes):
        return repositorios.aporte_del_mes(self.conexion, mes)

    def guardar_paquete(self, corrida, paquete):
        repositorios.guardar_paquete(self.conexion, corrida, paquete)

    def leer_paquete(self, corrida=None):
        return repositorios.leer_paquete(self.conexion, corrida=corrida)

    def guardar_plan(self, corrida, plan, origen, posiciones):
        return repositorios.guardar_plan(self.conexion, corrida, plan, origen, posiciones)

    def existe_plan(self, huella, perfil_riesgo, horizonte, origen):
        return repositorios.existe_plan(self.conexion, huella, perfil_riesgo, horizonte, origen)

    def guardar_seguimiento_mensual(self, plan_id, filas):
        return seguimiento_planes_repo.guardar_seguimiento_mensual(self.conexion, plan_id, filas)

    def leer_seguimiento_mensual(self, plan_id):
        return seguimiento_planes_repo.leer_seguimiento_mensual(self.conexion, plan_id)

    def reemplazar_anteriores(self, plan_id):
        return seguimiento_planes_repo.reemplazar_anteriores(self.conexion, plan_id)

    def planes_seguidos(self):
        return seguimiento_planes_repo.planes_seguidos(self.conexion)

    def listar_planes(self, limite=200):
        return repositorios.listar_planes(self.conexion, limite=limite)

    def leer_plan(self, plan_id):
        return repositorios.leer_plan(self.conexion, plan_id)

    def planes_abiertos(self):
        return repositorios.planes_abiertos(self.conexion)

    def posiciones_de_plan(self, plan_id):
        return repositorios.posiciones_de_plan(self.conexion, plan_id)

    def guardar_resultado_plan(self, plan_id, resultado):
        repositorios.guardar_resultado_plan(self.conexion, plan_id, resultado)

    def resultados_de_planes(self):
        return repositorios.resultados_de_planes(self.conexion)

    def guardar_validacion(self, validacion):
        repositorios.guardar_validacion(self.conexion, validacion)

    def ultima_validacion(self):
        return repositorios.ultima_validacion(self.conexion)

    def ultima_fecha_serie(self, serie):
        return repositorios.ultima_fecha_serie(self.conexion, serie)

    def leer_cache(self, clave):
        return repositorios.leer_cache(self.conexion, clave)

    def guardar_cache(self, clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo):
        repositorios.guardar_cache(
            self.conexion, clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo
        )

    def registrar_salud_fuente(self, fuente, ok, desde_copia, antiguedad_dias, duracion_ms, detalle, momento=None):
        repositorios.registrar_salud_fuente(
            self.conexion, fuente, ok, desde_copia, antiguedad_dias, duracion_ms, detalle, momento=momento
        )

    def salud_fuentes_reciente(self, limite=100):
        return repositorios.salud_fuentes_reciente(self.conexion, limite=limite)

    def ultima_relectura_completa(self):
        return repositorios.ultima_relectura_completa(self.conexion)

    def guardar_feriados(self, filas, fuente):
        repositorios.guardar_feriados(self.conexion, filas, fuente)

    def leer_feriados(self, anio=None):
        return repositorios.leer_feriados(self.conexion, anio=anio)

    def registrar_prueba_regla(self, fila):
        repositorios.registrar_prueba_regla(self.conexion, fila)

    def huellas_reglas_probadas(self):
        return repositorios.huellas_reglas_probadas(self.conexion)

    def listar_pruebas_reglas(self, limite=200):
        return repositorios.listar_pruebas_reglas(self.conexion, limite=limite)

    def registrar_auditoria(self, accion, objeto=None, detalle=None):
        return auditoria.registrar(self.conexion, accion, objeto=objeto, detalle=detalle)

    def listar_auditoria(self, antes_de=None, limite=50):
        return auditoria.listar(self.conexion, antes_de=antes_de, limite=limite)

    def leer_preferencias(self):
        return preferencias.leer_todas(self.conexion)

    def guardar_preferencia(self, clave, valor):
        return preferencias.guardar(self.conexion, clave, valor)

    def listar_comisiones_persona(self):
        return comisiones_repo.listar_comisiones_persona(self.conexion)

    def agregar_comision_persona(self, *, broker, plan, clase, campo, valor, desde, nota=""):
        return comisiones_repo.agregar_comision_persona(
            self.conexion, broker=broker, plan=plan, clase=clase, campo=campo, valor=valor, desde=desde, nota=nota
        )

    def crear_trabajo(self, trabajo_id, tipo, carril, opciones, *, padre_id=None, corrida_id=None, analisis_id=None):
        return trabajos_repo.crear_trabajo(
            self.conexion,
            trabajo_id,
            tipo,
            carril,
            opciones,
            padre_id=padre_id,
            corrida_id=corrida_id,
            analisis_id=analisis_id,
        )

    def actualizar_trabajo(self, trabajo_id, **campos):
        trabajos_repo.actualizar_trabajo(self.conexion, trabajo_id, **campos)

    def leer_trabajo(self, trabajo_id):
        return trabajos_repo.leer_trabajo(self.conexion, trabajo_id)

    def trabajo_activo_en_carril(self, carril):
        return trabajos_repo.trabajo_activo_en_carril(self.conexion, carril)

    def listar_trabajos(self, limite=50):
        return trabajos_repo.listar_trabajos(self.conexion, limite=limite)

    def agregar_evento_trabajo(self, trabajo_id, orden, tipo, paso, datos, momento=None):
        return trabajos_repo.agregar_evento(self.conexion, trabajo_id, orden, tipo, paso, datos, momento=momento)

    def listar_eventos_trabajo(self, trabajo_id, despues_de_orden=0):
        return trabajos_repo.listar_eventos(self.conexion, trabajo_id, despues_de_orden=despues_de_orden)

    def interrumpir_trabajos_corriendo(self):
        return trabajos_repo.interrumpir_corriendo(self.conexion)

    def podar_eventos_trabajo(self, conservar_por_tipo=50):
        return trabajos_repo.podar_eventos(self.conexion, conservar_por_tipo=conservar_por_tipo)

    def crear_analisis(self, corrida_id, **campos):
        return analisis_repo.crear_analisis(self.conexion, corrida_id, **campos)

    def leer_analisis(self, corrida_id, version=None):
        return analisis_repo.leer_analisis(self.conexion, corrida_id, version=version)

    def buscar_analisis_por_huella(self, corrida_id: int, huella_foto: str, huella_config: str, huella_textos: str):
        return analisis_repo.buscar_analisis_por_huella(
            self.conexion, corrida_id, huella_foto, huella_config, huella_textos
        )

    def guardar_resultado_analista(self, analisis_id: int, tarea: str, contenido: dict, fuentes):
        analisis_repo.guardar_resultado_analista(self.conexion, analisis_id, tarea, contenido, fuentes)

    def leer_resultados_analistas(self, analisis_id: int):
        return analisis_repo.leer_resultados_analistas(self.conexion, analisis_id)

    def ultimo_analisis_con_analistas(self, corrida_id: int):
        return analisis_repo.ultimo_analisis_con_analistas(self.conexion, corrida_id)

    def listar_analisis(self, corrida_id):
        return analisis_repo.listar_analisis(self.conexion, corrida_id)

    def registrar_seccion_ia(self, analisis_id, seccion, estado, **campos):
        return analisis_repo.registrar_seccion(self.conexion, analisis_id, seccion, estado, **campos)

    def guardar_variante_analisis(self, analisis_id, variante):
        analisis_repo.guardar_variante_analisis(self.conexion, analisis_id, variante)

    def cerrar_analisis(self, analisis_id, estado, costo_usd=None):
        analisis_repo.cerrar_analisis(self.conexion, analisis_id, estado, costo_usd=costo_usd)

    def elegir_variante(self, corrida_id, variante, analisis_version=None):
        return analisis_repo.elegir_variante(self.conexion, corrida_id, variante, analisis_version)

    def variante_vigente(self, corrida_id):
        return analisis_repo.variante_vigente(self.conexion, corrida_id)

    def leer_corrida(self, corrida_id):
        return repositorios.leer_corrida(self.conexion, corrida_id)

    def listar_corridas(self, antes_de=None, limite=50):
        return repositorios.listar_corridas(self.conexion, antes_de=antes_de, limite=limite)

    def leer_contador_seguridad(self, clave: str):
        return telemetria_repo.leer_contador_seguridad(self.conexion, clave)

    def guardar_contador_seguridad(self, clave: str, *, intentos_fallidos: int, bloqueado_hasta, actualizado: str):
        telemetria_repo.guardar_contador_seguridad(
            self.conexion,
            clave,
            intentos_fallidos=intentos_fallidos,
            bloqueado_hasta=bloqueado_hasta,
            actualizado=actualizado,
        )

    def sumar_cuota_ia(self, proveedor: str, clave_huella: str, modelo: str, dia: str, *, pedidos: int, tokens: int):
        return telemetria_repo.sumar_cuota_ia(
            self.conexion,
            proveedor=proveedor,
            clave_huella=clave_huella,
            modelo=modelo,
            dia=dia,
            pedidos=pedidos,
            tokens=tokens,
        )

    def leer_cuota_ia(self, proveedor: str, clave_huella: str, modelo: str, dia: str):
        return telemetria_repo.leer_cuota_ia(
            self.conexion,
            proveedor=proveedor,
            clave_huella=clave_huella,
            modelo=modelo,
            dia=dia,
        )

    def registrar_llamada_ia_v3(self, **campos):
        telemetria_repo.registrar_llamada_ia_v3(self.conexion, **campos)

    def listar_llamadas_ia_desde(self, desde_iso: str):
        return telemetria_repo.listar_llamadas_ia_desde(self.conexion, desde_iso)

    def leer_cache_ia(self, clave: str, ahora_iso: str):
        return telemetria_repo.leer_cache_ia(self.conexion, clave, ahora_iso)

    def guardar_cache_ia(self, clave: str, respuesta: dict, creado_iso: str, expira_iso: str):
        telemetria_repo.guardar_cache_ia(self.conexion, clave, respuesta, creado_iso, expira_iso)

    def purgar_cache_ia(self, ahora_iso: str):
        return telemetria_repo.purgar_cache_ia(self.conexion, ahora_iso)

    def listar_muestras_velocidad_ia(self, proveedor: str, modelo: str, *, limite: int = 30):
        return telemetria_repo.listar_muestras_velocidad_ia(self.conexion, proveedor, modelo, limite=limite)

    def ultimo_uso_modelo_ia(self, proveedor: str, modelo: str) -> str | None:
        return telemetria_repo.ultimo_uso_modelo_ia(self.conexion, proveedor, modelo)

    def guardar_propuestas_ia(self, corrida_id: int, analisis_version: int, propuestas: list[dict]):
        return propuestas_repo.guardar_propuestas(self.conexion, corrida_id, analisis_version, propuestas)

    def listar_propuestas_ia(self, corrida_id: int, analisis_version: int | None = None):
        return propuestas_repo.listar_propuestas(self.conexion, corrida_id, analisis_version)

    def crear_consulta_ia(self, corrida_id: int, analisis_version: int | None, chip: str | None, pregunta_saneada: str):
        return consultas_repo.crear_consulta(self.conexion, corrida_id, analisis_version, chip, pregunta_saneada)

    def cerrar_consulta_ia(self, consulta_id: int, *, estado: str, respuesta=None, proveedor=None, costo_usd=None):
        return consultas_repo.cerrar_consulta(
            self.conexion,
            consulta_id,
            estado=estado,
            respuesta=respuesta,
            proveedor=proveedor,
            costo_usd=costo_usd,
        )

    def leer_consulta_ia(self, consulta_id: int):
        return consultas_repo.leer_consulta(self.conexion, consulta_id)

    def listar_consultas_ia(self, corrida_id: int, limite: int = 20):
        return consultas_repo.listar_consultas(self.conexion, corrida_id, limite=limite)

    def guardar_estudio(self, estudio, corrida_id=None):
        return estudio_repo.guardar_estudio(self.conexion, estudio, corrida_id)

    def leer_estudio(self, estudio_id: int):
        return estudio_repo.leer_estudio(self.conexion, estudio_id)

    def leer_estudio_vigente(self):
        return estudio_repo.leer_estudio_vigente(self.conexion)

    def listar_estudios(self, limite: int = 50):
        return estudio_repo.listar_estudios(self.conexion, limite)

    def guardar_lectura_tarifa(self, tarifa, validacion, hallazgos=(), *, confirma_a=None):
        return tarifas_repo.guardar_lectura(self.conexion, tarifa, validacion, hallazgos, confirma_a=confirma_a)

    def listar_tarifas_aceptadas(self, broker, plan, limite=20):
        return tarifas_repo.listar_aceptadas(self.conexion, broker, plan, limite)

    def ultima_tarifa_aceptada(self, broker, plan):
        return tarifas_repo.ultima_aceptada(self.conexion, broker, plan)

    def ultima_lectura_tarifa(self, broker, plan):
        return tarifas_repo.ultima_lectura(self.conexion, broker, plan)

    def tarifa_retenida_pendiente(self, broker, plan):
        return tarifas_repo.retenida_pendiente(self.conexion, broker, plan)

    def listar_lecturas_tarifas(self, broker=None, limite=50):
        return tarifas_repo.listar_lecturas(self.conexion, broker, limite)

    def leer_ultima_tesis_obs(self, corrida_id: int):
        return observatorio_repo.leer_ultima_tesis(self.conexion, corrida_id)

    def listar_hechos_validos_obs(self, corrida_id: int):
        return observatorio_repo.listar_hechos_validos(self.conexion, corrida_id)

    def leer_aprobacion_decision(self, aprobacion_id: int):
        return aprobaciones_repo.leer_aprobacion(self.conexion, aprobacion_id)

    def crear_lote_ordenes(self, **campos):
        return ordenes_repo.crear_lote_con_ordenes(self.conexion, **campos)

    def leer_lote_ordenes(self, lote_id: int):
        return ordenes_repo.leer_lote(self.conexion, lote_id)

    def listar_lotes_ordenes(self, limite: int = 20):
        return ordenes_repo.listar_lotes(self.conexion, limite=limite)

    def leer_orden_v4(self, orden_id: int):
        return ordenes_repo.leer_orden(self.conexion, orden_id)

    def agregar_evento_orden_v4(self, orden_id: int, *, estado: str, detalle: dict):
        return ordenes_repo.agregar_evento_orden(self.conexion, orden_id, estado=estado, detalle=detalle)

    def listar_ordenes_para_tope_mensual(self):
        return ordenes_repo.listar_ordenes_para_tope_mensual(self.conexion)

    def sincronizar_instrumentos(self, items: list[dict]):
        return renta_fija_repo.sincronizar_instrumentos(self.conexion, items)

    def listar_instrumentos_db(self, tipo: str | None = None):
        return renta_fija_repo.listar_instrumentos(self.conexion, tipo=tipo)

    def registrar_verificacion_cronograma(self, **campos):
        return renta_fija_repo.registrar_verificacion(self.conexion, **campos)

    def listar_verificaciones_cronograma(self, limite: int = 50):
        return renta_fija_repo.listar_verificaciones(self.conexion, limite=limite)

    def listar_corridas_aprobadas_para_seguimiento(self):
        return seguimiento_repo.listar_corridas_aprobadas(self.conexion)

    def existe_seguimiento_recomendacion(self, corrida_id: int, horizonte_meses: int, version_metodo: int = 1) -> bool:
        return seguimiento_repo.existe_seguimiento(
            self.conexion, corrida_id, horizonte_meses, version_metodo=version_metodo
        )

    def guardar_seguimiento_recomendacion(self, item: dict):
        return seguimiento_repo.guardar_seguimiento(self.conexion, item)

    def listar_seguimiento_recomendaciones(self, horizonte_meses: int = 3, version_metodo: int = 1):
        return seguimiento_repo.listar_seguimiento(
            self.conexion, horizonte_meses=horizonte_meses, version_metodo=version_metodo
        )

    def agregar_tenencia_cartera(self, **campos):
        return cartera_repo.agregar_tenencia(self.conexion, **campos)

    def registrar_operacion_manual(self, **campos):
        return ordenes_repo.registrar_operacion_manual(self.conexion, **campos)
