"""Regenera los PNG, .ico, instalador.png y la lámina iconos-revision.png desde los SVG.

Uso: uv run python scripts/iconos.py

Dibuja cada SVG en un `canvas` del tamaño exacto con Edge o Chrome sin cabeza (sin dependencias).
"""

from __future__ import annotations

import base64
import json
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_PUBLICA = RAIZ / "interfaz" / "public" / "iconos"
CARPETA_SOFTWARE = RAIZ / "software" / "iconos"
CARPETA_WEB = RAIZ / "software" / "web" / "iconos"
RUTA_INSTALADOR = RAIZ / "empaquetado" / "instalador.png"
RUTA_REVISION = RAIZ / "instrucciones" / "planes" / "iconos-revision.png"

TAMANOS_ICO = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
TAMANOS_APP = (192, 512)
CHICO = 32  # hasta acá se usa la versión simplificada


def _pagina_html() -> str:
    return """<!doctype html><meta charset="utf-8"><pre id="salida"></pre><script>
const trabajos = %s;
(async () => {
  const salida = [];
  for (const t of trabajos) {
    const ancho = t.ancho;
    const alto = t.alto;
    const lienzo = document.createElement("canvas");
    lienzo.width = ancho;
    lienzo.height = alto;
    const ctx = lienzo.getContext("2d");
    if (t.tipo === "svg") {
      const imagen = new Image();
      imagen.src = "data:image/svg+xml;base64," + t.svg;
      await imagen.decode();
      ctx.drawImage(imagen, 0, 0, ancho, alto);
    } else if (t.tipo === "instalador") {
      const grad = ctx.createLinearGradient(0, 0, ancho, alto);
      grad.addColorStop(0, "#12508f");
      grad.addColorStop(1, "#2f8bee");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, ancho, alto);
      const glifo = new Image();
      glifo.src = "data:image/svg+xml;base64," + t.svg;
      await glifo.decode();
      const lado = 160;
      ctx.drawImage(glifo, (ancho - lado) / 2, 64, lado, lado);
      ctx.fillStyle = "#ffffff";
      ctx.font = '600 32px "Segoe UI Variable Display", "Segoe UI", system-ui, sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillText("Inversor", ancho / 2, 248);
    } else if (t.tipo === "revision") {
      const fondos = [
        ["Claro #f6f8fa", "#f6f8fa", "#111827"],
        ["Oscuro #0b0c0e", "#0b0c0e", "#e7ebf2"],
        ["Barra #1c2128", "#1c2128", "#e7ebf2"],
      ];
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, ancho, alto);
      const img = new Image();
      img.src = "data:image/svg+xml;base64," + t.svg;
      await img.decode();
      const chico = new Image();
      chico.src = "data:image/svg+xml;base64," + t.chico;
      await chico.decode();
      let y = 24;
      for (const [titulo, bg, fg] of fondos) {
        ctx.fillStyle = bg;
        ctx.fillRect(16, y, ancho - 32, 336);
        ctx.fillStyle = fg;
        ctx.font = '600 14px "Segoe UI", sans-serif';
        ctx.fillText(titulo, 32, y + 26);
        let x = 32;
        for (const lado of t.lados) {
          const fuente = lado <= 32 ? chico : img;
          ctx.drawImage(fuente, x, y + 44, lado, lado);
          ctx.fillStyle = fg;
          ctx.font = '12px "Segoe UI", sans-serif';
          ctx.fillText(String(lado), x, y + 44 + lado + 16);
          x += Math.max(lado + 20, 36);
        }
        y += 352;
      }
    }
    salida.push(lienzo.toDataURL("image/png").split(",")[1]);
  }
  document.getElementById("salida").textContent = JSON.stringify(salida);
})();
</script>"""


def medidas(png: bytes) -> tuple[int, int]:
    """(ancho, alto) leídos del encabezado de un PNG."""
    if png[:8] != b"\x89PNG\r\n\x1a\n" or png[12:16] != b"IHDR":
        raise ValueError("No es un PNG.")
    return struct.unpack(">II", png[16:24])


