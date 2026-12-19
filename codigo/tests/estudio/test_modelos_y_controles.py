"""G19: forma del estudio y controles deterministas (evidencia, coherencia con las series, frases vacías)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from inversor.dominio.estudio.controles import controlar_modulo, controlar_sintesis, frases_vacias
from inversor.dominio.estudio.cuaderno import armar_cuaderno
from inversor.dominio.estudio.modelos import ModuloEstudio, SintesisEstudio
from inversor.dominio.estudio.modulos import MODULOS
from pydantic import ValidationError

HOY = date(2026, 12, 18)


def _mecanismo(**k):
    return {
        "causa": "La tasa real positiva encarece el crédito a las empresas y al consumo.",
        "efecto": "Se enfría la demanda interna y baja la presión sobre los precios en pocos meses.",
        "canal": "tasas",
        "evidencia": ["{{est.deriv.tasa_real_ex_ante}}", "{{est.ar.badlar.valor}}"],
        **k,
    }


def _modulo(**k):
    base = {
        "modulo": "M3",
        "titulo": "Monetario y tasas",
        "tendencia": "mejora",
        "conviccion": "media",
        "diagnostico": "La BADLAR está en {{est.ar.badlar.valor}} y la inflación esperada en {{est.ar.rem.valor}}. "
        * 3,
        "mecanismos": [_mecanismo(), _mecanismo(canal="expectativas")],
        "riesgos": ["Una aceleración de precios licuaría el rendimiento real de las tasas."],
        "que_cambiaria_el_cuadro": ["Un salto del dólar libre por encima de la banda."],
        "brechas_de_datos": [],
    }
    return {**base, **k}


def _cuaderno_con_badlar_cayendo():
    badlar = [(HOY - timedelta(days=400 - i), 60.0 - i * 0.05) for i in range(400)]
    return armar_cuaderno({"bcra:badlar": badlar, "bcra:rem_12m": [(HOY, 24.0)]}, HOY)


def test_hay_ocho_modulos_con_marco_y_indicadores_propios():
    assert [m.id for m in MODULOS] == [f"M{i}" for i in range(1, 9)]
    for m in MODULOS:
        assert m.pregunta and len(m.marco) >= 3 and m.indicadores


def test_un_modulo_sin_evidencia_no_valida():
    with pytest.raises(ValidationError):
        ModuloEstudio.model_validate(_modulo(mecanismos=[_mecanismo(evidencia=[])]))
    with pytest.raises(ValidationError):
        ModuloEstudio.model_validate(_modulo(mecanismos=[_mecanismo()]))  # al menos dos


def test_la_sintesis_exige_los_tres_escenarios_y_un_solo_mas_probable():
    esc = [
        {
            "nombre": n,
            "verosimilitud": v,
            "narrativa": "Narrativa suficientemente larga para el escenario " * 2,
            "disparadores": ["algo"],
        }
        for n, v in (("base", "mas_probable"), ("favorable", "posible"), ("adverso", "poco_probable"))
    ]
    clases = [
        {"clase": c, "h3": "neutral", "h6": "neutral", "h12": "neutral", "motivo": "Sin ventaja clara por ahora."}
        for c in ("mercado_amplio", "tecnologia_ia", "energia", "refugio", "bonos_usd", "pesos")
    ]
    ok = {
        "tesis_central": "La disciplina monetaria sostiene la baja de la inflación pero con actividad frágil. " * 4,
        "interacciones": [_mecanismo(), _mecanismo(canal="fiscal")],
        "escenarios": esc,
        "por_clase": clases,
        "que_vigilar": ["Reservas", "Brecha"],
        "limites": ["Faltan datos fiscales."],
    }
    SintesisEstudio.model_validate(ok)
    malo = {**ok, "escenarios": [{**e, "verosimilitud": "mas_probable"} for e in esc]}
    with pytest.raises(ValidationError):
        SintesisEstudio.model_validate(malo)
    with pytest.raises(ValidationError):
        SintesisEstudio.model_validate({**ok, "escenarios": esc[:2]})


def test_control_de_evidencia_exige_marcas_existentes():
    cuaderno = _cuaderno_con_badlar_cayendo()
    r = controlar_modulo(ModuloEstudio.model_validate(_modulo()), cuaderno, minimo_marcas=3)
    assert r.marcas_citadas >= 3 and r.desconocidas == [] and r.avisos == []
    falso = _modulo(
        diagnostico="Dato inventado {{est.ar.nada.valor}} y {{est.ar.badlar.valor}} y {{est.ar.rem.valor}}. " * 3
    )
    r2 = controlar_modulo(ModuloEstudio.model_validate(falso), cuaderno, minimo_marcas=3)
    assert "est.ar.nada.valor" in r2.desconocidas and any("no existe" in a for a in r2.avisos)


def test_pocas_marcas_es_un_aviso():
    cuaderno = _cuaderno_con_badlar_cayendo()
    pobre = _modulo(
        diagnostico="Un diagnóstico sin cifras. " * 20,
        mecanismos=[_mecanismo(evidencia=["{{est.ar.badlar.valor}}"])] * 2,
    )
    r = controlar_modulo(ModuloEstudio.model_validate(pobre), cuaderno, minimo_marcas=4)
    assert any("pocas" in a.lower() for a in r.avisos)


def test_coherencia_con_la_serie_principal():
    cuaderno = _cuaderno_con_badlar_cayendo()  # tasas bajando
    # M3 dice que "empeora" cuando la tasa real cae: para este módulo bajar la tasa es «mejora» para el crédito
    contradictorio = ModuloEstudio.model_validate(_modulo(tendencia="empeora"))
    r = controlar_modulo(contradictorio, cuaderno, minimo_marcas=1)
    assert any("contradice" in a for a in r.avisos)


def test_frases_vacias_se_cuentan():
    texto = "Es importante destacar que, en el contexto actual, cabe destacar el crecimiento."
    assert frases_vacias(texto) == 3
    assert frases_vacias("La BADLAR cayó 8 puntos en seis meses.") == 0


def test_probabilidades_numericas_se_avisan():
    cuaderno = _cuaderno_con_badlar_cayendo()
    m = ModuloEstudio.model_validate(
        _modulo(diagnostico="Hay una probabilidad del 70 % de que baje. {{est.ar.badlar.valor}} " * 3)
    )
    assert any("probabilidad" in a for a in controlar_modulo(m, cuaderno, minimo_marcas=1).avisos)


def test_control_de_sintesis_exige_disparadores_y_clases():
    r = controlar_sintesis({"escenarios": [{"nombre": "base", "disparadores": []}], "por_clase": []})
    assert r.avisos
