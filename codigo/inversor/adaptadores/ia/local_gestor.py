"""Detección de hardware (GPU NVIDIA / CPU + RAM), Ollama en disco/PATH, Top 3 adaptativo e instalación 1-clic."""

from __future__ import annotations

import ctypes
import json
import logging
import os
import platform
import re
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx2

from inversor.adaptadores.ia.proveedores.comun import validar_url_local

log = logging.getLogger("inversor.ia")

URL_DESCARGA_OLLAMA = "https://ollama.com/download/windows"
URL_INSTALADOR_OLLAMA_WIN = "https://ollama.com/download/OllamaSetup.exe"
_RE_MODELO_LOCAL = re.compile(r"^[a-zA-Z0-9._-]+(?::[a-zA-Z0-9._-]+)?$")
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class OllamaNoInstaladoError(RuntimeError):
    """Indica que no se encontró Ollama corriendo ni instalado en el equipo."""


@dataclass(frozen=True, slots=True)
class ModeloLocalRecomendado:
    """Modelo gratuito recomendado de código abierto para correr localmente con Ollama."""

    id: str
    nombre: str
    orden: int
    tamano_gb: float
    contexto_tokens: int
    vram_min_mb: int
    licencia: str
    descripcion: str
    perfil: str = "gpu_alta"
    ram_min_gb: int = 12


CATALOGO_LOCAL_GPU_ALTA: tuple[ModeloLocalRecomendado, ...] = (
    ModeloLocalRecomendado(
        id="qwen3:14b",
        nombre="Qwen 3 14B",
        orden=1,
        tamano_gb=9.3,
        contexto_tokens=40960,
        vram_min_mb=10240,
        licencia="Apache 2.0",
        descripcion="Mejor equilibrio para Inversor: excelente español, JSON estricto y análisis económico.",
        perfil="gpu_alta",
        ram_min_gb=16,
    ),
    ModeloLocalRecomendado(
        id="gemma3:12b",
        nombre="Gemma 3 12B",
        orden=2,
        tamano_gb=8.1,
        contexto_tokens=131072,
        vram_min_mb=9216,
        licencia="Gemma Open Weights",
        descripcion="Muy rápido, contexto de 128K y gran precisión leyendo noticias en español.",
        perfil="gpu_alta",
        ram_min_gb=16,
    ),
    ModeloLocalRecomendado(
        id="deepseek-r1:14b",
        nombre="DeepSeek-R1 14B",
        orden=3,
        tamano_gb=9.0,
        contexto_tokens=131072,
        vram_min_mb=10240,
        licencia="MIT",
        descripcion="Especializado en razonamiento macroeconómico paso a paso.",
        perfil="gpu_alta",
        ram_min_gb=16,
    ),
)

CATALOGO_LOCAL_GPU_MEDIA: tuple[ModeloLocalRecomendado, ...] = (
    ModeloLocalRecomendado(
        id="qwen3:8b",
        nombre="Qwen 3 8B",
        orden=1,
        tamano_gb=5.2,
        contexto_tokens=40960,
        vram_min_mb=6144,
        licencia="Apache 2.0",
        descripcion="Excelente español y JSON estricto para placas de 6–8 GB de VRAM.",
        perfil="gpu_media",
        ram_min_gb=12,
    ),
    ModeloLocalRecomendado(
        id="gemma3:4b",
        nombre="Gemma 3 4B",
        orden=2,
        tamano_gb=3.3,
        contexto_tokens=131072,
        vram_min_mb=4096,
        licencia="Gemma Open Weights",
        descripcion="Muy ágil para leer noticias y resúmenes con baja VRAM.",
        perfil="gpu_media",
        ram_min_gb=8,
    ),
    ModeloLocalRecomendado(
        id="deepseek-r1:8b",
        nombre="DeepSeek-R1 8B",
        orden=3,
        tamano_gb=4.9,
        contexto_tokens=131072,
        vram_min_mb=6144,
        licencia="MIT",
        descripcion="Razonamiento macroeconómico optimizado para GPU media.",
        perfil="gpu_media",
        ram_min_gb=12,
    ),
)

CATALOGO_LOCAL_CPU: tuple[ModeloLocalRecomendado, ...] = (
    ModeloLocalRecomendado(
        id="qwen3:8b",
        nombre="Qwen 3 8B",
        orden=1,
        tamano_gb=5.2,
        contexto_tokens=40960,
        vram_min_mb=0,
        licencia="Apache 2.0",
        descripcion="Mejor calidad en español y JSON estricto para notebooks i7 con 16 GB de RAM sin GPU.",
        perfil="cpu_estandar",
        ram_min_gb=12,
    ),
    ModeloLocalRecomendado(
        id="gemma3:4b",
        nombre="Gemma 3 4B",
        orden=2,
        tamano_gb=3.3,
        contexto_tokens=131072,
        vram_min_mb=0,
        licencia="Gemma Open Weights",
        descripcion="Muy rápido en CPU y liviano de RAM, ideal para uso fluido diario.",
        perfil="cpu_estandar",
        ram_min_gb=8,
    ),
    ModeloLocalRecomendado(
        id="qwen3:4b",
        nombre="Qwen 3 4B",
        orden=3,
        tamano_gb=2.6,
        contexto_tokens=40960,
        vram_min_mb=0,
        licencia="Apache 2.0",
        descripcion="Ultraliviano: menor uso de memoria para correr análisis en segundo plano sin lentitud.",
        perfil="cpu_estandar",
        ram_min_gb=6,
    ),
)

