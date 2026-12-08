"""Controles de calidad y vigencia sobre los datos ya guardados."""

from inversor.nucleo.fechas import a_fecha
from inversor.nucleo.formato import pct


def chequeos(repo, universo, hoy):
    """Devuelve (criticos, avisos)."""
    criticos, avisos = [], []

    def ultimo(serie):
        puntos = repo.leer_serie(serie, hasta=hoy)
        return puntos[-1] if puntos else None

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
