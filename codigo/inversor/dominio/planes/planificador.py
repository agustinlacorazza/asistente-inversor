"""Elige el reparto por clase: el mayor rendimiento esperado que no pasa el tope de pérdida en los peores casos.

Sin optimizador ni azar: grilla exhaustiva, frontera y una regla de elección fija. Con las mismas entradas el
resultado es idéntico. `software/web/motor.js` repite `cumple` y `elegir`.
"""

from inversor.dominio.riesgo.escenarios import CLASES
from inversor.dominio.riesgo.medidas import NIVEL

VERSION_MOTOR = "1.0"
NOMBRES = {
    "mercado_amplio": "Mercado amplio",
    "tecnologia_ia": "Tecnología e IA",
    "energia": "Energía",
    "refugio": "Refugio",
    "cripto": "Cripto",
    "acciones_ar": "Acciones argentinas",
    "bonos_usd": "Bonos en dólares",
    "pesos": "Letras y bonos CER",
    "dolares": "Dólares sin invertir",
    "liquidez": "Liquidez en pesos",
}
RENTA_VARIABLE = ("mercado_amplio", "tecnologia_ia", "energia", "refugio", "cripto", "acciones_ar")
ARGENTINA = ("bonos_usd", "pesos", "acciones_ar")
TESORO = ("bonos_usd", "pesos")
TEMAS = ("tecnologia_ia", "energia")
SUMAS = (
    ("renta_variable", RENTA_VARIABLE, "Renta variable"),
    ("argentina", ARGENTINA, "Riesgo Argentina"),
    ("tesoro", TESORO, "Deuda del Tesoro argentino"),
)
_GRUPOS = [(clave, tuple(CLASES.index(c) for c in clases), nombre) for clave, clases, nombre in SUMAS]
_LIQUIDEZ = CLASES.index("liquidez")


def limites(plan, perfil, dentro):
    """Límites del plan combinados con los del perfil: siempre vale el más estricto."""
    del_perfil = perfil["limites"]
    por_instrumento = min(plan.get("por_instrumento", 100), del_perfil["max_por_instrumento"])
    por_tema = min(plan.get("por_tema", 100), del_perfil["max_por_tema"])
    maximos = {}
    for clase in CLASES:
        if clase not in dentro:
            maximo = 0.0
        elif clase in ("liquidez", "dolares"):
            maximo = 100.0
        else:
            maximo = min(100.0, *[por_instrumento / i["q"] for i in dentro[clase]])
        if clase in TEMAS:
            maximo = min(maximo, por_tema)
        if clase in ("cripto", "acciones_ar"):
            maximo = min(maximo, plan.get(clase, 100))
        maximos[clase] = round(maximo, 6)
    return {
        "max_clase": maximos,
        "renta_variable": plan.get("renta_variable", 100),
        "argentina": plan.get("argentina", 100),
        "tesoro": del_perfil["max_deuda_tesoro_ar"],
        "liquidez_minima": max(plan.get("liquidez_minima", 0), del_perfil["min_liquidez"]),
    }


def para_optimizar(lim, optimizar_dolares):
    """Los límites con que se busca el reparto: los dólares sin invertir no son un refugio del optimizador (en pesos
    reales tienen riesgo propio) y solo entran si la configuración lo pide. El ajuste a mano conserva el límite
    completo."""
    if optimizar_dolares:
        return lim
    return {**lim, "max_clase": {**lim["max_clase"], "dolares": 0.0}}


def piso_de_rendimiento(mu, dentro):
    """Lo mínimo que tiene que esperar un plan: no perderle a la inflación (0 real) ni rendir menos que quedarse en
    la liquidez, que siempre se puede mantener al 100 % (las letras tienen topes por perfil y no sirven de piso).
    `mu`: rendimiento esperado real por clase, en el orden de CLASES."""
    liquidez = [mu[_LIQUIDEZ]] if "liquidez" in dentro else []
    return max([0.0, *liquidez])


