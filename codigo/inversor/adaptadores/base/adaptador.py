"""Repositorio SQLite que implementa el puerto de persistencia."""

from inversor.adaptadores.base import conexion, migraciones, repositorios, respaldos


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
