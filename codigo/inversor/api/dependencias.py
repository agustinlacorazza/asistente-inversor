"""Único punto de la capa API que conecta adaptadores con la aplicación."""

from inversor.adaptadores.archivos import guardar_archivos
from inversor.adaptadores.base import RepositorioSQLite, ahora
from inversor.adaptadores.fuentes import actualizar, chequeos
from inversor.adaptadores.ia import proveedores as ia_proveedores
from inversor.adaptadores.ia.proveedores import (
    CLASES as CLASES_IA,
)
from inversor.adaptadores.ia.proveedores import (
    ErrorIA,
    sin_seguimiento,
)
from inversor.adaptadores.secretos import boveda as secretos_boveda
from inversor.adaptadores.secretos.boveda import (
    CANTIDAD_PREGUNTAS,
    MIN_CONTRASENA,
    BovedaBloqueada,
    ClaveIncorrecta,
    ErrorSecretos,
)
from inversor.aplicacion import corrida_mensual
from inversor.config.carga import config
from inversor.nucleo.fechas import hoy as hoy_actual


def abrir_repositorio(ruta=None):
    return RepositorioSQLite.abrir(ruta)


def verificar_base():
    RepositorioSQLite.abrir().cerrar()


def ahora_iso():
    return ahora()


def corrida_mensual_adaptadores():
    return {
        "actualizar_fuentes": actualizar,
        "chequeos_datos": chequeos,
        "crear_ia": ia_proveedores.crear,
        "sin_seguimiento": sin_seguimiento,
        "guardar_informe": guardar_archivos,
        "ahora_fn": ahora,
    }


def correr_mensual(repo, ia=False, actualizar_datos=True, log=print, cliente=None, guardar=True, proveedor=None):
    return corrida_mensual.mensual(
        repo,
        ia=ia,
        actualizar=actualizar_datos,
        log=log,
        cliente=cliente,
        guardar=guardar,
        proveedor=proveedor,
        **corrida_mensual_adaptadores(),
    )


def actualizar_fuentes_ahora(repo, log=print, completo=False):
    return actualizar(repo, config("universo"), config("bonos"), hoy_actual(), log=log, completo=completo)


def proveedor_valido(nombre):
    return isinstance(nombre, str) and nombre in CLASES_IA


def estado_ia(ia_cfg):
    return ia_proveedores.estado(ia_cfg)


def probar_ia(proveedor, clave, ia_cfg):
    if not clave:
        activa = ia_proveedores.clave_activa(proveedor)
        if not activa:
            raise ValueError("Ingresa tu clave de API.")
        return ia_proveedores.probar(proveedor, activa, ia_cfg)
    return ia_proveedores.probar(proveedor, clave, ia_cfg)


def boveda_ia():
    return secretos_boveda.BOVEDA_IA


__all__ = [
    "CANTIDAD_PREGUNTAS",
    "CLASES_IA",
    "MIN_CONTRASENA",
    "BovedaBloqueada",
    "ClaveIncorrecta",
    "ErrorIA",
    "ErrorSecretos",
    "abrir_repositorio",
    "actualizar_fuentes_ahora",
    "ahora_iso",
    "boveda_ia",
    "correr_mensual",
    "corrida_mensual_adaptadores",
    "estado_ia",
    "probar_ia",
    "proveedor_valido",
    "verificar_base",
]