CATALOGO_LOCAL_TOP3: tuple[ModeloLocalRecomendado, ...] = CATALOGO_LOCAL_GPU_ALTA


def _unir_catalogos() -> tuple[ModeloLocalRecomendado, ...]:
    vistos: set[str] = set()
    salida: list[ModeloLocalRecomendado] = []
    for item in (*CATALOGO_LOCAL_GPU_ALTA, *CATALOGO_LOCAL_GPU_MEDIA, *CATALOGO_LOCAL_CPU):
        if item.id not in vistos:
            vistos.add(item.id)
            salida.append(item)
    return tuple(salida)


CATALOGO_LOCAL_COMPLETO: tuple[ModeloLocalRecomendado, ...] = _unir_catalogos()


def validar_nombre_modelo_local(modelo: str) -> str:
    """Valida nombre `nombre[:etiqueta]` sin espacios ni inyección de parámetros."""
    limpio = str(modelo or "").strip()
    if not limpio or len(limpio) > 120 or not _RE_MODELO_LOCAL.match(limpio):
        raise ValueError("Nombre de modelo local inválido (solo letras, números, '.', '_' o '-').")
    return limpio


def url_base_ollama_raiz(url_base: str | None) -> str:
    """Normaliza la URL loopback de Ollama quitando el sufijo `/v1`."""
    segura = validar_url_local(url_base or "http://127.0.0.1:11434/v1")
    sin_barra = segura.rstrip("/")
    if sin_barra.endswith("/v1"):
        sin_barra = sin_barra[:-3]
    return sin_barra.rstrip("/")


def _canon_modelo(nombre: str | None) -> str:
    txt = str(nombre or "").strip().lower()
    if txt.endswith(":latest"):
        txt = txt[:-7]
    return txt


def _coincide_modelo(a: str | None, b: str | None) -> bool:
    ca, cb = _canon_modelo(a), _canon_modelo(b)
    return bool(ca and cb and ca == cb)


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_uint32),
        ("dwMemoryLoad", ctypes.c_uint32),
        ("ullTotalPhys", ctypes.c_uint64),
        ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64),
        ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64),
        ("ullAvailVirtual", ctypes.c_uint64),
        ("sullAvailExtendedVirtual", ctypes.c_uint64),
    ]


def detectar_equipo() -> dict[str, Any]:
    """Detecta núcleos de CPU y RAM física total del equipo sin dependencias externas."""
    cpu_nucleos = os.cpu_count()
    ram_total_gb: float | None = None
    if platform.system() == "Windows":
        try:
            mem = _MemoryStatusEx()
            mem.dwLength = ctypes.sizeof(_MemoryStatusEx)
            windll = getattr(ctypes, "windll", None)
            if windll is not None and windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
                ram_total_gb = round(mem.ullTotalPhys / (1024**3), 1)
        except Exception:
            ram_total_gb = None
    return {
        "ram_total_gb": ram_total_gb,
        "cpu_nucleos": cpu_nucleos,
    }


