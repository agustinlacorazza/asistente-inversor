"""Preferencias de interfaz del usuario (aisladas de los contadores de seguridad)."""

from __future__ import annotations

import json

from .migraciones import ahora

CLAVES_PREFERENCIAS = frozenset(
    {
        "tema",
        "densidad",
        "bienvenida_completa",
        "ia_proveedor_preferido",
        "ia_motor_por_superficie",
        "formato_moneda",
        "columna_actividad",
        "version_anterior",
        "actualizaciones_origen",
        "actualizaciones_automaticas",
        "aviso_legal_version",
        "sin_solo_color",
        "moneda_vista",
        "objetivo_vista",
        "aporte_inteligente",
        "modo_rebalanceo",
        "broker_vista",
        "decidir_brokers",
    }
)


def clave_valida(clave: str) -> bool:
    return clave in CLAVES_PREFERENCIAS


def leer_todas(base) -> dict[str, object]:
    filas = base.execute("SELECT clave, valor_json FROM preferencias ORDER BY clave").fetchall()
    return {clave: json.loads(valor_json) for clave, valor_json in filas}


def guardar(base, clave: str, valor: object) -> dict[str, object]:
    if clave not in CLAVES_PREFERENCIAS:
        raise ValueError(f"Preferencia desconocida: {clave}")
    momento = ahora()
    valor_json = json.dumps(valor, ensure_ascii=False)
    with base:
        base.execute(
            "INSERT INTO preferencias (clave, valor_json, actualizado) VALUES (?,?,?) "
            "ON CONFLICT(clave) DO UPDATE SET valor_json=excluded.valor_json, actualizado=excluded.actualizado",
            (clave, valor_json, momento),
        )
    return {"clave": clave, "valor": valor, "actualizado": momento}
