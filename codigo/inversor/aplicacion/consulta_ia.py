"""Caso de uso "Preguntale a la IA": saneamiento estricto y consulta corta en el carril IA (v4 §2.5)."""

from __future__ import annotations

import json
import logging
import re
from decimal import Decimal
from typing import Any, Callable

from inversor.aplicacion import ia as agentes
from inversor.aplicacion.evidencia import (
    construir_catalogo,
    formatear_bloque_evidencia,
    validar_ajuste,
)
from inversor.aplicacion.modelos_ia import Mensaje, PedidoLLM, TipoTarea
from inversor.config.carga import cargar_consultas_ia, cargar_ejes
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.cartera.asignacion import construir_detallado
from inversor.dominio.observatorio.modelos import Clase

log_ia = logging.getLogger("inversor.ia")

MENSAJE_PRIVACIDAD = (
    "La IA solo trabaja con porcentajes: sacá el monto y volvé a preguntar (por ejemplo, 'si pongo el 20 % en bonos…')."
)

_CLASES_CARTERA: tuple[str, ...] = tuple(Clase.__args__)  # type: ignore[attr-defined]

# Patrones de saneamiento (§2.5.3): primero se anonimizan identificadores personales
# (correo, CUIT/CUIL, CBU/CVU y alias) y luego se rechazan montos o cantidades de tenencia.
_RE_CORREO = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_RE_CUIT = re.compile(r"\b\d{2}-?\d{8}-?\d\b")
_RE_CBU = re.compile(r"\b\d{22}\b")
_RE_ALIAS = re.compile(r"\b[a-z]{2,}\.[a-z]{2,}\.[a-z]{2,}\b", re.IGNORECASE)

_RE_MONTO_MONEDA = re.compile(
    r"(?i)(?:(\$|ars|usd|us\$|u\$s|pesos|d[oó]lares)\s*\d|\b\d[\d.,]*\s*(?:ars|usd|us\$|u\$s|pesos|d[oó]lares)\b)",
)
_RE_MONTO_UNIDAD = re.compile(
    r"(?i)\d[\d.,]*\s*(mil|millones|palos|k|m)\b",
)
_RE_MILES_PUNTO = re.compile(r"\b\d{1,3}(?:\.\d{3})+\b")
_RE_NUMERO_PORC = re.compile(r"\b\d+(?:[.,]\d+)?\s*%")
_RE_NUMEROS_SUELTOS = re.compile(r"\b\d+(?:[.,]\d+)?\b")
_RE_TENENCIA_CANT = re.compile(r"(?i)\b(tengo|compr[eé]|vend[ií])\b.*\d")

_SISTEMA_CONSULTOR = (
    "Sos un analista financiero asistente para un inversor minorista en Argentina. "
    "Respondés preguntas cortas únicamente con los porcentajes, indicadores y evidencia provistos. "
    "No inventes datos ni montos absolutos. Usá marcas {{...}} o [[...]] para citar hechos o cifras del contexto. "
    "Devolvé 1 a 4 párrafos claros en español rioplatense y, solo si la pregunta pide cambios, ajustes acotados."
)


def sanear_pregunta(texto: str) -> tuple[str, list[str]]:
    """Sanea una pregunta antes de enviarla a la IA o rechaza si contiene montos/cantidades (`v4` §2.5.3)."""
    original = str(texto or "").strip()
    if not original:
        return "", ["pregunta_vacia"]

    red = _RE_CORREO.sub("[correo]", original)
    red = _RE_CUIT.sub("[cuit]", red)
    red = _RE_CBU.sub("[cbu]", red)
    red = _RE_ALIAS.sub("[alias]", red)

    bloqueos: list[str] = []
    if _RE_MONTO_MONEDA.search(red):
        bloqueos.append("monto_moneda")
    if _RE_MONTO_UNIDAD.search(red):
        bloqueos.append("monto_unidad")
    if _RE_MILES_PUNTO.search(red):
        bloqueos.append("monto_miles")
    if _RE_TENENCIA_CANT.search(red):
        bloqueos.append("tenencia_cantidad")

    if not bloqueos:
        sin_porcentajes = _RE_NUMERO_PORC.sub(" ", red)
        for m in _RE_NUMEROS_SUELTOS.finditer(sin_porcentajes):
            bruto = m.group(0).replace(",", ".")
            try:
                val = float(bruto)
            except ValueError:
                continue
            entero = int(val) if val.is_integer() else None
            if entero is not None and 1900 <= entero <= 2100:
                continue
            if val >= 1000.0:
                bloqueos.append("numero_grande")
                break

    if bloqueos:
        return "", bloqueos
    return re.sub(r"\s+", " ", red).strip(), []


