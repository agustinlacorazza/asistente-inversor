"""Único punto de la capa API que conecta adaptadores con la aplicación."""

from inversor.adaptadores.archivos import guardar_archivos
from inversor.adaptadores.base import RepositorioSQLite, ahora
from inversor.adaptadores.fuentes import actualizar, chequeos
from inversor.adaptadores.ia import (
    CLASES as CLASES_IA,
)
from inversor.adaptadores.ia import (
    ErrorIA,
    clave_activa,
    crear,
    sin_seguimiento,
)
from inversor.adaptadores.ia import (
    estado as estado_proveedores,
)
from inversor.adaptadores.ia import (
    probar as probar_proveedor,
)
from inversor.adaptadores.secretos import (
    BOVEDA_IA,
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
        "crear_ia": crear,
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


def actualizar_fuentes_ahora(repo, log=print):
    return actualizar(repo, config("universo"), config("bonos"), hoy_actual(), log=log)


def proveedor_valido(nombre):
    return isinstance(nombre, str) and nombre in CLASES_IA


def estado_ia(ia_cfg):
    return estado_proveedores(ia_cfg)


def probar_ia(proveedor, clave, ia_cfg):
    if not clave:
        activa = clave_activa(proveedor)
        if not activa:
            raise ValueError("Ingresa tu clave de API.")
        return probar_proveedor(proveedor, activa, ia_cfg)
    return probar_proveedor(proveedor, clave, ia_cfg)


def boveda_ia():
    return BOVEDA_IA


__all__ = [
    "BOVEDA_IA",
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
