"""G26: `validar_paleta.py` (V1 a V12) sobre el repositorio real y sobre árboles rotos a propósito."""

import json
import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "scripts"))

import reglas_fuentes  # noqa: E402
import validar_paleta as vp  # noqa: E402

ESTILOS = RAIZ / "interfaz" / "src" / "estilos"
COMPONENTE_OK = 'export const A = () => <p className="text-texto bg-superficie border-borde p-4">hola</p>;\n'


@pytest.fixture
def arbol(tmp_path):
    """Un árbol mínimo y válido: tokens.css y base.css reales, un componente sano y un baseline vacío."""
    src = tmp_path / "interfaz" / "src"
    (src / "estilos").mkdir(parents=True)
    for nombre in ("tokens.css", "base.css"):
        shutil.copy(ESTILOS / nombre, src / "estilos" / nombre)
    (src / "ui").mkdir()
    (src / "ui" / "Ejemplo.tsx").write_text(COMPONENTE_OK, encoding="utf-8")
    (src / "graficos").mkdir()
    (src / "graficos" / "G.tsx").write_text('export const G = "Ver como tabla";\n', encoding="utf-8")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "baseline_cajas.json").write_text("{}", encoding="utf-8")
    return tmp_path


def editar(arbol: Path, relativa: str, viejo: str, nuevo: str) -> None:
    ruta = arbol / "interfaz" / "src" / relativa
    texto = ruta.read_text(encoding="utf-8")
    assert viejo in texto, viejo
    ruta.write_text(texto.replace(viejo, nuevo, 1), encoding="utf-8")


def escribir(arbol: Path, relativa: str, texto: str) -> None:
    ruta = arbol / "interfaz" / "src" / relativa
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def reglas(errores: list[str]) -> set[str]:
    return {e.split(":")[0] for e in errores}


def test_el_repositorio_real_pasa_todo():
    errores, _avisos, informe = vp.validar(RAIZ)
    assert errores == []
    assert any(linea.startswith("K1 ") for linea in informe)


def test_un_arbol_sano_pasa_y_avisa_de_las_fuentes(arbol):
    errores, avisos, _ = vp.validar(arbol)
    assert errores == []
    assert len(avisos) == 1 and "woff2" in avisos[0]


def test_con_las_fuentes_no_hay_aviso(arbol):
    carpeta = arbol / "interfaz" / "public" / "fuentes"
    carpeta.mkdir(parents=True)
    (carpeta / "InterVariable.woff2").write_bytes(b"wOF2")
    assert vp.validar(arbol)[1] == []


def test_v1_un_hex_editado_a_mano(arbol):
    editar(arbol, "estilos/tokens.css", "--gris-3: #eceff2;", "--gris-3: #eceff3;")
    assert "V1" in reglas(vp.validar(arbol)[0])


def test_v1_falta_un_paso(arbol):
    editar(arbol, "estilos/tokens.css", "  --verde-4: #cdf3d9;\n", "")
    assert "V1" in reglas(vp.validar(arbol)[0])


def test_v2_contraste_insuficiente(arbol):
    editar(arbol, "estilos/tokens.css", "--texto-3: var(--gris-10);", "--texto-3: var(--gris-6);")
    errores = vp.validar(arbol)[0]
    assert any(e.startswith("V2: K3") for e in errores)


def test_v2_borde_de_campo_bajo_3_a_1(arbol):
    editar(arbol, "estilos/tokens.css", "--borde-campo: var(--gris-8);", "--borde-campo: var(--gris-6);")
    assert any(e.startswith("V2: K5") for e in vp.validar(arbol)[0])


def test_v3_falta_un_semantico(arbol):
    editar(arbol, "estilos/tokens.css", "  --hover-elevado: var(--gris-5);\n", "")
    assert any(e.startswith("V3: falta --hover-elevado") for e in vp.validar(arbol)[0])


def test_v3_un_semantico_apunta_a_otro_paso(arbol):
    editar(arbol, "estilos/tokens.css", "--borde: var(--gris-6);", "--borde: var(--gris-7);")
    assert any(e.startswith("V3: --borde en claro") for e in vp.validar(arbol)[0])