def resolver_chips(corrida_datos: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Construye los chips listos (máx. `max_visibles`, por defecto 5) expandiendo `explicar:{ticker}`."""
    cfg = cargar_consultas_ia()
    filas = [
        f
        for f in ((corrida_datos or {}).get("recomendacion") or {}).get("filas") or ()
        if str(f.get("ticker") or "").upper() != "LIQUIDEZ"
    ]
    filas_ord = sorted(filas, key=lambda f: float(f.get("peso") or 0.0), reverse=True)

    salida: list[dict[str, Any]] = []
    for chip in cfg.chips:
        if chip.id == "explicar:{ticker}":
            for fila in filas_ord[:2]:
                if len(salida) >= cfg.max_visibles:
                    break
                tk = str(fila.get("ticker") or "").upper()
                peso_txt = f"{float(fila.get('peso') or 0.0):.1f}".replace(".", ",")
                salida.append(
                    {
                        "id": f"explicar:{tk}",
                        "texto": chip.texto.replace("{TICKER}", tk).replace("{peso}", peso_txt),
                        "tipo": chip.tipo,
                        "plantilla": chip.plantilla.replace("{TICKER}", tk).replace("{peso}", peso_txt),
                    }
                )
        else:
            if len(salida) >= cfg.max_visibles:
                break
            salida.append(
                {
                    "id": chip.id,
                    "texto": chip.texto,
                    "tipo": chip.tipo,
                    "plantilla": chip.plantilla,
                }
            )
    return salida[: cfg.max_visibles]


def estimar_consulta(
    pasarela: Any,
    ia_cfg: Any,
    gastado_mes_usd: Decimal,
    proveedor: str | None = None,
) -> dict[str, Any]:
    """Estima el costo previo y estado de tope mensual para una consulta corta."""
    tope = Decimal(str(getattr(ia_cfg, "tope_mensual_usd", Decimal("10.00")) or Decimal("10.00")))
    prov_efectivo = proveedor
    if not prov_efectivo and getattr(ia_cfg, "rutas", None):
        ruta = ia_cfg.rutas.get(TipoTarea.CONSULTOR) or ia_cfg.rutas.get(TipoTarea.ESTRATEGA)
        if ruta and ruta.destinos:
            prov_efectivo = ruta.destinos[0].proveedor

    es_local = prov_efectivo == "local"
    costo_est: Decimal | None = Decimal("0") if es_local else None
    entra_tope = gastado_mes_usd < tope

    if pasarela is not None and hasattr(pasarela, "estimar"):
        try:
            est = pasarela.estimar(
                [
                    PedidoLLM(
                        tarea=TipoTarea.CONSULTOR,
                        mensajes=[Mensaje(rol="usuario", texto="Consulta corta de cartera en porcentajes.")],
                        max_tokens_salida=600,
                        plazo_s=90.0,
                    )
                ]
            )
            provs = list(getattr(est, "proveedores", ()) or ())
            if provs:
                prov_efectivo = str(provs[0])
                es_local = prov_efectivo == "local"
            cmax = getattr(est, "costo_usd_max", None)
            costo_est = None if cmax is None else Decimal(str(cmax))
            if es_local:
                costo_est = Decimal("0")
            if getattr(est, "entra_en_tope", None) is False:
                entra_tope = False
        except Exception:
            pass

    if getattr(pasarela, "tope_agotado", False):
        entra_tope = False

    nombre_p = (prov_efectivo or "s/d").capitalize()
    if es_local:
        etiqueta = "Gratis · local"
    elif costo_est is None:
        etiqueta = f"Costo s/d · {nombre_p}"
    elif costo_est == 0:
        etiqueta = f"Gratis · {nombre_p}"
    else:
        c_num = f"{float(costo_est):.3f}".replace(".", ",")
        etiqueta = f"≈ US$ {c_num} · {nombre_p}"

    return {
        "proveedor": prov_efectivo,
        "es_local": es_local,
        "costo_estimado_usd": f"{float(costo_est):.4f}" if costo_est is not None else None,
        "etiqueta": etiqueta,
        "tope_mensual_usd": f"{float(tope):.2f}",
        "gastado_mes_usd": f"{float(gastado_mes_usd):.4f}",
        "tope_agotado": not entra_tope,
    }


def _esquema_responder(
    ids_citables: tuple[str, ...], *, permitir_ajustes: bool, usar_enum: bool = True
) -> dict[str, Any]:
    esq_proponer = agentes.esquema_proponer(ids_citables, usar_enum=usar_enum)
    items_aj = esq_proponer["properties"]["ajustes"]["items"]
    ajustes_prop: dict[str, Any] = {
        "type": "array",
        "items": items_aj,
        "maxItems": 3 if permitir_ajustes else 0,
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["parrafos", "ajustes"],
        "properties": {
            "parrafos": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 4,
            },
            "ajustes": ajustes_prop,
        },
    }


def _armar_disponibles_seguros(datos: dict[str, Any]) -> dict[str, tuple[str, ...]]:
    """Arma marcas públicas sin incluir `aporte` ni datos personales."""
    limpio = dict(datos)
    # Quitar costos/montos personales por si existen en tablero
    limpio.pop("costos_ia", None)
    try:
        disp = agentes.marcas(limpio)
    except Exception:
        disp = {}
        for region, prefijo in (("argentina", "ar"), ("mundo", "mundo")):
            for it in (datos.get("tablero") or {}).get(region) or ():
                clave = str(it.get("clave") or "").strip()
                if clave and it.get("valor") is not None:
                    disp[f"{prefijo}.{clave}.valor"] = (str(it["valor"]), str(it.get("nombre") or clave))
    return {k: v for k, v in disp.items() if not (len(v) >= 3 and bool(v[2]))}


def _foto_compacta_sin_montos(datos: dict[str, Any]) -> dict[str, Any]:
    rec = datos.get("recomendacion") or {}
    return {
        "fecha": datos.get("fecha"),
        "ccl": datos.get("ccl"),
        "cartera_porcentajes": [
            {
                "ticker": f.get("ticker"),
                "clase": f.get("clase"),
                "peso": round(float(f.get("peso") or 0.0), 2),
            }
            for f in rec.get("filas") or ()
        ],
        "bonos": [
            {"ticker": b.get("ticker"), "tir": b.get("tir"), "duracion": b.get("duracion"), "ley": b.get("ley")}
            for b in datos.get("bonos") or ()
        ][:8],
        "letras": [
            {"ticker": lt.get("ticker"), "tem": lt.get("tem"), "dias": lt.get("dias")}
            for lt in (datos.get("pesos") or {}).get("letras") or ()
        ][:8],
    }


def _ejes_meta_seguro() -> dict[str, str]:
    try:
        return {str(e.id): str(e.nombre) for e in cargar_ejes().ejes}
    except Exception:
        return {}


def _tipo_objetivo(obj: str, perfil: dict[str, Any], datos: dict[str, Any]) -> str:
    if obj in _CLASES_CARTERA or obj in (perfil.get("vehiculos") or {}):
        return "clase"
    tickers_v = {t for v in (perfil.get("vehiculos") or {}).values() for t in v}
    bonos_t = {b.get("ticker") for b in datos.get("bonos", ())}
    letras_t = {lt.get("ticker") for lt in (datos.get("pesos") or {}).get("letras", ())}
    if obj in tickers_v or obj in bonos_t or obj in letras_t:
        return "instrumento"
    return "desconocido"


def _emitir_paso(cb: Callable[..., Any] | None, paso: str, estado: str, texto: str | None = None) -> None:
    if cb is not None:
        cb(paso, estado, texto)


def consultar(
    repo: Any,
    pasarela: Any,
    *,
    corrida_id: int,
    analisis_version: int | None = None,
    chip: str | None = None,
    pregunta_saneada: str,
    consulta_id: int | None = None,
    paso_cb: Callable[..., Any] | None = None,
    cancelado_cb: Callable[[], bool] | None = None,
    evento_propuesta_cb: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Ejecuta una consulta corta por `PasarelaIA`, valida ajustes/evidencia y guarda el resultado."""
    _emitir_paso(paso_cb, "leyendo_corrida", "empieza", "Leyendo la corrida")
    corrida = repo.leer_corrida(corrida_id)
    if not corrida:
        raise ValueError(f"Corrida #{corrida_id} inexistente.")
    datos = dict(corrida)
    perfil_ef = cargar_perfil()

    an = repo.leer_analisis(corrida_id, analisis_version)
    ver_ef = int(an["version"]) if an is not None else (analisis_version or 1)

    tesis = None
    hechos_validos: list[dict[str, Any]] = []
    try:
        tesis_row = repo.leer_ultima_tesis_obs(corrida_id) if hasattr(repo, "leer_ultima_tesis_obs") else None
        if tesis_row:
            tesis = tesis_row.get("contenido")
        hechos_validos = (
            repo.listar_hechos_validos_obs(corrida_id) if hasattr(repo, "listar_hechos_validos_obs") else []
        )
    except Exception:
        tesis = None
        hechos_validos = []

    disponibles = _armar_disponibles_seguros(datos)
    catalogo = construir_catalogo(
        tesis,
        hechos_validos,
        disponibles,
        base_filas=(datos.get("recomendacion") or {}).get("filas") or (),
        ejes_meta=_ejes_meta_seguro(),
    )

    chips_todos = {c.id: c.tipo for c in cargar_consultas_ia().chips}
    chip_clave = "explicar:{ticker}" if (chip or "").startswith("explicar:") else (chip or "")
    tipo_chip = chips_todos.get(chip_clave) or "propone_ajustes"
    permitir_ajustes = tipo_chip != "solo_explica"

    cid_consulta = consulta_id
    if cid_consulta is None:
        fila_c = repo.crear_consulta_ia(
            corrida_id,
            ver_ef,
            chip,
            pregunta_saneada,
        )
        cid_consulta = int(fila_c["id"])

    _emitir_paso(paso_cb, "leyendo_corrida", "termina", "Leyendo la corrida")

    if cancelado_cb and cancelado_cb():
        repo.cerrar_consulta_ia(cid_consulta, estado="cancelada")
        return {"consulta_id": cid_consulta, "estado": "cancelada", "parrafos": [], "propuestas_creadas": 0}

    _emitir_paso(paso_cb, "pensando", "empieza", "Pensando")
    props_existentes = repo.listar_propuestas_ia(corrida_id, ver_ef) if hasattr(repo, "listar_propuestas_ia") else []
    tarjetas_resumen = [
        {
            "objetivo": p["objetivo"],
            "delta_pp": p["aplicable_pp"],
            "estado": p["estado"],
            "origen": p["origen"],
        }
        for p in props_existentes[:15]
    ]
    contexto_usuario = {
        "foto_compacta": _foto_compacta_sin_montos(datos),
        "limites_perfil_pp": perfil_ef.get("limites"),
        "propuestas_actuales": tarjetas_resumen,
        "catalogo_evidencia": formatear_bloque_evidencia(catalogo),
        "instruccion_tipo": (
            "Pregunta informativa: explicá con precisión sin proponer ajustes."
            if not permitir_ajustes
            else "Podés proponer hasta 3 ajustes concretos en porcentaje si aportan valor."
        ),
        "pregunta": pregunta_saneada,
    }
    esq = _esquema_responder(catalogo.ids_citables, permitir_ajustes=permitir_ajustes, usar_enum=True)
    pedido = PedidoLLM(
        tarea=TipoTarea.CONSULTOR,
        mensajes=[
            Mensaje(rol="sistema", texto=_SISTEMA_CONSULTOR),
            Mensaje(rol="usuario", texto=json.dumps(contexto_usuario, ensure_ascii=False)),
        ],
        prefijo_comun=1,
        esquema=esq,
        herramienta="responder",
        esfuerzo="medio",
        max_tokens_salida=1200,
        plazo_s=90.0,
    )

    try:
        resp = pasarela.generar(pedido)
    except Exception as exc:
        _emitir_paso(paso_cb, "pensando", "fallido", str(exc))
        repo.cerrar_consulta_ia(
            cid_consulta,
            estado="fallida",
            respuesta={"motivo_error": str(exc)},
        )
        raise

    _emitir_paso(paso_cb, "pensando", "termina", "Pensando")

    if cancelado_cb and cancelado_cb():
        repo.cerrar_consulta_ia(cid_consulta, estado="cancelada")
        return {"consulta_id": cid_consulta, "estado": "cancelada", "parrafos": [], "propuestas_creadas": 0}

    _emitir_paso(paso_cb, "verificando_cifras", "empieza", "Verificando cifras")
    cruda = dict(resp.datos or {}) if isinstance(resp.datos, dict) else {}
    hechos_map = {h["codigo"]: h for h in hechos_validos if h.get("codigo")} or None

    parrafos_limpios: list[str] = []
    for p_txt in cruda.get("parrafos") or ():
        limp, _ = agentes.completar(str(p_txt), disponibles, hechos_validos=hechos_map)
        if limp:
            parrafos_limpios.append(limp)
    if not parrafos_limpios and resp.texto:
        limp, _ = agentes.completar(resp.texto, disponibles, hechos_validos=hechos_map)
        if limp:
            parrafos_limpios.append(limp)
    if not parrafos_limpios:
        parrafos_limpios = ["La IA no encontró cifras citables suficientes para responder."]

    ajustes_crudos = list(cruda.get("ajustes") or ()) if permitir_ajustes else []
    propuestas_creadas = 0
    if ajustes_crudos and hasattr(repo, "guardar_propuestas_ia"):
        evaluados = [(aj, validar_ajuste(aj, catalogo)) for aj in ajustes_crudos]
        ajustes_con_respaldo = [aj for aj, ev in evaluados if ev.estado == "ok"]
        recortes_detalle: list[dict[str, Any]] = []
        if ajustes_con_respaldo:
            tendencias_map = {
                str(x.get("ticker") or ""): bool(x.get("tendencia", True))
                for x in (datos.get("renta_variable") or ())
                if x.get("ticker")
            }
            _, _, recortes_detalle = construir_detallado(
                perfil_ef,
                datos.get("bonos") or (),
                (datos.get("pesos") or {}).get("letras") or (),
                tendencias_map,
                ajustes_con_respaldo,
            )

        filas_bd: list[dict[str, Any]] = []
        for aj, ev_res in evaluados:
            obj = str(aj.get("objetivo") or "")
            grupo = str(aj.get("grupo") or f"c_{cid_consulta}")
            pedido_pp = float(aj.get("delta_pp") or 0.0)
            mot_limp, _ = agentes.completar(str(aj.get("motivo") or ""), disponibles, hechos_validos=hechos_map)
            ev_lista = [
                {
                    "id": eid,
                    "tipo": catalogo.por_id[eid].tipo,
                    "titulo": catalogo.por_id[eid].titulo,
                }
                for eid in ev_res.validos
                if eid in catalogo.por_id
            ]
            det_match = next(
                (
                    d
                    for d in recortes_detalle
                    if d.get("objetivo") == obj and (str(d.get("grupo") or "") == grupo or not d.get("grupo"))
                ),
                None,
            )
            limite_p: dict[str, Any] | None = None
            if ev_res.estado == "sin_respaldo":
                est_p = "sin_respaldo"
                aplicable_pp = 0.0
            elif det_match and det_match.get("tipo") == "fuera_de_cartera":
                est_p = "fuera_de_cartera"
                aplicable_pp = 0.0
            elif det_match and det_match.get("tipo") in ("banda_instrumento", "banda_clase"):
                est_p = "acotada"
                aplicable_pp = float(det_match["aplicado_pp"])
                limite_p = {"tipo": det_match["tipo"], "valor": det_match["limite"]}
            else:
                est_p = "aplicable"
                aplicable_pp = pedido_pp
            filas_bd.append(
                {
                    "origen": "consulta",
                    "consulta_id": cid_consulta,
                    "grupo": grupo,
                    "objetivo": obj,
                    "tipo_objetivo": _tipo_objetivo(obj, perfil_ef, datos),
                    "pedido_pp": pedido_pp,
                    "aplicable_pp": aplicable_pp,
                    "motivo": mot_limp or "Ajuste sugerido en consulta",
                    "evidencia": ev_lista,
                    "estado": est_p,
                    "limite": limite_p,
                }
            )
        guardadas = repo.guardar_propuestas_ia(corrida_id, ver_ef, filas_bd)
        propuestas_creadas = len(guardadas)
        if evento_propuesta_cb is not None:
            for g in guardadas:
                evento_propuesta_cb(int(g["id"]), str(g["estado"]))

    costo_str = f"{float(resp.costo_usd):.6f}" if getattr(resp, "costo_usd", None) is not None else None
    repo.cerrar_consulta_ia(
        cid_consulta,
        estado="lista",
        respuesta={"parrafos": parrafos_limpios, "propuestas_creadas": propuestas_creadas},
        proveedor=getattr(resp, "proveedor", None),
        costo_usd=costo_str,
    )
    _emitir_paso(paso_cb, "verificando_cifras", "termina", "Verificando cifras")
    return {
        "consulta_id": cid_consulta,
        "corrida_id": corrida_id,
        "analisis_version": ver_ef,
        "estado": "lista",
        "parrafos": parrafos_limpios,
        "propuestas_creadas": propuestas_creadas,
        "proveedor": getattr(resp, "proveedor", None),
        "costo_usd": costo_str,
    }