def armar_ico(pngs: list[bytes]) -> bytes:
    """Un .ico con las imágenes PNG embebidas (formato aceptado desde Windows Vista)."""
    indice, cuerpo = b"", b""
    desde = 6 + 16 * len(pngs)
    for png in pngs:
        ancho, alto = medidas(png)
        indice += struct.pack(
            "<BBBBHHII",
            ancho % 256,
            alto % 256,
            0,
            0,
            1,
            32,
            len(png),
            desde + len(cuerpo),
        )
        cuerpo += png
    return struct.pack("<HHH", 0, 1, len(pngs)) + indice + cuerpo


def _svg_b64(svg: str, ancho: int, alto: int) -> str:
    con_medida = svg.replace("<svg ", f'<svg width="{ancho}" height="{alto}" ', 1)
    return base64.b64encode(con_medida.encode("utf-8")).decode("ascii")


def _ejecutar_lote(navegador: str, trabajos: list[dict[str, object]], opciones: tuple[str, ...] = ()) -> list[bytes]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporal:
        pagina = Path(temporal) / "iconos.html"
        pagina.write_text(_pagina_html() % json.dumps(trabajos), encoding="utf-8")
        resultado = subprocess.run(
            [
                navegador,
                "--headless=new",
                "--disable-gpu",
                f"--user-data-dir={Path(temporal) / 'perfil'}",
                "--no-first-run",
                *opciones,
                "--virtual-time-budget=10000",
                "--dump-dom",
                pagina.as_uri(),
            ],
            capture_output=True,
            timeout=120,
        )
    encontrado = re.search(
        r'<pre id="salida">(\[.*?\])</pre>',
        resultado.stdout.decode("utf-8", "replace"),
        re.S,
    )
    if not encontrado:
        raise RuntimeError("El navegador no devolvió las imágenes.")
    return [base64.b64decode(texto) for texto in json.loads(encontrado.group(1))]


def rasterizar(navegador: str, trabajos: list[tuple[str, int]], opciones: tuple[str, ...] = ()) -> list[bytes]:
    """[(texto SVG, lado)] → [bytes PNG], en una sola ejecución del navegador."""
    lote: list[dict[str, object]] = [
        {"tipo": "svg", "svg": _svg_b64(svg, lado, lado), "ancho": lado, "alto": lado} for svg, lado in trabajos
    ]
    return _ejecutar_lote(navegador, lote, opciones)


def _svg_maskable(normal_svg: str) -> str:
    inner = re.sub(r"^\s*<svg[^>]*>|</svg>\s*$", "", normal_svg.strip())
    # Reemplazar el rect redondeado por cuadrado pleno y encoger contenido interno al 80% centrado
    inner_sin_fondo = re.sub(r'<rect width="1024" height="1024"[^>]*/>', "", inner, count=1)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">'
        '<defs><linearGradient id="fondoM" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#2f8bee"/><stop offset="1" stop-color="#12508f"/>'
        "</linearGradient></defs>"
        '<rect width="1024" height="1024" fill="url(#fondoM)"/>'
        f'<g transform="translate(102.4 102.4) scale(0.8)">{inner_sin_fondo}</g>'
        "</svg>"
    )


def _sincronizar_carpetas() -> None:
    for destino in (CARPETA_SOFTWARE, CARPETA_WEB):
        destino.mkdir(parents=True, exist_ok=True)
        for archivo in CARPETA_PUBLICA.iterdir():
            if archivo.is_file():
                shutil.copy2(archivo, destino / archivo.name)
    manifiesto = CARPETA_PUBLICA.parent / "manifest.webmanifest"
    if manifiesto.is_file():
        (CARPETA_WEB.parent / "manifest.webmanifest").parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(manifiesto, CARPETA_WEB.parent / "manifest.webmanifest")


