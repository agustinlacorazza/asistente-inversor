"""Estudio económico de ejemplo (datos 100% sintéticos) para las capturas del README. No se usa en las pruebas."""

from __future__ import annotations


def _mec(causa: str, efecto: str, canal: str, evidencia: list[str]) -> dict:
    return {"causa": causa, "efecto": efecto, "canal": canal, "evidencia": evidencia}


def _modulo(id_: str, nombre: str, tendencia: str, conviccion: str, diagnostico: str, mecanismos: list[dict],
            riesgos: list[str], cambiaria: list[str], brechas: list[str]) -> dict:
    return {
        "id": id_,
        "nombre": nombre,
        "estado": "ok",
        "contenido": {
            "modulo": id_, "titulo": nombre, "tendencia": tendencia, "conviccion": conviccion,
            "diagnostico": diagnostico, "mecanismos": mecanismos, "riesgos": riesgos,
            "que_cambiaria_el_cuadro": cambiaria, "brechas_de_datos": brechas,
        },
        "controles": {"marcas_citadas": 7, "frases_vacias": 0, "avisos": []},
    }


MODULOS = [
    _modulo(
        "M1", "Actividad y empleo", "estable", "media",
        "La actividad se mueve de costado: el EMAE sube 0,4 % en el mes pero sigue 1,2 % por debajo de su nivel de hace un año. "
        "La desocupación está en 7,1 %, en la parte media de su rango de cinco años. No hay señal de recesión profunda, "
        "tampoco de recuperación sostenida.",
        [_mec("El crédito se encarece cuando la tasa real es positiva.", "Los sectores que dependen de financiamiento (construcción, bienes durables) crecen menos.", "tasas", ["EMAE +0,4 % mensual", "BADLAR 31,2 % TNA"]),
         _mec("La inflación bajando devuelve poder de compra al salario.", "El consumo masivo se recupera de a poco, sin pasar por un salto.", "precios_relativos", ["Inflación mensual 2,1 %"])],
        ["Un cierre de crédito por mora en familias."], ["Dos meses seguidos de EMAE por encima de su tendencia."], [],
    ),
    _modulo(
        "M2", "Precios e inflación", "mejora", "alta",
        "La inflación mensual bajó a 2,1 % y el ritmo de los últimos tres meses, anualizado, es 26 %, por debajo del 31 % "
        "interanual. El REM espera 24 % a doce meses: el mercado cree que la baja sigue, aunque más lento que lo observado.",
        [_mec("El ancla cambiaria sostiene los precios de bienes transables.", "La inflación de bienes cae primero y arrastra a los servicios con rezago.", "tipo_de_cambio", ["Dólar mayorista +0,9 % en el mes"]),
         _mec("Expectativas de inflación a la baja.", "Las paritarias piden menos aumento y se reduce la inercia.", "expectativas", ["REM 24 % a 12 meses"])],
        ["Ajustes de precios regulados concentrados en un mes."], ["Una inflación mensual que vuelva a superar 3 %."], [],
    ),
    _modulo(
        "M3", "Monetario y tasas", "estable", "media",
        "La BADLAR está en 31,2 % TNA. Contra el REM, la tasa real ex ante es de +6,1 % anual: quedarse en pesos rinde por encima "
        "de lo que se espera de inflación, pero el margen es angosto frente a un error de pronóstico de dos puntos.",
        [_mec("Tasa real positiva y estable.", "Hace atractivo mantener liquidez en pesos frente a dolarizar.", "tasas", ["Tasa real ex ante +6,1 %"]),
         _mec("Base monetaria casi sin cambios.", "No hay presión monetaria adicional sobre el dólar financiero.", "expectativas", ["Base monetaria sin variación en 3 meses"])],
        ["Un recorte de tasas más rápido que la baja de inflación."], ["Tasa real ex ante por debajo de +2 %."], [],
    ),
    _modulo(
        "M4", "Cambiario y externo", "mejora", "media",
        "El dólar oficial está a 7 % del piso de la banda y la brecha con el CCL es de 4,3 %. Las reservas subieron 3,1 % en el trimestre. "
        "El carry en dólares del mes es +1,1 %: quedarse en pesos le ganó al dólar libre.",
        [_mec("Brecha chica y estable.", "Baja la demanda de cobertura y se reduce el riesgo de salto cambiario.", "tipo_de_cambio", ["Brecha CCL 4,3 %"]),
         _mec("Reservas en suba.", "Mejora la capacidad de sostener la banda.", "externo", ["Reservas +3,1 % en 3 meses"])],
        ["Una liquidación del agro menor a la esperada."], ["Brecha por encima de 15 %."], ["No hay datos de términos de intercambio con soja."],
    ),
    _modulo(
        "M5", "Fiscal y deuda soberana", "mejora", "baja",
        "El riesgo país está en 640 puntos y cayó 9 % en tres meses mientras la deuda emergente subió 2 %: la mejora es propia, no solo del contexto. "
        "El cuaderno no trae resultado fiscal, así que el diagnóstico se apoya solo en lo que descuenta el mercado.",
        [_mec("Riesgo país en baja.", "Se abre la posibilidad de refinanciar vencimientos en el mercado.", "fiscal", ["Riesgo país 640 puntos"]),
         _mec("Mejora de reservas.", "Reduce la prima por riesgo de pago a corto plazo.", "externo", ["Reservas +3,1 % en 3 meses"])],
        ["Una lectura fiscal peor que la que descuenta el mercado."], ["Riesgo país por encima de 900 puntos."], ["Falta el resultado fiscal."],
    ),
    _modulo(
        "M6", "Internacional", "estable", "media",
        "El rendimiento del Tesoro de EE. UU. a 10 años está en 4,2 % y la volatilidad (VIX) en 15: el apetito por riesgo es normal. "
        "El índice dólar se mantiene sin tendencia y el petróleo WTI está en 71 dólares, sin presión sobre la balanza energética.",
        [_mec("Tasas largas de EE. UU. estables.", "No hay presión nueva sobre los emergentes.", "externo", ["Tesoro 10 años 4,2 %"]),
         _mec("Volatilidad baja.", "Favorece que los capitales sigan entrando a deuda emergente.", "externo", ["VIX 15"])],
        ["Un salto de tasas en EE. UU. por inflación."], ["VIX por encima de 25."], [],
    ),
    _modulo(
        "M7", "Sectores y microeconomía", "estable", "baja",
        "Energía es el sector con mejor posición relativa: petróleo estable y producción en suba. Consumo y construcción dependen del crédito "
        "y de la tasa real, que sigue positiva. No hay datos sectoriales finos, así que la lectura es de segunda mano.",
        [_mec("Petróleo estable.", "Las empresas energéticas sostienen sus márgenes.", "precios_relativos", ["WTI 71 US$/barril"]),
         _mec("Tasa real positiva.", "Las empresas con deuda en pesos pagan más intereses reales.", "tasas", ["Tasa real ex ante +6,1 %"])],
        ["Falta de datos para medir márgenes por sector."], ["Datos de rentabilidad sectorial."], ["Sin datos por sector."],
    ),
    _modulo(
        "M8", "Mercado de instrumentos", "mejora", "media",
        "Las letras y los bonos CER dejan un rendimiento real esperado de +4,8 % anual, con una inflación implícita en el mercado de 25 %, "
        "apenas por encima del REM. Quedarse en pesos es la opción que mejor le gana a la inflación hoy; el dólar financiero rinde menos y la renta variable "
        "agrega riesgo sin una prima clara.",
        [_mec("Breakeven de inflación cerca del REM.", "El mercado no descuenta una aceleración de precios.", "expectativas", ["Breakeven 25 %"]),
         _mec("Carry positivo.", "Mantener pesos rinde más que dolarizar en el corto plazo.", "tipo_de_cambio", ["Carry en dólares +1,1 %"])],
        ["Una devaluación que supere el carry."], ["Breakeven por encima de 35 %."], [],
    ),
]

