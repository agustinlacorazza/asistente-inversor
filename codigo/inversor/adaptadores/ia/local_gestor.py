"""Detección de hardware GPU NVIDIA, Ollama en disco/PATH, Top 3 gratuito y descarga automática."""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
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


CATALOGO_LOCAL_TOP3: tuple[ModeloLocalRecomendado, ...] = (
    ModeloLocalRecomendado(
        id="qwen3:14b",
        nombre="Qwen 3 14B",
        orden=1,
        tamano_gb=9.3,
        contexto_tokens=40960,
        vram_min_mb=10240,
        licencia="Apache 2.0",
        descripcion="Mejor equilibrio para Inversor: excelente español, JSON estricto y análisis económico.",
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
    ),
)
_TOP3_IDS = tuple(m.id for m in CATALOGO_LOCAL_TOP3)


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
    """Si Ollama está instalado pero apagado, lo inicia en segundo plano con GPU/CPU y contexto >= 16K."""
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


def _mejor_modelo_recomendado(vram_mb: int | None) -> str:
    if vram_mb is None:
        return CATALOGO_LOCAL_TOP3[0].id
    for m in CATALOGO_LOCAL_TOP3:
        if vram_mb >= m.vram_min_mb:
            return m.id
    return "gemma3:12b"


def evaluar_actualizacion_local(
    modelo_configurado: str | None,
    modelos_instalados: Sequence[str],
    vram_mb: int | None,
) -> dict[str, Any]:
    """Evalúa si conviene usar el modelo actual o sugerir actualización gratuita a una generación superior."""
    mejor_sugerido = _mejor_modelo_recomendado(vram_mb)
    if not modelos_instalados:
        return {
            "disponible": False,
            "modelo_actual": modelo_configurado,
            "modelo_sugerido": mejor_sugerido,
            "motivo": None,
        }

    top3_instalados = [m for m in _TOP3_IDS if any(_coincide_modelo(m, inst) for inst in modelos_instalados)]
    if top3_instalados:
        if modelo_configurado and any(_coincide_modelo(modelo_configurado, t) for t in top3_instalados):
            return {
                "disponible": False,
                "modelo_actual": modelo_configurado,
                "modelo_sugerido": None,
                "motivo": None,
            }
        # Si hay otro modelo del Top 3 instalado y ninguno explícito configurado, usarlo directo
        if not modelo_configurado:
            return {
                "disponible": False,
                "modelo_actual": top3_instalados[0],
                "modelo_sugerido": None,
                "motivo": None,
            }

    actual_ref = modelo_configurado or str(modelos_instalados[0])
    # Si hay un modelo anterior instalado (p. ej. llama3:8b, qwen2.5:7b, mistral:7b)
    return {
        "disponible": True,
        "modelo_actual": actual_ref,
        "modelo_sugerido": mejor_sugerido,
        "motivo": (
            f"Tenés instalado '{actual_ref}', pero está disponible '{mejor_sugerido}' gratis "
            "con mejor español, razonamiento económico y JSON estricto."
        ),
    }


