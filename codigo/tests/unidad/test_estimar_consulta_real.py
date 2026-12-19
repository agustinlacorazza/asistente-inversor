"""B4 de G16: la estimación de la consulta usa el destino real que eligió la pasarela."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

from inversor.aplicacion import consulta_ia
from inversor.aplicacion.modelos_ia import Estimacion


class _Pasarela:
    def __init__(self, est):
        self._est = est

    def estimar(self, pedidos):
        return self._est


_CFG = SimpleNamespace(tope_mensual_usd=Decimal("10.00"), rutas={})


def _est(**kw):
    base = dict(pedidos=1, costo_usd_min=Decimal("0"), costo_usd_max=Decimal("0"), segundos_min=2, entra_en_tope=True)
    base.update(kw)
    return Estimacion(**base)


def test_estimacion_muestra_el_proveedor_gratuito_que_responde():
    r = consulta_ia.estimar_consulta(_Pasarela(_est(proveedores=["gemini"], modelos=["gemini-x"])), _CFG, Decimal("0"))
    assert r["proveedor"] == "gemini"
    assert r["costo_estimado_usd"] == "0.0000"
    assert "Gemini" in r["etiqueta"] and "0,000" not in r["etiqueta"]
    assert r["etiqueta"].startswith("Gratis")


def test_estimacion_sin_precio_dice_sin_dato():
    r = consulta_ia.estimar_consulta(_Pasarela(_est(costo_usd_max=None, proveedores=["claude"])), _CFG, Decimal("0"))
    assert r["costo_estimado_usd"] is None
    assert "s/d" in r["etiqueta"] and "Claude" in r["etiqueta"]


def test_estimacion_de_pago_usa_el_costo_de_la_pasarela():
    r = consulta_ia.estimar_consulta(
        _Pasarela(_est(costo_usd_max=Decimal("0.0123"), proveedores=["claude"])), _CFG, Decimal("0")
    )
    assert r["costo_estimado_usd"] == "0.0123"
    assert "0,012" in r["etiqueta"]


def test_estimacion_local_es_gratis_local():
    r = consulta_ia.estimar_consulta(_Pasarela(_est(proveedores=["local"])), _CFG, Decimal("0"), proveedor="local")
    assert r["es_local"] is True and r["etiqueta"] == "Gratis · local"
