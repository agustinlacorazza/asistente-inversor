"""Regenera los PNG y los .ico desde los SVG. Solo para desarrollo:  python herramientas/iconos.py

Dibuja cada SVG en un `canvas` del tamaño exacto con Edge o Chrome sin cabeza (sin dependencias).
"""
import base64
import json
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = RAIZ / "software" / "web" / "iconos"
TAMANOS_ICO = (16, 24, 32, 48, 64, 128, 256)
TAMANOS_APP = (192, 512)  # los pide el manifiesto
CHICO = 24  # hasta acá se usa el dibujo simplificado

PAGINA = """<!doctype html><meta charset="utf-8"><pre id="salida"></pre><script>
const trabajos = %s;
(async () => {
  const salida = [];
  for (const [svg, lado] of trabajos) {
    const imagen = new Image();
    imagen.src = "data:image/svg+xml;base64," + svg;
    await imagen.decode();
    const lienzo = document.createElement("canvas");
    lienzo.width = lienzo.height = lado;
    lienzo.getContext("2d").drawImage(imagen, 0, 0, lado, lado);
    salida.push(lienzo.toDataURL("image/png").split(",")[1]);
  }
  document.getElementById("salida").textContent = JSON.stringify(salida);
})();
</script>"""


def medidas(png):
    """(ancho, alto) leídos del encabezado de un PNG."""
    if png[:8] != b"\x89PNG\r\n\x1a\n" or png[12:16] != b"IHDR":
        raise ValueError("No es un PNG.")
    return struct.unpack(">II", png[16:24])


def armar_ico(pngs):
    """Un .ico con las imágenes PNG embebidas (formato aceptado desde Windows Vista)."""
    indice, cuerpo = b"", b""
    desde = 6 + 16 * len(pngs)
    for png in pngs:
        ancho, alto = medidas(png)
        indice += struct.pack("<BBBBHHII", ancho % 256, alto % 256, 0, 0, 1, 32, len(png), desde + len(cuerpo))
        cuerpo += png
    return struct.pack("<HHH", 0, 1, len(pngs)) + indice + cuerpo


def rasterizar(navegador, trabajos, opciones=()):
    """[(texto SVG, lado)] → [bytes PNG], en una sola ejecución del navegador."""
    datos = []
    for svg, lado in trabajos:
        con_medida = svg.replace("<svg ", f'<svg width="{lado}" height="{lado}" ', 1)
        datos.append([base64.b64encode(con_medida.encode("utf-8")).decode("ascii"), lado])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporal:
        pagina = Path(temporal) / "iconos.html"
        pagina.write_text(PAGINA % json.dumps(datos), encoding="utf-8")
        resultado = subprocess.run(
            [navegador, "--headless=new", "--disable-gpu", f"--user-data-dir={Path(temporal) / 'perfil'}",
             "--no-first-run", *opciones, "--virtual-time-budget=10000", "--dump-dom", pagina.as_uri()],
            capture_output=True, timeout=120)
    encontrado = re.search(r'<pre id="salida">(\[.*?\])</pre>', resultado.stdout.decode("utf-8", "replace"), re.S)
    if not encontrado:
        raise RuntimeError("El navegador no devolvió las imágenes.")
    return [base64.b64decode(texto) for texto in json.loads(encontrado.group(1))]


def main():
    sys.path.insert(0, str(RAIZ / "codigo"))
    from inversor.escritorio import SIN_CUENTA, buscar_navegador

    navegador = buscar_navegador()
    if not navegador:
        raise SystemExit("Hace falta Edge o Chrome para generar los iconos.")
    for nombre in ("inversor", "generar"):
        normal = (CARPETA / f"{nombre}.svg").read_text(encoding="utf-8")
        chico = (CARPETA / f"{nombre}-chico.svg").read_text(encoding="utf-8")
        lados = TAMANOS_ICO + (TAMANOS_APP if nombre == "inversor" else ())
        pngs = rasterizar(navegador, [(chico if lado <= CHICO else normal, lado) for lado in lados], SIN_CUENTA)
        for lado, png in zip(lados, pngs):
            if medidas(png) != (lado, lado):
                raise RuntimeError(f"{nombre} {lado}: salió de {medidas(png)}")
            (CARPETA / f"{nombre}-{lado}.png").write_bytes(png)
        (CARPETA / f"{nombre}.ico").write_bytes(armar_ico(pngs[:len(TAMANOS_ICO)]))
        print(f"{nombre}: {len(lados)} PNG y {nombre}.ico")


if __name__ == "__main__":
    main()
