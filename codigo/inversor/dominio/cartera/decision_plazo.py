"""Lo que compra «Decidir hoy» en las claves de plazo: el reparto del plan, repartido dentro de cada clase (G23, O5).

A diferencia de `asignacion.construir_detallado` (la asignación estratégica del perfil, que solo usa `largo`), acá el
objetivo por clase es el del plan, literal:

1. El peso de cada instrumento es `pesos_clase[clase] × q`, con los `q` de `dentro_de_clase` del plan (los instrumentos
   son los del plazo, no los del perfil).
2. No se aplica el filtro de tendencia (ya está dentro del rendimiento esperado del plan) ni se resta la liquidez mínima
   a la letra: el plan ya la separó.
3. Los ajustes de la IA se aplican encima con las mismas bandas que `construir_detallado`.
4. Los límites del perfil por instrumento, por tema y de deuda del Tesoro solo recortan; cada recorte queda anotado.
5. La liquidez es el residual explícito: `100 − Σ`. Si lo repartido supera lo que deja la liquidez mínima, se reduce
   todo en proporción. Ninguna clase se pierde en silencio: lo que no se reparte aparece en `recortes`.
"""

from inversor.dominio.cartera.asignacion import LIQUIDEZ, TEMAS
from inversor.dominio.riesgo.escenarios import CLASES

NOMBRES = {
    "mercado_amplio": "Mercado amplio",
    "tecnologia_ia": "Tecnología e IA",
    "energia": "Energía",
    "refugio": "Refugio",
    "cripto": "Cripto",
    "acciones_ar": "Acciones argentinas",
    "bonos_usd": "Bonos en dólares",
    "pesos": "Pesos",
    "dolares": "Dólares sin invertir",
}
TOLERANCIA = 1e-9
_CLASES_REPARTIDAS = tuple(c for c in CLASES if c != "liquidez")


def _detalle(tipo, objetivo, pedido, aplicado, limite, grupo=""):
    return {
        "tipo": tipo,
        "objetivo": objetivo,
        "pedido_pp": float(pedido),
        "aplicado_pp": float(aplicado),
        "limite": None if limite is None else float(limite),
        "grupo": grupo,
    }


def _partes(dentro, clase):
    """{ticker: q normalizado} de una clase, en orden de ticker (el orden fija la suma y el desempate)."""
    crudo = {t: float(q) for t, q in (dentro.get(clase) or {}).items() if q and q > 0}
    total = 0.0
    for t in sorted(crudo):
        total += crudo[t]
    if total <= 0:
        return {}
    if abs(total - 1) <= TOLERANCIA:
        return {t: crudo[t] for t in sorted(crudo)}
    return {t: crudo[t] / total for t in sorted(crudo)}


class _Reparto:
    """Pesos por instrumento del plan, con su clase, su `q` dentro de la clase y el peso que traía el plan."""

    def __init__(self, plan, w):
        dentro = plan.get("dentro_de_clase") or {}
        self.clave = str(plan.get("clave") or "")
        self.orden, self.pesos, self.base, self.clase_de, self.q, self.motivos = [], {}, {}, {}, {}, {}
        self.recortes, self.detalle = [], []
        for k, clase in enumerate(CLASES):
            if clase == "liquidez":
                continue
            partes = _partes(dentro, clase)
            if w[k] > 0 and not partes:
                self.recortes.append(
                    f"{NOMBRES[clase]} {w[k]:.1f}% no tiene instrumento disponible: ese peso queda en liquidez."
                )
                self.detalle.append(_detalle("sin_instrumento", clase, w[k], 0.0, None))
            for t, q in partes.items():
                self.orden.append(t)
                self.clase_de[t], self.q[t] = clase, q
                self.pesos[t] = self.base[t] = w[k] * q if w[k] > 0 else 0.0
                self.motivos[t] = f"Peso del plan {self.clave}"

    def tickers_de(self, clase):
        return [t for t in self.orden if self.clase_de[t] == clase]

    def suma(self, clases):
        total = 0.0
        for t in self.orden:
            if self.clase_de[t] in clases:
                total += self.pesos[t]
        return total

    def escalar(self, clases, factor):
        for t in self.orden:
            if self.clase_de[t] in clases:
                self.pesos[t] *= factor