def test_v3_la_impresion_no_es_claro(arbol):
    css = (arbol / "interfaz" / "src" / "estilos" / "tokens.css").read_text(encoding="utf-8")
    sin_impresion = css.replace("    --superficie: var(--gris-1);\n    --hundido", "    --hundido", 1)
    (arbol / "interfaz" / "src" / "estilos" / "tokens.css").write_text(sin_impresion, encoding="utf-8")
    assert any("impresión" in e for e in vp.validar(arbol)[0])


def test_v4_primitivas_en_un_componente(arbol):
    escribir(arbol, "ui/Malo.tsx", 'export const M = "bg-gris-3 text-[color:var(--azul-11)]";\n')
    errores = [e for e in vp.validar(arbol)[0] if e.startswith("V4")]
    assert len(errores) == 2


def test_v4_el_propio_tokens_css_puede_usarlas(arbol):
    assert not [e for e in vp.validar(arbol)[0] if e.startswith("V4")]


def test_v5_variable_inexistente(arbol):
    escribir(arbol, "ui/Malo.tsx", 'export const M = "text-[length:var(--texto-h2)]";\n')
    assert any(e.startswith("V5") and "--texto-h2" in e for e in vp.validar(arbol)[0])


def test_v5_acepta_radix_y_tailwind_y_las_locales(arbol):
    escribir(
        arbol,
        "ui/Bien.tsx",
        'export const B = <i style={{ "--ancho": "4px" }} className="w-[var(--ancho)] w-[var(--radix-x)]" />;\n',
    )
    assert not [e for e in vp.validar(arbol)[0] if e.startswith("V5")]


def test_v6_clase_semantica_inexistente(arbol):
    escribir(arbol, "ui/Malo.tsx", 'export const M = "bg-superficie-2 text-texto-suave hover:bg-hover";\n')
    errores = [e for e in vp.validar(arbol)[0] if e.startswith("V6")]
    assert len(errores) == 2 and not any("hover:bg-hover" in e for e in errores)


def test_v7_colores_sueltos(arbol):
    escribir(
        arbol,
        "ui/Malo.tsx",
        'export const M = { c: "#ff0000", d: "rgb(1 2 3)", e: "color-mix(in srgb, red, blue)" };\n',
    )
    editar(arbol, "estilos/base.css", ".tabular-nums {", ".x { color: rgba(0, 0, 0, 0.5); }\n.tabular-nums {")
    errores = [e for e in vp.validar(arbol)[0] if e.startswith("V7")]
    assert len(errores) == 4


def test_v7_color_mix_se_permite_en_css_y_los_comentarios_no_cuentan(arbol):
    escribir(arbol, "ui/Bien.tsx", "// color de ejemplo #ff0000\nexport const B = 1; /* rgb(1 2 3) */\n")
    assert not [e for e in vp.validar(arbol)[0] if e.startswith("V7")]


def test_v8_dos_series_iguales(arbol):
    editar(arbol, "estilos/tokens.css", "--s2: var(--serie-2-9);", "--s2: var(--serie-1-9);")
    assert any(e.startswith("V8") for e in vp.validar(arbol)[0])


def test_v8_series_bajas_sin_ver_como_tabla(arbol):
    (arbol / "interfaz" / "src" / "graficos" / "G.tsx").write_text("export const G = 1;\n", encoding="utf-8")
    assert any(e.startswith("V8") and "Ver como tabla" in e for e in vp.validar(arbol)[0])


def test_v9_oscuro_sin_separacion_de_niveles(arbol):
    editar(
        arbol,
        "estilos/tokens.css",
        "  --superficie: var(--gris-2);\n  --hundido: var(--gris-1);",
        "  --superficie: var(--gris-1);\n  --hundido: var(--gris-1);",
    )
    assert any(e.startswith("V9: K16") for e in vp.validar(arbol)[0])