ESCENARIOS = [
    {"nombre": "adverso", "verosimilitud": "poco_probable", "narrativa": "Un salto del dólar financiero por una liquidación del agro menor a la prevista. La brecha vuelve a abrirse y la inflación se frena en 2,5 % mensual.", "disparadores": ["Brecha CCL sobre 15 %", "Inflación mensual sobre 3 %"]},
    {"nombre": "base", "verosimilitud": "mas_probable", "narrativa": "Desinflación gradual con tasa real positiva y dólar dentro de la banda. La actividad se recupera despacio y el riesgo país sigue bajando sin saltos.", "disparadores": ["REM a 12 meses por debajo de 25 %", "Riesgo país bajo 700 puntos"]},
    {"nombre": "favorable", "verosimilitud": "posible", "narrativa": "Entran capitales por el acceso a mercados y baja el riesgo país. La tasa real cede sin que la inflación se acelere y el crédito reactiva el consumo.", "disparadores": ["Emisión de deuda en el mercado internacional", "Riesgo país bajo 550 puntos"]},
]


def _fila(clase: str, h3: str, h6: str, h12: str, motivo: str) -> dict:
    return {"clase": clase, "h3": h3, "h6": h6, "h12": h12, "motivo": motivo}


ESTUDIO = {
    "version": "1",
    "fecha": "2026-12-18",
    "estado": "ok",
    "motivo": None,
    "modulos": MODULOS,
    "sintesis": {
        "tesis_central": (
            "La economía está en una desinflación ordenada con actividad que no despega. La tasa real positiva y un dólar anclado por la banda hacen que "
            "quedarse en pesos le gane a la inflación esperada, con un margen de algo más de cuatro puntos anuales. El principal riesgo no está en los precios sino "
            "en el sector externo: una liquidación del agro menor reabriría la brecha. Por eso el estudio favorece pesos (letras y CER) y bonos en dólares, y es cauto con la renta variable."
        ),
        "interacciones": [
            _mec("Tasa real positiva y brecha chica.", "Se refuerzan mutuamente: nadie compra cobertura si el peso rinde.", "tasas", ["Tasa real ex ante +6,1 %", "Brecha CCL 4,3 %"]),
            _mec("Riesgo país en baja y reservas en suba.", "Reducen el riesgo de un salto cambiario y habilitan el financiamiento.", "externo", ["Riesgo país 640 puntos", "Reservas +3,1 %"]),
        ],
        "escenarios": ESCENARIOS,
        "por_clase": [
            _fila("pesos", "favorece", "favorece", "neutral", "Tasa real positiva y breakeven cerca del REM."),
            _fila("bonos_usd", "favorece", "favorece", "favorece", "Riesgo país en baja y reservas en suba."),
            _fila("mercado_amplio", "neutral", "neutral", "favorece", "Actividad floja a corto plazo; mejora si baja la tasa."),
            _fila("tecnologia_ia", "neutral", "neutral", "incierto", "Depende del ciclo global más que de Argentina."),
            _fila("energia", "favorece", "neutral", "neutral", "Petróleo estable y producción en suba."),
            _fila("refugio", "perjudica", "neutral", "neutral", "Baja demanda de cobertura con brecha chica."),
        ],
        "que_vigilar": ["Liquidación del agro y reservas", "Brecha entre el dólar oficial y el CCL", "Inflación mensual contra el REM"],
        "limites": ["No hay resultado fiscal en los datos.", "Los datos sectoriales son de segunda mano."],
    },
    "revision": {"veredicto": "aprobar", "objeciones": []},
    "avisos": [],
    "marcas": {},
    "metricas": {"modulos_ok": 8, "marcas_citadas": 56, "marcas_por_modulo": 7.0, "frases_vacias": 0, "avisos": 0},
    "proveedores": [{"proveedor": "local", "modelo": "qwen3:14b"}],
    "uso": {"entrada": 0, "salida": 0},
    "costo_usd": "0",
}
