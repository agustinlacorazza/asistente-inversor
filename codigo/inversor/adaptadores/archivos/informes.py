"""Escritura de informes en Markdown, HTML y JSON."""

import json

from inversor.dominio.informe.textos import a_html, markdown
from inversor.dominio.mercado.situacion import mes_de
from inversor.nucleo import rutas


def guardar_archivos(estado, carpeta=None):
    carpeta = carpeta or rutas.INFORMES
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f"informe_{estado['fecha']}_{estado.get('corrida', 0)}"
    texto = markdown(estado)
    (carpeta / f"{nombre}.md").write_text(texto, encoding="utf-8")
    (carpeta / f"{nombre}.html").write_text(a_html(texto, f"Informe {mes_de(estado['fecha'])}"), encoding="utf-8")
    (carpeta / f"{nombre}.json").write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    return nombre