def test_v9_hover_indistinguible(arbol):
    editar(arbol, "estilos/tokens.css", "--hover: var(--gris-4);", "--hover: var(--gris-2);")
    assert any(e.startswith("V9: K19") for e in vp.validar(arbol)[0])


CAJA = 'export const C = () => <div className="rounded-[var(--radio-md)] border border-borde bg-hundido p-3">x</div>;\n'


def test_v10_una_caja_nueva_rompe_el_baseline(arbol):
    escribir(arbol, "dominio/Caja.tsx", CAJA)
    assert any(e.startswith("V10: dominio/Caja.tsx") for e in vp.validar(arbol)[0])


def test_v10_dentro_del_baseline_pasa_y_los_estructurales_no_cuentan(arbol):
    escribir(arbol, "dominio/Caja.tsx", CAJA)
    escribir(arbol, "ui/Tarjeta.tsx", CAJA)
    (arbol / "scripts" / "baseline_cajas.json").write_text('{"dominio/Caja.tsx": 1}', encoding="utf-8")
    assert not [e for e in vp.validar(arbol)[0] if e.startswith("V10")]
    assert reglas_fuentes.contar_cajas(arbol) == {"dominio/Caja.tsx": 1}


def test_v10_sin_baseline(arbol):
    (arbol / "scripts" / "baseline_cajas.json").unlink()
    assert any(e.startswith("V10: falta") for e in vp.validar(arbol)[0])


def test_v10_el_trinquete_solo_baja(arbol, capsys):
    escribir(arbol, "dominio/Caja.tsx", CAJA)
    ruta = arbol / "scripts" / "baseline_cajas.json"
    assert vp.actualizar_baseline(arbol) == 0  # baseline vacío: se crea con lo que hay
    assert json.loads(ruta.read_text(encoding="utf-8")) == {"dominio/Caja.tsx": 1}
    escribir(arbol, "dominio/Otra.tsx", CAJA)
    assert vp.actualizar_baseline(arbol) == 1  # subió: no se deja
    assert json.loads(ruta.read_text(encoding="utf-8")) == {"dominio/Caja.tsx": 1}
    (arbol / "interfaz" / "src" / "dominio" / "Otra.tsx").unlink()
    (arbol / "interfaz" / "src" / "dominio" / "Caja.tsx").write_text("export const C = 1;\n", encoding="utf-8")
    assert vp.actualizar_baseline(arbol) == 0  # bajó: se acepta
    assert json.loads(ruta.read_text(encoding="utf-8")) == {}
    capsys.readouterr()


def test_v11_tamanos_y_pesos(arbol):
    escribir(arbol, "ui/Malo.tsx", 'export const M = "text-[15px] font-bold text-[13px] font-semibold";\n')
    errores = [e for e in vp.validar(arbol)[0] if e.startswith("V11")]
    assert len(errores) == 2


def test_v12_densidad_incompleta(arbol):
    editar(arbol, "estilos/tokens.css", "  --alto-fila-lista: 48px;\n", "")
    assert any(e.startswith("V12") and "--alto-fila-lista" in e for e in vp.validar(arbol)[0])


def test_v12_la_compacta_no_baja_de_32(arbol):
    editar(arbol, "estilos/tokens.css", "--alto-fila: 32px;", "--alto-fila: 28px;")
    assert any(e.startswith("V12") for e in vp.validar(arbol)[0])


def test_cada_regla_tiene_una_prueba_que_la_rompe():
    # guardia: si se agrega una regla V13 sin prueba, esta lista se queda corta
    fuente = Path(__file__).read_text(encoding="utf-8")
    for n in range(1, 13):
        assert f"test_v{n}_" in fuente, f"falta una prueba que rompa V{n}"


def test_la_linea_de_comandos_devuelve_0_y_1(arbol, capsys):
    assert vp.principal(["--raiz", str(arbol)]) == 0
    editar(arbol, "estilos/tokens.css", "--hover: var(--gris-4);", "--hover: var(--gris-2);")
    assert vp.principal(["--raiz", str(arbol)]) == 1
    capsys.readouterr()