def _num(x):
    return f"{x:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def cumple(w, lim):
    """`w`: porcentajes en el orden de CLASES. Devuelve los incumplimientos (vacío si cumple)."""
    salida = []

    def mal(clave, valor, limite, texto):
        salida.append({"clave": clave, "valor": valor, "limite": limite, "texto": texto})

    total = sum(w)
    if abs(total - 100) > 0.01:
        mal("suma", total, 100, f"El reparto suma {_num(total)}% y tiene que sumar 100%.")
    for clase, peso in zip(CLASES, w):
        maximo = lim["max_clase"][clase]
        if peso > maximo + 1e-6:
            mal(clase, peso, maximo, f"{NOMBRES[clase]} {_num(peso)}%: el máximo es {_num(maximo)}%.")
        elif peso < -1e-9:
            mal(clase, peso, 0, f"{NOMBRES[clase]}: no puede ser negativo.")
    for clave, indices, nombre in _GRUPOS:
        suma = sum(w[i] for i in indices)
        if suma > lim[clave] + 1e-6:
            mal(clave, suma, lim[clave], f"{nombre} {_num(suma)}%: el máximo es {_num(lim[clave])}%.")
    if w[_LIQUIDEZ] < lim["liquidez_minima"] - 1e-6:
        mal(
            "liquidez_minima",
            w[_LIQUIDEZ],
            lim["liquidez_minima"],
            f"Liquidez {_num(w[_LIQUIDEZ])}%: el mínimo es {_num(lim['liquidez_minima'])}%.",
        )
    return salida


class Evaluador:
    """Rendimiento esperado y CVaR de un reparto sobre una matriz de escenarios."""

    def __init__(self, m, mu, nivel=NIVEL):
        self.columnas = [list(c) for c in zip(*m["R"])]
        self.p, self.mu, self.cola = m["p"], mu, 1 - nivel
        self.ceros = [0.0] * len(self.p)

    def sumar(self, parcial, k, peso):
        """`parcial` más `peso`% de la clase k (rendimiento por escenario)."""
        if not peso:
            return parcial
        x = peso / 100
        return [a + x * b for a, b in zip(parcial, self.columnas[k])]

    def cvar(self, r):
        resto, suma = self.cola, 0.0
        for valor, p in sorted(zip(r, self.p)):
            if p >= resto - 1e-12:
                return -(suma + valor * resto) / self.cola
            suma += valor * p
            resto -= p
        return -suma / self.cola

    def esperado(self, w):
        return sum(x * m for x, m in zip(w, self.mu)) / 100

    def prob_perdida(self, w):
        """Chance de que el reparto termine en pérdida (en la moneda de la matriz: pesos reales = por debajo de la
        inflación)."""
        r = self.ceros
        for k, peso in enumerate(w):
            r = self.sumar(r, k, peso)
        return sum(p for valor, p in zip(r, self.p) if valor < 0)

    def __call__(self, w):
        r = self.ceros
        for k, peso in enumerate(w):
            r = self.sumar(r, k, peso)
        return self.esperado(w), self.cvar(r)


def grilla(ev, lim, paso):
    """{reparto: (esperado, cvar)} de todas las combinaciones de `paso` puntos que cumplen los límites."""
    puntos = {}
    ultimo = len(CLASES) - 1
    pertenece = [[g for g, (_, indices, _) in enumerate(_GRUPOS) if k in indices] for k in range(len(CLASES))]
    topes = [lim[clave] for clave, _, _ in _GRUPOS]
    maximos = [lim["max_clase"][c] for c in CLASES]
    w = [0] * len(CLASES)
    usados = [0] * len(_GRUPOS)

    def recorrer(k, resta, parcial):
        if k == ultimo:
            if lim["liquidez_minima"] - 1e-6 <= resta <= maximos[k] + 1e-6:
                w[k] = resta
                puntos[tuple(w)] = (ev.esperado(w), ev.cvar(ev.sumar(parcial, k, resta)))
                w[k] = 0
            return
        for peso in range(0, resta + 1, paso):
            if peso > maximos[k] + 1e-6 or any(usados[g] + peso > topes[g] + 1e-6 for g in pertenece[k]):
                break
            for g in pertenece[k]:
                usados[g] += peso
            w[k] = peso
            recorrer(k + 1, resta - peso, ev.sumar(parcial, k, peso))
            w[k] = 0
            for g in pertenece[k]:
                usados[g] -= peso

    recorrer(0, 100, ev.ceros)
    return puntos


def _distancia(w, preferido):
    return sum(abs(a - b) for a, b in zip(w, preferido))


