"""Formato argentino de números y porcentajes."""


def num(x, dec=0):
    """Formato argentino: 1.234,56."""
    if x is None:
        return "s/d"
    return f"{x:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def pct(x, signo=False, dec=1):
    """`x` en tanto por uno."""
    if x is None:
        return "s/d"
    return ("+" if signo and x > 0 else "") + num(100 * x, dec) + "%"
