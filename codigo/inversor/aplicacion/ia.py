"""Capa de aplicación de IA (sin importar adaptadores). Los agentes leen y explican; el código calcula (`14`)."""

from __future__ import annotations

import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from inversor.aplicacion.modelos_ia import Mensaje, PedidoLLM, SeccionIA, TipoTarea
from inversor.aplicacion.protocolo_ia import (
    ANALISTAS,
    COMUN,
    PROTOCOLO_VERSION,
    SISTEMA_ESTRATEGA_BASE,
    SISTEMA_EXPLICAR_PLANES,
    SISTEMA_REVISOR_RIESGO_BASE,
    SISTEMA_VERIFICADOR,
    SISTEMAS_REDACTOR,
)
from inversor.dominio.costos import resumen_costos_para_ia
from inversor.dominio.mercado.situacion import cambio_texto, valor_texto
from inversor.dominio.observatorio.modelos import HechosEje, RevisionTesis, Tesis, esquema_strict_de_modelo
from inversor.nucleo.formato import num, pct
from inversor.nucleo.huella import huella_json

MARCA = re.compile(r"\{\{\s*([^{}\s]+)\s*\}\}")
REF_HECHO = re.compile(r"\[\[([^\[\]\s]+)\]\]")
CIFRA_SUELTA = re.compile(r"\d+[.,]\d+|\d+\s?%|(?:US)?\$\s?\d")
PROVEEDORES = ("claude", "openai", "gemini", "openrouter", "local")


class ErrorIA(Exception):
    pass


def _objeto(**campos):
    return {"type": "object", "properties": campos, "required": list(campos), "additionalProperties": False}


TEXTO = {"type": "string"}
LISTA = {"type": "array", "items": TEXTO}
_PATRON_EVIDENCIA = r"^([A-Z]{2}-[A-Z]{3}|[A-Z]{2}-[A-Z0-9-]+\.\d+|H-[A-Z0-9-]+|[a-z0-9_.]+)$"


def esquema_proponer(ids_citables: list[str] | tuple[str, ...], *, usar_enum: bool = True) -> dict[str, Any]:
    """Esquema v2 de `proponer` con `evidencia` (enum <= 150 o pattern) y `grupo` (`v4` §2.4.2b)."""
    ids_lista = list(ids_citables)
    if usar_enum and 0 < len(ids_lista) <= 150:
        item_ev: dict[str, Any] = {"type": "string", "enum": ids_lista}
    else:
        item_ev = {"type": "string", "pattern": _PATRON_EVIDENCIA}
    item = _objeto(
        objetivo=TEXTO,
        delta_pp={"type": "number"},
        motivo=TEXTO,
        evidencia={"type": "array", "items": item_ev, "minItems": 1, "maxItems": 3},
        grupo=TEXTO,
    )
    return _objeto(
        ajustes={"type": "array", "items": item, "maxItems": 6},
        razonamiento=LISTA,
        riesgos=LISTA,
    )


def esquema_reparar_evidencia(ids_citables: list[str] | tuple[str, ...], *, usar_enum: bool = True) -> dict[str, Any]:
    """Esquema corto para la única reparación `estratega_evidencia` por análisis (`v4` §2.4.2c)."""
    ids_lista = list(ids_citables)
    if usar_enum and 0 < len(ids_lista) <= 150:
        item_ev: dict[str, Any] = {"type": "string", "enum": ids_lista}
    else:
        item_ev = {"type": "string", "pattern": _PATRON_EVIDENCIA}
    item = _objeto(
        indice={"type": "integer"},
        evidencia={"type": "array", "items": item_ev, "minItems": 1, "maxItems": 3},
    )
    return _objeto(ajustes={"type": "array", "items": item})


HERRAMIENTAS = {
    "entregar_informe": _objeto(ultimo_mes=TEXTO, ultimo_anio=TEXTO, claves=LISTA, riesgos=LISTA, fuentes=LISTA),
    "proponer": _objeto(
        ajustes={"type": "array", "items": _objeto(objetivo=TEXTO, delta_pp={"type": "number"}, motivo=TEXTO)},
        razonamiento=LISTA,
        riesgos=LISTA,
    ),
    "revisar": _objeto(veredicto={"type": "string", "enum": ["aprobar", "observar"]}, objeciones=LISTA),
    "redactar": _objeto(
        resumen=LISTA,
        argentina_mes=TEXTO,
        argentina_anio=TEXTO,
        mundo_mes=TEXTO,
        mundo_anio=TEXTO,
        por_que=LISTA,
        que_vigilar=LISTA,
    ),
    "redactar_resumen": _objeto(resumen=LISTA, por_que=LISTA),
    "redactar_region": _objeto(mes=TEXTO, anio=TEXTO),
    "redactar_vigilar": _objeto(que_vigilar=LISTA),
    "redactar_costos": _objeto(parrafos=LISTA),
    "verificar": _objeto(correcto={"type": "boolean"}, problemas=LISTA),
    "explicar": _objeto(parrafos=LISTA),
    "entregar_hechos": esquema_strict_de_modelo(HechosEje),
    "entregar_tesis": esquema_strict_de_modelo(Tesis),
    "revisar_tesis": esquema_strict_de_modelo(RevisionTesis),
}