def _aplicar_ajustes(r, ajustes, limites, justificado):
    clases_con_instrumento = {r.clase_de[t] for t in r.orden}
    cambiado = {}
    for a in ajustes or []:
        objetivo, delta, grupo = a["objetivo"], float(a["delta_pp"]), str(a.get("grupo") or "")
        es_pesos = (objetivo in r.pesos and r.clase_de[objetivo] == "pesos") or objetivo == "pesos"
        if not justificado and not es_pesos:
            r.recortes.append(f"Se ignoró un ajuste sobre '{objetivo}': el plan no está justificado hoy.")
            r.detalle.append(_detalle("plan_no_justificado", objetivo, delta, 0.0, None, grupo))
            continue
        if objetivo in r.pesos:
            banda, tipo = limites["banda_instrumento_pp"], "banda_instrumento"
        elif objetivo in clases_con_instrumento:
            banda, tipo = limites["banda_clase_pp"], "banda_clase"
        else:
            r.recortes.append(f"Se ignoró un ajuste sobre '{objetivo}': no está en la cartera.")
            r.detalle.append(_detalle("fuera_de_cartera", objetivo, delta, 0.0, None, grupo))
            continue
        previo = cambiado.get(objetivo, 0)
        aplicado = max(-banda, min(banda, previo + delta)) - previo
        if abs(aplicado - delta) > TOLERANCIA:
            r.recortes.append(
                f"Ajuste de {objetivo} recortado de {delta:+.1f} a {aplicado:+.1f} puntos (banda ±{banda})."
            )
            r.detalle.append(_detalle(tipo, objetivo, delta, aplicado, banda, grupo))
        cambiado[objetivo] = previo + aplicado
        motivo = a.get("motivo") or "Ajuste táctico"
        if objetivo in r.pesos:
            r.pesos[objetivo] = max(0.0, r.pesos[objetivo] + aplicado)
            r.motivos[objetivo] = motivo
        else:
            for t in r.tickers_de(objetivo):
                r.pesos[t] = max(0.0, r.pesos[t] + aplicado * r.q[t])
                r.motivos[t] = motivo


def _aplicar_limites(r, limites):
    tope_inst = limites["max_por_instrumento"]
    for t in r.orden:
        if r.pesos[t] > tope_inst + TOLERANCIA:
            antes = r.pesos[t]
            r.recortes.append(f"{t} limitado al {tope_inst}% por instrumento.")
            r.detalle.append(_detalle("max_por_instrumento", t, antes, tope_inst, tope_inst))
            r.pesos[t] = float(tope_inst)
    for tema in TEMAS:
        total = r.suma((tema,))
        if total > limites["max_por_tema"] + TOLERANCIA:
            r.recortes.append(f"{NOMBRES[tema]} limitado al {limites['max_por_tema']}% por tema.")
            r.detalle.append(_detalle("max_por_tema", tema, total, limites["max_por_tema"], limites["max_por_tema"]))
            r.escalar((tema,), limites["max_por_tema"] / total)
    tesoro = r.suma(("bonos_usd", "pesos"))
    tope_tesoro = limites["max_deuda_tesoro_ar"]
    if tesoro > tope_tesoro + TOLERANCIA:
        exceso, en_pesos = tesoro - tope_tesoro, r.suma(("pesos",))
        r.recortes.append(
            f"La deuda del Tesoro argentino no puede superar {tope_tesoro}%: se recortó de {tesoro:.1f}% "
            f"a {tope_tesoro}%."
        )
        r.detalle.append(_detalle("max_deuda_tesoro", "bonos_usd+pesos", tesoro, tope_tesoro, tope_tesoro))
        recorte_pesos = min(exceso, en_pesos)
        if recorte_pesos > 0:
            r.escalar(("pesos",), (en_pesos - recorte_pesos) / en_pesos)
        if exceso - recorte_pesos > TOLERANCIA:
            en_bonos = r.suma(("bonos_usd",))
            r.escalar(("bonos_usd",), (en_bonos - (exceso - recorte_pesos)) / en_bonos)


def filas_desde_plan(plan, perfil, ajustes=None):
    """`(filas, recortes, recortes_detalle)` con el mismo formato que `construir_detallado`.

    `plan`: `{clave, pesos_clase, dentro_de_clase, justificado}` de `ctx.planes[clave]`. Sin `pesos_clase` (sin plan o
    sin caución) no se propone nada: 100 % liquidez. Las filas van por clase (orden de `CLASES`), por ticker, y al
    final la liquidez."""
    limites = perfil["limites"]
    w = plan.get("pesos_clase")
    if not isinstance(w, (list, tuple)) or len(w) != len(CLASES):
        w = [0.0] * (len(CLASES) - 1) + [100.0]
    r = _Reparto(plan, [float(x) for x in w])
    _aplicar_ajustes(r, ajustes, limites, bool(plan.get("justificado")))
    _aplicar_limites(r, limites)

    resto = 100.0 - r.suma(_CLASES_REPARTIDAS)
    minimo = limites["min_liquidez"]
    if resto < minimo - TOLERANCIA:
        r.escalar(_CLASES_REPARTIDAS, (100 - minimo) / (100 - resto))
        r.recortes.append(f"Se redujo todo proporcionalmente para dejar {minimo}% líquido.")
        resto = float(minimo)
    filas = [
        {
            "ticker": t,
            "clase": r.clase_de[t],
            "peso": r.pesos[t],
            "estrategico": r.base[t],
            "motivo": r.motivos[t],
        }
        for clase in _CLASES_REPARTIDAS
        for t in r.tickers_de(clase)
        if r.pesos[t] > 0
    ]
    filas.append(
        {
            "ticker": LIQUIDEZ,
            "clase": "pesos",
            "peso": max(0.0, resto),
            "estrategico": float(w[CLASES.index("liquidez")]),
            "motivo": "Caución o fondo money market: lo que el plan deja líquido",
        }
    )
    return filas, r.recortes, r.detalle
