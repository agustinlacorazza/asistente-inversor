"""Auditoría encadenada con SHA-256 (de solo agregar)."""

from __future__ import annotations

import hashlib
import json

from .migraciones import ahora

_SEMILLA = "0" * 64


def _calcular_hash(momento: str, accion: str, objeto: str | None, detalle_json: str, hash_anterior: str) -> str:
    payload = json.dumps(
        [momento, accion, objeto, detalle_json, hash_anterior],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def registrar(base, accion: str, objeto: str | None = None, detalle: dict | None = None) -> dict:
    """Inserta un evento encadenado con el hash de la fila anterior."""
    momento = ahora()
    detalle_json = json.dumps(detalle or {}, ensure_ascii=False, sort_keys=True)
    with base:
        ultima = base.execute("SELECT hash FROM auditoria ORDER BY id DESC LIMIT 1").fetchone()
        hash_anterior = ultima[0] if ultima else _SEMILLA
        digest = _calcular_hash(momento, accion, objeto, detalle_json, hash_anterior)
        cur = base.execute(
            "INSERT INTO auditoria (momento, accion, objeto, detalle_json, hash_anterior, hash) VALUES (?,?,?,?,?,?)",
            (momento, accion, objeto, detalle_json, hash_anterior, digest),
        )
    return {
        "id": cur.lastrowid,
        "momento": momento,
        "accion": accion,
        "objeto": objeto,
        "detalle": json.loads(detalle_json),
        "hash_anterior": hash_anterior,
        "hash": digest,
    }


def listar(base, antes_de: int | None = None, limite: int = 50) -> list[dict]:
    """Lista los registros más recientes paginados por cursor (`id < antes_de`)."""
    if antes_de is not None:
        filas = base.execute(
            "SELECT id, momento, accion, objeto, detalle_json, hash_anterior, hash "
            "FROM auditoria WHERE id < ? ORDER BY id DESC LIMIT ?",
            (antes_de, limite),
        ).fetchall()
    else:
        filas = base.execute(
            "SELECT id, momento, accion, objeto, detalle_json, hash_anterior, hash "
            "FROM auditoria ORDER BY id DESC LIMIT ?",
            (limite,),
        ).fetchall()
    return [
        {
            "id": f[0],
            "momento": f[1],
            "accion": f[2],
            "objeto": f[3],
            "detalle": json.loads(f[4]),
            "hash_anterior": f[5],
            "hash": f[6],
        }
        for f in filas
    ]


def verificar_cadena(base) -> bool:
    """Comprueba que toda la cadena de auditoría mantiene consistencia criptográfica."""
    anterior = _SEMILLA
    for momento, accion, objeto, detalle_json, hash_ant, digest in base.execute(
        "SELECT momento, accion, objeto, detalle_json, hash_anterior, hash FROM auditoria ORDER BY id"
    ).fetchall():
        if hash_ant != anterior:
            return False
        esperado = _calcular_hash(momento, accion, objeto, detalle_json, hash_ant)
        if digest != esperado:
            return False
        anterior = digest
    return True
