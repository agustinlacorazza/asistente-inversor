"""Controles deterministas del estudio: evidencia citada, coherencia con las series y frases vacías.

Los controles avisan, no borran: lo que no pasa se muestra marcado, nunca desaparece en silencio."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from inversor.dominio.estudio.cuaderno import PATRON_MARCA, Cuaderno
from inversor.dominio.estudio.modelos import ModuloEstudio
from inversor.dominio.estudio.modulos import MODULOS

FRASES_VACIAS = (
    "es importante destacar",
    "cabe destacar",
    "cabe mencionar",
    "en el contexto actual",
    "sin lugar a dudas",
    "es fundamental",
    "en conclusión",
    "como es sabido",
    "no cabe duda",
    "a nivel general",
)
MAX_FRASES_VACIAS = 3
PROBABILIDAD_NUMERICA = re.compile(r"probabilidad[^.]{0,40}?\d+\s*(%|por ciento)", re.IGNORECASE)
MINIMO_MARCAS_DEFECTO = 6


@dataclass
class ResultadoControl:
    marcas_citadas: int = 0
    desconocidas: list[str] = field(default_factory=list)
    frases_vacias: int = 0
    avisos: list[str] = field(default_factory=list)


def frases_vacias(texto: str) -> int:
    bajo = texto.lower()
    return sum(bajo.count(f) for f in FRASES_VACIAS)


def textos_del_modulo(m: ModuloEstudio) -> list[str]:
    salida = [m.diagnostico, *m.riesgos, *m.que_cambiaria_el_cuadro, *m.brechas_de_datos]
    for x in m.mecanismos:
        salida.extend([x.causa, x.efecto, *x.evidencia])
    return salida


def _coherencia(m: ModuloEstudio, cuaderno: Cuaderno) -> str | None:
    if m.tendencia not in {"mejora", "empeora"}:
        return None
    definicion = next((x for x in MODULOS if x.id == m.modulo), None)
    if definicion is None:
        return None
    votos = []
    for indicador, signo in definicion.principales:
        hecho = cuaderno.hechos.get(f"est.{indicador}.tendencia")
        if hecho is None or hecho.texto not in {"sube", "baja"}:
            continue
        votos.append(1 if (hecho.texto == "sube") == (signo > 0) else -1)
    if not votos or sum(votos) == 0:
        return None
    lectura = "mejora" if sum(votos) > 0 else "empeora"
    if lectura != m.tendencia and abs(sum(votos)) == len(votos):
        return (
            f"{m.modulo}: la tendencia «{m.tendencia}» contradice lo que muestran las series principales "
            f"({lectura}); revisá el diagnóstico."
        )
    return None


def controlar_modulo(
    m: ModuloEstudio, cuaderno: Cuaderno, *, minimo_marcas: int = MINIMO_MARCAS_DEFECTO
) -> ResultadoControl:
    textos = textos_del_modulo(m)
    todas = [marca for t in textos for marca in PATRON_MARCA.findall(t)]
    conocidas = {x for x in todas if x in cuaderno.hechos}
    desconocidas = sorted({x for x in todas if x not in cuaderno.hechos})
    r = ResultadoControl(marcas_citadas=len(conocidas), desconocidas=desconocidas)
    r.frases_vacias = sum(frases_vacias(t) for t in textos)
    for d in desconocidas:
        r.avisos.append(f"{m.modulo}: cita {{{{{d}}}}} que no existe en el cuaderno; se muestra como s/d.")
    if r.marcas_citadas < minimo_marcas:
        r.avisos.append(
            f"{m.modulo}: cita pocas cifras del cuaderno ({r.marcas_citadas} de al menos {minimo_marcas}); "
            "el diagnóstico puede ser superficial."
        )
    if r.frases_vacias > MAX_FRASES_VACIAS:
        r.avisos.append(f"{m.modulo}: tiene {r.frases_vacias} frases de relleno sin contenido.")
    if any(PROBABILIDAD_NUMERICA.search(t) for t in textos):
        r.avisos.append(f"{m.modulo}: da una probabilidad numérica; el estudio solo usa niveles cualitativos.")
    incoherente = _coherencia(m, cuaderno)
    if incoherente:
        r.avisos.append(incoherente)
    return r


def controlar_sintesis(s: Mapping[str, Any]) -> ResultadoControl:
    r = ResultadoControl()
    for e in s.get("escenarios") or []:
        if not e.get("disparadores"):
            r.avisos.append(f"Síntesis: el escenario «{e.get('nombre')}» no tiene disparadores observables.")
    if len(s.get("por_clase") or []) != 6:
        r.avisos.append("Síntesis: no cubre las seis clases de activos.")
    texto = " ".join(str(s.get(k) or "") for k in ("tesis_central",))
    r.frases_vacias = frases_vacias(texto)
    if r.frases_vacias > MAX_FRASES_VACIAS:
        r.avisos.append(f"Síntesis: tiene {r.frases_vacias} frases de relleno sin contenido.")
    if PROBABILIDAD_NUMERICA.search(texto):
        r.avisos.append("Síntesis: da una probabilidad numérica; el estudio solo usa niveles cualitativos.")
    return r
