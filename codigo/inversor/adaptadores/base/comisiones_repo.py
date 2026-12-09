"""Repositorio SQLite de comisiones propias y migración D-14 desde `perfil_usuario.json`."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from inversor.config.migraciones import VERSION_ACTUAL as VERSION_CONFIG_ACTUAL
from inversor.nucleo.fechas import ahora_ba

from .migraciones import ahora

_COLS_COMISION = ("id", "broker", "plan", "clase", "campo", "valor", "desde", "nota", "creado")


def _serializar_valor(valor: object) -> str | None:
    if valor is None:
        return None
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return str(valor)


def _deserializar_valor(texto: str | None) -> str | bool | None:
    if texto is None:
        return None
    if texto == "true":
        return True
    if texto == "false":
        return False
    return texto


def listar_comisiones_persona(base) -> list[dict]:
    filas = base.execute(
        "SELECT id, broker, plan, clase, campo, valor, desde, nota, creado FROM comisiones_persona ORDER BY id"
    ).fetchall()
    salida: list[dict] = []
    for f in filas:
        item = dict(zip(_COLS_COMISION, f))
        item["valor"] = _deserializar_valor(item["valor"])
        salida.append(item)
    return salida


def agregar_comision_persona(
    base,
    *,
    broker: str,
    plan: str,
    clase: str,
    campo: str,
    valor: object,
    desde: str,
    nota: str = "",
) -> dict:
    momento = ahora()
    valor_txt = _serializar_valor(valor)
    with base:
        cur = base.execute(
            "INSERT INTO comisiones_persona (broker, plan, clase, campo, valor, desde, nota, creado) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (broker, plan, clase, campo, valor_txt, desde, nota, momento),
        )
    return {
        "id": cur.lastrowid,
        "broker": broker,
        "plan": plan,
        "clase": clase,
        "campo": campo,
        "valor": _deserializar_valor(valor_txt),
        "desde": desde,
        "nota": nota,
        "creado": momento,
    }


def migrar_desde_perfil(base, ruta_perfil: Path) -> int:
    """Migra `brokers.comisiones_propias` de `perfil_usuario.json` a `comisiones_persona` (`16` D-14).

    Es idempotente: si `comisiones_persona` ya tiene filas o no existe el archivo/clave, no duplica.
    """
    ruta = Path(ruta_perfil)
    if not ruta.is_file():
        return 0
    ya_hay = base.execute("SELECT 1 FROM comisiones_persona LIMIT 1").fetchone()
    if ya_hay is not None:
        return 0

    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return 0
    if not isinstance(datos, dict):
        return 0
    brokers = datos.get("brokers")
    if not isinstance(brokers, dict) or "comisiones_propias" not in brokers:
        return 0

    propias = brokers.get("comisiones_propias") or []
    marca = ahora_ba().strftime("%Y%m%d-%H%M%S")
    respaldo = ruta.with_name(f"{ruta.stem}.{marca}{ruta.suffix}")
    shutil.copy2(ruta, respaldo)

    insertadas = 0
    hoy_txt = ahora_ba().date().isoformat()
    with base:
        for item in propias:
            if not isinstance(item, dict):
                continue
            nota_orig = (item.get("nota") or "").strip()
            nota = f"Migrado del perfil{(': ' + nota_orig) if nota_orig else ''}"
            base.execute(
                "INSERT INTO comisiones_persona (broker, plan, clase, campo, valor, desde, nota, creado) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (
                    str(item["broker"]),
                    str(item.get("plan") or "estandar"),
                    str(item["clase"]),
                    str(item["campo"]),
                    _serializar_valor(item.get("valor")),
                    str(item.get("desde") or hoy_txt),
                    nota[:200],
                    ahora(),
                ),
            )
            insertadas += 1

    del brokers["comisiones_propias"]
    datos["version_config"] = max(int(datos.get("version_config") or 1), VERSION_CONFIG_ACTUAL)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return insertadas