class GestorLocalIA:
    """Coordina estado de GPU, modelos instalados, descargas streaming vía `/api/pull` y validación por corrida."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._descarga: dict[str, Any] = {
            "en_curso": False,
            "modelo": None,
            "estado": "inactivo",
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
        contexto_cfg = int(getattr(cfg_local, "contexto_tokens", None) or 16384)

        gpu = detectar_gpu_nvidia()
        binario = buscar_binario_ollama()
        carpeta = carpeta_modelos_ollama()
        corriendo, modelos_api = consultar_ollama_tags(url_base, transport=transport)
        modelos_disco = listar_modelos_en_disco(carpeta)

        # Unificar manteniendo orden y sin duplicar canon
        unificados: list[str] = []
        vistos_canon: set[str] = set()
        for raw in [*modelos_api, *modelos_disco]:
            c = _canon_modelo(raw)
            if c and c not in vistos_canon:
                vistos_canon.add(c)
                unificados.append(raw)

        usar_gpu_ef = bool(gpu["usar_gpu_recomendado"]) if usar_gpu_cfg is None else bool(usar_gpu_cfg)
        recomendados: list[dict[str, Any]] = []
        for item in CATALOGO_LOCAL_TOP3:
            vram_mb = gpu.get("vram_mb")
            cabe = bool(gpu["tiene_nvidia"] and (vram_mb is None or int(vram_mb) >= item.vram_min_mb))
            instalado = any(_coincide_modelo(item.id, m) for m in unificados)
            recomendados.append(
                {
                    "id": item.id,
                    "nombre": item.nombre,
                    "orden": item.orden,
                    "tamano_gb": item.tamano_gb,
                    "contexto_tokens": item.contexto_tokens,
                    "vram_min_mb": item.vram_min_mb,
                    "licencia": item.licencia,
                    "descripcion": item.descripcion,
                    "instalado": instalado,
                    "cabe_en_gpu": cabe,
                }
            )

        modelo_listo = bool(modelo_cfg and any(_coincide_modelo(modelo_cfg, m) for m in unificados))
        if not modelo_listo and unificados:
            # Si hay un modelo Top 3 instalado aunque todavía no esté guardado en modelo_principal
            top3_inst = next((r["id"] for r in recomendados if r["instalado"]), None)
            if top3_inst:
                modelo_listo = True

        actualizacion = evaluar_actualizacion_local(modelo_cfg, unificados, gpu.get("vram_mb"))
        return {
            "ollama_instalado": bool(binario or corriendo),
            "ollama_corriendo": bool(corriendo),
            "ruta_ollama": binario,
            "carpeta_modelos": str(carpeta),
            "url_descarga_ollama": URL_DESCARGA_OLLAMA,
            "gpu": gpu,
            "usar_gpu_configurado": usar_gpu_ef,
            "contexto_tokens": contexto_cfg,
            "modelo_configurado": modelo_cfg,
            "modelo_listo": modelo_listo,
            "modelos_instalados": unificados,
            "recomendados": recomendados,
            "actualizacion": actualizacion,
            "descarga": self.estado_descarga(),
        }

    def preparar(
        self,
        modelo: str,
        *,
        cfg_local: Any,
        usar_gpu: bool = True,
        contexto_tokens: int = 16384,
        guardar_cb: Callable[[dict[str, Any]], None],
        auditar_cb: Callable[[str, dict[str, Any]], None] | None = None,
        transport: Any = None,
        sincrono_para_test: bool = False,
    ) -> dict[str, Any]:
        modelo_ok = validar_nombre_modelo_local(modelo)
        url_base = getattr(cfg_local, "url_base", None) or "http://127.0.0.1:11434/v1"
        raiz = url_base_ollama_raiz(url_base)

        est_prev = self.estado(cfg_local, transport=transport)
        ya_instalado = any(_coincide_modelo(modelo_ok, m) for m in est_prev["modelos_instalados"])

        if not est_prev["ollama_corriendo"]:
            ok_srv, _bin = asegurar_servidor_ollama(
                url_base,
                usar_gpu=usar_gpu,
                contexto_tokens=contexto_tokens,
                transport=transport,
            )
            if not ok_srv:
                raise OllamaNoInstaladoError(
                    "Ollama no está instalado o no responde en 127.0.0.1:11434. "
                    f"Instalalo desde {URL_DESCARGA_OLLAMA} y volvé a comprobar."
                )

        if ya_instalado:
            guardar_cb(
                {
                    "activo": True,
                    "nivel": "local",
                    "modelo_principal": modelo_ok,
                    "url_base": f"{raiz}/v1",
                    "usar_gpu": bool(usar_gpu),
                    "contexto_tokens": int(contexto_tokens),
                }
            )
            if auditar_cb is not None:
                auditar_cb(
                    "ia.local_modelo_activado",
                    {"modelo": modelo_ok, "usar_gpu": bool(usar_gpu), "contexto_tokens": int(contexto_tokens)},
                )
            self._fijar_descarga(
                en_curso=False,
                modelo=modelo_ok,
                estado="listo",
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
                        "usar_gpu": usar_gpu,
                        "contexto_tokens": contexto_tokens,
                    },
                )(),
                transport=transport,
            )

        with self._lock:
            if self._descarga["en_curso"]:
                return self.estado(cfg_local, transport=transport)
            self._descarga.update(
                {
                    "en_curso": True,
                    "modelo": modelo_ok,
                    "estado": "descargando",
                    "porcentaje": 0,
                    "bytes_descargados": 0,
                    "bytes_totales": 0,
                    "detalle": f"Iniciando descarga de {modelo_ok} en Ollama...",
                    "error": None,
                }
            )

        def _worker_pull() -> None:
            try:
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
                        st = str(ev.get("status") or "descargando")
                        pct = int(round((comp / tot) * 100)) if tot > 0 else self.estado_descarga()["porcentaje"]
                        self._fijar_descarga(
                            en_curso=True,
                            modelo=modelo_ok,
                            estado="descargando",
                            porcentaje=min(99, max(0, pct)),
                            bytes_descargados=comp,
                            bytes_totales=tot,
                            detalle=st,
                            error=None,
                        )
                guardar_cb(
                    {
                        "activo": True,
                        "nivel": "local",
                        "modelo_principal": modelo_ok,
                        "url_base": f"{raiz}/v1",
                        "usar_gpu": bool(usar_gpu),
                        "contexto_tokens": int(contexto_tokens),
                    }
                )
                if auditar_cb is not None:
                    auditar_cb(
                        "ia.local_modelo_preparado",
                        {"modelo": modelo_ok, "usar_gpu": bool(usar_gpu), "contexto_tokens": int(contexto_tokens)},
                    )
                self._fijar_descarga(
                    en_curso=False,
                    modelo=modelo_ok,
                    estado="listo",
                    porcentaje=100,
                    detalle=f"{modelo_ok} descargado y configurado.",
                    error=None,
                )
            except Exception as exc:
                msg = str(exc)[:240]
                log.warning("IA local: falló preparación de %s: %s", modelo_ok, msg)
                self._fijar_descarga(
                    en_curso=False,
                    modelo=modelo_ok,
                    estado="error",
                    detalle="No se pudo descargar el modelo.",
                    error=msg,
                )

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

        # Si el configurado falta o no había ninguno, elegir el mejor Top 3 ya instalado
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
