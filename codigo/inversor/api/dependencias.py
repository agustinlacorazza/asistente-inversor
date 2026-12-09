"""Único punto de la capa API que conecta adaptadores con la aplicación."""

import os
from pathlib import Path

from inversor.adaptadores.archivos import guardar_archivos
from inversor.adaptadores.base import RepositorioSQLite, ahora, auditoria, comisiones_repo
from inversor.adaptadores.fuentes import actualizar, chequeos
from inversor.adaptadores.ia import PasarelaLegada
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
from inversor.aplicacion import analisis_ia, corrida_mensual
from inversor.config.carga import config
from inversor.config.carga import perfil as cargar_perfil
from inversor.nucleo import rutas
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


def crear_pasarela_ia(proveedor=None, cliente=None):
    return PasarelaLegada(cargar_perfil()["ia"], proveedor=proveedor, cliente=cliente)


def correr_analisis_ia(
    repo, corrida_id, datos, *, trabajo_id=None, proveedor=None, cliente=None, log=print, avisar=None, cancelado=None
):
    pasarela = crear_pasarela_ia(proveedor=proveedor, cliente=cliente)
    return analisis_ia.ejecutar(
        repo,
        corrida_id,
        datos,
        cargar_perfil(),
        pasarela,
        trabajo_id=trabajo_id,
        proveedor=proveedor,
        log=log,
        avisar=avisar,
        cancelado=cancelado,
        sin_seguimiento=sin_seguimiento,
    )


def correr_mensual(
    repo,
    ia=False,
    actualizar_datos=True,
    log=print,
    cliente=None,
    guardar=True,
    proveedor=None,
    *,
    avisar=None,
    cancelado=None,
):
    datos = corrida_mensual.mensual(
        repo,
        ia=False,
        actualizar=actualizar_datos,
        log=log,
        cliente=None,
        guardar=guardar,
        proveedor=None,
        avisar=avisar,
        cancelado=cancelado,
        **corrida_mensual_adaptadores(),
    )
    if ia and guardar and datos.get("corrida") and datos.get("recomendacion", {}).get("filas"):
        datos["analisis_ia"] = correr_analisis_ia(
            repo,
            datos["corrida"],
            datos,
            proveedor=proveedor,
            cliente=cliente,
            log=log,
            avisar=avisar,
            cancelado=cancelado,
        )
    return datos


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


def carpeta_datos():
    return rutas.DATOS


def carpeta_descargas():
    return rutas.resolver_rutas().descargas


def abrir_carpeta_sistema(carpeta: Path) -> None:
    ruta = Path(carpeta).resolve()
    ruta.mkdir(parents=True, exist_ok=True)
    if os.name == "nt" and hasattr(os, "startfile"):
        os.startfile(str(ruta))  # type: ignore[attr-defined]


def carpeta_informes():
    return rutas.INFORMES


def carpeta_web():
    return rutas.WEB


def verificar_cadena_auditoria(repo):
    return auditoria.verificar_cadena(repo.conexion)


def migrar_comisiones_si_aplica(repo):
    return comisiones_repo.migrar_desde_perfil(repo.conexion, rutas.DATOS / "perfil_usuario.json")


__all__ = [
    "CANTIDAD_PREGUNTAS",
    "CLASES_IA",
    "MIN_CONTRASENA",
    "BovedaBloqueada",
    "ClaveIncorrecta",
    "ErrorIA",
    "ErrorSecretos",
    "abrir_carpeta_sistema",
    "abrir_repositorio",
    "actualizar_fuentes_ahora",
    "ahora_iso",
    "boveda_ia",
    "carpeta_datos",
    "carpeta_descargas",
    "carpeta_informes",
    "carpeta_web",
    "correr_analisis_ia",
    "correr_mensual",
    "corrida_mensual_adaptadores",
    "crear_pasarela_ia",
    "estado_ia",
    "migrar_comisiones_si_aplica",
    "probar_ia",
    "proveedor_valido",
    "verificar_base",
    "verificar_cadena_auditoria",
]
