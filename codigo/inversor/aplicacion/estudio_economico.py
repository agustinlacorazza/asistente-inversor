"""Estudio económico profesional: ocho módulos, síntesis del economista jefe, comité crítico y controles.

La IA razona y propone; el código arma el cuaderno de datos, valida la forma, cuenta la evidencia y reemplaza las
marcas `{{est.*}}` por cifras con su fuente. A la IA solo van datos de mercado. Ninguna llamada va a un SDK directo:
todo pasa por la `PasarelaIA`."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ValidationError

from inversor.aplicacion import ia as app_ia
from inversor.aplicacion.modelos_ia import Mensaje, PedidoLLM, TipoTarea
from inversor.dominio.estudio.controles import controlar_modulo, controlar_sintesis
from inversor.dominio.estudio.cuaderno import PATRON_MARCA, Cuaderno, sustituir_marcas
from inversor.dominio.estudio.modelos import ModuloEstudio, RevisionEstudio, SintesisEstudio
from inversor.dominio.estudio.modulos import MODULOS, Modulo
from inversor.dominio.observatorio.modelos import esquema_strict_de_modelo

log = logging.getLogger("inversor.ia")

VERSION_ESTUDIO = "1"
MIN_HECHOS_DEL_CUADERNO = 12
ORDEN_ESCENARIOS = ("base", "favorable", "adverso")
MAX_CHARS_ENTRADA = 28000
TOPES = {
    TipoTarea.ECONOMISTA_MODULO: (5000, 300.0),
    TipoTarea.ECONOMISTA_JEFE: (6500, 360.0),
    TipoTarea.COMITE_ESTUDIO: (1800, 150.0),
}

REGLAS = (
    "Reglas: las cifras solo se citan con marcas {{est.…}} copiadas EXACTAS de la lista que recibís; no inventes "
    "marcas ni escribas números sueltos. Distinguí dato, interpretación y opinión. Las probabilidades son solo "
    "cualitativas (más probable, posible, poco probable): nunca porcentajes. No des órdenes de compra ni venta ni "
    "prometas resultados, no opines sobre personas ni partidos: evaluá las medidas por sus efectos económicos. Si la "
    "evidencia es poca, la convicción es baja y lo decís en brechas_de_datos. Escribí en español rioplatense (voseo), "
    "claro y concreto, sin frases de relleno."
)
SISTEMA_MODULO = (
    "Sos un economista profesional. Estudiás un tema de la economía para alguien que invierte en pesos en "
    "Argentina y quiere ganarle a la inflación. Seguí este protocolo: (1) diagnóstico con nivel, dirección, ritmo y "
    "posición histórica de los indicadores; (2) al menos dos mecanismos causales, cada uno con su canal y su "
    "evidencia; (3) riesgos y qué haría cambiar el cuadro; (4) lo que no pudiste ver. " + REGLAS
)
SISTEMA_JEFE = (
    "Sos el economista jefe. Recibís los diagnósticos de ocho módulos y el cuaderno de derivados. Integrá: una "
    "tesis central; cómo se afectan los temas entre sí (interacciones con canal y evidencia); tres escenarios "
    "(base, favorable, adverso) con un solo «más probable» y disparadores observables; y qué favorece o perjudica a "
    "cada clase de activo a 3, 6 y 12 meses, siempre pensando en el rendimiento real en pesos frente a la "
    "inflación. No repitas los módulos: conectalos y resolvé contradicciones entre ellos. " + REGLAS
)
SISTEMA_COMITE = (
    "Sos el comité crítico del estudio. Buscá solo problemas concretos: afirmaciones que contradicen los datos, "
    "argumentos sin evidencia, módulos que se contradicen entre sí, omisiones importantes, sesgo (de optimismo, de "
    "anclaje, de confirmación) y escenarios sin disparadores. Si no encontrás problemas reales, aprobá."
)


def _esquema(modelo: type[BaseModel]) -> dict[str, Any]:
    return esquema_strict_de_modelo(modelo)


def _llamar(
    pasarela: Any, tarea: TipoTarea, modelo: type[BaseModel], sistema: str, mensaje: str, herramienta: str
) -> tuple[Any, dict[str, Any], list[str]]:
    """Una tarea estructurada; ante forma inválida repara UNA vez. Devuelve (modelo|None, meta, avisos)."""
    tokens, plazo = TOPES[tarea]
    esquema = _esquema(modelo)
    pedido = PedidoLLM(
        tarea=tarea,
        mensajes=[
            Mensaje(rol="sistema", texto=f"{app_ia.COMUN}\n\n{sistema}"),
            Mensaje(rol="usuario", texto=mensaje[:MAX_CHARS_ENTRADA]),
        ],
        prefijo_comun=1,
        esquema=esquema,
        herramienta=herramienta,
        esfuerzo="alto",
        buscar=False,
        max_tokens_salida=tokens,
        plazo_s=plazo,
    )
    meta: dict[str, Any] = {"proveedor": None, "modelo": None, "entrada": 0, "salida": 0, "costo": Decimal("0")}

    def _sumar(resp: Any) -> None:
        meta["proveedor"], meta["modelo"] = resp.proveedor, resp.modelo
        meta["entrada"] += int(resp.uso.entrada)
        meta["salida"] += int(resp.uso.salida)
        meta["costo"] += Decimal(str(resp.costo_usd or 0))

    resp = pasarela.generar(pedido)
    _sumar(resp)
    try:
        return modelo.model_validate(resp.datos), meta, []
    except (ValidationError, TypeError, ValueError) as exc:
        crudo = json.dumps(resp.datos, ensure_ascii=False) if resp.datos is not None else (resp.texto or "")
        reparar = PedidoLLM(
            tarea=TipoTarea.REPARAR_SALIDA,
            mensajes=[
                Mensaje(
                    rol="sistema", texto=f"Repará el JSON para que cumpla el esquema de {herramienta} sin inventar."
                ),
                Mensaje(rol="usuario", texto=f"Error: {exc}\nSalida previa:\n{crudo[:16000]}"),
            ],
            esquema=esquema,
            herramienta=herramienta,
            esfuerzo="bajo",
            buscar=False,
            max_tokens_salida=tokens,
            plazo_s=90.0,
        )
        try:
            resp2 = pasarela.generar(reparar)
            _sumar(resp2)
            return modelo.model_validate(resp2.datos), meta, []
        except Exception as exc2:
            return None, meta, [f"{herramienta}: la salida no cumplió la forma pedida ({str(exc2)[:120]})."]


def _mensaje_modulo(m: Modulo, cuaderno: Cuaderno) -> str:
    lineas = [
        linea for linea in cuaderno.para_prompt() if any(linea.startswith(f"est.{ind}.") for ind in m.indicadores)
    ]
    faltan = [i for i in m.indicadores if i in cuaderno.faltantes or f"deriv.{i}" in cuaderno.faltantes]
    return (
        f"MÓDULO {m.id} · {m.nombre}\nPregunta: {m.pregunta}\nMarco de análisis:\n"
        + "\n".join(f"- {x}" for x in m.marco)
        + "\n\nIndicadores (marca = valor (fuente, fecha)):\n"
        + ("\n".join(lineas) if lineas else "(sin datos para este módulo)")
        + ("\n\nNo hay datos de: " + ", ".join(faltan) if faltan else "")
        + f'\n\nDevolvé el módulo con modulo="{m.id}" y titulo="{m.nombre}".'
    )


def _resumen_modulo(m: dict[str, Any]) -> dict[str, Any]:
    c = m["contenido"]
    return {
        "id": m["id"],
        "nombre": m["nombre"],
        "tendencia": c["tendencia"],
        "conviccion": c["conviccion"],
        "diagnostico": c["diagnostico"][:900],
        "mecanismos": [{"causa": x["causa"], "efecto": x["efecto"], "canal": x["canal"]} for x in c["mecanismos"]],
        "riesgos": c["riesgos"],
        "brechas": c["brechas_de_datos"],
    }


def _ordenar_escenarios(s: dict[str, Any]) -> None:
    s["escenarios"] = sorted(s["escenarios"], key=lambda e: ORDEN_ESCENARIOS.index(e["nombre"]))


def _sustituir(obj: Any, cuaderno: Cuaderno, usadas: dict[str, Any]) -> Any:
    if isinstance(obj, str):
        for marca in PATRON_MARCA.findall(obj):
            h = cuaderno.hechos.get(marca)
            if h is not None:
                usadas[marca] = {
                    "texto": h.texto,
                    "fuente": h.fuente,
                    "fecha": h.fecha.isoformat() if h.fecha else None,
                }
        return sustituir_marcas(obj, cuaderno)[0]
    if isinstance(obj, list):
        return [_sustituir(x, cuaderno, usadas) for x in obj]
    if isinstance(obj, dict):
        return {k: _sustituir(v, cuaderno, usadas) for k, v in obj.items()}
    return obj


def hacer_estudio(
    cuaderno: Cuaderno,
    pasarela: Any,
    *,
    hoy: date,
    estudio_anterior: dict[str, Any] | None = None,
    emitir: Callable[..., None] | None = None,
    cancelado: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    """Corre el estudio. Un módulo que falla queda marcado; si falla el jefe quedan los módulos (`parcial`)."""
    base: dict[str, Any] = {
        "version": VERSION_ESTUDIO,
        "fecha": hoy.isoformat(),
        "estado": "no_disponible",
        "motivo": None,
        "modulos": [],
        "sintesis": None,
        "revision": None,
        "avisos": [],
        "marcas": {},
        "metricas": {},
        "proveedores": [],
        "uso": {"entrada": 0, "salida": 0},
        "costo_usd": "0",
    }
    if len(cuaderno.hechos) < MIN_HECHOS_DEL_CUADERNO:
        base["motivo"] = "Faltan datos para hacer un estudio con respaldo: bajá los datos del día primero."
        return base
    costo, proveedores = Decimal("0"), []
    paso = {"n": 0}

    def _avance(texto: str) -> None:
        paso["n"] += 1
        if emitir is not None:
            emitir(tipo="paso", paso="estudio", estado="corriendo", detalle=texto, avance=min(1.0, paso["n"] / 11))

    def _acumular(meta: dict[str, Any]) -> None:
        nonlocal costo
        costo += meta["costo"]
        base["uso"]["entrada"] += meta["entrada"]
        base["uso"]["salida"] += meta["salida"]
        if meta["proveedor"] and (meta["proveedor"], meta["modelo"]) not in proveedores:
            proveedores.append((meta["proveedor"], meta["modelo"]))

    def _corto() -> bool:
        return bool(cancelado and cancelado())

    for mod in MODULOS:
        if _corto():
            return _cerrar(base, "cancelado", costo, proveedores, cuaderno=cuaderno)
        _avance(f"Módulo {mod.id}: {mod.nombre}")
        obj, meta, avisos = _llamar(
            pasarela,
            TipoTarea.ECONOMISTA_MODULO,
            ModuloEstudio,
            SISTEMA_MODULO,
            _mensaje_modulo(mod, cuaderno),
            "entregar_modulo",
        )
        _acumular(meta)
        entrada: dict[str, Any] = {
            "id": mod.id,
            "nombre": mod.nombre,
            "estado": "fallido",
            "contenido": None,
            "controles": None,
        }
        if obj is not None:
            ctrl = controlar_modulo(obj, cuaderno)
            entrada.update(
                estado="ok",
                contenido=obj.model_dump(),
                controles={
                    "marcas_citadas": ctrl.marcas_citadas,
                    "frases_vacias": ctrl.frases_vacias,
                    "avisos": ctrl.avisos,
                },
            )
            base["avisos"].extend(ctrl.avisos)
        else:
            base["avisos"].append(f"{mod.id} ({mod.nombre}): no se pudo completar. " + " ".join(avisos))
        base["modulos"].append(entrada)

    ok = [m for m in base["modulos"] if m["estado"] == "ok"]
    if not ok:
        base["estado"], base["motivo"] = "fallido", "Ningún módulo pudo completarse."
        return _cerrar(base, "fallido", costo, proveedores, cuaderno=cuaderno)

    resumenes = [_resumen_modulo(m) for m in ok]
    derivados = [x for x in cuaderno.para_prompt() if x.startswith("est.deriv.")]
    anterior = (estudio_anterior or {}).get("sintesis") or {}
    msj_jefe = (
        "Diagnósticos de los módulos:\n"
        + json.dumps(resumenes, ensure_ascii=False)
        + "\n\nDerivados del cuaderno:\n"
        + "\n".join(derivados)
        + (
            "\n\nTesis del estudio anterior (para continuidad): " + str(anterior.get("tesis_central"))[:700]
            if anterior
            else ""
        )
        + "\n\nCitá cifras solo con marcas {{est.…}} de las listas que ya viste."
    )
    if _corto():
        return _cerrar(base, "cancelado", costo, proveedores, cuaderno=cuaderno)
    _avance("Síntesis del economista jefe")
    sintesis, meta, avisos = _llamar(
        pasarela, TipoTarea.ECONOMISTA_JEFE, SintesisEstudio, SISTEMA_JEFE, msj_jefe, "entregar_sintesis"
    )
    _acumular(meta)
    if sintesis is None:
        base["avisos"].extend(avisos or ["El economista jefe no pudo integrar el estudio."])
        return _cerrar(base, "parcial", costo, proveedores, cuaderno=cuaderno)

    if _corto():
        return _cerrar(base, "cancelado", costo, proveedores, cuaderno=cuaderno)
    _avance("Comité crítico")
    revision, meta, avisos_c = _llamar(
        pasarela,
        TipoTarea.COMITE_ESTUDIO,
        RevisionEstudio,
        SISTEMA_COMITE,
        "Síntesis:\n"
        + json.dumps(sintesis.model_dump(), ensure_ascii=False)
        + "\n\nAvisos de los controles:\n"
        + "\n".join(base["avisos"][:20])
        + "\n\nDiagnósticos:\n"
        + json.dumps(resumenes, ensure_ascii=False),
        "revisar_estudio",
    )
    _acumular(meta)
    if revision is None:
        base["avisos"].append("El comité crítico no pudo revisar el estudio; se muestra sin revisión.")
    elif revision.veredicto == "observar" and revision.objeciones and not _corto():
        _avance("Corrección del jefe")
        corregida, meta, avisos_k = _llamar(
            pasarela,
            TipoTarea.ECONOMISTA_JEFE,
            SintesisEstudio,
            SISTEMA_JEFE,
            msj_jefe
            + "\n\nTu síntesis anterior: "
            + json.dumps(sintesis.model_dump(), ensure_ascii=False)
            + "\nObjeciones del comité: "
            + json.dumps([o.model_dump() for o in revision.objeciones], ensure_ascii=False)
            + "\nCorregí solo lo que las objeciones justifican.",
            "entregar_sintesis",
        )
        _acumular(meta)
        if corregida is not None:
            sintesis = corregida
        else:
            base["avisos"].extend(avisos_k)
    s = sintesis.model_dump()
    _ordenar_escenarios(s)
    ctrl_s = controlar_sintesis(s)
    base["avisos"].extend(ctrl_s.avisos)
    base["sintesis"] = s
    base["revision"] = revision.model_dump() if revision is not None else None
    estado = "ok" if len(ok) == len(MODULOS) else "parcial"
    return _cerrar(base, estado, costo, proveedores, cuaderno=cuaderno)


def _cerrar(
    base: dict[str, Any],
    estado: str,
    costo: Decimal,
    proveedores: list[tuple[Any, Any]],
    *,
    cuaderno: Cuaderno | None = None,
) -> dict[str, Any]:
    base["estado"] = estado
    base["costo_usd"] = str(costo)
    base["proveedores"] = [{"proveedor": p, "modelo": m} for p, m in proveedores]
    ok = [m for m in base["modulos"] if m["estado"] == "ok"]
    citadas = sum(m["controles"]["marcas_citadas"] for m in ok)
    base["metricas"] = {
        "modulos_ok": len(ok),
        "marcas_citadas": citadas,
        "marcas_por_modulo": round(citadas / len(ok), 1) if ok else 0,
        "frases_vacias": sum(m["controles"]["frases_vacias"] for m in ok),
        "avisos": len(base["avisos"]),
    }
    if cuaderno is not None:
        usadas: dict[str, Any] = {}
        base["modulos"] = _sustituir(base["modulos"], cuaderno, usadas)
        base["sintesis"] = _sustituir(base["sintesis"], cuaderno, usadas)
        base["avisos"] = _sustituir(base["avisos"], cuaderno, usadas)
        base["marcas"] = usadas
    return base