_HERRAMIENTAS_INTERNAS = {
    "reparar_evidencia": _objeto(
        ajustes={
            "type": "array",
            "items": _objeto(indice={"type": "integer"}, evidencia=LISTA),
        }
    ),
}

PLAZOS_TAREA_S = {
    "analista_argentina": 180.0,
    "analista_mundo": 180.0,
    "analista_acciones": 180.0,
    "analista_renta_fija": 180.0,
    "estratega": 120.0,
    "estratega_revision": 120.0,
    "estratega_evidencia": 60.0,
    "riesgo": 120.0,
    "planes": 90.0,
    "redactor": 90.0,
    "redactor_resumen": 90.0,
    "redactor_argentina": 90.0,
    "redactor_mundo": 90.0,
    "redactor_que_vigilar": 90.0,
    "redactor_costos": 90.0,
    "redactor_correccion": 90.0,
    "verificador": 60.0,
    "lector_noticias": 90.0,
    "pensador": 240.0,
    "pensador_revision": 240.0,
    "critico_tesis": 120.0,
}

ESPERADOS_TAREA_S = {
    "analista_argentina": 60.0,
    "analista_mundo": 60.0,
    "analista_acciones": 60.0,
    "analista_renta_fija": 60.0,
    "estratega": 40.0,
    "estratega_revision": 40.0,
    "estratega_evidencia": 20.0,
    "riesgo": 40.0,
    "planes": 30.0,
    "redactor": 30.0,
    "redactor_resumen": 30.0,
    "redactor_argentina": 30.0,
    "redactor_mundo": 30.0,
    "redactor_que_vigilar": 30.0,
    "redactor_costos": 30.0,
    "verificador": 15.0,
    "lector_noticias": 30.0,
    "pensador": 80.0,
    "critico_tesis": 40.0,
}

MAX_TOKENS_SALIDA_TAREA = {
    "analista_argentina": 3000,
    "analista_mundo": 3000,
    "analista_acciones": 3000,
    "analista_renta_fija": 3000,
    "estratega": 2500,
    "estratega_revision": 2500,
    "estratega_evidencia": 1200,
    "riesgo": 2000,
    "planes": 2000,
    "redactor": 4000,
    "redactor_resumen": 1800,
    "redactor_argentina": 1800,
    "redactor_mundo": 1800,
    "redactor_que_vigilar": 1500,
    "redactor_costos": 1500,
    "verificador": 1000,
    "lector_noticias": 1500,
    "pensador": 4000,
    "pensador_revision": 4000,
    "critico_tesis": 1500,
}


def ajustes_ia(ia, proveedor=None):
    """Modelo y precios del proveedor elegido."""
    nombre = proveedor or ia.get("proveedor") or "claude"
    if nombre not in PROVEEDORES:
        raise ErrorIA(f"Proveedor de IA desconocido: {nombre}. Usa {', '.join(PROVEEDORES)}.")
    if nombre in ia and isinstance(ia[nombre], dict):
        propios = ia[nombre]
    elif "proveedores" in ia and isinstance(ia["proveedores"].get(nombre), dict):
        p_cfg = ia["proveedores"][nombre]
        propios = {"modelo": p_cfg.get("modelo_principal") or nombre, "precios": {}}
    else:
        propios = ia if nombre == "claude" else {"modelo": nombre, "precios": {}}
    return {
        "proveedor": nombre,
        "modelo": propios.get("modelo") or nombre,
        "precios": propios.get("precios")
        or {"entrada_usd_por_millon": 0, "salida_usd_por_millon": 0, "busqueda_usd_por_mil": 0},
        "busquedas_por_analista": int(ia.get("busquedas_por_analista", 3)),
        "dominios": list(ia.get("dominios") or ()),
    }


