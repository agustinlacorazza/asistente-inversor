"""Actualización incremental de series y fotos desde las fuentes externas."""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from typing import Any

from inversor.adaptadores.fuentes.argentinadatos import (
    CATEGORIAS_FCI,
    bonos_cer,
    dolar_historico,
    fci,
    fci_cerca_de,
    feriados,
    letras,
    plazos_fijos,
    riesgo_pais,
)
from inversor.adaptadores.fuentes.bcra import bcra
from inversor.adaptadores.fuentes.bls import ipc_eeuu
from inversor.adaptadores.fuentes.byma import caucion
from inversor.adaptadores.fuentes.data912 import ccl_implicito, en_vivo, historia_bono, sin_picos
from inversor.adaptadores.fuentes.dolarapi import dolares_hoy
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.seriestiempo import serie as serie_tiempo
from inversor.adaptadores.fuentes.yahoo import ajustar_splits, yahoo
from inversor.config.carga import cargar_estudio
from inversor.nucleo.fechas import ZONA, a_fecha, ahora_utc


def _series_macro() -> list[Any]:
    """Las series macro del estudio (IPC de EE. UU., EMAE, IPC y desempleo); sin catálogo no se baja ninguna."""
    try:
        return list(cargar_estudio().series_macro)
    except Exception:
        return []


def desde_incremental(ultima: date | None, hoy: date, desde_largo: date) -> date:
    """Desde cuándo pedir una serie: 10 días antes del último dato, pero nunca después de hoy.

    El BCRA publica por adelantado la banda cambiaria y el CER (hay datos de enero de 2027 en diciembre de
    2026): pedir `desde` en el futuro devuelve HTTP 400 y la serie queda vieja."""
    if not ultima:
        return desde_largo
    return min(ultima, hoy) - timedelta(days=10)


def _registrar_resultado(
    repo: Any,
    estado: list[dict[str, Any]],
    nombre: str,
    funcion: Callable[[], Any],
    *,
    cliente: ClienteHttp,
    hoy: date,
) -> Any:
    copias_antes = len(cliente.copias_usadas)
    t0 = time.monotonic()
    try:
        resultado = funcion()
        duracion_ms = int((time.monotonic() - t0) * 1000)
        usaron_copia = cliente.copias_usadas[copias_antes:]
        if usaron_copia:
            ultimo_aviso = usaron_copia[-1]
            obtenido = ultimo_aviso["obtenido"]
            antiguedad = max(0.0, float((hoy - obtenido.astimezone(ZONA).date()).days))
            detalle = str(ultimo_aviso["mensaje"])
            repo.registrar_salud_fuente(nombre, True, True, antiguedad, duracion_ms, detalle)
            estado.append({"fuente": nombre, "ok": True, "desde_copia": True, "detalle": detalle})
        else:
            repo.registrar_salud_fuente(nombre, True, False, 0.0, duracion_ms, "")
            estado.append({"fuente": nombre, "ok": True, "desde_copia": False, "detalle": ""})
        return resultado
    except Exception as e:
        duracion_ms = int((time.monotonic() - t0) * 1000)
        detalle = f"{type(e).__name__}: {e}"[:200]
        repo.registrar_salud_fuente(nombre, False, False, None, duracion_ms, detalle)
        estado.append({"fuente": nombre, "ok": False, "desde_copia": False, "detalle": detalle})
        return None


def _combinar_yahoo(
    repo: Any,
    serie: str,
    nuevos: list[tuple[date, float]],
    relectura: bool,
) -> tuple[list[tuple[date, float]], bool]:
    """Combina serie incremental de Yahoo, detectando cambios > 0.5% en solapamientos."""
    if relectura:
        return nuevos, False
    existentes = repo.leer_serie(serie)
    if not existentes:
        return nuevos, False
    mapa_viejo = dict(existentes)
    cambio_hist = False
    for d, v_nuevo in nuevos:
        v_viejo = mapa_viejo.get(d)
        if v_viejo and abs(v_nuevo / v_viejo - 1) > 0.005:
            cambio_hist = True
        mapa_viejo[d] = v_nuevo
    return ajustar_splits(sorted(mapa_viejo.items())), cambio_hist