def _buscar_navegador() -> str | None:
    import os

    candidatos = [
        shutil.which("msedge"),
        shutil.which("chrome"),
        shutil.which("chromium"),
    ]
    for env_var in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base = os.environ.get(env_var)
        if base:
            candidatos.append(str(Path(base) / "Microsoft" / "Edge" / "Application" / "msedge.exe"))
            candidatos.append(str(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"))
    for c in candidatos:
        if c and Path(c).is_file():
            return str(c)
    return None


def main() -> None:
    navegador = _buscar_navegador()
    if not navegador:
        raise SystemExit("Hace falta Edge o Chrome para generar los iconos.")
    opciones_nav = ()

    trabajos: list[dict[str, object]] = []
    indices: list[tuple[str, int]] = []

    inversor_svg = (CARPETA_PUBLICA / "inversor.svg").read_text(encoding="utf-8")
    inversor_chico = (CARPETA_PUBLICA / "inversor-chico.svg").read_text(encoding="utf-8")
    glifo_svg = (CARPETA_PUBLICA / "inversor-glifo.svg").read_text(encoding="utf-8").replace("currentColor", "#ffffff")

    for nombre in ("inversor", "generar"):
        normal = (CARPETA_PUBLICA / f"{nombre}.svg").read_text(encoding="utf-8")
        chico = (CARPETA_PUBLICA / f"{nombre}-chico.svg").read_text(encoding="utf-8")
        lados = TAMANOS_ICO + (TAMANOS_APP if nombre == "inversor" else ())
        for lado in lados:
            svg = chico if lado <= CHICO else normal
            indices.append((f"{nombre}-{lado}.png", lado))
            trabajos.append({"tipo": "svg", "svg": _svg_b64(svg, lado, lado), "ancho": lado, "alto": lado})

    indices.append(("inversor-maskable-512.png", 512))
    trabajos.append({"tipo": "svg", "svg": _svg_b64(_svg_maskable(inversor_svg), 512, 512), "ancho": 512, "alto": 512})

    indices.append(("__instalador__", 0))
    trabajos.append(
        {
            "tipo": "instalador",
            "svg": _svg_b64(glifo_svg, 160, 160),
            "ancho": 600,
            "alto": 360,
        }
    )

    indices.append(("__revision__", 0))
    trabajos.append(
        {
            "tipo": "revision",
            "svg": _svg_b64(inversor_svg, 256, 256),
            "chico": _svg_b64(inversor_chico, 32, 32),
            "lados": list(TAMANOS_ICO),
            "ancho": 1120,
            "alto": 1088,
        }
    )

    pngs = _ejecutar_lote(navegador, trabajos, opciones_nav)
    generados: dict[str, bytes] = {}
    for (etiqueta, lado), png in zip(indices, pngs):
        if etiqueta == "__instalador__":
            if medidas(png) != (600, 360):
                raise RuntimeError(f"instalador.png salió de {medidas(png)}")
            RUTA_INSTALADOR.parent.mkdir(parents=True, exist_ok=True)
            RUTA_INSTALADOR.write_bytes(png)
        elif etiqueta == "__revision__":
            RUTA_REVISION.parent.mkdir(parents=True, exist_ok=True)
            RUTA_REVISION.write_bytes(png)
        else:
            if medidas(png) != (lado, lado):
                raise RuntimeError(f"{etiqueta} salió de {medidas(png)}")
            (CARPETA_PUBLICA / etiqueta).write_bytes(png)
            generados[etiqueta] = png

    for nombre in ("inversor", "generar"):
        ico_pngs = [generados[f"{nombre}-{lado}.png"] for lado in TAMANOS_ICO]
        (CARPETA_PUBLICA / f"{nombre}.ico").write_bytes(armar_ico(ico_pngs))

    _sincronizar_carpetas()
    print(f"Íconos generados ({len(TAMANOS_ICO)} tamaños ICO, maskable, instalador.png, iconos-revision.png).")


if __name__ == "__main__":
    main()