def marcas(datos):
    """{id: (valor formateado, descripción)} con todo lo que la IA puede citar."""
    salida = {}
    for region, prefijo in (("argentina", "ar"), ("mundo", "mundo")):
        for f in datos.get("tablero", {}).get(region, ()):
            base = f"{prefijo}.{f['clave']}"
            salida[f"{base}.valor"] = (valor_texto(f), f"{f['nombre']} al {f['fecha']}")
            salida[f"{base}.mes"] = (cambio_texto(f, "mes"), f"{f['nombre']}: cambio en 1 mes")
            salida[f"{base}.anio"] = (cambio_texto(f, "anio"), f"{f['nombre']}: cambio en 1 año")
    for x in list(datos.get("renta_variable", ())) + list(datos.get("acciones_ar", ())):
        for campo, nombre in (("r1m", "1 mes"), ("r12m", "12 meses"), ("desde_max", "distancia al máximo anual")):
            salida[f"accion.{x['ticker']}.{campo}"] = (pct(x[campo], signo=True), f"{x['nombre']}, {nombre}")
    for b in datos.get("bonos", ()):
        salida[f"bono.{b['ticker']}.tir"] = (pct(b["tir"]), f"TIR de {b['ticker']} (ley {b['ley']})")
        salida[f"bono.{b['ticker']}.duracion"] = (num(b["duracion"], 1), f"duración de {b['ticker']}")
    for letra in datos.get("pesos", {}).get("letras", ()):
        salida[f"letra.{letra['ticker']}.tem"] = (
            pct(letra["tem"], dec=2),
            f"tasa mensual de {letra['ticker']}, {letra['dias']} días",
        )
        salida[f"letra.{letra['ticker']}.equilibrio"] = (
            f"${num(letra['equilibrio'])}",
            f"CCL de equilibrio de {letra['ticker']}",
        )
    for f in datos.get("recomendacion", {}).get("filas", ()):
        salida[f"cartera.{f['ticker']}.peso"] = (f"{num(f['peso'], 1)}%", f"peso sugerido de {f['ticker']}")
    for k, (val, desc, privado) in resumen_costos_para_ia(datos.get("costos_ia")).items():
        salida[k] = (val, desc, privado)
    return salida


def completar_con_notas(texto, disponibles, hechos_validos=None):
    """Reemplaza `{{...}}` y `[[...]]`; descarta frases con referencias/marcas inválidas o cifras sueltas."""
    hechos_map = hechos_validos if isinstance(hechos_validos, dict) else {}
    buenas, malas = [], []
    notas: list[dict] = []
    indice_por_codigo: dict[str, int] = {}

    for frase in re.split(r"(?<=[.!?])\s+", str(texto or "").strip()):
        if not frase:
            continue
        ids = MARCA.findall(frase)
        refs = REF_HECHO.findall(frase)
        if refs and hechos_validos is None:
            malas.append(frase)
            continue
        if any(i not in disponibles for i in ids) or any(r not in hechos_map for r in refs):
            malas.append(frase)
            continue
        resto = REF_HECHO.sub("", MARCA.sub("", frase))
        if CIFRA_SUELTA.search(resto):
            malas.append(frase)
            continue
        txt_frase = MARCA.sub(lambda m: disponibles[m.group(1)][0], frase)
        if refs:

            def _sub_ref(m):
                cod = m.group(1)
                if cod not in indice_por_codigo:
                    n = len(notas) + 1
                    indice_por_codigo[cod] = n
                    hecho_obj = hechos_map[cod]
                    notas.append(
                        {
                            "numero": n,
                            "codigo": cod,
                            "afirmacion": hecho_obj.get("afirmacion") if isinstance(hecho_obj, dict) else "",
                            "citas": list(hecho_obj.get("citas") or ()) if isinstance(hecho_obj, dict) else [],
                        }
                    )
                return f"[{indice_por_codigo[cod]}]"

            txt_frase = REF_HECHO.sub(_sub_ref, txt_frase)
        buenas.append(txt_frase)
    return " ".join(buenas), malas, notas


def completar(texto, disponibles, hechos_validos=None):
    """Reemplaza marcas (y opcionalmente referencias `[[id]]`) eliminando frases inválidas."""
    if hechos_validos is None:
        buenas, malas = [], []
        for frase in re.split(r"(?<=[.!?])\s+", str(texto or "").strip()):
            if not frase:
                continue
            ids = MARCA.findall(frase)
            resto = MARCA.sub("", frase)
            if any(i not in disponibles for i in ids) or CIFRA_SUELTA.search(resto):
                malas.append(frase)
            else:
                buenas.append(MARCA.sub(lambda m: disponibles[m.group(1)][0], frase))
        return " ".join(buenas), malas
    buenas_txt, malas, _ = completar_con_notas(texto, disponibles, hechos_validos=hechos_validos)
    return buenas_txt, malas


