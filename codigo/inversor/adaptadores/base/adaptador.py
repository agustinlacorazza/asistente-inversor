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

    def leer_serie(self, serie, hasta=None):
        return repositorios.leer_serie(self.conexion, serie, hasta=hasta)

    def guardar_foto(self, panel, datos, fecha=None):
        repositorios.guardar_foto(self.conexion, panel, datos, fecha=fecha)

    def leer_foto(self, panel):
        return repositorios.leer_foto(self.conexion, panel)

    def fotos_anteriores(self, panel, antes_de):
        return repositorios.fotos_anteriores(self.conexion, panel, antes_de)

    def ultimas_fotos(self, panel, limite=20):
        return repositorios.ultimas_fotos(self.conexion, panel, limite=limite)

    def guardar_corrida(self, fecha, estado, resumen):
        return repositorios.guardar_corrida(self.conexion, fecha, estado, resumen)

    def ultima_corrida(self):
        return repositorios.ultima_corrida(self.conexion)

    def aprobar(self, corrida_id):
        repositorios.aprobar(self.conexion, corrida_id)

    def recomendaciones_por_mes(self):
        return repositorios.recomendaciones_por_mes(self.conexion)

    def guardar_llamada_ia(self, corrida_id, datos):
        repositorios.guardar_llamada_ia(self.conexion, corrida_id, datos)

    def guardar_aporte(self, mes, monto_ars):
        repositorios.guardar_aporte(self.conexion, mes, monto_ars)

    def aporte_del_mes(self, mes):
        return repositorios.aporte_del_mes(self.conexion, mes)

    def guardar_paquete(self, paquete):
        repositorios.guardar_paquete(self.conexion, paquete)

    def leer_paquete(self):
        return repositorios.leer_paquete(self.conexion)

    def guardar_plan(self, resultado, fecha=None, origen="sistema"):
        return repositorios.guardar_plan(self.conexion, resultado, fecha=fecha, origen=origen)

    def existe_plan(self, huella, plan, horizonte):
        return repositorios.existe_plan(self.conexion, huella, plan, horizonte)

    def listar_planes(self, perfil=None, horizonte=None, limite=30):
        return repositorios.listar_planes(self.conexion, perfil=perfil, horizonte=horizonte, limite=limite)

    def leer_plan(self, plan_id):
        return repositorios.leer_plan(self.conexion, plan_id)

    def planes_abiertos(self):
        return repositorios.planes_abiertos(self.conexion)

    def posiciones_de_plan(self, plan_id):
        return repositorios.posiciones_de_plan(self.conexion, plan_id)

    def guardar_resultado_plan(self, plan_id, datos):
        repositorios.guardar_resultado_plan(self.conexion, plan_id, datos)

    def resultados_de_planes(self):
        return repositorios.resultados_de_planes(self.conexion)

    def guardar_validacion(self, datos):
        repositorios.guardar_validacion(self.conexion, datos)

    def ultima_validacion(self):
        return repositorios.ultima_validacion(self.conexion)
