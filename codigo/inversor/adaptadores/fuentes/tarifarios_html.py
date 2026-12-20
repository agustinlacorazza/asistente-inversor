"""Lectura tolerante de la página de tarifas de un broker: del HTML a comisiones por tipo de instrumento (G25, B1).

**No conocemos el marcado real de las páginas** (V5-80/V5-81: se escribió contra lo que describe `inversor7` H5 y se
prueba con fragmentos sintéticos «ejemplo inventado»). Por eso no se apoya en clases CSS ni en una estructura fija: el
HTML se aplana a líneas de texto (cada fila de tabla es una línea con sus celdas unidas por « | »; cada párrafo,
ítem o título, otra) y sobre esas líneas se buscan porcentajes, el tipo de instrumento de la etiqueta que los precede,
el tramo de volumen que los acompaña, las banderas de IVA y de derechos y la vigencia. Lo que no se encuentra o es
ambiguo queda en `None` con su motivo: **nunca un valor inventado**. La estructura real hay que confirmarla en la
primera corrida real.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser

from inversor.dominio.costos.tarifa_modelos import (
    ETIQUETA_TIPO,
    DerechoMercado,
    TarifaInstrumento,
    TramoVolumen,
    comision_menor_volumen,
)

_BLOQUES = frozenset(
    "p div li ul ol section article table thead tbody tfoot caption h1 h2 h3 h4 h5 h6 br header footer main aside "
    "dl dt dd form hr".split()
)
_TITULOS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
_OMITIR = frozenset({"script", "style", "noscript", "template", "svg", "head"})
_ESPACIOS = re.compile(r"\s+")
MAX_LINEAS = 4000


@dataclass(frozen=True, slots=True)
class Linea:
    """Una línea de texto de la página, con el último título visto antes."""

    seccion: str
    texto: str


class _Aplanador(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lineas: list[Linea] = []
        self._omitir = 0
        self._buf: list[str] = []
        self._celdas: list[str] | None = None
        self._celda: list[str] | None = None
        self._seccion = ""
        self._titulo = False

    @staticmethod
    def _limpiar(partes: list[str]) -> str:
        return _ESPACIOS.sub(" ", " ".join(partes).replace("\xa0", " ")).strip()

    def _emitir(self, texto: str) -> None:
        if texto and len(self.lineas) < MAX_LINEAS:
            self.lineas.append(Linea(self._seccion, texto))

    def _vaciar(self) -> None:
        texto = self._limpiar(self._buf)
        self._buf = []
        if texto:
            if self._titulo:
                self._seccion = texto
            self._emitir(texto)

    def _cerrar_celda(self) -> None:
        if self._celda is not None and self._celdas is not None:
            texto = self._limpiar(self._celda)
            if texto:
                self._celdas.append(texto)
        self._celda = None

    def _cerrar_fila(self) -> None:
        self._cerrar_celda()
        if self._celdas:
            self._emitir(" | ".join(self._celdas))
        self._celdas = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _OMITIR:
            self._omitir += 1
            return
        if self._omitir:
            return
        if tag == "tr":
            self._cerrar_fila()
            self._vaciar()
            self._celdas = []
        elif tag in ("td", "th"):
            self._cerrar_celda()
            if self._celdas is None:
                self._celdas = []
            self._celda = []
        elif tag in _BLOQUES:
            if self._celda is not None:
                self._celda.append(" ")
            else:
                self._vaciar()
                self._titulo = tag in _TITULOS

    def handle_endtag(self, tag: str) -> None:
        if tag in _OMITIR:
            self._omitir = max(0, self._omitir - 1)
            return
        if self._omitir:
            return
        if tag in ("td", "th"):
            self._cerrar_celda()
        elif tag == "tr":
            self._cerrar_fila()
        elif tag in _BLOQUES and self._celda is None:
            self._vaciar()
            self._titulo = False

    def handle_data(self, data: str) -> None:
        if self._omitir:
            return
        (self._celda if self._celda is not None else self._buf).append(data)

    def cerrar(self) -> list[Linea]:
        self.close()
        self._cerrar_fila()
        self._vaciar()
        return self.lineas


def aplanar(html: str) -> list[Linea]:
    """El HTML como líneas de texto. HTML roto: se usa lo que se alcanzó a leer."""
    aplanador = _Aplanador()
    try:
        aplanador.feed(html)
        return aplanador.cerrar()
    except Exception:  # noqa: BLE001 - un HTML roto no debe tirar la corrida
        return aplanador.lineas


# --- números y volúmenes ---------------------------------------------------------------------------------------------

_PCT = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{1,4})?)\s*%")
_MONTO = re.compile(r"\$\s*(\d[\d.,]*)(?:\s*(millones|millón|millon|mm|m)\b)?", re.IGNORECASE)
_MILES = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?")


def _decimal_pct(texto: str) -> Decimal | None:
    try:
        return Decimal(texto.replace(",", "."))
    except InvalidOperation:
        return None


def _monto(numero: str, sufijo: str | None) -> Decimal | None:
    """`7.500.000` -> 7500000; `7,5` + `M` -> 7500000; `1.500` -> 1500 (un solo punto con tres cifras es miles)."""
    try:
        if _MILES.fullmatch(numero):
            base = Decimal(numero.replace(".", "").replace(",", "."))
        elif "," in numero:
            base = Decimal(numero.replace(".", "").replace(",", "."))
        elif numero.count(".") == 1 and not sufijo and len(numero.split(".")[1]) == 3:
            base = Decimal(numero.replace(".", ""))
        else:
            base = Decimal(numero)
    except InvalidOperation:
        return None
    return base * 1_000_000 if sufijo else base


def _montos(texto: str) -> list[tuple[int, int, Decimal]]:
    salida: list[tuple[int, int, Decimal]] = []
    for m in _MONTO.finditer(texto):
        valor = _monto(m.group(1).rstrip(".,"), m.group(2))
        if valor is not None:
            salida.append((m.start(), m.end(), valor))
    return salida


_DESDE_KW = re.compile(r"m[aá]s\s+de|desde|a\s+partir\s+de|superior\s+a|mayor(?:es)?\s+a|excedente", re.IGNORECASE)
_HASTA_KW = re.compile(r"\bhasta\b|menor(?:es)?\s+a|inferior\s+a", re.IGNORECASE)
_ENTRE_KW = re.compile(r"\bentre\b|\bde\s+\$.*\ba\s+\$", re.IGNORECASE)


def _volumen(segmento: str) -> tuple[tuple[int, int], Decimal | None, Decimal | None] | None:
    """`(posición, desde, hasta)` de la frase de volumen mensual del segmento, o `None`. «Hasta $ X» arranca en 0."""
    montos = _montos(segmento)
    if not montos:
        return None
    inicio = montos[0][0]
    for kw in (_DESDE_KW, _HASTA_KW, _ENTRE_KW):
        previas = [m.start() for m in kw.finditer(segmento) if m.end() <= montos[0][0]]
        if previas:
            inicio = min(inicio, previas[-1])
    pos = (inicio, montos[-1][1])
    primero = montos[0][2]
    segundo = montos[1][2] if len(montos) > 1 else None
    if _DESDE_KW.search(segmento):
        return pos, primero, segundo if _HASTA_KW.search(segmento) else None
    if _HASTA_KW.search(segmento):
        return pos, Decimal(0), primero
    if segundo is not None and _ENTRE_KW.search(segmento):
        return pos, primero, segundo
    return None


def tramos_de_linea(texto: str) -> list[tuple[Decimal, TramoVolumen]]:
    """Cada porcentaje de la línea con su tramo de volumen, si lo dice. La frase de volumen se asigna al porcentaje más
    cercano (`0,5 % (hasta $ 7,5 M), 0,3 %` y `Hasta $ 7,5 M: 0,5 %; más de $ 7,5 M: 0,3 %` dan lo mismo)."""
    crudos = [(m, _decimal_pct(m.group(1))) for m in _PCT.finditer(texto)]
    pcts = [(m, v) for m, v in crudos if v is not None]
    if not pcts:
        return []
    n = len(pcts)
    por_pct: list[tuple[Decimal | None, Decimal | None] | None] = [None] * n
    regiones: list[tuple[int, int, int | None, int | None]] = []  # (ini, fin, dueño_izq, dueño_der)
    regiones.append((0, pcts[0][0].start(), 0, 0))
    for k in range(1, n):
        regiones.append((pcts[k - 1][0].end(), pcts[k][0].start(), k - 1, k))
    regiones.append((pcts[-1][0].end(), len(texto), n - 1, n - 1))
    for ini, fin, izq, der in regiones:
        vol = _volumen(texto[ini:fin])
        if vol is None or izq is None or der is None:
            continue
        (p_ini, p_fin), desde, hasta = vol
        resto = texto[ini:fin][p_fin:]
        if re.fullmatch(r"[\s:=>–-]*", resto):  # «Más de $ X: 0,3 %»: la frase es la etiqueta del porcentaje que sigue
            dueno = der
        else:
            dueno = izq if p_ini <= len(resto) else der
        if por_pct[dueno] is None:
            por_pct[dueno] = (desde, hasta)
    salida: list[tuple[Decimal, TramoVolumen]] = []
    for (m, valor), rango in zip(pcts, por_pct, strict=True):
        desde, hasta = rango if rango is not None else (None, None)
        salida.append((valor, TramoVolumen(desde=desde, hasta=hasta, comision_pct=valor, texto=m.group(0))))
    return salida


# --- tipos de instrumento ---------------------------------------------------------------------------------------------

_TIPOS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("acciones", re.compile(r"\bacci[oó]n(?:es)?\b", re.IGNORECASE)),
    ("cedear", re.compile(r"\bcedears?\b", re.IGNORECASE)),
    ("etf", re.compile(r"\betfs?\b", re.IGNORECASE)),
    ("bonos", re.compile(r"\bbonos?\b|\bt[ií]tulos?\s+p[uú]blicos?\b", re.IGNORECASE)),
    ("on", re.compile(r"(?i:obligaci[oó]n(?:es)?\s+negociables?)|\bONs?\b")),
    ("letras", re.compile(r"\bletras?\b", re.IGNORECASE)),
)
_TIPO_A_DERECHO = {"acciones": "acciones_ar", "cedear": "cedear", "bonos": "bonos", "letras": "letras"}


def tipos_de(etiqueta: str) -> list[str]:
    return [tipo for tipo, patron in _TIPOS if patron.search(etiqueta)]


# Banderas de IVA y de derechos. Las NEGACIONES («no incluye IVA», «sin IVA», «+ IVA») se evalúan primero y todo lleva
# límite de palabra: «demás IVA» o «basin IVA» no son «más IVA» ni «sin IVA» (B1 de la revisión del Economista de G25).
_MAS_IVA = re.compile(
    r"(?:\+|\bm[aá]s\b)\s*iva\b|\b(?:no\s+incluy\w+|sin|no\s+incluido)\s+(?:el\s+)?iva\b|\biva\s+no\s+incluido",
    re.IGNORECASE,
)
_INCLUYE_IVA = re.compile(r"\biva\s+incluido|\bincluye\s+(?:el\s+)?iva\b|\bcon\s+iva\s+incluido", re.IGNORECASE)
_DERECHOS_MAS = re.compile(
    r"(?:\+|\bm[aá]s\b)\s*derechos\b|\b(?:sin|no\s+incluy\w+|ni)\s+(?:los\s+)?derechos\b|\bderechos\s+no\s+incluidos",
    re.IGNORECASE,
)
_DERECHOS_INCLUIDOS = re.compile(r"\bincluye\s+(?:los\s+)?derechos\b|\bderechos\s+incluidos", re.IGNORECASE)
_MINIMO = re.compile(r"m[ií]nimo[^$\d]{0,30}\$\s*(\d[\d.,]*)(?:\s*(millones|mm|m)\b)?", re.IGNORECASE)
_VIGENCIA_TEXTO = re.compile(
    r"vigent\w*\s+desde\s+(?:el\s+)?(\d{1,2})\s*(?:ro|do|er|º|°)?\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})",
    re.IGNORECASE,
)
_VIGENCIA_NUM = re.compile(r"vigent\w*\s+desde\s+(?:el\s+)?(\d{1,2})[/-](\d{1,2})[/-](\d{4})", re.IGNORECASE)
_MESES = {
    m: i + 1
    for i, m in enumerate(
        "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    )
}
_MESES["setiembre"] = 9
_ORIENTATIVO = re.compile(r"orientativ[oa]s?", re.IGNORECASE)
_CAUCION = re.compile(r"cauci[oó]n", re.IGNORECASE)
_COLOCADORA = re.compile(r"colocador", re.IGNORECASE)
_MENSUAL = re.compile(r"mensual", re.IGNORECASE)
_ANUAL = re.compile(r"anual|\btna\b|\btea\b", re.IGNORECASE)


def _bandera_iva(texto: str) -> bool | None:
    if _MAS_IVA.search(texto):  # primero las negaciones: «no incluye IVA» es IVA aparte, no incluido
        return False
    return True if _INCLUYE_IVA.search(texto) else None


def _bandera_derechos(texto: str) -> bool | None:
    if _DERECHOS_MAS.search(texto):
        return False
    return True if _DERECHOS_INCLUIDOS.search(texto) else None


def _vigencia(texto: str) -> date | None:
    m = _VIGENCIA_TEXTO.search(texto)
    if m:
        mes = _MESES.get(m.group(2).lower())
        if mes:
            try:
                return date(int(m.group(3)), mes, int(m.group(1)))
            except ValueError:
                return None
    n = _VIGENCIA_NUM.search(texto)
    if n:
        try:
            return date(int(n.group(3)), int(n.group(2)), int(n.group(1)))
        except ValueError:
            return None
    return None


@dataclass(slots=True)
class _Acumulado:
    tramos: list[TramoVolumen] = field(default_factory=list)
    minimo: Decimal | None = None
    iva: set[bool] = field(default_factory=set)
    derechos: set[bool] = field(default_factory=set)
    periodicidad: set[str] = field(default_factory=set)
    notas: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Extraccion:
    instrumentos: tuple[TarifaInstrumento, ...]
    derechos_mercado: tuple[DerechoMercado, ...]
    vigente_desde: date | None
    orientativo: bool
    fragmento: tuple[str, ...]  # las líneas que se leyeron: de ahí sale la huella

    @property
    def hash_fragmento(self) -> str | None:
        if not self.fragmento:
            return None
        return hashlib.sha256("\n".join(self.fragmento).encode("utf-8")).hexdigest()


def _unico(valores: set[bool]) -> bool | None:
    return next(iter(valores)) if len(valores) == 1 else None


def _instrumento(tipo: str, a: _Acumulado) -> TarifaInstrumento:
    vistos: dict[tuple[Decimal | None, Decimal | None], set[Decimal]] = {}
    for t in a.tramos:
        vistos.setdefault((t.desde, t.hasta), set()).add(t.comision_pct)
    notas = list(a.notas)
    conflicto = any(len(p) > 1 for (desde, _), p in vistos.items() if desde is not None)
    unicos: list[TramoVolumen] = []
    for t in a.tramos:
        if not any(u.desde == t.desde and u.hasta == t.hasta and u.comision_pct == t.comision_pct for u in unicos):
            unicos.append(t)
    unicos.sort(key=lambda t: (t.desde is None, t.desde or Decimal(0)))
    pct: Decimal | None = None
    if conflicto:
        notas.append("la página muestra valores distintos sin tramo identificable")
    else:
        pct, motivo = comision_menor_volumen(unicos)
        if motivo:
            notas.append(f"no se pudo identificar el tramo de menor volumen ({motivo})")
        elif len(unicos) > 1:
            notas.append("tarifa del primer tramo de volumen; con más volumen mensual podría ser menor")
    if len(a.iva) > 1:
        notas.append("la página dice cosas distintas sobre el IVA")
    if len(a.derechos) > 1:
        notas.append("la página dice cosas distintas sobre los derechos")
    periodicidad = next(iter(a.periodicidad)) if len(a.periodicidad) == 1 else None
    return TarifaInstrumento(
        tipo=tipo,
        etiqueta=ETIQUETA_TIPO.get(tipo, tipo),
        comision_pct=pct,
        minimo_ars=a.minimo,
        incluye_iva=_unico(a.iva),
        incluye_derechos=_unico(a.derechos),
        tramos=tuple(unicos),
        periodicidad=periodicidad,
        nota="; ".join(notas) or None,
    )


def extraer(lineas: list[Linea], *, ignorar_banderas: bool = False) -> Extraccion:
    """Las comisiones por tipo de instrumento, los derechos de mercado, la vigencia y si son «orientativas».

    `ignorar_banderas`: la página es ambigua o «orientativa» (Bull): no se declara qué incluye, para que el costo salga
    «estimado» (con IVA y derechos sumados, que es lo conservador)."""
    acum: dict[str, _Acumulado] = {}
    derechos: dict[str, DerechoMercado] = {}
    usadas: list[str] = []
    vigente: date | None = None
    orientativo = False
    for ln in lineas:
        texto = ln.texto
        v = _vigencia(texto)
        if v is not None and vigente is None:
            vigente = v
            usadas.append(texto)
        if _ORIENTATIVO.search(texto):
            orientativo = True
            usadas.append(texto)
        pcts = tramos_de_linea(texto)
        if not pcts:
            continue
        primer_pct = _PCT.search(texto)
        etiqueta = texto[: primer_pct.start()] if primer_pct else texto
        es_derecho = bool(re.search(r"derechos", texto.split("|")[0], re.IGNORECASE)) or (
            re.search(r"derechos", ln.seccion, re.IGNORECASE) is not None
            and not re.search(r"cauci|comisi", etiqueta, re.IGNORECASE)
        )
        if es_derecho:
            for tipo in tipos_de(etiqueta):
                clase = _TIPO_A_DERECHO.get(tipo)
                if clase and clase not in derechos:
                    derechos[clase] = DerechoMercado(
                        clase=clase,
                        pct=pcts[0][0],
                        mas_iva=None if (iva_d := _bandera_iva(texto)) is None else not iva_d,
                        etiqueta=ETIQUETA_TIPO.get(tipo, tipo),
                    )
                    usadas.append(texto)
            continue
        if _CAUCION.search(etiqueta) and _COLOCADORA.search(texto):
            a = acum.setdefault("caucion_colocadora", _Acumulado())
            a.tramos.append(pcts[0][1])
            if _MENSUAL.search(texto):
                a.periodicidad.add("mensual")
            elif _ANUAL.search(texto):
                a.periodicidad.add("anual")
            if not ignorar_banderas and (iva := _bandera_iva(texto)) is not None:
                a.iva.add(iva)
            usadas.append(texto)
            continue
        if _CAUCION.search(etiqueta):
            continue
        tipos = tipos_de(etiqueta)
        if not tipos:
            continue
        minimo = _MINIMO.search(texto)
        for tipo in tipos:
            a = acum.setdefault(tipo, _Acumulado())
            a.tramos.extend(t for _, t in pcts)
            if minimo:
                a.minimo = _monto(minimo.group(1).rstrip(".,"), minimo.group(2))
            if not ignorar_banderas:
                if (iva := _bandera_iva(texto)) is not None:
                    a.iva.add(iva)
                if (der := _bandera_derechos(texto)) is not None:
                    a.derechos.add(der)
        usadas.append(texto)
    instrumentos = tuple(_instrumento(t, a) for t, a in acum.items())
    return Extraccion(
        instrumentos=instrumentos,
        derechos_mercado=tuple(derechos.values()),
        vigente_desde=vigente,
        orientativo=orientativo,
        fragmento=tuple(dict.fromkeys(usadas)),
    )