def _validar(entrada, esquema):
    if not isinstance(entrada, dict):
        raise ErrorIA("La respuesta no tiene el formato pedido.")
    tipos = {
        "string": str,
        "array": list,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
        "object": dict,
    }
    for campo, regla in esquema.get("properties", {}).items():
        if campo not in entrada:
            if campo in ("evidencia", "grupo"):
                continue
            raise ErrorIA(f"Falta o está mal el campo '{campo}'.")
        valor = entrada[campo]
        if "anyOf" in regla:
            permitidos = tuple(
                type(None) if r.get("type") == "null" else tipos[r["type"]]
                for r in regla["anyOf"]
                if r.get("type") == "null" or r.get("type") in tipos
            )
            if not isinstance(valor, permitidos):
                raise ErrorIA(f"Falta o está mal el campo '{campo}'.")
            continue
        tipo_r = regla.get("type")
        if tipo_r in tipos and not isinstance(valor, tipos[tipo_r]):
            raise ErrorIA(f"Falta o está mal el campo '{campo}'.")
        if tipo_r == "boolean":
            continue
        if tipo_r == "integer" and isinstance(valor, bool):
            raise ErrorIA(f"Falta o está mal el campo '{campo}'.")
        if tipo_r == "object" and isinstance(regla.get("properties"), dict):
            _validar(valor, regla)
        elif tipo_r == "array" and isinstance(regla.get("items"), dict) and regla["items"].get("type") == "object":
            for item in valor:
                _validar(item, regla["items"])
    return entrada


_TAREA_POR_ROL = {
    "analista_argentina": TipoTarea.ANALISTA_ARGENTINA,
    "analista_mundo": TipoTarea.ANALISTA_MUNDO,
    "analista_acciones": TipoTarea.ANALISTA_ACCIONES,
    "analista_renta_fija": TipoTarea.ANALISTA_RENTA_FIJA,
    "estratega": TipoTarea.ESTRATEGA,
    "estratega_revision": TipoTarea.ESTRATEGA,
    "estratega_evidencia": TipoTarea.ESTRATEGA,
    "riesgo": TipoTarea.REVISOR_RIESGO,
    "redactor": TipoTarea.REDACTOR,
    "redactor_resumen": TipoTarea.REDACTOR,
    "redactor_argentina": TipoTarea.REDACTOR,
    "redactor_mundo": TipoTarea.REDACTOR,
    "redactor_que_vigilar": TipoTarea.REDACTOR,
    "redactor_costos": TipoTarea.REDACTOR,
    "redactor_correccion": TipoTarea.REDACTOR,
    "verificador": TipoTarea.VERIFICADOR,
    "planes": TipoTarea.EXPLICAR_PLANES,
    "lector_noticias": TipoTarea.LECTOR_NOTICIAS,
    "pensador": TipoTarea.PENSADOR,
    "pensador_revision": TipoTarea.PENSADOR,
    "critico_tesis": TipoTarea.CRITICO_TESIS,
}
_ESFUERZO_A_PASARELA = {"low": "bajo", "medium": "medio", "alto": "alto", "high": "alto"}
_SECCION_POR_ROL = {
    "analista_argentina": SeccionIA.ARGENTINA,
    "analista_renta_fija": SeccionIA.ARGENTINA,
    "analista_mundo": SeccionIA.MUNDO,
    "analista_acciones": SeccionIA.MUNDO,
    "estratega": SeccionIA.PROPUESTA,
    "estratega_revision": SeccionIA.PROPUESTA,
    "estratega_evidencia": SeccionIA.PROPUESTA,
    "riesgo": SeccionIA.PROPUESTA,
    "redactor": SeccionIA.RESUMEN,
    "redactor_resumen": SeccionIA.RESUMEN,
    "redactor_argentina": SeccionIA.ARGENTINA,
    "redactor_mundo": SeccionIA.MUNDO,
    "redactor_que_vigilar": SeccionIA.QUE_VIGILAR,
    "redactor_costos": SeccionIA.COSTOS,
    "verificador": SeccionIA.RESUMEN,
    "planes": SeccionIA.PLANES,
    "pensador": SeccionIA.VISION,
    "pensador_revision": SeccionIA.VISION,
    "critico_tesis": SeccionIA.VISION,
}


def _bloque_datos(disponibles, *, compacto: bool = False):
    lineas = []
    for clave, info in disponibles.items():
        es_priv = len(info) == 3 and info[2]
        val_str = "[reservado]" if es_priv else str(info[0])
        if compacto:
            lineas.append(f"{{{{{clave}}}}}={val_str}")
        else:
            lineas.append(f"{{{{{clave}}}}} = {val_str}  ({info[1]})")
    return "\n".join(lineas)


