"""Controles automáticos y deterministas de la tesis del pensador antes de guardarla (`15/03` §10)."""

from __future__ import annotations

from typing import Any

CLASES_VALIDAS = {"mercado_amplio", "tecnologia_ia", "energia", "refugio", "bonos_usd", "pesos"}
NOMBRES_ESCENARIO = {"base", "favorable", "adverso"}
ORDEN_ESCENARIOS = ["base", "favorable", "adverso"]


def validar_estructura_tesis(
    tesis: dict[str, Any],
    *,
    series_disponibles: set[str],
) -> tuple[dict[str, Any] | None, list[str]]:
    """Controles de `03 §10` puntos 4 a 7. Devuelve `(tesis_corregida, descartes)`.

    Si los escenarios no cumplen la forma exigida (exactamente `base`, `favorable` y `adverso`, con
    `base` siempre `mas_probable`), la tesis entera se rechaza (`tesis_corregida = None`): la llamada
    debe reintentar con `reparar_salida` una sola vez, nunca corregirse por su cuenta.
    """
    descartes: list[str] = []
    escenarios = list(tesis.get("escenarios") or ())
    nombres = [e.get("nombre") for e in escenarios]
    base_esc = next((e for e in escenarios if e.get("nombre") == "base"), None)
    if (
        len(escenarios) != 3
        or set(nombres) != NOMBRES_ESCENARIO
        or len(nombres) != len(set(nombres))
        or base_esc is None
        or base_esc.get("verosimilitud") != "mas_probable"
    ):
        return None, ["escenarios_invalidos"]

    escenarios_ok: list[dict[str, Any]] = []
    for esc in sorted(escenarios, key=lambda e: ORDEN_ESCENARIOS.index(e.get("nombre"))):
        esc = dict(esc)
        if esc.get("nombre") != "base" and esc.get("verosimilitud") == "mas_probable":
            esc["verosimilitud"] = "posible"
            descartes.append(f"verosimilitud_corregida:{esc.get('nombre')}")
        vistas: set[str] = set()
        implicancias_ok: list[dict[str, Any]] = []
        for imp in esc.get("implicancias") or ():
            clase = imp.get("clase")
            if clase not in CLASES_VALIDAS or clase in vistas:
                descartes.append(f"implicancia_descartada:{esc.get('nombre')}:{clase}")
                continue
            vistas.add(clase)
            implicancias_ok.append(imp)
        esc["implicancias"] = implicancias_ok
        escenarios_ok.append(esc)

    senales_ok: list[dict[str, Any]] = []
    for sen in tesis.get("senales") or ():
        serie = sen.get("serie")
        escenario = sen.get("escenario")
        if serie not in series_disponibles:
            descartes.append(f"senal_descartada:{serie}:serie_no_evaluable")
            continue
        if escenario not in NOMBRES_ESCENARIO:
            descartes.append(f"senal_descartada:{serie}:escenario_inexistente")
            continue
        senales_ok.append(sen)

    ejes_ok: list[dict[str, Any]] = []
    vistos_eje: set[str] = set()
    for eje in tesis.get("ejes") or ():
        eid = eje.get("eje")
        if not eid or eid in vistos_eje:
            descartes.append(f"eje_descartado:{eid}")
            continue
        vistos_eje.add(eid)
        ejes_ok.append(eje)

    salida = dict(tesis)
    salida["escenarios"] = escenarios_ok
    salida["senales"] = senales_ok
    salida["ejes"] = ejes_ok
    return salida, descartes
