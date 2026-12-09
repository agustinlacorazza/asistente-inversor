"""Controles de calidad, consistencia cruzada y vigencia sobre los datos guardados."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Literal

from inversor.adaptadores.base import observatorio_repo
from inversor.nucleo.fechas import a_fecha, dias_habiles
from inversor.nucleo.formato import pct


@dataclass(frozen=True, slots=True)
class Hallazgo:
    """Resultado de un chequeo de calidad de datos (`04` §7)."""

    severidad: Literal["critico", "aviso", "info"]
    serie: str
    mensaje: str
    efecto: str


def _ultimo_punto(repo: Any, serie: str, hoy: date) -> tuple[date, float] | None:
    puntos = repo.leer_serie(serie, hasta=hoy)
    return puntos[-1] if puntos else None


def _chequear_integridad_serie(
    serie: str, puntos: list[tuple[date, float]], hoy: date, feriados: frozenset[date]
) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    vistas: set[date] = set()
    anterior: date | None = None
    for dia, valor in puntos:
        if dia > hoy:
            hallazgos.append(
                Hallazgo(
                    severidad="critico",
                    serie=serie,
                    mensaje=f"{serie}: fecha futura ({dia:%d/%m/%Y}).",
                    efecto="La serie se descarta en la corrida",
                )
            )
            break
        if dia in vistas or (anterior is not None and dia < anterior):
            hallazgos.append(
                Hallazgo(
                    severidad="critico",
                    serie=serie,
                    mensaje=f"{serie}: fechas desordenadas o repetidas ({dia:%d/%m/%Y}).",
                    efecto="La serie se descarta en la corrida",
                )
            )
            break
        vistas.add(dia)
        anterior = dia

    for dia, valor in puntos:
        invalido = False
        if not math.isfinite(valor):
            invalido = True
        elif serie.startswith(("px:", "dolar:", "bono:", "ar:", "adr:")) and valor <= 0:
            invalido = True
        elif serie == "riesgo_pais" and valor < 0:
            invalido = True
        elif serie in ("bcra:badlar", "bcra:plazo_fijo", "bcra:tamar") and (valor < 0 or valor > 1000):
            invalido = True
        if invalido:
            hallazgos.append(
                Hallazgo(
                    severidad="critico",
                    serie=serie,
                    mensaje=f"{serie}: valor imposible ({valor}) el {dia:%d/%m/%Y}.",
                    efecto="El valor se descarta",
                )
            )
            break

    if serie.startswith(("px:", "dolar:")):
        recientes = [p for p in puntos if p[0] <= hoy and (hoy - p[0]).days <= 45]
        for (d1, _), (d2, _) in zip(recientes, recientes[1:]):
            if d2 > d1 and dias_habiles(d1, d2, feriados) - 1 > 10:
                hallazgos.append(
                    Hallazgo(
                        severidad="aviso",
                        serie=serie,
                        mensaje=f"{serie}: hueco de más de 10 días hábiles entre {d1:%d/%m/%Y} y {d2:%d/%m/%Y}.",
                        efecto="Se informa",
                    )
                )
                break
    return hallazgos


def evaluar_calidad(
    repo: Any,
    universo: dict[str, Any],
    hoy: date,
    feriados: frozenset[date] | None = None,
    bonos_datos: dict[str, Any] | None = None,
) -> list[Hallazgo]:
    """Evalúa todos los controles de `04` §7 y devuelve una lista tipada de `Hallazgo`."""
    fer = (
        feriados if feriados is not None else (repo.leer_feriados() if hasattr(repo, "leer_feriados") else frozenset())
    )
    hallazgos: list[Hallazgo] = []

    for serie, nombre, maximo, es_critico in (
        ("dolar:ccl", "Dólar CCL", 7, True),
        ("px:SPY", "S&P 500", 7, True),
        ("riesgo_pais", "Riesgo país", 10, False),
        ("bcra:reservas", "Reservas", 12, False),
        ("bcra:inflacion_mensual", "Inflación", 75, False),
        ("bcra:rem_12m", "REM", 75, False),
        ("bcra:banda_superior", "Banda cambiaria", 7, False),
    ):
        punto = _ultimo_punto(repo, serie, hoy)
        if punto is None:
            hallazgos.append(
                Hallazgo(
                    severidad="critico" if es_critico else "aviso",
                    serie=serie,
                    mensaje=f"Falta la serie: {nombre}.",
                    efecto="Sin recomendación" if es_critico else "Se informa con la fecha",
                )
            )
        elif (hoy - punto[0]).days > maximo:
            hallazgos.append(
                Hallazgo(
                    severidad="critico" if es_critico else "aviso",
                    serie=serie,
                    mensaje=f"{nombre}: último dato del {punto[0]:%d/%m/%Y} (viejo).",
                    efecto="Sin recomendación" if es_critico else "Se informa con la fecha",
                )
            )

    for serie in ("dolar:ccl", "riesgo_pais", "px:SPY"):
        hallazgos.extend(_chequear_integridad_serie(serie, repo.leer_serie(serie), hoy, fer))

    for ticker in universo["renta_variable"]:
        pts = repo.leer_serie(f"px:{ticker}")
        if ticker != "SPY":
            hallazgos.extend(_chequear_integridad_serie(f"px:{ticker}", pts, hoy, fer))
        recientes = [p for p in pts if (hoy - p[0]).days <= 30 and p[0] <= hoy]
        for (_, antes), (dia, valor) in zip(recientes, recientes[1:]):
            if antes and abs(valor / antes - 1) > 0.25:
                hallazgos.append(
                    Hallazgo(
                        severidad="aviso",
                        serie=f"px:{ticker}",
                        mensaje=(
                            f"{ticker}: salto de {pct(valor / antes - 1, signo=True, dec=0)} el {dia:%d/%m}. "
                            "Puede ser real, un split o un error de la fuente: verifícalo."
                        ),
                        efecto="Se informa",
                    )
                )

    bonos, fecha = repo.leer_foto("arg_bonds")
    if not bonos:
        hallazgos.append(
            Hallazgo(
                severidad="critico",
                serie="foto:arg_bonds",
                mensaje="No hay precios de bonos.",
                efecto="Sin recomendación",
            )
        )
    else:
        if fecha and (hoy - a_fecha(fecha)).days > 5:
            hallazgos.append(
                Hallazgo(
                    severidad="critico",
                    serie="foto:arg_bonds",
                    mensaje=f"Precios de bonos del {fecha} (viejos).",
                    efecto="Sin recomendación",
                )
            )
        if all((datos.get("v") or 0) == 0 for datos in bonos.values()):
            hallazgos.append(
                Hallazgo(
                    severidad="aviso",
                    serie="foto:arg_bonds",
                    mensaje="Bonos sin operaciones hoy (volumen 0): se usan los precios del último cierre.",
                    efecto="Se informa",
                )
            )
        mep = _ultimo_punto(repo, "dolar:mep", hoy)
        if mep and "AL30" in bonos and "AL30D" in bonos and bonos["AL30D"].get("c"):
            implicito = bonos["AL30"]["c"] / bonos["AL30D"]["c"]
            if abs(implicito / mep[1] - 1) > 0.05:
                hallazgos.append(
                    Hallazgo(
                        severidad="aviso",
                        serie="dolar:mep",
                        mensaje=f"AL30/AL30D da un MEP de ${implicito:.0f}, lejos del publicado (${mep[1]:.0f}).",
                        efecto="Se informa",
                    )
                )

    ccl_real = _ultimo_punto(repo, "dolar:ccl", hoy)
    ccl_impl, _ = repo.leer_foto("ccl_implicito")
    if ccl_real and isinstance(ccl_impl, dict) and ccl_impl:
        valores_impl = sorted(float(v) for v in ccl_impl.values() if isinstance(v, (int, float)) and v > 0)
        if valores_impl:
            mediana = valores_impl[len(valores_impl) // 2]
            if abs(mediana / ccl_real[1] - 1) > 0.03:
                hallazgos.append(
                    Hallazgo(
                        severidad="aviso",
                        serie="dolar:ccl",
                        mensaje=(
                            f"CCL implícito de acciones (${mediana:.0f}) difiere más de 3% "
                            f"del publicado por ArgentinaDatos (${ccl_real[1]:.0f}). Se usa ArgentinaDatos."
                        ),
                        efecto="Se usa ArgentinaDatos y se informa",
                    )
                )

    if bonos_datos and any(not c.get("verificado") for c in bonos_datos.get("cronogramas", {}).values()):
        hallazgos.append(
            Hallazgo(
                severidad="aviso",
                serie="bonos:cronogramas",
                mensaje="Algunos cronogramas de bonos no están verificados contra el prospecto.",
                efecto="Se informa",
            )
        )

    return hallazgos


def chequeos(repo: Any, universo: dict[str, Any], hoy: date) -> tuple[list[str], list[str]]:
    """Devuelve (criticos, avisos) manteniendo compatibilidad histórica con el golden."""
    criticos: list[str] = []
    avisos: list[str] = []

    def ultimo(serie: str) -> tuple[date, float] | None:
        return _ultimo_punto(repo, serie, hoy)

    for serie, nombre, maximo, critico in (
        ("dolar:ccl", "Dólar CCL", 7, True),
        ("px:SPY", "S&P 500", 7, True),
        ("riesgo_pais", "Riesgo país", 10, False),
        ("bcra:reservas", "Reservas", 12, False),
        ("bcra:inflacion_mensual", "Inflación", 75, False),
        ("bcra:rem_12m", "REM", 75, False),
        ("bcra:banda_superior", "Banda cambiaria", 7, False),
    ):
        punto = ultimo(serie)
        if punto is None:
            (criticos if critico else avisos).append(f"Falta la serie: {nombre}.")
        elif (hoy - punto[0]).days > maximo:
            (criticos if critico else avisos).append(f"{nombre}: último dato del {punto[0]:%d/%m/%Y} (viejo).")

    for ticker in universo["renta_variable"]:
        recientes = [p for p in repo.leer_serie(f"px:{ticker}") if (hoy - p[0]).days <= 30]
        for (_, antes), (dia, valor) in zip(recientes, recientes[1:]):
            if antes and abs(valor / antes - 1) > 0.25:
                avisos.append(
                    f"{ticker}: salto de {pct(valor / antes - 1, signo=True, dec=0)} el {dia:%d/%m}. "
                    "Puede ser real, un split o un error de la fuente: verifícalo."
                )

    bonos, fecha = repo.leer_foto("arg_bonds")
    if not bonos:
        criticos.append("No hay precios de bonos.")
    else:
        if (hoy - a_fecha(fecha)).days > 5:
            avisos.append(f"Precios de bonos del {fecha}.")
        mep = ultimo("dolar:mep")
        if mep and "AL30" in bonos and "AL30D" in bonos:
            implicito = bonos["AL30"]["c"] / bonos["AL30D"]["c"]
            if abs(implicito / mep[1] - 1) > 0.05:
                avisos.append(f"AL30/AL30D da un MEP de ${implicito:.0f}, lejos del publicado (${mep[1]:.0f}).")
    return criticos, avisos


def evaluar_calidad_noticias(
    base: Any,
    fuentes: Sequence[Any],
    *,
    ahora_dt: datetime | None = None,
) -> list[Hallazgo]:
    """Controles no bloqueantes de calidad y vigencia del Observatorio (`15/01` §8)."""
    ref = ahora_dt or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    else:
        ref = ref.astimezone(timezone.utc)

    ultimos = observatorio_repo.ultimo_documento_por_fuente(base)
    salud = observatorio_repo.salud_reciente_noticias(base)
    hallazgos: list[Hallazgo] = []

    for f in fuentes:
        fid = str(f["id"] if isinstance(f, dict) else getattr(f, "id"))
        nombre = str(f.get("nombre", fid) if isinstance(f, dict) else getattr(f, "nombre", fid))
        activa = bool(f.get("activa", False) if isinstance(f, dict) else getattr(f, "activa", False))
        if not activa:
            continue

        reg_salud = salud.get(fid)
        if reg_salud is not None and not reg_salud.get("ok", True):
            detalle = reg_salud.get("detalle") or "sin detalle"
            hallazgos.append(
                Hallazgo(
                    severidad="aviso",
                    serie=f"noticias:{fid}",
                    mensaje=f"{nombre}: falló la última descarga ({detalle}).",
                    efecto="Se usan los documentos guardados",
                )
            )

        vacios = observatorio_repo.feeds_vacios_consecutivos(base, fid)
        if vacios >= 3:
            hallazgos.append(
                Hallazgo(
                    severidad="aviso",
                    serie=f"noticias:{fid}",
                    mensaje=f"{nombre}: devolvió feed vacío {vacios} veces seguidas.",
                    efecto="Se informa",
                )
            )

        ult_iso = ultimos.get(fid)
        if ult_iso:
            try:
                dt_ult = datetime.fromisoformat(ult_iso.replace("Z", "+00:00"))
                if dt_ult.tzinfo is None:
                    dt_ult = dt_ult.replace(tzinfo=timezone.utc)
                else:
                    dt_ult = dt_ult.astimezone(timezone.utc)
                if (ref - dt_ult).days > 30:
                    hallazgos.append(
                        Hallazgo(
                            severidad="aviso",
                            serie=f"noticias:{fid}",
                            mensaje=f"{nombre}: sin documentos nuevos hace más de 30 días ({dt_ult:%d/%m/%Y}).",
                            efecto="Se informa",
                        )
                    )
            except ValueError:
                pass

    return hallazgos