def construir_foto_compacta(datos: dict, disponibles: dict, presupuesto_tokens: int = 8000) -> str:
    """Construye contexto compacto sin series crudas acotado a `presupuesto_tokens` (`14` §5.1.4)."""
    fecha = str(datos.get("fecha") or "")
    encabezado = f"Fecha: {fecha}\n\nDatos disponibles:\n"
    completo = encabezado + _bloque_datos(disponibles, compacto=False)
    if (len(completo) // 4) <= presupuesto_tokens:
        return completo
    compacto = encabezado + _bloque_datos(disponibles, compacto=True)
    if (len(compacto) // 4) <= presupuesto_tokens:
        return compacto
    max_chars = max(512, presupuesto_tokens * 4)
    return compacto[:max_chars]


def calcular_huellas_analisis(
    datos: dict,
    perfil: dict,
    proveedor_id: str,
    modelo: str,
    *,
    huella_dossier: str | None = None,
    huella_tesis_anterior: str | None = None,
    textos_extra: dict | None = None,
) -> tuple[str, str, str]:
    """Devuelve `(huella_foto, huella_config, huella_textos)` deterministas para reutilización (`14` §5.1.6).

    `huella_dossier` y `huella_tesis_anterior` (`15/04` §3) hacen que cambie `huella_foto` cuando cambian las
    noticias del Observatorio o la tesis del mes anterior, aun si los datos de mercado son idénticos.
    """
    foto_pura = {
        "fecha": datos.get("fecha"),
        "ccl": datos.get("ccl"),
        "tablero": datos.get("tablero"),
        "renta_variable": [
            {k: x.get(k) for k in ("ticker", "r1m", "r12m", "desde_max")} for x in datos.get("renta_variable", ())
        ],
        "acciones_ar": [
            {k: x.get(k) for k in ("ticker", "r1m", "r12m", "desde_max")} for x in datos.get("acciones_ar", ())
        ],
        "bonos": [{k: b.get(k) for k in ("ticker", "tir", "duracion", "ley")} for b in datos.get("bonos", ())],
        "letras": [
            {k: lt.get(k) for k in ("ticker", "tem", "equilibrio", "dias")}
            for lt in datos.get("pesos", {}).get("letras", ())
        ],
        "recomendacion": [
            {k: f.get(k) for k in ("ticker", "peso")} for f in datos.get("recomendacion", {}).get("filas", ())
        ],
        "planes": datos.get("planes"),
        "costos_ia": datos.get("costos_ia"),
        "huella_dossier": huella_dossier,
        "huella_tesis_anterior": huella_tesis_anterior,
    }
    cfg_pura = {
        "proveedor": proveedor_id,
        "modelo": modelo,
        "limites": perfil.get("limites"),
        "dominios": (perfil.get("ia") or {}).get("dominios"),
        "busquedas_por_analista": (perfil.get("ia") or {}).get("busquedas_por_analista"),
    }
    textos_puros = {
        "protocolo_version": PROTOCOLO_VERSION,
        "comun": COMUN,
        "analistas": ANALISTAS,
        "estratega": SISTEMA_ESTRATEGA_BASE,
        "riesgo": SISTEMA_REVISOR_RIESGO_BASE,
        "redactores": SISTEMAS_REDACTOR,
        "verificador": SISTEMA_VERIFICADOR,
        "explicar_planes": SISTEMA_EXPLICAR_PLANES,
        "herramientas": sorted(HERRAMIENTAS),
        "observatorio": textos_extra or {},
    }
    return (
        huella_json(foto_pura),
        huella_json(cfg_pura),
        huella_json(textos_puros),
    )


class Sesion:
    def __init__(self, cliente, ajustes, repo=None, log=print):
        self.cliente, self.ajustes, self.repo, self.log = cliente, ajustes, repo, log
        self.urls, self.registro = {}, []
        self._lock = threading.Lock()

    def pedir(
        self,
        rol,
        sistema,
        mensaje,
        herramienta,
        esfuerzo="medium",
        buscar=False,
        *,
        plazo_s: float | None = None,
        max_tokens_salida: int | None = None,
        seccion: SeccionIA | None = None,
        esquema: dict | None = None,
    ):
        """Una conversación hasta que el modelo entrega con `herramienta` vía PasarelaIA o mock legado."""
        esquema_efectivo = (
            esquema if esquema is not None else HERRAMIENTAS.get(herramienta) or _HERRAMIENTAS_INTERNAS[herramienta]
        )
        uso = {"entrada": 0, "salida": 0, "busquedas": 0}
        fuentes_rol: dict[str, str] = {}
        plazo_efectivo = float(plazo_s if plazo_s is not None else PLAZOS_TAREA_S.get(rol, 120.0))
        tokens_efectivo = int(
            max_tokens_salida if max_tokens_salida is not None else MAX_TOKENS_SALIDA_TAREA.get(rol, 4000)
        )
        etiqueta = seccion or _SECCION_POR_ROL.get(rol)
        t0 = time.monotonic()
        try:
            if hasattr(self.cliente, "generar"):
                pedido = PedidoLLM(
                    tarea=_TAREA_POR_ROL.get(rol, TipoTarea.REDACTOR),
                    mensajes=[
                        Mensaje(rol="sistema", texto=f"{COMUN}\n\n{sistema}"),
                        Mensaje(rol="usuario", texto=mensaje),
                    ],
                    prefijo_comun=1,
                    esquema=esquema_efectivo,
                    herramienta=herramienta,
                    esfuerzo=_ESFUERZO_A_PASARELA.get(esfuerzo, "medio"),
                    buscar=buscar,
                    dominios=list(self.ajustes.get("dominios") or ()),
                    max_busquedas=int(self.ajustes.get("busquedas_por_analista", 0)) if buscar else 0,
                    max_tokens_salida=tokens_efectivo,
                    plazo_s=plazo_efectivo,
                    etiqueta=etiqueta,
                )
                resp = self.cliente.generar(pedido)
                entrega = resp.datos
                uso["entrada"] = resp.uso.entrada
                uso["salida"] = resp.uso.salida
                uso["busquedas"] = resp.uso.busquedas
                fuentes_rol = dict(resp.fuentes)
                duracion_ms = resp.latencia_ms
                modelo = resp.modelo
                proveedor = resp.proveedor
                costo_usd = float(resp.costo_usd)
            else:
                entrega = self.cliente.conversar(
                    f"{COMUN}\n\n{sistema}",
                    mensaje,
                    herramienta,
                    esquema_efectivo,
                    esfuerzo,
                    buscar,
                    self.ajustes,
                    uso,
                    fuentes_rol,
                )
                duracion_ms = max(0, int((time.monotonic() - t0) * 1000))
                modelo = self.ajustes.get("modelo")
                proveedor = self.ajustes.get("proveedor")
                p = self.ajustes["precios"]
                costo_usd = (
                    uso["entrada"] * p["entrada_usd_por_millon"] / 1e6
                    + uso["salida"] * p["salida_usd_por_millon"] / 1e6
                    + uso["busquedas"] * p["busqueda_usd_por_mil"] / 1000
                )
            valida = _validar(entrega, esquema_efectivo)
            with self._lock:
                self.urls.update(fuentes_rol)
                self.registro.append(
                    {
                        "rol": rol,
                        "respuesta": valida,
                        "fuentes": fuentes_rol,
                        "duracion_ms": duracion_ms,
                        "modelo": modelo,
                        "proveedor": proveedor,
                        "costo_usd": costo_usd,
                        **uso,
                    }
                )
            return valida
        except Exception:
            duracion_ms = max(0, int((time.monotonic() - t0) * 1000))
            with self._lock:
                self.urls.update(fuentes_rol)
                self.registro.append(
                    {
                        "rol": rol,
                        "respuesta": None,
                        "fuentes": fuentes_rol,
                        "duracion_ms": duracion_ms,
                        "modelo": self.ajustes.get("modelo"),
                        "proveedor": self.ajustes.get("proveedor"),
                        "costo_usd": 0.0,
                        **uso,
                    }
                )
            raise

    def costo(self):
        with self._lock:
            return sum(float(r.get("costo_usd") or 0) for r in self.registro)

    def guardar(self, corrida):
        if self.repo is None:
            return
        with self._lock:
            copia = list(self.registro)
        for r in copia:
            self.repo.guardar_llamada_ia(
                corrida,
                r["rol"],
                r["respuesta"],
                r["entrada"],
                r["salida"],
                float(r.get("costo_usd") or 0.0),
            )


def _limpiar_campo(valor, disponibles, clave_q, quitadas_por_clave, *, hechos_validos=None):
    bueno, malas = completar(valor, disponibles, hechos_validos=hechos_validos)
    if malas:
        quitadas_por_clave[clave_q] = quitadas_por_clave.get(clave_q, 0) + len(malas)
    return bueno


def limpiar_objeto_seccion(
    datos_sec: dict,
    disponibles: dict,
    *,
    hechos_validos: dict | None = None,
) -> tuple[dict, int]:
    """Aplica la regla de cifras/marcas a todos los textos o listas de una sección."""
    quitadas: dict[str, int] = {}
    salida: dict = {}
    for k, v in datos_sec.items():
        if isinstance(v, list):
            limpios = [_limpiar_campo(x, disponibles, k, quitadas, hechos_validos=hechos_validos) for x in v]
            salida[k] = [x for x in limpios if x]
        else:
            salida[k] = _limpiar_campo(v, disponibles, k, quitadas, hechos_validos=hechos_validos)
    return salida, sum(quitadas.values())


def correr(
    datos,
    perfil,
    construir,
    repo=None,
    adaptador=None,
    log=print,
    proveedor=None,
    sin_seguimiento=lambda u: u,
):
    """Flujo completo directo (compatibilidad CLI/directa)."""
    if adaptador is None:
        raise ErrorIA("Falta un adaptador de IA configurado.")
    prov_id = proveedor or getattr(adaptador, "proveedor_id", None) or getattr(adaptador, "id", None)
    parametros = ajustes_ia(perfil["ia"], prov_id)
    sesion = Sesion(adaptador, parametros, repo, log)
    disponibles = marcas(datos)
    contexto = construir_foto_compacta(datos, disponibles)
    avisos = []
    nombre_visible = getattr(adaptador, "nombre", prov_id or "IA")

    log(f"IA ({nombre_visible}): los cuatro analistas están buscando y leyendo…")

    def analizar(rol):
        try:
            return sesion.pedir(rol, ANALISTAS[rol], contexto, "entregar_informe", buscar=True)
        except Exception as e:
            avisos.append(f"{rol}: {e}")
            return None

    with ThreadPoolExecutor(max_workers=4) as grupo:
        informes = dict(zip(ANALISTAS, grupo.map(analizar, ANALISTAS)))
    informes = {k: v for k, v in informes.items() if v}
    resultado = {
        "avisos": avisos,
        "texto": None,
        "ajustes": [],
        "razonamiento": [],
        "riesgos_propuesta": [],
        "veredicto": None,
        "recortes": [],
        "objeciones": [],
        "fuentes": [],
        "fuentes_por_analista": {},
        "costo": 0.0,
        "titulos": {},
        "proveedor": nombre_visible,
        "proveedor_id": parametros["proveedor"],
        "modelo": parametros["modelo"],
        "quitadas": {},
        "sesion": sesion,
    }
    if not informes:
        avisos.append("Ningún analista respondió: se usa solo el análisis por reglas.")
        resultado["costo"] = sesion.costo()
        return resultado

    fuentes_por_analista = {}
    for rol_a, inf_a in informes.items():
        fuentes_por_analista[rol_a] = list(
            dict.fromkeys(u for u in map(sin_seguimiento, inf_a.get("fuentes", ())) if u in sesion.urls)
        )
    resultado["fuentes_por_analista"] = fuentes_por_analista

    try:
        log("IA: el estratega propone ajustes dentro de las bandas…")
        limites = json.dumps(perfil["limites"], ensure_ascii=False)
        base_filas, _ = construir([])
        pedido = (
            f"{contexto}\n\nInformes de los analistas:\n{json.dumps(informes, ensure_ascii=False)}\n\n"
            f"Cartera por reglas: {json.dumps([(f['ticker'], f['clase'], round(f['peso'], 1)) for f in base_filas])}\n"
            f"Límites que el código aplica siempre: {limites}"
        )
        sistema = SISTEMA_ESTRATEGA_BASE
        propuesta = sesion.pedir("estratega", sistema, pedido, "proponer", "high")
        filas, recortes = construir(propuesta["ajustes"])

        log("IA: el revisor de riesgo la cuestiona…")
        revision = sesion.pedir(
            "riesgo",
            SISTEMA_REVISOR_RIESGO_BASE,
            f"{pedido}\n\nPropuesta: {json.dumps(propuesta, ensure_ascii=False)}\n"
            f"Cartera resultante: {json.dumps([(f['ticker'], round(f['peso'], 1)) for f in filas])}\n"
            f"Recortes del código: {json.dumps(recortes, ensure_ascii=False)}",
            "revisar",
            "high",
        )
        resultado["veredicto"] = revision["veredicto"]
        if revision["veredicto"] == "observar":
            resultado["objeciones"] = revision["objeciones"]
            propuesta = sesion.pedir(
                "estratega_revision",
                sistema,
                f"{pedido}\n\nTu propuesta anterior: {json.dumps(propuesta, ensure_ascii=False)}\n"
                f"Objeciones del revisor: {json.dumps(revision['objeciones'], ensure_ascii=False)}\n"
                "Corrige o mantén, explicando por qué.",
                "proponer",
                "high",
            )
        resultado["ajustes"] = propuesta["ajustes"]
        resultado["razonamiento"] = list(propuesta.get("razonamiento") or ())
        resultado["riesgos_propuesta"] = list(propuesta.get("riesgos") or ())
        filas, recortes = construir(propuesta["ajustes"])
        resultado["recortes"] = list(recortes)

        log("IA: redactando y verificando el informe…")
        disponibles.update(
            {f"cartera.{f['ticker']}.peso": (f"{num(f['peso'], 1)}%", f"peso de {f['ticker']}") for f in filas}
        )
        material = (
            f"Datos disponibles:\n{_bloque_datos(disponibles)}\n\n"
            f"Informes: {json.dumps(informes, ensure_ascii=False)}\n\n"
            f"Propuesta final: {json.dumps(propuesta, ensure_ascii=False)}\n"
            "Cartera final: "
            f"{json.dumps([(f['ticker'], round(f['peso'], 1), f['motivo']) for f in filas], ensure_ascii=False)}"
        )
        sistema = SISTEMAS_REDACTOR["completo"]
        texto = sesion.pedir("redactor", sistema, material, "redactar")
        control = sesion.pedir(
            "verificador",
            SISTEMA_VERIFICADOR,
            f"{material}\n\nTexto a verificar: {json.dumps(texto, ensure_ascii=False)}",
            "verificar",
            "high",
        )
        if not control["correcto"]:
            texto = sesion.pedir(
                "redactor_correccion",
                sistema,
                f"{material}\n\nTu texto: {json.dumps(texto, ensure_ascii=False)}\n"
                f"Corrige estos problemas: {json.dumps(control['problemas'], ensure_ascii=False)}",
                "redactar",
            )

        quitadas: list[str] = []
        quitadas_por_clave: dict[str, int] = {}

        def limpio(t, clave):
            bueno, malas = completar(t, disponibles)
            quitadas.extend(malas)
            quitadas_por_clave[clave] = quitadas_por_clave.get(clave, 0) + len(malas)
            return bueno

        resultado["texto"] = {
            k: ([limpio(x, k) for x in v] if isinstance(v, list) else limpio(v, k)) for k, v in texto.items()
        }
        resultado["texto"] = {
            k: ([x for x in v if x] if isinstance(v, list) else v) for k, v in resultado["texto"].items()
        }
        for a in resultado["ajustes"]:
            a["motivo"] = limpio(a["motivo"], "ajustes") or "Ajuste propuesto por la IA"
        resultado["razonamiento"] = [r for r in (limpio(x, "razonamiento") for x in resultado["razonamiento"]) if r]
        resultado["riesgos_propuesta"] = [
            r for r in (limpio(x, "riesgos_propuesta") for x in resultado["riesgos_propuesta"]) if r
        ]
        resultado["objeciones"] = [limpio(o, "objeciones") for o in resultado["objeciones"]]
        resultado["quitadas"] = quitadas_por_clave
        if quitadas:
            avisos.append(f"Se quitaron {len(quitadas)} frases de la IA con cifras sin respaldo.")
    except Exception as e:
        avisos.append(f"La IA no pudo completar el análisis: {e}")
        resultado["ajustes"] = []

    citadas = [u for i in informes.values() for u in map(sin_seguimiento, i["fuentes"]) if u in sesion.urls]
    resultado["fuentes"] = list(dict.fromkeys(citadas))
    resultado["titulos"] = {u: sesion.urls[u] for u in resultado["fuentes"] if sesion.urls[u]}
    resultado["costo"] = sesion.costo()
    return resultado


def marcas_planes(planes):
    """Lo que la IA puede citar de los planes: solo porcentajes, nunca el monto."""
    salida = {}
    for p in planes["planes"]:
        base = f"plan.{p['perfil']}.{p['horizonte']}"
        nombre = f"plan {p['perfil']} a {p['horizonte']} meses"
        if p["esperado"] is None:
            continue
        for campo, texto in (
            ("esperado", "resultado esperado"),
            ("p10", "escenario malo (10)"),
            ("p90", "escenario bueno (90)"),
            ("cvar", "pérdida media en el peor 5%"),
            ("tope", "máximo de pérdida aceptado"),
            ("prob_perdida", "probabilidad de perder"),
        ):
            salida[f"{base}.{campo}"] = (pct(p[campo]), f"{nombre}: {texto}")
        for clase, peso in p["clases"].items():
            salida[f"{base}.peso.{clase}"] = (f"{num(peso, 1)}%", f"{nombre}: peso de {clase}")
    return salida


def explicar_planes(planes, sesion, log=print):
    """Párrafos que explican los planes usando solo su JSON. No cambia pesos ni topes."""
    disponibles = marcas_planes(planes)
    if not disponibles:
        return []
    log("IA: explicando los planes a 3 y 6 meses…")
    material = (
        f"Datos disponibles:\n{_bloque_datos(disponibles)}\n\n"
        f"Avisos de los planes: {json.dumps(planes['avisos'], ensure_ascii=False)}\n"
        f"Estado de la prueba histórica: {planes['validacion']['estado']}"
    )
    respuesta = sesion.pedir(
        "planes",
        SISTEMA_EXPLICAR_PLANES,
        material,
        "explicar",
        seccion=SeccionIA.PLANES,
    )
    return [p for p in (completar(x, disponibles)[0] for x in respuesta["parrafos"]) if p]