def detectar_gpu_nvidia() -> dict[str, Any]:
    """Consulta `nvidia-smi` (sin ventana) para detectar GPU NVIDIA y VRAM disponible en MiB."""
    sin_gpu = {
        "tiene_nvidia": False,
        "nombre": None,
        "vram_mb": None,
        "driver": None,
        "usar_gpu_recomendado": False,
    }
    exe = shutil.which("nvidia-smi")
    if not exe:
        return sin_gpu
    try:
        proc = subprocess.run(
            [exe, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=3.0,
            check=False,
            creationflags=_CREATE_NO_WINDOW,
        )
    except Exception:
        return sin_gpu
    if proc.returncode != 0 or not proc.stdout.strip():
        return sin_gpu

    primera = proc.stdout.strip().splitlines()[0]
    partes = [p.strip() for p in primera.split(",")]
    if not partes or not partes[0]:
        return sin_gpu
    vram_mb: int | None = None
    if len(partes) >= 2:
        try:
            vram_mb = int(float(partes[1]))
        except ValueError:
            vram_mb = None
    driver = partes[2] if len(partes) >= 3 and partes[2] else None
    return {
        "tiene_nvidia": True,
        "nombre": partes[0],
        "vram_mb": vram_mb,
        "driver": driver,
        "usar_gpu_recomendado": True,
    }


def clasificar_perfil_hardware(
    gpu: dict[str, Any],
    equipo: dict[str, Any],
) -> tuple[str, str, int, tuple[ModeloLocalRecomendado, ...]]:
    """Clasifica el equipo en `gpu_alta`, `gpu_media` o `cpu_estandar` y elige su Top 3."""
    ram_gb = equipo.get("ram_total_gb")
    cpu_n = equipo.get("cpu_nucleos")
    tiene_gpu = bool(gpu.get("tiene_nvidia"))
    vram_mb = gpu.get("vram_mb")

    if tiene_gpu and (vram_mb is None or int(vram_mb) >= 10240):
        etiqueta = f"GPU NVIDIA {round(int(vram_mb) / 1024)} GB VRAM" if vram_mb else "GPU NVIDIA (modelos 12B–14B)"
        return "gpu_alta", etiqueta, 16384, CATALOGO_LOCAL_GPU_ALTA

    if tiene_gpu and int(vram_mb or 0) >= 5500:
        etiqueta = f"GPU NVIDIA media ({round(int(vram_mb) / 1024)} GB VRAM)"
        return "gpu_media", etiqueta, 12288, CATALOGO_LOCAL_GPU_MEDIA

    partes_cpu = []
    if cpu_n:
        partes_cpu.append(f"{int(cpu_n)} hilos CPU")
    if ram_gb:
        partes_cpu.append(f"{int(round(float(ram_gb)))} GB RAM")
    sufijo = " · ".join(partes_cpu) if partes_cpu else "sin GPU dedicada"
    etiqueta = f"Modo CPU ({sufijo})"

    if ram_gb is not None and float(ram_gb) < 10.0:
        # Notebook de 8 GB RAM: priorizar modelos 4B primero para evitar swaps
        reordenado = tuple(
            ModeloLocalRecomendado(
                id=m.id,
                nombre=m.nombre,
                orden=idx,
                tamano_gb=m.tamano_gb,
                contexto_tokens=m.contexto_tokens,
                vram_min_mb=m.vram_min_mb,
                licencia=m.licencia,
                descripcion=m.descripcion,
                perfil=m.perfil,
                ram_min_gb=m.ram_min_gb,
            )
            for idx, m in enumerate(
                sorted(CATALOGO_LOCAL_CPU, key=lambda x: x.tamano_gb),
                start=1,
            )
        )
        return "cpu_estandar", etiqueta, 8192, reordenado

    return "cpu_estandar", etiqueta, 8192, CATALOGO_LOCAL_CPU


def buscar_binario_ollama() -> str | None:
    """Busca el ejecutable `ollama` en PATH y rutas estándar de Windows."""
    en_path = shutil.which("ollama")
    if en_path:
        return en_path
    candidatos: list[Path] = []
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        candidatos.append(Path(local_app) / "Programs" / "Ollama" / "ollama.exe")
    prog_files = os.environ.get("ProgramFiles")
    if prog_files:
        candidatos.append(Path(prog_files) / "Ollama" / "ollama.exe")
    for cand in candidatos:
        if cand.is_file():
            return str(cand)
    return None


def carpeta_modelos_ollama() -> Path:
    """Carpeta local donde Ollama guarda los manifiestos y blobs de modelos."""
    env_dir = (os.environ.get("OLLAMA_MODELS") or "").strip()
    if env_dir:
        return Path(env_dir)
    return Path.home() / ".ollama" / "models"


def listar_modelos_en_disco(carpeta: Path | None = None) -> list[str]:
    """Inspecciona `<carpeta>/manifests/registry.ollama.ai/library/<modelo>/<tag>` sin levantar servidor."""
    base = carpeta or carpeta_modelos_ollama()
    lib_dir = base / "manifests" / "registry.ollama.ai" / "library"
    if not lib_dir.is_dir():
        return []
    encontrados: list[str] = []
    try:
        for mod_dir in sorted(lib_dir.iterdir()):
            if not mod_dir.is_dir():
                continue
            for tag_file in sorted(mod_dir.iterdir()):
                if tag_file.is_file():
                    encontrados.append(f"{mod_dir.name}:{tag_file.name}")
    except OSError:
        return []
    return encontrados


def consultar_ollama_tags(
    url_base: str | None,
    *,
    timeout_s: float = 1.5,
    transport: Any = None,
) -> tuple[bool, list[str]]:
    """Consulta `GET /api/tags` en Ollama loopback y devuelve `(corriendo, lista_modelos)`."""
    raiz = url_base_ollama_raiz(url_base)
    try:
        with httpx2.Client(timeout=timeout_s, transport=transport, trust_env=False) as cli:
            resp = cli.get(f"{raiz}/api/tags")
            if resp.status_code != 200:
                return False, []
            data = resp.json()
    except Exception:
        return False, []
    modelos: list[str] = []
    for item in data.get("models") or ():
        if isinstance(item, dict) and item.get("name"):
            modelos.append(str(item["name"]))
    return True, modelos


def asegurar_servidor_ollama(
    url_base: str | None,
    *,
    usar_gpu: bool = True,
    contexto_tokens: int = 16384,
    esperar_s: float = 8.0,
    transport: Any = None,
) -> tuple[bool, str | None]:
    """Si Ollama está instalado pero apagado, lo inicia en segundo plano con GPU/CPU y contexto configurado."""
    corriendo, _ = consultar_ollama_tags(url_base, transport=transport)
    binario = buscar_binario_ollama()
    if corriendo:
        return True, binario
    if not binario:
        return False, None

    env = dict(os.environ)
    env["OLLAMA_CONTEXT_LENGTH"] = str(max(2048, int(contexto_tokens)))
    if usar_gpu:
        env["OLLAMA_FLASH_ATTENTION"] = "1"
    else:
        env["CUDA_VISIBLE_DEVICES"] = ""

    try:
        subprocess.Popen(
            [binario, "serve"],
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=_CREATE_NO_WINDOW | getattr(subprocess, "DETACHED_PROCESS", 0),
        )
    except Exception as exc:
        log.warning("IA local: no se pudo iniciar `ollama serve`: %s", exc)
        return False, binario

    limite = time.monotonic() + max(0.5, float(esperar_s))
    while time.monotonic() < limite:
        ok, _ = consultar_ollama_tags(url_base, timeout_s=1.0, transport=transport)
        if ok:
            return True, binario
        time.sleep(0.25)
    return False, binario


def _mejor_modelo_recomendado(
    vram_mb: int | None,
    catalogo: Sequence[ModeloLocalRecomendado] | None = None,
) -> str:
    lista = tuple(catalogo) if catalogo else CATALOGO_LOCAL_TOP3
    if vram_mb is None or vram_mb <= 0:
        return lista[0].id
    for m in lista:
        if vram_mb >= m.vram_min_mb:
            return m.id
    return lista[-1].id


def evaluar_actualizacion_local(
    modelo_configurado: str | None,
    modelos_instalados: Sequence[str],
    vram_mb: int | None,
    catalogo_top3: Sequence[ModeloLocalRecomendado] | None = None,
) -> dict[str, Any]:
    """Evalúa si conviene usar el modelo actual o sugerir actualización gratuita para el hardware actual."""
    cat = tuple(catalogo_top3) if catalogo_top3 else CATALOGO_LOCAL_TOP3
    ids_cat = tuple(m.id for m in cat)
    mejor_sugerido = _mejor_modelo_recomendado(vram_mb, cat)
    if not modelos_instalados:
        return {
            "disponible": False,
            "modelo_actual": modelo_configurado,
            "modelo_sugerido": mejor_sugerido,
            "motivo": None,
        }

    top3_instalados = [m for m in ids_cat if any(_coincide_modelo(m, inst) for inst in modelos_instalados)]
    if top3_instalados:
        if modelo_configurado and any(_coincide_modelo(modelo_configurado, t) for t in top3_instalados):
            return {
                "disponible": False,
                "modelo_actual": modelo_configurado,
                "modelo_sugerido": None,
                "motivo": None,
            }
        if not modelo_configurado:
            return {
                "disponible": False,
                "modelo_actual": top3_instalados[0],
                "modelo_sugerido": None,
                "motivo": None,
            }

    actual_ref = modelo_configurado or str(modelos_instalados[0])
    return {
        "disponible": True,
        "modelo_actual": actual_ref,
        "modelo_sugerido": mejor_sugerido,
        "motivo": (
            f"Tenés instalado '{actual_ref}', pero está disponible '{mejor_sugerido}' gratis "
            "adaptado a tu equipo con mejor español y JSON estricto."
        ),
    }


def _serializar_catalogo(
    items: Sequence[ModeloLocalRecomendado],
    *,
    unificados: Sequence[str],
    gpu: dict[str, Any],
    ram_total_gb: float | None,
) -> list[dict[str, Any]]:
    vram_mb = gpu.get("vram_mb")
    salida: list[dict[str, Any]] = []
    for idx, item in enumerate(items, start=1):
        cabe_gpu = bool(gpu.get("tiene_nvidia") and (vram_mb is None or int(vram_mb) >= item.vram_min_mb))
        cabe_ram = True if ram_total_gb is None else float(ram_total_gb) >= float(item.ram_min_gb)
        instalado = any(_coincide_modelo(item.id, m) for m in unificados)
        salida.append(
            {
                "id": item.id,
                "nombre": item.nombre,
                "orden": idx,
                "tamano_gb": item.tamano_gb,
                "contexto_tokens": item.contexto_tokens,
                "vram_min_mb": item.vram_min_mb,
                "licencia": item.licencia,
                "descripcion": item.descripcion,
                "instalado": instalado,
                "cabe_en_gpu": cabe_gpu if item.vram_min_mb > 0 else cabe_ram,
                "perfil": item.perfil,
                "ram_min_gb": item.ram_min_gb,
            }
        )
    return salida


class GestorLocalIA:
    """Coordina perfilado GPU/CPU, auto-instalación de Ollama, descargas `/api/pull` y validación por corrida."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._descarga: dict[str, Any] = {
            "en_curso": False,
            "modelo": None,
            "estado": "inactivo",
            "etapa": "inactivo",
            "paso_actual": 0,
            "pasos_totales": 0,
            "porcentaje": 0,
            "bytes_descargados": 0,
            "bytes_totales": 0,
            "detalle": None,
            "error": None,
        }

    def estado_descarga(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._descarga)

    def _fijar_descarga(self, **campos: Any) -> None:
        with self._lock:
            self._descarga.update(campos)

    def estado(self, cfg_local: Any, *, transport: Any = None) -> dict[str, Any]:
        url_base = getattr(cfg_local, "url_base", None) or "http://127.0.0.1:11434/v1"
        modelo_cfg = getattr(cfg_local, "modelo_principal", None)
        usar_gpu_cfg = getattr(cfg_local, "usar_gpu", None)
        contexto_cfg = getattr(cfg_local, "contexto_tokens", None)

        gpu = detectar_gpu_nvidia()
        equipo = detectar_equipo()
        perfil_hw, etiqueta_perfil, contexto_rec, cat_top3 = clasificar_perfil_hardware(gpu, equipo)
        contexto_efectivo = int(contexto_cfg) if contexto_cfg else int(contexto_rec)

        binario = buscar_binario_ollama()
        carpeta = carpeta_modelos_ollama()
        corriendo, modelos_api = consultar_ollama_tags(url_base, transport=transport)
        modelos_disco = listar_modelos_en_disco(carpeta)

        unificados: list[str] = []
        vistos_canon: set[str] = set()
        for raw in [*modelos_api, *modelos_disco]:
            c = _canon_modelo(raw)
            if c and c not in vistos_canon:
                vistos_canon.add(c)
                unificados.append(raw)

        usar_gpu_ef = bool(gpu["usar_gpu_recomendado"]) if usar_gpu_cfg is None else bool(usar_gpu_cfg)
        recomendados = _serializar_catalogo(
            cat_top3,
            unificados=unificados,
            gpu=gpu,
            ram_total_gb=equipo.get("ram_total_gb"),
        )
        catalogo_completo = _serializar_catalogo(
            CATALOGO_LOCAL_COMPLETO,
            unificados=unificados,
            gpu=gpu,
            ram_total_gb=equipo.get("ram_total_gb"),
        )

        modelo_listo = bool(modelo_cfg and any(_coincide_modelo(modelo_cfg, m) for m in unificados))
        if not modelo_listo and unificados:
            top3_inst = next((r["id"] for r in recomendados if r["instalado"]), None)
            if top3_inst:
                modelo_listo = True

        actualizacion = evaluar_actualizacion_local(
            modelo_cfg,
            unificados,
            gpu.get("vram_mb"),
            catalogo_top3=cat_top3,
        )
        return {
            "ollama_instalado": bool(binario or corriendo),
            "ollama_corriendo": bool(corriendo),
            "ruta_ollama": binario,
            "carpeta_modelos": str(carpeta),
            "url_descarga_ollama": URL_DESCARGA_OLLAMA,
            "gpu": gpu,
            "perfil_hardware": perfil_hw,
            "etiqueta_perfil": etiqueta_perfil,
            "ram_total_gb": equipo.get("ram_total_gb"),
            "cpu_nucleos": equipo.get("cpu_nucleos"),
            "contexto_recomendado": contexto_rec,
            "usar_gpu_configurado": usar_gpu_ef,
            "contexto_tokens": contexto_efectivo,
            "modelo_configurado": modelo_cfg,
            "modelo_listo": modelo_listo,
            "modelos_instalados": unificados,
            "recomendados": recomendados,
            "catalogo_completo": catalogo_completo,
            "actualizacion": actualizacion,
            "descarga": self.estado_descarga(),
        }

    def _descargar_instalador_windows(
        self,
        destino: Path,
        *,
        paso_actual: int,
        pasos_totales: int,
        modelo_ok: str,
        transport_descarga: Any = None,
    ) -> None:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with (
            httpx2.Client(
                timeout=httpx2.Timeout(20.0, read=600.0),
                follow_redirects=True,
                transport=transport_descarga,
                trust_env=False,
            ) as cli,
            cli.stream("GET", URL_INSTALADOR_OLLAMA_WIN) as resp,
        ):
            if resp.status_code >= 400:
                raise RuntimeError(f"No pudimos bajar el instalador oficial de Ollama (HTTP {resp.status_code}).")
            tot = int(resp.headers.get("content-length") or 0)
            comp = 0
            primeros_bytes = b""
            with destino.open("wb") as fh:
                for chunk in resp.iter_bytes(chunk_size=131072):
                    if not chunk:
                        continue
                    if len(primeros_bytes) < 2:
                        primeros_bytes += chunk[: 2 - len(primeros_bytes)]
                    fh.write(chunk)
                    comp += len(chunk)
                    pct_etapa = round((comp / tot) * 25) if tot > 0 else 12
                    self._fijar_descarga(
                        en_curso=True,
                        modelo=modelo_ok,
                        estado="descargando",
                        etapa="descargando_ollama",
                        paso_actual=paso_actual,
                        pasos_totales=pasos_totales,
                        porcentaje=min(25, max(2, pct_etapa)),
                        bytes_descargados=comp,
                        bytes_totales=tot,
                        detalle="Descargando instalador oficial de Ollama...",
                        error=None,
                    )
            if not primeros_bytes.startswith(b"MZ"):
                raise RuntimeError("El archivo descargado no parece un instalador ejecutable válido de Windows.")

    def _instalar_ollama_silencioso(self, ruta_exe: Path) -> None:
        proc = subprocess.run(
            [str(ruta_exe), "/VERYSILENT", "/NORESTART"],
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
            creationflags=_CREATE_NO_WINDOW,
        )
        if proc.returncode != 0:
            detalle = (proc.stderr or proc.stdout or "").strip()[:160]
            raise RuntimeError(f"El instalador de Ollama terminó con código {proc.returncode}. {detalle}".strip())

    def preparar(
        self,
        modelo: str,
        *,
        cfg_local: Any,
        usar_gpu: bool = True,
        contexto_tokens: int | None = None,
        instalar_ollama_auto: bool = True,
        guardar_cb: Callable[[dict[str, Any]], None],
        auditar_cb: Callable[[str, dict[str, Any]], None] | None = None,
        transport: Any = None,
        transport_descarga: Any = None,
        instalador_fn: Callable[[Path], None] | None = None,
        sincrono_para_test: bool = False,
    ) -> dict[str, Any]:
        modelo_ok = validar_nombre_modelo_local(modelo)
        url_base = getattr(cfg_local, "url_base", None) or "http://127.0.0.1:11434/v1"
        raiz = url_base_ollama_raiz(url_base)

        est_prev = self.estado(cfg_local, transport=transport)
        ctx_efectivo = int(contexto_tokens or est_prev["contexto_recomendado"] or 16384)
        gpu_efectivo = bool(usar_gpu and est_prev["gpu"]["tiene_nvidia"])
        ya_instalado_modelo = any(_coincide_modelo(modelo_ok, m) for m in est_prev["modelos_instalados"])
        falta_ollama = not est_prev["ollama_instalado"]

        if falta_ollama and not instalar_ollama_auto:
            raise OllamaNoInstaladoError(
                "Ollama no está instalado o no responde en 127.0.0.1:11434. "
                f"Instalalo desde {URL_DESCARGA_OLLAMA} y volvé a comprobar."
            )

        if not falta_ollama and not est_prev["ollama_corriendo"]:
            ok_srv, _bin = asegurar_servidor_ollama(
                url_base,
                usar_gpu=gpu_efectivo,
                contexto_tokens=ctx_efectivo,
                transport=transport,
            )
            if not ok_srv:
                if not instalar_ollama_auto:
                    raise OllamaNoInstaladoError(
                        "Ollama no está instalado o no responde en 127.0.0.1:11434. "
                        f"Instalalo desde {URL_DESCARGA_OLLAMA} y volvé a comprobar."
                    )
                falta_ollama = True

        if not falta_ollama and ya_instalado_modelo:
            guardar_cb(
                {
                    "activo": True,
                    "nivel": "local",
                    "modelo_principal": modelo_ok,
                    "url_base": f"{raiz}/v1",
                    "usar_gpu": gpu_efectivo,
                    "contexto_tokens": ctx_efectivo,
                }
            )
            if auditar_cb is not None:
                auditar_cb(
                    "ia.local_modelo_activado",
                    {"modelo": modelo_ok, "usar_gpu": gpu_efectivo, "contexto_tokens": ctx_efectivo},
                )
            self._fijar_descarga(
                en_curso=False,
                modelo=modelo_ok,
                estado="listo",
                etapa="listo",
                paso_actual=1,
                pasos_totales=1,
                porcentaje=100,
                bytes_descargados=0,
                bytes_totales=0,
                detalle=f"{modelo_ok} ya está instalado y quedó configurado.",
                error=None,
            )
            return self.estado(
                type(
                    "_CfgTmp",
                    (),
                    {
                        "url_base": f"{raiz}/v1",
                        "modelo_principal": modelo_ok,
                        "usar_gpu": gpu_efectivo,
                        "contexto_tokens": ctx_efectivo,
                    },
                )(),
                transport=transport,
            )

        pasos_totales = 4 if falta_ollama else 2
        etapa_inicial = "descargando_ollama" if falta_ollama else "descargando_modelo"
        detalle_inicial = (
            "Descargando instalador oficial de Ollama..."
            if falta_ollama
            else f"Iniciando descarga de {modelo_ok} en Ollama..."
        )

        with self._lock:
            if self._descarga["en_curso"]:
                return self.estado(cfg_local, transport=transport)
            self._descarga.update(
                {
                    "en_curso": True,
                    "modelo": modelo_ok,
                    "estado": "descargando",
                    "etapa": etapa_inicial,
                    "paso_actual": 1,
                    "pasos_totales": pasos_totales,
                    "porcentaje": 2,
                    "bytes_descargados": 0,
                    "bytes_totales": 0,
                    "detalle": detalle_inicial,
                    "error": None,
                }
            )

        def _worker_pull() -> None:
            tmp_setup: Path | None = None
            try:
                base_pct_pull = 0
                span_pct_pull = 98
                paso_pull = 1

                if falta_ollama:
                    tmp_setup = Path(tempfile.gettempdir()) / f"inversor_ollama_setup_{os.getpid()}.exe"
                    self._descargar_instalador_windows(
                        tmp_setup,
                        paso_actual=1,
                        pasos_totales=4,
                        modelo_ok=modelo_ok,
                        transport_descarga=transport_descarga,
                    )

                    self._fijar_descarga(
                        en_curso=True,
                        modelo=modelo_ok,
                        estado="descargando",
                        etapa="instalando_ollama",
                        paso_actual=2,
                        pasos_totales=4,
                        porcentaje=30,
                        bytes_descargados=0,
                        bytes_totales=0,
                        detalle="Instalando Ollama en tu usuario (sin cambiar tu sistema)...",
                        error=None,
                    )
                    if instalador_fn is not None:
                        instalador_fn(tmp_setup)
                    else:
                        self._instalar_ollama_silencioso(tmp_setup)

                    self._fijar_descarga(
                        en_curso=True,
                        modelo=modelo_ok,
                        estado="descargando",
                        etapa="iniciando_ollama",
                        paso_actual=3,
                        pasos_totales=4,
                        porcentaje=42,
                        detalle="Iniciando servicio local de Ollama...",
                        error=None,
                    )
                    ok_srv, _bin = asegurar_servidor_ollama(
                        url_base,
                        usar_gpu=gpu_efectivo,
                        contexto_tokens=ctx_efectivo,
                        esperar_s=20.0,
                        transport=transport,
                    )
                    if not ok_srv:
                        raise RuntimeError(
                            "Ollama se instaló pero todavía no respondió en 127.0.0.1:11434. "
                            "Probá volver a comprobar en unos segundos."
                        )
                    base_pct_pull = 45
                    span_pct_pull = 53
                    paso_pull = 4

                # Revalidar si el modelo ya quedó en disco antes de bajarlo
                _corr, mods_api = consultar_ollama_tags(url_base, transport=transport)
                ya_en_ollama = any(_coincide_modelo(modelo_ok, m) for m in mods_api)

                if not ya_en_ollama:
                    self._fijar_descarga(
                        en_curso=True,
                        modelo=modelo_ok,
                        estado="descargando",
                        etapa="descargando_modelo",
                        paso_actual=paso_pull,
                        pasos_totales=pasos_totales,
                        porcentaje=max(base_pct_pull, 5),
                        bytes_descargados=0,
                        bytes_totales=0,
                        detalle=f"Descargando modelo {modelo_ok}...",
                        error=None,
                    )
                    with (
                        httpx2.Client(
                            timeout=httpx2.Timeout(10.0, read=1800.0), transport=transport, trust_env=False
                        ) as cli,
                        cli.stream("POST", f"{raiz}/api/pull", json={"name": modelo_ok, "stream": True}) as resp,
                    ):
                        if resp.status_code >= 400:
                            cuerpo = resp.read().decode("utf-8", errors="replace")[:200]
                            raise RuntimeError(f"Ollama rechazó la descarga ({resp.status_code}): {cuerpo}")
                        for linea in resp.iter_lines():
                            if not linea:
                                continue
                            try:
                                ev = json.loads(linea)
                            except ValueError:
                                continue
                            if ev.get("error"):
                                raise RuntimeError(str(ev["error"]))
                            tot = int(ev.get("total") or 0)
                            comp = int(ev.get("completed") or 0)
                            st = str(ev.get("status") or "descargando modelo")
                            frac = (comp / tot) if tot > 0 else 0.0
                            pct = (
                                base_pct_pull + int(round(frac * span_pct_pull))
                                if tot > 0
                                else self.estado_descarga()["porcentaje"]
                            )
                            self._fijar_descarga(
                                en_curso=True,
                                modelo=modelo_ok,
                                estado="descargando",
                                etapa="descargando_modelo",
                                paso_actual=paso_pull,
                                pasos_totales=pasos_totales,
                                porcentaje=min(98, max(base_pct_pull, pct)),
                                bytes_descargados=comp,
                                bytes_totales=tot,
                                detalle=st,
                                error=None,
                            )

                self._fijar_descarga(
                    en_curso=True,
                    modelo=modelo_ok,
                    estado="descargando",
                    etapa="configurando",
                    paso_actual=pasos_totales,
                    pasos_totales=pasos_totales,
                    porcentaje=99,
                    detalle=f"Activando {modelo_ok} ({'GPU NVIDIA' if gpu_efectivo else 'Modo CPU'})...",
                    error=None,
                )
                guardar_cb(
                    {
                        "activo": True,
                        "nivel": "local",
                        "modelo_principal": modelo_ok,
                        "url_base": f"{raiz}/v1",
                        "usar_gpu": gpu_efectivo,
                        "contexto_tokens": ctx_efectivo,
                    }
                )
                if auditar_cb is not None:
                    auditar_cb(
                        "ia.local_modelo_preparado",
                        {"modelo": modelo_ok, "usar_gpu": gpu_efectivo, "contexto_tokens": ctx_efectivo},
                    )
                self._fijar_descarga(
                    en_curso=False,
                    modelo=modelo_ok,
                    estado="listo",
                    etapa="listo",
                    paso_actual=pasos_totales,
                    pasos_totales=pasos_totales,
                    porcentaje=100,
                    detalle=f"{modelo_ok} listo y configurado ({'GPU NVIDIA' if gpu_efectivo else 'Modo CPU'}).",
                    error=None,
                )
            except Exception as exc:
                msg = str(exc)[:240]
                log.warning("IA local: falló preparación de %s: %s", modelo_ok, msg)
                self._fijar_descarga(
                    en_curso=False,
                    modelo=modelo_ok,
                    estado="error",
                    etapa="error",
                    detalle="No se pudo completar la instalación automática.",
                    error=msg,
                )
            finally:
                if tmp_setup is not None and tmp_setup.exists():
                    try:
                        tmp_setup.unlink()
                    except OSError:
                        pass

        if sincrono_para_test:
            _worker_pull()
        else:
            threading.Thread(target=_worker_pull, daemon=True, name=f"inv-ollama-pull-{modelo_ok}").start()

        return self.estado(cfg_local, transport=transport)

    def asegurar_modelo_para_corrida(
        self,
        cfg_local: Any,
        *,
        guardar_cb: Callable[[dict[str, Any]], None] | None = None,
        transport: Any = None,
    ) -> str | None:
        """Antes de correr con `local`, levanta Ollama si está instalado y valida el modelo instalado."""
        est = self.estado(cfg_local, transport=transport)
        if not est["ollama_instalado"]:
            return getattr(cfg_local, "modelo_principal", None)

        if not est["ollama_corriendo"]:
            asegurar_servidor_ollama(
                getattr(cfg_local, "url_base", None),
                usar_gpu=bool(est["usar_gpu_configurado"]),
                contexto_tokens=int(est["contexto_tokens"]),
                transport=transport,
            )
            est = self.estado(cfg_local, transport=transport)

        instalados = est["modelos_instalados"]
        if not instalados:
            return getattr(cfg_local, "modelo_principal", None)

        modelo_cfg = getattr(cfg_local, "modelo_principal", None)
        if modelo_cfg and any(_coincide_modelo(modelo_cfg, m) for m in instalados):
            if est["actualizacion"]["disponible"] and est["actualizacion"]["modelo_sugerido"]:
                log.info(
                    "IA local: se usará '%s' ya instalado (actualización opcional disponible: %s)",
                    modelo_cfg,
                    est["actualizacion"]["modelo_sugerido"],
                )
            else:
                log.info("IA local: modelo '%s' validado y listo en equipo.", modelo_cfg)
            return modelo_cfg

        elegido = next((r["id"] for r in est["recomendados"] if r["instalado"]), instalados[0])
        if hasattr(cfg_local, "modelo_principal"):
            cfg_local.modelo_principal = elegido
        if guardar_cb is not None:
            try:
                guardar_cb(
                    {
                        "activo": True,
                        "nivel": "local",
                        "modelo_principal": elegido,
                        "url_base": getattr(cfg_local, "url_base", None) or "http://127.0.0.1:11434/v1",
                        "usar_gpu": bool(est["usar_gpu_configurado"]),
                        "contexto_tokens": int(est["contexto_tokens"]),
                    }
                )
            except Exception as exc:
                log.warning("IA local: no se pudo persistir modelo auto-seleccionado (%s): %s", elegido, exc)
        log.info("IA local: seleccionado automáticamente modelo ya instalado '%s'.", elegido)
        return elegido


GESTOR_LOCAL = GestorLocalIA()