def frontera(puntos, preferido):
    """Repartos que nadie supera a la vez en rendimiento (más) y riesgo (menos), de menor a mayor riesgo."""
    orden = sorted(puntos.items(), key=lambda x: (round(x[1][1], 10), -x[1][0], _distancia(x[0], preferido), x[0]))
    salida, mejor = [], float("-inf")
    for w, (esperado, riesgo) in orden:
        if esperado > mejor + 1e-10:
            salida.append((w, esperado, riesgo))
            mejor = esperado
    return salida


def refinar(puntos, ev, lim, preferido, paso, vueltas):
    """Desde cada punto de la frontera prueba mover `paso` puntos entre cada par de clases."""
    actual = frontera(puntos, preferido)
    vistos = set()
    for _ in range(vueltas):
        for w, _, _ in actual:
            if w in vistos:
                continue
            vistos.add(w)
            for a in range(len(CLASES)):
                if w[a] < paso:
                    continue
                for b in range(len(CLASES)):
                    if a == b:
                        continue
                    nuevo = list(w)
                    nuevo[a] -= paso
                    nuevo[b] += paso
                    nuevo = tuple(nuevo)
                    if nuevo not in puntos and not cumple(nuevo, lim):
                        puntos[nuevo] = ev(nuevo)
        siguiente = frontera(puntos, preferido)
        if siguiente == actual:
            break
        actual = siguiente
    return actual


def adelgazar(puntos, maximo):
    """Como mucho `maximo` puntos de la frontera, conservando los extremos."""
    if len(puntos) <= maximo:
        return puntos
    paso = (len(puntos) - 1) / (maximo - 1)
    return [puntos[round(i * paso)] for i in range(maximo)]


def elegir(curva, tope, robustez, p_max=None, probs=None, piso=None):
    """De los que no pasan el tope, el de mayor rendimiento; a menos de `robustez` de ese máximo gana el de menor
    riesgo, porque esa diferencia el modelo no la distingue. None si ninguno cumple.

    `p_max` y `probs` ({reparto: chance de perderle a la inflación}): entre los que caben en el tope se prefieren los
    que no pasan `p_max`; si ninguno lo logra, se elige el que menos puede perder (el aviso lo da quien llama).
    Ignorar la regla y elegir el de mayor rendimiento hacía que «Moderado» saliera más riesgoso que «Alto».

    `piso`: rendimiento esperado mínimo. Ningún reparto que rinda menos se elige, ni siquiera por `p_max`: una regla
    de riesgo no puede empujar a algo que rinde menos que quedarse quieto en lo más seguro."""
    admisibles = [p for p in curva if p[2] <= tope + 1e-9]
    if piso is not None:
        admisibles = [p for p in admisibles if p[1] >= piso - 1e-9]
    if not admisibles:
        return None
    if p_max is not None and probs:
        bajos = [p for p in admisibles if probs.get(tuple(p[0]), 1.0) <= p_max + 1e-9]
        if not bajos:
            return admisibles[0]  # la curva va de menor a mayor riesgo
        admisibles = bajos
    maximo = admisibles[-1][1]
    return next(p for p in admisibles if p[1] >= maximo - robustez - 1e-12)


def sensibilidad(puntos, tope, robustez, deltas, preferido, elegido, umbral):
    """Repite la elección moviendo el rendimiento esperado de cada clase ±δ. Mover μ en δ desplaza todos los
    escenarios de la clase: el CVaR de cada reparto cambia exactamente en −peso·δ, sin reevaluar la grilla."""
    peor, motivo = 0, None
    for k, delta in enumerate(deltas):
        if not delta:
            continue
        for signo in (1, -1):
            d = signo * delta
            movidos = []
            for w, (esperado, riesgo) in puntos.items():
                r = riesgo - w[k] / 100 * d
                if r <= tope + 1e-9:
                    movidos.append((r, esperado + w[k] / 100 * d, w))
            if not movidos:
                continue
            maximo = max(e for _, e, _ in movidos)
            nuevo = min(
                (x for x in movidos if x[1] >= maximo - robustez - 1e-12),
                key=lambda x: (round(x[0], 10), -x[1], _distancia(x[2], preferido), x[2]),
            )[2]
            cambio = max(abs(a - b) for a, b in zip(nuevo, elegido))
            if cambio > peor:
                peor = cambio
                motivo = f"{NOMBRES[CLASES[k]]} {'rinde más' if signo > 0 else 'rinde menos'} de lo esperado"
    return {"estable": peor <= umbral, "mayor_cambio_pp": peor, "por": motivo}
