"""Los ocho módulos del estudio económico: pregunta, marco de análisis e indicadores del cuaderno de cada uno."""

from __future__ import annotations

from typing import NamedTuple


class Modulo(NamedTuple):
    id: str
    nombre: str
    pregunta: str
    marco: tuple[str, ...]
    indicadores: tuple[str, ...]  # ids del cuaderno (`ar.badlar`) o `deriv.*`
    principales: tuple[tuple[str, int], ...] = ()  # (indicador, +1 si subir es «mejora» / −1 si subir es «empeora»)


MODULOS: tuple[Modulo, ...] = (
    Modulo(
        "M1",
        "Actividad y empleo",
        "¿La economía real crece, se estanca o se contrae, y hacia dónde va?",
        (
            "Nivel y tendencia de la actividad (EMAE) y su aceleración",
            "Mercado laboral: desocupación y calidad del empleo",
            "Ciclo: dónde estamos frente a la historia (percentil) y qué lo sostiene",
            "Qué sectores o gastos tiran y cuáles frenan",
        ),
        ("ar.emae", "ar.desempleo", "ar.reservas", "mundo.sp500"),
        (("ar.emae", 1), ("ar.desempleo", -1)),
    ),
    Modulo(
        "M2",
        "Precios e inflación",
        "¿Qué inflación hay, qué se espera y cuál es el riesgo de que se acelere o ceda?",
        (
            "Inflación observada: mensual, interanual y ritmo de los últimos tres meses anualizado",
            "Expectativas (REM) frente a lo observado: sesgo y credibilidad",
            "Inercia, precios regulados y relativos, y pass-through del tipo de cambio",
            "Qué diría una inflación que sorprende al alza o a la baja para tasas y activos",
        ),
        ("ar.inflacion", "ar.inflacion_anual", "ar.rem", "ar.ipc", "ar.cer"),
        (("ar.inflacion_anual", -1), ("ar.inflacion", -1)),
    ),
    Modulo(
        "M3",
        "Monetario y tasas",
        "¿Cómo son la política monetaria y las tasas, y cuánto pagan en términos reales?",
        (
            "Nivel de tasas (BADLAR, TAMAR, depósitos) y su dirección",
            "Tasa real ex ante (contra el REM) y ex post (contra la inflación del mes)",
            "Base monetaria y condiciones de liquidez",
            "Qué implica para el costo del crédito, el consumo y el rendimiento de quedarse en pesos",
        ),
        (
            "ar.badlar",
            "ar.tamar",
            "ar.plazo_fijo",
            "ar.base_monetaria",
            "deriv.tasa_real_ex_ante",
            "deriv.tasa_real_ex_post",
        ),
        (("ar.badlar", -1),),
    ),
    Modulo(
        "M4",
        "Cambiario y externo",
        "¿El tipo de cambio está bajo presión o anclado, y cómo está el frente externo?",
        (
            "Nivel y dinámica de los dólares (oficial, MEP, CCL) y la brecha",
            "Banda cambiaria: distancia del dólar a sus límites",
            "Reservas internacionales y capacidad de sostener el régimen",
            "Tipo de cambio real, carry y términos de intercambio (si hay datos)",
        ),
        (
            "ar.ccl",
            "ar.mep",
            "ar.oficial",
            "ar.mayorista",
            "ar.banda_inferior",
            "ar.banda_superior",
            "ar.reservas",
            "deriv.brecha_ccl",
            "deriv.brecha_mep",
            "deriv.carry_usd",
            "deriv.tipo_de_cambio_real_12m",
            "deriv.terminos_intercambio_3m",
        ),
        (("ar.reservas", 1), ("ar.ccl", -1)),
    ),
    Modulo(
        "M5",
        "Fiscal y deuda soberana",
        "¿Qué dice el mercado sobre la solvencia argentina y su acceso al financiamiento?",
        (
            "Riesgo país: nivel, tendencia y comparación con emergentes",
            "Resultado fiscal y financiamiento (declarar si el dato no está en el cuaderno)",
            "Vencimientos de deuda próximos y fuentes de pago",
            "Qué cambiaría el cuadro: acceso a mercados, programa con el FMI, reservas",
        ),
        ("ar.riesgo", "deriv.riesgo_menos_emergentes_3m", "ar.reservas", "mundo.emergentes"),
        (("ar.riesgo", -1), ("ar.reservas", 1)),
    ),
    Modulo(
        "M6",
        "Internacional",
        "¿Qué pasa afuera que importa para Argentina y para los activos?",
        (
            "Tasas de EE. UU. (corto y 10 años) y política de la Fed",
            "Apetito de riesgo (VIX, S&P 500) y fortaleza del dólar global (DXY)",
            "Materias primas (petróleo) y deuda emergente",
            "Inflación de EE. UU. (para el tipo de cambio real) y canales de contagio",
        ),
        (
            "mundo.t10",
            "mundo.t3m",
            "mundo.vix",
            "mundo.dxy",
            "mundo.wti",
            "mundo.brent",
            "mundo.sp500",
            "mundo.emergentes",
            "mundo.cpi_eeuu",
        ),
        (("mundo.sp500", 1), ("mundo.vix", -1)),
    ),
    Modulo(
        "M7",
        "Sectores y microeconomía",
        "¿Qué sectores y empresas ganan o pierden con este cuadro y por qué?",
        (
            "Energía: precios del petróleo y su efecto en la balanza y las empresas del sector",
            "Consumo y crédito: sensibilidad a tasas reales y a salarios",
            "Empresas locales: financiamiento, márgenes y exposición cambiaria",
            "Quiénes son ganadores y perdedores relativos (sin recomendar compras)",
        ),
        ("mundo.wti", "mundo.brent", "ar.emae", "ar.desempleo", "ar.riesgo", "mundo.sp500"),
        (("ar.emae", 1),),
    ),
    Modulo(
        "M8",
        "Mercado de instrumentos",
        "¿Dónde está el rendimiento real esperado y qué riesgo de quedar por debajo de la inflación hay?",
        (
            "Rendimiento de quedarse en pesos frente a la inflación esperada (tasa real, letras y CER)",
            "Breakeven de inflación implícito en letras y bonos CER",
            "Dólar financiero, carry y riesgo país: qué paga cada vehículo",
            "Liquidez de los instrumentos y qué activos tienen ventaja o desventaja a 3, 6 y 12 meses",
        ),
        (
            "ar.badlar",
            "ar.cer",
            "ar.riesgo",
            "mundo.t10",
            "deriv.tasa_real_ex_ante",
            "deriv.tasa_real_ex_post",
            "deriv.breakeven_inflacion",
            "deriv.carry_usd",
            "deriv.brecha_ccl",
            "deriv.liquidez_letras_ars",
        ),
        (("ar.cer", 1),),
    ),
)
