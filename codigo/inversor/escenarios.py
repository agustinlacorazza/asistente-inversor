"""Escenarios conjuntos: cada fila es lo que pasó en una misma ventana real (o un episodio de estrés).

La historia aporta la forma del riesgo; el centro de cada clase se reemplaza por su rendimiento esperado.
El reemplazo es proporcional sobre (1 + r): restar una constante daría pérdidas de más del 100%.
"""

from .comun import valor_en

CLASES = (
    "mercado_amplio",
    "tecnologia_ia",
    "energia",
    "refugio",
    "cripto",
    "acciones_ar",
    "bonos_usd",
    "pesos",
    "dolares",
    "liquidez",
)


def ventanas(fines, meses, hasta=None):
    """[(inicio, fin)] superpuestas de `meses` meses sobre fines de mes; ninguna termina después de `hasta`."""
    return [
        (fines[i], fines[i + meses]) for i in range(len(fines) - meses) if hasta is None or fines[i + meses] <= hasta
    ]


def cambio(serie, desde, hasta):
    antes, despues = valor_en(serie, desde), valor_en(serie, hasta)
    return despues / antes - 1 if antes and despues else None


def empalmar(propia, sustituto):
    """Antes del primer dato propio usa los rendimientos del sustituto, escalados para empalmar."""
    if not propia or not sustituto:
        return propia
    primera, valor = propia[0]
    en_sustituto = valor_en(sustituto, primera)
    if not en_sustituto:
        return propia
    escala = valor / en_sustituto
    return [(d, p * escala) for d, p in sustituto if d < primera] + propia


def matriz(columnas, nombres, estres, peso_estres, mu, factor=1.0, extra=None):
    """`columnas`: {clase: [r por ventana]}; `estres`: [(nombre, {clase: r})]; `mu`: {clase: esperado}.

    Las clases sin columna quedan en cero. `factor` agranda los desvíos (calibración). `extra`: columnas que
    no son clases (la del S&P 500 para las referencias), con la misma forma {nombre: (ventanas, estrés, mu)}.
    Devuelve {R: filas × clases, p, nombres, extra}."""
    historicos, pruebas = len(nombres), len(estres)
    if not historicos:
        raise ValueError("No hay historia suficiente para armar escenarios.")
    peso = peso_estres if pruebas else 0.0
    p = (
        [(1 - peso) / historicos] * historicos + [peso / pruebas] * pruebas
        if pruebas
        else [1 / historicos] * historicos
    )

    def centrar(valores, esperado):
        media = sum(a * b for a, b in zip(valores, p))
        escala = (1 + esperado) / max(1 + media, 1e-9)
        return [max(-1.0, esperado + factor * ((1 + v) * escala - 1 - esperado)) for v in valores]

    por_clase = []
    for clase in CLASES:
        if clase not in columnas:
            por_clase.append([0.0] * len(p))
            continue
        valores = list(columnas[clase]) + [fila.get(clase, 0.0) for _, fila in estres]
        por_clase.append(centrar(valores, mu[clase]))
    adicionales = {n: centrar(list(h) + list(e), esperado) for n, (h, e, esperado) in (extra or {}).items()}
    return {
        "R": [list(fila) for fila in zip(*por_clase)],
        "p": p,
        "nombres": list(nombres) + [n for n, _ in estres],
        "extra": adicionales,
    }
