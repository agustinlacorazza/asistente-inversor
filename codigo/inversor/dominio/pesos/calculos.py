"""Cálculos puros de letras, caución, plazos fijos, fondos comunes y banda cambiaria."""

from inversor.dominio.pesos.cer import bonos_cer_desde_datos
from inversor.nucleo.fechas import a_fecha, valor_en


def inflacion_mensual_esperada(rem):
    return (1 + rem[-1][1] / 100) ** (1 / 12) - 1 if rem else None


def banda_en(banda_serie, dia):
    """Techo de la banda cambiaria en `dia`; extrapola con el ritmo de los últimos 30 datos publicados."""
    if not banda_serie:
        return None
    ultima, valor = banda_serie[-1]
    if dia <= ultima:
        return valor_en(banda_serie, dia)
    desde, anterior = banda_serie[-min(30, len(banda_serie))]
    diario = (valor / anterior) ** (1 / max((ultima - desde).days, 1))
    return valor * diario ** (dia - ultima).days


# BYMA devolvió la TNA de caución en % (22.0) y, desde 12/2026, como fracción (0.22). Una caución en pesos
# por debajo de 2 % anual no existió en la historia reciente y una por encima de 200 % tampoco: con la mediana
# por debajo de 2 la foto ya viene como fracción.
_UMBRAL_TNA_FRACCION = 2.0


def _tna_caucion_a_fraccion(caucion):
    tasas = sorted(t for _, t in caucion)
    if not tasas:
        return []
    divisor = 1.0 if tasas[len(tasas) // 2] < _UMBRAL_TNA_FRACCION else 100.0
    return [{"dias": d, "tna": t / divisor} for d, t in caucion]


def pesos_desde_datos(
    hoy, foto_letras, precios_n, precios_b, ccl, rem, banda_serie, caucion, fecha_caucion, plazos, foto_cer=None
):
    precios = {**(precios_b or {}), **(precios_n or {})}
    esperada = inflacion_mensual_esperada(rem)
    letras = []
    for letra in (foto_letras or {}).get("letras", []):
        vence = a_fecha(letra["fechaVencimiento"])
        dias = (vence - hoy).days
        if not 0 < dias <= 400:
            continue
        tem, tea = letra["temPorcentaje"] / 100, letra["teaPorcentaje"] / 100
        equilibrio = ccl[-1][1] * (1 + tea) ** (dias / 365) if ccl else None
        banda = banda_en(banda_serie, vence)
        letras.append(
            {
                "ticker": letra["ticker"],
                "vence": vence.isoformat(),
                "dias": dias,
                "tem": tem,
                "tea": tea,
                "tna": letra["tnaPorcentaje"] / 100,
                "volumen": letra.get("volumenEfectivoArs") or 0,
                "real": (1 + tem) / (1 + esperada) - 1 if esperada is not None else None,
                "equilibrio": equilibrio,
                "banda_al_vencimiento": banda,
                "precio": (precios.get(letra["ticker"]) or {}).get("c"),
            }
        )
    return {
        "letras": sorted(letras, key=lambda x: x["dias"]),
        "cer": bonos_cer_desde_datos(hoy, foto_cer),
        "datos_al": (foto_letras or {}).get("fechaActualizacion", "")[:10],
        "inflacion_esperada_mensual": esperada,
        "caucion": _tna_caucion_a_fraccion((caucion or [])[:6]),
        "caucion_fecha": fecha_caucion,
        "plazo_fijo": sorted(plazos or [], key=lambda x: -x["tna"])[:10],
    }


def fondos_desde_datos(foto_fci):
    """Rendimientos a 1, 3 y 12 meses, llevados al largo exacto del período."""
    salida = []
    for f in foto_fci or []:
        hoy = a_fecha(f["fecha"])
        fila = {"fondo": f["fondo"], "categoria": f["categoria"], "patrimonio": f["patrimonio"], "fecha": f["fecha"]}
        for periodo, largo in (("1m", 30), ("3m", 91), ("12m", 365)):
            antes = f.get("antes", {}).get(periodo)
            dias = (hoy - a_fecha(antes[1])).days if antes else 0
            fila[f"r{periodo}"] = (f["vcp"] / antes[0]) ** (largo / dias) - 1 if dias >= largo * 0.6 else None
        salida.append(fila)
    return sorted(salida, key=lambda x: (x["categoria"], -x["patrimonio"]))