def _fondos(hoy: date, viejos: list[str], cliente: ClienteHttp) -> list[dict[str, Any]]:
    """Los fondos más grandes de cada categoría con su valor de hace 1, 3 y 12 meses."""
    actuales = fci(viejos=viejos, cliente=cliente)
    elegidos: dict[str, dict[str, Any]] = {}
    for categoria in CATEGORIAS_FCI:
        propios = [
            (n, f)
            for n, f in actuales.items()
            if f["categoria"] == categoria and f["fecha"] and (hoy - a_fecha(f["fecha"])).days < 15
        ]
        elegidos.update(sorted(propios, key=lambda x: -x[1]["patrimonio"])[:8])
    pasados = {
        plazo: fci_cerca_de(hoy - timedelta(days=dias), set(elegidos), viejos=viejos, cliente=cliente)
        for plazo, dias in (("1m", 30), ("3m", 91), ("12m", 365))
    }
    return [
        {"fondo": n, **f, "antes": {p: [v[n]["vcp"], v[n]["fecha"]] for p, v in pasados.items() if n in v}}
        for n, f in elegidos.items()
    ]


def actualizar(
    repo: Any,
    universo: dict[str, Any],
    bonos_datos: dict[str, Any],
    hoy: date,
    log: Callable[[str], None] = print,
    *,
    cliente: ClienteHttp | None = None,
    completo: bool = False,
    avisar: Callable[..., None] | None = None,
    cancelado: Callable[[], bool] | None = None,
) -> list[dict[str, Any]]:
    """Descarga incremental (o completa mensual / con `completo=True`) de todas las fuentes."""
    propio = cliente is None
    cli = cliente or ClienteHttp(repo=repo)
    estado: list[dict[str, Any]] = []
    viejos: list[str] = []

    ultima_comp = repo.ultima_relectura_completa()
    relectura = bool(completo or (ultima_comp is not None and (hoy - ultima_comp).days >= 30))

    pedidos_yahoo: dict[str, str] = {f"px:{s}": s for s in [*universo["renta_variable"], *universo["indicadores"]]}
    pedidos_yahoo.update({f"ar:{s}": f"{s}.BA" for s in universo["acciones_ar"] if s not in universo["adr_usd"]})
    pedidos_yahoo.update({f"adr:{s}": adr for s, adr in universo["adr_usd"].items()})

    macro = _series_macro()
    total_pasos = (
        len(macro)
        + len(pedidos_yahoo)
        + len(universo["bcra"])
        + 6  # riesgo_pais, 3 dolares, dolarapi, feriados
        + len(bonos_datos["bonos"])
        + 11  # 5 paneles data912 + ccl_implicito + letras + bonos_cer + plazo_fijo + caucion + fci
    )
    progreso = 0

    def emitir(etiqueta: str) -> None:
        nonlocal progreso
        progreso += 1
        if avisar is not None:
            avisar(
                tipo="paso",
                paso="descarga",
                estado="corriendo",
                detalle=f"{progreso} de {total_pasos}: {etiqueta}",
                avance=min(1.0, progreso / max(1, total_pasos)),
            )

    def _chequear_cancelado() -> bool:
        return bool(cancelado and cancelado())

    try:
        log("Descargando precios históricos…")
        desde_yahoo: dict[str, date | None] = {}
        for serie in pedidos_yahoo:
            if relectura:
                desde_yahoo[serie] = None
            else:
                ult = repo.ultima_fecha_serie(serie)
                desde_yahoo[serie] = (ult - timedelta(days=10)) if ult else None

        with ThreadPoolExecutor(max_workers=4) as grupo:
            futuros = {
                serie: grupo.submit(yahoo, simbolo, viejos, cliente=cli, desde=desde_yahoo[serie])
                for serie, simbolo in pedidos_yahoo.items()
            }
        for serie, futuro in futuros.items():
            if _chequear_cancelado():
                return estado
            emitir(f"Yahoo {serie[3:]}")
            puntos = _registrar_resultado(repo, estado, f"Yahoo {serie[3:]}", futuro.result, cliente=cli, hoy=hoy)
            if puntos:
                combinados, cambio_hist = _combinar_yahoo(repo, serie, puntos, relectura or desde_yahoo[serie] is None)
                if cambio_hist:
                    repo.registrar_salud_fuente(
                        f"Yahoo {serie[3:]}", True, False, 0.0, 0, "Ajuste histórico > 0,5% (split o dividendos)."
                    )
                repo.guardar_serie(serie, combinados, "Yahoo", reemplazar=True)

        if _chequear_cancelado():
            return estado

        log("Descargando datos del BCRA, dólar y riesgo país…")
        desde_largo = hoy - timedelta(days=365 * 13)
        for variable, (clave, *_resto) in universo["bcra"].items():
            if _chequear_cancelado():
                return estado
            emitir(f"BCRA {clave}")
            ult = None if relectura else repo.ultima_fecha_serie(f"bcra:{clave}")
            desde_var = desde_incremental(ult, hoy, desde_largo)
            puntos = _registrar_resultado(
                repo,
                estado,
                f"BCRA {clave}",
                lambda v=variable, d=desde_var: bcra(v, d, viejos=viejos, cliente=cli),
                cliente=cli,
                hoy=hoy,
            )
            if puntos:
                repo.guardar_serie(f"bcra:{clave}", puntos, "BCRA", reemplazar=ult is None or relectura)

        emitir("Riesgo país")
        puntos = _registrar_resultado(
            repo,
            estado,
            "Riesgo país",
            lambda: riesgo_pais(viejos=viejos, cliente=cli),
            cliente=cli,
            hoy=hoy,
        )
        if puntos:
            repo.guardar_serie("riesgo_pais", puntos, "ArgentinaDatos")

        for casa, clave in (("contadoconliqui", "ccl"), ("bolsa", "mep"), ("oficial", "oficial")):
            emitir(f"Dólar {clave}")
            puntos = _registrar_resultado(
                repo,
                estado,
                f"Dólar {clave}",
                lambda c=casa: dolar_historico(c, viejos=viejos, cliente=cli),
                cliente=cli,
                hoy=hoy,
            )
            if puntos:
                repo.guardar_serie(f"dolar:{clave}", puntos, "ArgentinaDatos")

        emitir("Dólar de hoy")
        vivos = _registrar_resultado(
            repo, estado, "Dólar de hoy", lambda: dolares_hoy(viejos=viejos, cliente=cli), cliente=cli, hoy=hoy
        )
        if vivos:
            for casa, clave in (("contadoconliqui", "ccl"), ("bolsa", "mep"), ("oficial", "oficial")):
                if casa in vivos:
                    repo.guardar_serie(f"dolar:{clave}", [(hoy, vivos[casa])], "DolarApi", reemplazar=False)

        emitir("Feriados")
        feriados_anio = _registrar_resultado(
            repo,
            estado,
            "Feriados",
            lambda: feriados(hoy.year, viejos=viejos, cliente=cli),
            cliente=cli,
            hoy=hoy,
        )
        if feriados_anio:
            repo.guardar_feriados(feriados_anio, "ArgentinaDatos")

        if _chequear_cancelado():
            return estado

        log("Descargando la historia de los bonos…")
        desde_bonos: dict[str, date | None] = {}
        for t in bonos_datos["bonos"]:
            ult = None if relectura else repo.ultima_fecha_serie(f"bono:{t}")
            desde_bonos[t] = (ult - timedelta(days=10)) if ult else None
        with ThreadPoolExecutor(max_workers=4) as grupo:
            bonos_futuros = {
                t: grupo.submit(historia_bono, t, viejos, cliente=cli, desde=desde_bonos[t])
                for t in bonos_datos["bonos"]
            }
        for ticker, futuro in bonos_futuros.items():
            if _chequear_cancelado():
                return estado
            emitir(f"data912 historia {ticker}")
            puntos = _registrar_resultado(
                repo, estado, f"data912 historia {ticker}", futuro.result, cliente=cli, hoy=hoy
            )
            if puntos:
                if desde_bonos[ticker] is not None and not relectura:
                    previos = dict(repo.leer_serie(f"bono:{ticker}"))
                    previos.update(dict(puntos))
                    repo.guardar_serie(f"bono:{ticker}", sin_picos(sorted(previos.items())), "data912")
                else:
                    repo.guardar_serie(f"bono:{ticker}", puntos, "data912")

        log("Descargando cotizaciones locales, letras y fondos…")
        for panel in ("arg_stocks", "arg_cedears", "arg_bonds", "arg_notes", "arg_corp"):
            if _chequear_cancelado():
                return estado
            emitir(f"data912 {panel}")
            datos = _registrar_resultado(
                repo,
                estado,
                f"data912 {panel}",
                lambda p=panel: en_vivo(p, viejos=viejos, cliente=cli),
                cliente=cli,
                hoy=hoy,
            )
            if datos:
                repo.guardar_foto(panel, datos)

        for nombre, etiqueta, funcion in (
            ("ccl_implicito", "CCL implícito", lambda: ccl_implicito(viejos=viejos, cliente=cli)),
            ("letras", "Letras", lambda: letras(viejos=viejos, cliente=cli)),
            ("bonos_cer", "Bonos CER", lambda: bonos_cer(viejos=viejos, cliente=cli)),
            ("plazo_fijo", "Plazos fijos", lambda: plazos_fijos(viejos=viejos, cliente=cli)),
            ("caucion", "Cauciones BYMA", lambda: caucion(viejos=viejos, cliente=cli)),
            ("fci", "Fondos comunes", lambda: _fondos(hoy, viejos, cli)),
        ):
            if _chequear_cancelado():
                return estado
            emitir(etiqueta)
            datos = _registrar_resultado(repo, estado, etiqueta, funcion, cliente=cli, hoy=hoy)
            if datos:
                repo.guardar_foto(nombre, datos)

        log("Descargando datos macro (IPC de EE. UU., actividad, empleo)…")
        for s in macro:
            if _chequear_cancelado():
                return estado
            emitir(s.nombre)
            desde_macro = hoy - timedelta(days=365 * s.anios_historia)
            if s.fuente == "BLS":
                pedir_macro = lambda d=desde_macro: ipc_eeuu(d, viejos=viejos, cliente=cli)  # noqa: E731
            else:
                pedir_macro = lambda i=s.id, d=desde_macro: serie_tiempo(i, d, viejos=viejos, cliente=cli)  # noqa: E731
            puntos = _registrar_resultado(repo, estado, s.nombre, pedir_macro, cliente=cli, hoy=hoy)
            if puntos:
                repo.guardar_serie(s.clave, puntos, s.fuente)

        if relectura or ultima_comp is None:
            repo.registrar_salud_fuente(
                "relectura_completa", True, False, 0.0, 0, f"Relectura completa al {ahora_utc().date().isoformat()}."
            )
        repo.commit()

        if cli.copias_usadas:
            mensajes = [c["mensaje"] for c in cli.copias_usadas]
            estado.append(
                {
                    "fuente": "Copia local",
                    "ok": False,
                    "detalle": " ".join(dict.fromkeys(mensajes)),
                }
            )
        return estado
    finally:
        if propio:
            cli.cerrar()
