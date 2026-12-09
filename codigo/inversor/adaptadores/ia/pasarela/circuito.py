"""Cortacircuito por destino (`15` §7.3): cerrado -> abierto -> semiabierto con enfriamiento creciente."""

from __future__ import annotations

import threading
from dataclasses import dataclass


@dataclass
class _EstadoCircuito:
    fallos_consecutivos: int = 0
    enfriamiento_actual_s: float = 0.0
    abierto_hasta_mono: float | None = None
    semiabierto_en_vuelo: bool = False


class CortacircuitoProveedor:
    """Administra cortacircuitos por destino con tope de enfriamiento de 30 min."""

    _TOPE_ENFRIAMIENTO_S = 1800.0

    def __init__(self, *, fallos_para_abrir: int = 3, enfriamiento_s: float = 120.0) -> None:
        self._umbral = max(1, int(fallos_para_abrir))
        self._base_enfriamiento = max(1.0, float(enfriamiento_s))
        self._estados: dict[str, _EstadoCircuito] = {}
        self._lock = threading.Lock()

    def esta_abierto(self, destino: str, ahora_mono: float) -> bool:
        with self._lock:
            st = self._estados.get(destino)
            if not st or st.abierto_hasta_mono is None:
                return False
            if ahora_mono < st.abierto_hasta_mono:
                return True
            # Pasó el enfriamiento -> semiabierto: deja pasar 1 pedido real
            if st.semiabierto_en_vuelo:
                return True
            st.abierto_hasta_mono = None
            st.semiabierto_en_vuelo = True
            return False

    def registrar_exito(self, destino: str) -> None:
        with self._lock:
            self._estados[destino] = _EstadoCircuito()

    def registrar_fallo(self, destino: str, ahora_mono: float) -> bool:
        """Devuelve True si el cortacircuito quedó abierto tras este fallo."""
        with self._lock:
            st = self._estados.setdefault(destino, _EstadoCircuito())
            if st.semiabierto_en_vuelo:
                st.semiabierto_en_vuelo = False
                st.enfriamiento_actual_s = min(
                    self._TOPE_ENFRIAMIENTO_S,
                    max(self._base_enfriamiento, st.enfriamiento_actual_s * 2.0),
                )
                st.abierto_hasta_mono = ahora_mono + st.enfriamiento_actual_s
                return True

            st.fallos_consecutivos += 1
            if st.fallos_consecutivos >= self._umbral:
                st.enfriamiento_actual_s = max(self._base_enfriamiento, st.enfriamiento_actual_s)
                st.abierto_hasta_mono = ahora_mono + st.enfriamiento_actual_s
                return True
            return False

    def momento_cierre(self, destino: str) -> float | None:
        with self._lock:
            st = self._estados.get(destino)
            return st.abierto_hasta_mono if st else None
