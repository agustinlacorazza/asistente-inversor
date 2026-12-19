"""Lectura tipada de configuración (`codigo/config/*.json`), superposición y exportación de esquemas."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorConfiguracion, FuenteNoEsFeed, FuenteNoLegible
from inversor.nucleo.fechas import hoy
from inversor.nucleo.formato import num

from .migraciones import migrar_config
from .modelos import (
    CatalogoComisiones,
    ConfigConsultasIA,
    ConfigPlanes,
    CronogramaBonos,
    Perfil,
    Universo,
    formatear_errores_pydantic,
)
from .modelos_estudio import CatalogoEstudio
from .modelos_observatorio import CatalogoAgenda, CatalogoEjes, CatalogoFuentes, ConfigObservatorio, FuenteNoticias

CLASES_PERFIL: dict[str, str] = {
    "mercado_amplio": "Mercado amplio",
    "tecnologia_ia": "Tecnología e IA",
    "energia": "Energía",
    "refugio": "Refugio",
    "bonos_usd": "Bonos en dólares",
    "pesos": "Pesos",
}

PERFILES_PLAN: tuple[str, ...] = ("moderado", "alto")
LIMITES_PLAN: tuple[str, ...] = (
    "renta_variable",
    "argentina",
    "por_instrumento",
    "por_tema",
    "cripto",
    "acciones_ar",
    "liquidez_minima",
)
COSTOS_PLAN: tuple[str, ...] = ("cedear", "bonos_usd", "pesos", "acciones_ar", "liquidez")


def config(nombre: str) -> dict[str, Any]:
    """Lee un archivo JSON de `codigo/config/<nombre>.json`."""
    ruta = rutas.CONFIG / f"{nombre}.json"
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ErrorConfiguracion(f"No se pudo leer {ruta.name}: {e}") from e
    if not isinstance(datos, dict):
        raise ErrorConfiguracion(f"{ruta.name} tiene que ser un objeto JSON.")
    return dict(datos)


def _superponer(base: dict[str, Any], encima: dict[str, Any]) -> dict[str, Any]:
    """Fusión por claves: los objetos se combinan; el resto (y los instrumentos de cada clase) se reemplaza."""
    salida: dict[str, Any] = dict(base)
    for clave, valor in encima.items():
        previo = salida.get(clave)
        if clave == "vehiculos" and isinstance(previo, dict) and isinstance(valor, dict):
            salida[clave] = {**previo, **valor}
        elif isinstance(previo, dict) and isinstance(valor, dict):
            salida[clave] = _superponer(previo, valor)
        else:
            salida[clave] = valor
    return salida


def perfil() -> dict[str, Any]:
    """El perfil de ejemplo (`config/perfil.json`) con lo que cargó el usuario encima."""
    ejemplo = config("perfil")
    ruta = rutas.DATOS / "perfil_usuario.json"
    if not ruta.is_file():
        return ejemplo
    try:
        propio = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise ErrorConfiguracion(f"No se pudo leer tu perfil ({ruta.name}): {e}") from e
    if not isinstance(propio, dict):
        raise ErrorConfiguracion(f"Tu perfil ({ruta.name}) tiene que ser un objeto JSON.")
    return _superponer(ejemplo, {"es_ejemplo": False, **propio})


def ia_config() -> Any:
    """Lee `ia.json` con `ia_usuario.json` encima y lo valida con `ConfigIA` (`15` §4)."""
    from .modelos_ia import ConfigIA

    base = config("ia")
    ruta = rutas.DATOS / "ia_usuario.json"
    if ruta.is_file():
        try:
            propio = json.loads(ruta.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as e:
            raise ErrorConfiguracion(f"No se pudo leer {ruta.name}: {e}") from e
        if not isinstance(propio, dict):
            raise ErrorConfiguracion(f"{ruta.name} tiene que ser un objeto JSON.")
        base = _superponer(base, propio)
    try:
        return ConfigIA.model_validate(base)
    except ValidationError as exc:
        errores = formatear_errores_pydantic(exc, "ia_usuario.json" if ruta.is_file() else "ia.json")
        raise ErrorConfiguracion("\n".join(errores)) from exc


def guardar_ia_usuario(datos: dict[str, Any]) -> Any:
    """Valida y persiste `ia_usuario.json` tras fusionar con `ia.json`."""
    from .modelos_ia import ConfigIA

    base = config("ia")
    combinado = _superponer(base, datos)
    try:
        validado = ConfigIA.model_validate(combinado)
    except ValidationError as exc:
        errores = formatear_errores_pydantic(exc, "ia_usuario.json")
        raise ErrorConfiguracion("\n".join(errores)) from exc

    destino = rutas.DATOS / "ia_usuario.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return validado


def migrar_perfil_ia_si_aplica() -> bool:
    """Migra `perfil_usuario.json → ia` a `ia_usuario.json` haciendo copia previa (`15` §4)."""
    import shutil

    from inversor.nucleo.fechas import ahora_utc

    destino = rutas.DATOS / "ia_usuario.json"
    origen = rutas.DATOS / "perfil_usuario.json"
    if destino.is_file() or not origen.is_file():
        return False
    try:
        crudo = json.loads(origen.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    bloque_ia = crudo.get("ia") if isinstance(crudo, dict) else None
    if not isinstance(bloque_ia, dict) or not bloque_ia:
        return False

    carpeta_copias = rutas.DATOS / "copias"
    carpeta_copias.mkdir(parents=True, exist_ok=True)
    marca = ahora_utc().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(origen, carpeta_copias / f"perfil_usuario-antes-ia-{marca}.json")

    preferido = str(bloque_ia.get("proveedor") or "claude")
    provs_usr: dict[str, Any] = {}
    for pid in ("claude", "openai", "gemini"):
        modelo_cfg = (bloque_ia if pid == "claude" else bloque_ia.get(pid) or {}).get("modelo")
        entrada_prov: dict[str, Any] = {"activo": True}
        if modelo_cfg:
            entrada_prov["modelo_principal"] = str(modelo_cfg)
        provs_usr[pid] = entrada_prov

    orden_respaldo = [preferido] + [p for p in ("claude", "gemini", "openai", "openrouter", "local") if p != preferido]
    nuevo_usr: dict[str, Any] = {
        "version_config": 1,
        "proveedores": provs_usr,
        "respaldo_general": orden_respaldo,
    }
    if bloque_ia.get("tope_mensual_usd") is not None:
        nuevo_usr["tope_mensual_usd"] = str(bloque_ia["tope_mensual_usd"])

    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(nuevo_usr, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


def cargar_universo() -> Universo:
    """Carga y valida estrictamente `universo.json`."""
    datos = migrar_config("universo.json", config("universo"))
    try:
        return Universo.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="universo.json"))) from exc


def cargar_bonos() -> CronogramaBonos:
    """Carga y valida estrictamente `bonos.json`."""
    datos = migrar_config("bonos.json", config("bonos"))
    try:
        return CronogramaBonos.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="bonos.json"))) from exc


def cargar_comisiones() -> CatalogoComisiones:
    """Carga y valida estrictamente `comisiones.json`."""
    datos = migrar_config("comisiones.json", config("comisiones"))
    try:
        return CatalogoComisiones.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="comisiones.json"))) from exc


def cargar_perfil_estricto() -> Perfil:
    """Carga, migra y valida estrictamente el perfil efectivo (base + `perfil_usuario.json`)."""
    from .validacion import validar_perfil

    archivo = "perfil_usuario.json" if (rutas.DATOS / "perfil_usuario.json").is_file() else "perfil.json"
    datos = migrar_config(archivo, perfil())
    errores = validar_perfil(datos, archivo=archivo)
    if errores:
        raise ErrorConfiguracion("; ".join(errores))
    try:
        return Perfil.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo=archivo))) from exc


def planes_config() -> dict[str, Any]:
    """Configuración de los planes a 3 y 6 meses (`config/planes.json` + `planes_usuario.json`)."""
    from .validacion import validar_planes

    datos = config("planes")
    ruta = rutas.DATOS / "planes_usuario.json"
    archivo = "planes.json"
    if ruta.is_file():
        archivo = "planes_usuario.json"
        try:
            propio = json.loads(ruta.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as e:
            raise ErrorConfiguracion(f"No se pudo leer la configuración de tus planes ({ruta.name}): {e}") from e
        if not isinstance(propio, dict):
            raise ErrorConfiguracion(f"La configuración de tus planes ({ruta.name}) tiene que ser un objeto JSON.")
        datos = _superponer(datos, propio)
        for nombre, p in (propio.get("perfiles") or {}).items():
            if isinstance(p, dict) and "referencia" in p and nombre in datos.get("perfiles", {}):
                datos["perfiles"][nombre]["referencia"] = p["referencia"]
    datos = migrar_config(archivo, datos)
    errores = validar_planes(datos, archivo=archivo)
    if errores:
        raise ErrorConfiguracion("; ".join(errores))
    return datos


def cargar_planes_estricto() -> ConfigPlanes:
    """Carga y valida estrictamente `planes.json` + `planes_usuario.json`."""
    datos = planes_config()
    archivo = "planes_usuario.json" if (rutas.DATOS / "planes_usuario.json").is_file() else "planes.json"
    try:
        return ConfigPlanes.model_validate(datos)
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo=archivo))) from exc


def cargar_estudio() -> CatalogoEstudio:
    """Carga y valida estrictamente `estudio_economico.json` (series macro que se bajan solas)."""
    try:
        return CatalogoEstudio.model_validate(config("estudio_economico"))
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="estudio_economico.json"))) from exc


def cargar_ejes() -> CatalogoEjes:
    """Carga y valida estrictamente `ejes_economicos.json` (los ejes fijos del Observatorio)."""
    try:
        return CatalogoEjes.model_validate(config("ejes_economicos"))
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="ejes_economicos.json"))) from exc


def _ruta_fuentes_usuario() -> Path:
    return rutas.DATOS / "fuentes_noticias_usuario.json"


def _leer_fuentes_usuario() -> dict[str, Any]:
    ruta = _ruta_fuentes_usuario()
    if not ruta.is_file():
        return {"activas": {}, "propias": []}
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise ErrorConfiguracion(f"No se pudo leer {ruta.name}: {e}") from e
    if not isinstance(datos, dict):
        raise ErrorConfiguracion(f"{ruta.name} tiene que ser un objeto JSON.")
    return {"activas": dict(datos.get("activas") or {}), "propias": list(datos.get("propias") or [])}


def _aplicar_preferencia_propia(cruda: Any, activas: dict[str, bool]) -> Any:
    """La preferencia `activas` también manda en las fuentes propias (H1); sin dirección verificada nunca se activa."""
    if not isinstance(cruda, dict):
        return cruda
    activa = bool(activas.get(str(cruda.get("id")), cruda.get("activa", False)))
    if activa and (cruda.get("url") is None or cruda.get("url_verificada") is None):
        activa = False
    return {**cruda, "activa": activa}


def cargar_fuentes_noticias() -> CatalogoFuentes:
    """Carga el catálogo base + `fuentes_noticias_usuario.json` (activación y fuentes propias, DO-08)."""
    try:
        base = CatalogoFuentes.model_validate(config("fuentes_noticias"))
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="fuentes_noticias.json"))) from exc
    usuario = _leer_fuentes_usuario()
    activas: dict[str, bool] = usuario["activas"]
    # Ids desconocidos en `activas` (p. ej. fuentes que ya no están en el catálogo) se ignoran sin fallar.
    fuentes = [
        f.model_copy(update={"activa": bool(activas[f.id]) and f.url is not None and f.url_verificada is not None})
        if f.id in activas
        else f
        for f in base.fuentes
    ]
    for cruda in usuario["propias"]:
        try:
            fuentes.append(FuenteNoticias.model_validate(_aplicar_preferencia_propia(cruda, activas)))
        except ValidationError as exc:
            errores = formatear_errores_pydantic(exc, archivo="fuentes_noticias_usuario.json")
            raise ErrorConfiguracion("; ".join(errores)) from exc
    try:
        catalogo = CatalogoFuentes(version=base.version, fuentes=fuentes)
    except ValidationError as exc:
        errores = formatear_errores_pydantic(exc, archivo="fuentes_noticias_usuario.json")
        raise ErrorConfiguracion("; ".join(errores)) from exc
    ids_ejes = {e.id for e in cargar_ejes().ejes}
    for fuente in catalogo.fuentes:
        for eje in fuente.ejes_sugeridos:
            if eje not in ids_ejes:
                raise ErrorConfiguracion(
                    f"fuentes_noticias.json: la fuente {fuente.id} sugiere un eje que no existe ({eje})."
                )
    return catalogo


def activar_fuente_usuario(fuente_id: str, activa: bool) -> FuenteNoticias:
    """Activa o desactiva una fuente (catálogo o propia) y persiste la preferencia (DO-08)."""
    catalogo = cargar_fuentes_noticias()
    objetivo = next((f for f in catalogo.fuentes if f.id == fuente_id), None)
    if objetivo is None:
        raise ErrorConfiguracion(f"Fuente desconocida: {fuente_id}")
    if (objetivo.url is None or objetivo.url_verificada is None) and activa:
        raise ErrorConfiguracion(f"La fuente {fuente_id} no tiene una dirección verificada todavía.")
    usuario = _leer_fuentes_usuario()
    usuario["activas"][fuente_id] = bool(activa)
    _guardar_fuentes_usuario(usuario)
    return objetivo.model_copy(update={"activa": bool(activa)})


def agregar_fuente_usuario(
    *,
    id_fuente: str,
    nombre: str,
    url: str,
    ambito: str,
    idioma: str,
    max_items: int = 50,
    validar_url: Callable[[str], str],
    host_de_url: Callable[[str], str],
    sondear_feed: Callable[[str], Any],
) -> FuenteNoticias:
    """Agrega una fuente propia (DO-08): queda inactiva hasta que la persona la active a mano.

    `validar_url`/`host_de_url`/`sondear_feed` se inyectan desde quien llama (p. ej. la ruta de la API) porque
    `config` no puede importar `adaptadores` (capas, `16` §1): ahí viven la validación de SSRF con resolución DNS
    real y el sondeo de la dirección. `sondear_feed(url)` devuelve un objeto con `es_feed`, `es_pagina`, `motivo`
    y `candidatos`. Una dirección que no se pudo leer o que no es un feed **nunca se guarda**: levanta
    `FuenteNoEsFeed` (página HTML; trae los candidatos) o `FuenteNoLegible` (trae el motivo). Si es un feed,
    `url_verificada` es hoy (hora de Buenos Aires).
    """
    existentes = {f.id for f in cargar_fuentes_noticias().fuentes}
    if id_fuente in existentes:
        raise ErrorConfiguracion(f"Ya existe una fuente con id '{id_fuente}'.")
    try:
        url_validada = validar_url(url)
    except Exception as exc:
        raise ErrorConfiguracion(
            f"Esa dirección no es un RSS público válido (tiene que ser https y de un sitio público): {exc}"
        ) from exc
    host = host_de_url(url_validada)
    sondeo = sondear_feed(url_validada)
    if not bool(getattr(sondeo, "es_feed", False)):
        motivo = str(getattr(sondeo, "motivo", None) or "No se pudo comprobar que la dirección sea un feed.")
        if bool(getattr(sondeo, "es_pagina", False)):
            raise FuenteNoEsFeed(motivo, tuple(getattr(sondeo, "candidatos", ()) or ()))
        raise FuenteNoLegible(motivo)
    nueva = {
        "id": id_fuente,
        "nombre": nombre,
        "tipo": "rss",
        "url": url_validada,
        "url_verificada": hoy().isoformat(),
        "host_permitidos": [host],
        "ambito": ambito,
        "idioma": idioma,
        "oficial": False,
        "texto_completo": False,
        "ejes_sugeridos": [],
        "activa": False,
        "nota_terminos": "s/d",
        "max_items": max_items,
        "propia": True,
    }
    try:
        validada = FuenteNoticias.model_validate(nueva)
    except ValidationError as exc:
        errores = formatear_errores_pydantic(exc, archivo="fuentes_noticias_usuario.json")
        raise ErrorConfiguracion("; ".join(errores)) from exc
    usuario = _leer_fuentes_usuario()
    usuario["propias"].append(nueva)
    _guardar_fuentes_usuario(usuario)
    return validada


def marcar_fuente_verificada(fuente_id: str) -> FuenteNoticias:
    """Registra que hoy se comprobó que la dirección de una fuente **propia** es un feed (botón «Probar ahora»)."""
    usuario = _leer_fuentes_usuario()
    for cruda in usuario["propias"]:
        if isinstance(cruda, dict) and cruda.get("id") == fuente_id:
            cruda["url_verificada"] = hoy().isoformat()
            _guardar_fuentes_usuario(usuario)
            return next(f for f in cargar_fuentes_noticias().fuentes if f.id == fuente_id)
    raise ErrorConfiguracion(f"La fuente {fuente_id} no es una fuente propia: su verificación no se modifica.")


def _guardar_fuentes_usuario(datos: dict[str, Any]) -> None:
    ruta = _ruta_fuentes_usuario()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def cargar_consultas_ia() -> ConfigConsultasIA:
    """Carga y valida `config/consultas_ia.json` (`v4` §2.5)."""
    try:
        return ConfigConsultasIA.model_validate(config("consultas_ia"))
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="consultas_ia.json"))) from exc


def cargar_observatorio() -> ConfigObservatorio:
    """Carga y valida los parámetros de diseño del Observatorio (`observatorio.json`)."""
    try:
        return ConfigObservatorio.model_validate(config("observatorio"))
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="observatorio.json"))) from exc


def cargar_agenda() -> CatalogoAgenda:
    """Carga y valida `agenda.json` comprobando ejes existentes (`15/06` §2.5)."""
    try:
        agenda = CatalogoAgenda.model_validate(config("agenda"))
    except ValidationError as exc:
        raise ErrorConfiguracion("; ".join(formatear_errores_pydantic(exc, archivo="agenda.json"))) from exc
    ejes_validos = {e.id for e in cargar_ejes().ejes}
    for ev in agenda.eventos:
        if ev.eje not in ejes_validos:
            raise ErrorConfiguracion(f"agenda.json: el evento '{ev.titulo}' refiere a eje desconocido '{ev.eje}'.")
    return agenda


def exportar_esquemas_observatorio(carpeta: Path | None = None) -> list[Path]:
    """Exporta los JSON Schema de los archivos de configuración del Observatorio."""
    destino = carpeta or (rutas.CONFIG / "esquemas")
    destino.mkdir(parents=True, exist_ok=True)
    modelos: list[
        tuple[str, type[CatalogoFuentes | CatalogoEjes | ConfigObservatorio | CatalogoAgenda | CatalogoEstudio]]
    ] = [
        ("fuentes_noticias.schema.json", CatalogoFuentes),
        ("ejes_economicos.schema.json", CatalogoEjes),
        ("observatorio.schema.json", ConfigObservatorio),
        ("agenda.schema.json", CatalogoAgenda),
        ("estudio_economico.schema.json", CatalogoEstudio),
    ]
    escritos: list[Path] = []
    for nombre_archivo, modelo in modelos:
        ruta = destino / nombre_archivo
        ruta.write_text(json.dumps(modelo.model_json_schema(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        escritos.append(ruta)
    return escritos


def exportar_esquemas(carpeta: Path | None = None) -> list[Path]:
    """Exporta los JSON Schema de cada archivo de configuración."""
    destino = carpeta or (rutas.CONFIG / "esquemas")
    destino.mkdir(parents=True, exist_ok=True)
    modelos: list[tuple[str, type[Universo | CronogramaBonos | Perfil | ConfigPlanes | CatalogoComisiones]]] = [
        ("perfil.schema.json", Perfil),
        ("universo.schema.json", Universo),
        ("bonos.schema.json", CronogramaBonos),
        ("planes.schema.json", ConfigPlanes),
        ("comisiones.schema.json", CatalogoComisiones),
    ]
    escritos: list[Path] = []
    for nombre_archivo, modelo in modelos:
        ruta = destino / nombre_archivo
        contenido = json.dumps(modelo.model_json_schema(), indent=2, ensure_ascii=False) + "\n"
        ruta.write_text(contenido, encoding="utf-8")
        escritos.append(ruta)
    return escritos


__all__ = [
    "CLASES_PERFIL",
    "COSTOS_PLAN",
    "LIMITES_PLAN",
    "PERFILES_PLAN",
    "_superponer",
    "cargar_bonos",
    "cargar_comisiones",
    "cargar_agenda",
    "cargar_ejes",
    "cargar_fuentes_noticias",
    "cargar_observatorio",
    "cargar_perfil_estricto",
    "cargar_estudio",
    "cargar_planes_estricto",
    "cargar_universo",
    "config",
    "exportar_esquemas",
    "exportar_esquemas_observatorio",
    "marcar_fuente_verificada",
    "num",
    "perfil",
    "planes_config",
]
