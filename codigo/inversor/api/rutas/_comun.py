"""Contexto compartido de rutas FastAPI sin importar adaptadores directamente."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import Request

if TYPE_CHECKING:
    from inversor.api.app import EstadoApp


def obtener_estado(request: Request) -> EstadoApp:
    return request.app.state.inversor
