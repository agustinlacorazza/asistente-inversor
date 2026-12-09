"""Almacenamiento cifrado de secretos en Windows (DPAPI + contraseña/PIN + recuperación por preguntas).

Solo usa biblioteca estándar (`ctypes` sobre `crypt32.dll`, `hashlib.pbkdf2_hmac`, `os.urandom`).
Esquema de doble sobre:
- Una llave aleatoria de 32 bytes (`llave_boveda`) cifra el diccionario de secretos con DPAPI.
- `sobre_clave`: `llave_boveda` cifrada con DPAPI + entropía PBKDF2 de la contraseña/PIN.
- `sobre_recuperacion`: `llave_boveda` cifrada con DPAPI + entropía PBKDF2 de 2 respuestas normalizadas.
- `preguntas`: los textos de las 2 preguntas cifrados con DPAPI para que no queden en texto plano en disco.
Ni la contraseña, ni las respuestas, ni los secretos se guardan en texto plano ni vuelven al navegador.
"""

import base64
import ctypes
import hashlib
import json
import os
import re
import sys
import threading
from ctypes import wintypes
from pathlib import Path

from inversor.nucleo import rutas

CRYPTPROTECT_UI_FORBIDDEN = 0x01
ENTROPIA_APP = b"inversor-secretos-v1"
PREFIJO_CLAVE = b"inversor:clave:"
PREFIJO_PREGUNTAS = b"inversor:preguntas:"
ITERACIONES = 310_000
MIN_CONTRASENA = 4
CANTIDAD_PREGUNTAS = 2


class ErrorSecretos(Exception):
    pass


class ClaveIncorrecta(ErrorSecretos):
    pass


class BovedaBloqueada(ErrorSecretos):
    pass


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _configurar_dpapi():
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    pblob = ctypes.POINTER(_DATA_BLOB)
    crypt32.CryptProtectData.argtypes = [
        pblob,
        wintypes.LPCWSTR,
        pblob,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        pblob,
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    crypt32.CryptUnprotectData.argtypes = [
        pblob,
        ctypes.POINTER(wintypes.LPWSTR),
        pblob,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        pblob,
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    return crypt32, kernel32


def _a_blob(datos):
    buf = ctypes.create_string_buffer(datos, len(datos))
    ptr = ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte))
    return _DATA_BLOB(len(datos), ptr), buf


def disponible():
    """Indica si este sistema operativo ofrece DPAPI para cifrar secretos en disco."""
    return sys.platform == "win32"


def proteger_dpapi(datos, entropia=None):
    """Cifra `datos` (bytes) atados al usuario actual de Windows y opcionalmente a `entropia`."""
    if not disponible():
        raise ErrorSecretos("El cifrado en disco (DPAPI) solo está disponible en Windows.")
    crypt32, kernel32 = _configurar_dpapi()
    entrada, _buf_in = _a_blob(datos)
    ent_blob, _buf_ent = _a_blob(entropia) if entropia is not None else (None, None)
    salida = _DATA_BLOB()
    ok = crypt32.CryptProtectData(
        ctypes.byref(entrada),
        "Inversor",
        ctypes.byref(ent_blob) if ent_blob is not None else None,
        None,
        None,
        CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(salida),
    )
    if not ok:
        raise ErrorSecretos("Windows no pudo cifrar los datos.")
    try:
        return ctypes.string_at(salida.pbData, salida.cbData)
    finally:
        if salida.pbData:
            kernel32.LocalFree(ctypes.cast(salida.pbData, ctypes.c_void_p))


def desproteger_dpapi(blob, entropia=None):
    """Descifra `blob` (bytes) con DPAPI de Windows. Falla con `ClaveIncorrecta` si no coincide."""
    if not disponible():
        raise ErrorSecretos("El cifrado en disco (DPAPI) solo está disponible en Windows.")
    crypt32, kernel32 = _configurar_dpapi()
    entrada, _buf_in = _a_blob(blob)
    ent_blob, _buf_ent = _a_blob(entropia) if entropia is not None else (None, None)
    salida = _DATA_BLOB()
    ok = crypt32.CryptUnprotectData(
        ctypes.byref(entrada),
        None,
        ctypes.byref(ent_blob) if ent_blob is not None else None,
        None,
        None,
        CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(salida),
    )
    if not ok:
        raise ClaveIncorrecta("No se pudieron descifrar las claves guardadas.")
    try:
        return ctypes.string_at(salida.pbData, salida.cbData)
    finally:
        if salida.pbData:
            kernel32.LocalFree(ctypes.cast(salida.pbData, ctypes.c_void_p))


def normalizar_respuesta(texto):
    """Uniforma mayúsculas y espacios para que una diferencia menor no bloquee la recuperación."""
    return re.sub(r"\s+", " ", texto.strip()).casefold()


def _b64(datos):
    return base64.b64encode(datos).decode("ascii")


def _desde_b64(texto):
    try:
        return base64.b64decode(texto.encode("ascii"), validate=True)
    except (ValueError, AttributeError) as e:
        raise ErrorSecretos("El archivo de claves guardadas está dañado.") from e


def _derivar(prefijo, texto, sal, iteraciones):
    return hashlib.pbkdf2_hmac("sha256", prefijo + texto.encode("utf-8"), sal, iteraciones, dklen=32)


def _validar_contrasena(contrasena):
    if not isinstance(contrasena, str) or len(contrasena.strip()) < MIN_CONTRASENA:
        raise ValueError(f"La contraseña o PIN tiene que tener al menos {MIN_CONTRASENA} caracteres.")
    return contrasena


def _validar_lista_textos(lista, nombre):
    if not isinstance(lista, (list, tuple)) or len(lista) != CANTIDAD_PREGUNTAS:
        raise ValueError(f"Se necesitan exactamente {CANTIDAD_PREGUNTAS} {nombre}.")
    limpios = []
    for item in lista:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"Completa las {CANTIDAD_PREGUNTAS} {nombre}.")
        limpios.append(item.strip())
    return limpios


def _combinar_respuestas(respuestas):
    limpias = _validar_lista_textos(respuestas, "respuestas")
    return "\0".join(normalizar_respuesta(r) for r in limpias)


def _escribir_atomico(ruta, objeto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    provisoria = ruta.with_suffix(".tmp")
    contenido = json.dumps(objeto, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    try:
        provisoria.write_bytes(contenido)
        provisoria.replace(ruta)
    except BaseException:
        provisoria.unlink(missing_ok=True)
        raise


class Boveda:
    """Bóveda de secretos cifrados en disco con estado en RAM por sesión."""

    def __init__(self, nombre="ia", carpeta=None, proteger=None, desproteger=None, iteraciones=ITERACIONES):
        self.nombre = nombre
        self._carpeta = Path(carpeta) if carpeta is not None else None
        self._proteger = proteger or proteger_dpapi
        self._desproteger = desproteger or desproteger_dpapi
        self._personalizado = proteger is not None or desproteger is not None
        self._iteraciones = iteraciones
        self._cerrojo = threading.Lock()
        self._llave = None
        self._datos = None
        self._ruta_abierta = None

    def _ruta(self):
        base = self._carpeta if self._carpeta is not None else (rutas.DATOS / "secretos")
        return base / f"{self.nombre}.bin"

    def _sincronizar_ruta(self):
        if self._ruta_abierta is not None and self._ruta_abierta != self._ruta():
            self._llave = None
            self._datos = None
            self._ruta_abierta = None

    def disponible(self):
        return True if self._personalizado else disponible()

    def existe(self):
        with self._cerrojo:
            return self._ruta().is_file()

    def desbloqueada(self):
        with self._cerrojo:
            self._sincronizar_ruta()
            return self._llave is not None and self._datos is not None

    def estado(self):
        with self._cerrojo:
            self._sincronizar_ruta()
            ruta = self._ruta()
            existe = ruta.is_file()
            tiene_rec = False
            if existe:
                try:
                    archivo = json.loads(ruta.read_text(encoding="utf-8"))
                    tiene_rec = isinstance(archivo, dict) and "sobre_recuperacion" in archivo and "preguntas" in archivo
                except (OSError, ValueError):
                    tiene_rec = False
            return {
                "existe": existe,
                "desbloqueada": self._llave is not None and self._datos is not None,
                "disponible": self.disponible(),
                "tiene_recuperacion": tiene_rec,
            }

    def _leer_archivo(self):
        ruta = self._ruta()
        if not ruta.is_file():
            raise ErrorSecretos("Todavía no hay claves guardadas.")
        try:
            objeto = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise ErrorSecretos("El archivo de claves guardadas está dañado.") from e
        if not isinstance(objeto, dict) or not {"sobre_clave", "datos"}.issubset(objeto):
            raise ErrorSecretos("El archivo de claves guardadas está dañado.")
        return objeto

    def _envolver(self, llave, prefijo, texto):
        sal = os.urandom(16)
        entropia = _derivar(prefijo, texto, sal, self._iteraciones)
        try:
            blob = self._proteger(llave, entropia)
        except ErrorSecretos:
            raise
        except Exception as e:
            raise ErrorSecretos(f"No se pudo cifrar el archivo de claves: {e}") from e
        return {"sal": _b64(sal), "datos": _b64(blob)}

    def _desenvolver(self, sobre, prefijo, texto, iteraciones):
        if not isinstance(sobre, dict) or "sal" not in sobre or "datos" not in sobre:
            raise ErrorSecretos("El archivo de claves guardadas está dañado.")
        sal = _desde_b64(sobre["sal"])
        blob = _desde_b64(sobre["datos"])
        entropia = _derivar(prefijo, texto, sal, iteraciones)
        try:
            return self._desproteger(blob, entropia)
        except ClaveIncorrecta:
            raise
        except ErrorSecretos:
            raise
        except Exception as e:
            raise ClaveIncorrecta("No se pudieron descifrar las claves guardadas.") from e

    def _cifrar_datos(self, datos, llave):
        crudo = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        try:
            return _b64(self._proteger(crudo, llave))
        except ErrorSecretos:
            raise
        except Exception as e:
            raise ErrorSecretos(f"No se pudieron guardar las claves: {e}") from e

    def _descifrar_datos(self, texto_b64, llave):
        blob = _desde_b64(texto_b64)
        try:
            crudo = self._desproteger(blob, llave)
            objeto = json.loads(crudo.decode("utf-8"))
        except ClaveIncorrecta:
            raise
        except Exception as e:
            raise ErrorSecretos("El archivo de claves guardadas está dañado.") from e
        if not isinstance(objeto, dict):
            raise ErrorSecretos("El archivo de claves guardadas está dañado.")
        return objeto

    def _leer_iteraciones(self, archivo):
        valor = archivo.get("iteraciones")
        if valor is None:
            return self._iteraciones
        if not isinstance(valor, int) or isinstance(valor, bool) or valor < 1:
            raise ErrorSecretos("El archivo de claves guardadas está dañado.")
        return valor

    def crear(self, datos, contrasena, preguntas, respuestas):
        contrasena = _validar_contrasena(contrasena)
        preguntas = _validar_lista_textos(preguntas, "preguntas")
        respuestas_norm = _combinar_respuestas(respuestas)
        if not isinstance(datos, dict):
            raise ValueError("Los secretos deben ser un diccionario.")
        with self._cerrojo:
            if not self.disponible():
                raise ErrorSecretos("El cifrado en disco (DPAPI) solo está disponible en Windows.")
            ruta = self._ruta()
            if ruta.is_file():
                raise ErrorSecretos("Ya existen claves guardadas.")
            llave = os.urandom(32)
            sobre_clave = self._envolver(llave, PREFIJO_CLAVE, contrasena)
            sobre_rec = self._envolver(llave, PREFIJO_PREGUNTAS, respuestas_norm)
            try:
                preguntas_cif = _b64(
                    self._proteger(json.dumps(preguntas, ensure_ascii=False).encode("utf-8"), ENTROPIA_APP)
                )
            except ErrorSecretos:
                raise
            except Exception as e:
                raise ErrorSecretos(f"No se pudieron cifrar las preguntas: {e}") from e
            archivo = {
                "v": 1,
                "iteraciones": self._iteraciones,
                "sobre_clave": sobre_clave,
                "preguntas": preguntas_cif,
                "sobre_recuperacion": sobre_rec,
                "datos": self._cifrar_datos(datos, llave),
            }
            try:
                _escribir_atomico(ruta, archivo)
            except OSError as e:
                raise ErrorSecretos(f"No se pudo escribir el archivo de claves: {e}") from e
            self._llave = llave
            self._datos = dict(datos)
            self._ruta_abierta = ruta

    def descifrar_con_respuestas_sin_escribir(self, respuestas):
        """Descifra el archivo usando las 2 respuestas sin modificar ni reescribir `ia.bin` (`16` S-04)."""
        respuestas_norm = _combinar_respuestas(respuestas)
        with self._cerrojo:
            archivo = self._leer_archivo()
            if "sobre_recuperacion" not in archivo:
                raise ErrorSecretos("Las claves guardadas no tienen preguntas de recuperación.")
            iteraciones = self._leer_iteraciones(archivo)
            llave = self._desenvolver(archivo["sobre_recuperacion"], PREFIJO_PREGUNTAS, respuestas_norm, iteraciones)
            return dict(self._descifrar_datos(archivo["datos"], llave))

    def desbloquear(self, contrasena):
        if not isinstance(contrasena, str) or not contrasena:
            raise ClaveIncorrecta("Ingresa tu contraseña o PIN.")
        with self._cerrojo:
            self._sincronizar_ruta()
            archivo = self._leer_archivo()
            iteraciones = self._leer_iteraciones(archivo)
            llave = self._desenvolver(archivo["sobre_clave"], PREFIJO_CLAVE, contrasena, iteraciones)
            datos = self._descifrar_datos(archivo["datos"], llave)
            self._llave = llave
            self._datos = dict(datos)
            self._ruta_abierta = self._ruta()
            return dict(datos)

    def preguntas(self):
        with self._cerrojo:
            archivo = self._leer_archivo()
            if "preguntas" not in archivo:
                raise ErrorSecretos("Las claves guardadas no tienen preguntas de recuperación.")
            blob = _desde_b64(archivo["preguntas"])
            try:
                crudo = self._desproteger(blob, ENTROPIA_APP)
                lista = json.loads(crudo.decode("utf-8"))
            except Exception as e:
                raise ErrorSecretos("No se pudieron leer las preguntas de recuperación.") from e
            if not isinstance(lista, list) or len(lista) != CANTIDAD_PREGUNTAS:
                raise ErrorSecretos("Las preguntas de recuperación están dañadas.")
            return lista

    def recuperar(self, respuestas, nueva_contrasena):
        respuestas_norm = _combinar_respuestas(respuestas)
        nueva_contrasena = _validar_contrasena(nueva_contrasena)
        with self._cerrojo:
            self._sincronizar_ruta()
            archivo = self._leer_archivo()
            if "sobre_recuperacion" not in archivo:
                raise ErrorSecretos("Las claves guardadas no tienen preguntas de recuperación.")
            iteraciones = self._leer_iteraciones(archivo)
            llave = self._desenvolver(archivo["sobre_recuperacion"], PREFIJO_PREGUNTAS, respuestas_norm, iteraciones)
            datos = self._descifrar_datos(archivo["datos"], llave)
            archivo = {
                **archivo,
                "iteraciones": self._iteraciones,
                "sobre_clave": self._envolver(llave, PREFIJO_CLAVE, nueva_contrasena),
                "sobre_recuperacion": self._envolver(llave, PREFIJO_PREGUNTAS, respuestas_norm),
            }
            ruta = self._ruta()
            try:
                _escribir_atomico(ruta, archivo)
            except OSError as e:
                raise ErrorSecretos(f"No se pudo actualizar la contraseña: {e}") from e
            self._llave = llave
            self._datos = dict(datos)
            self._ruta_abierta = ruta
            return dict(datos)

    def obtener(self):
        with self._cerrojo:
            self._sincronizar_ruta()
            return dict(self._datos) if self._datos is not None else {}

    def _actualizar_en_cerrojo(self, datos):
        self._sincronizar_ruta()
        if self._llave is None or self._datos is None:
            raise BovedaBloqueada("Desbloquea tus claves guardadas antes de modificarlas.")
        archivo = self._leer_archivo()
        archivo = {**archivo, "datos": self._cifrar_datos(datos, self._llave)}
        ruta = self._ruta()
        try:
            _escribir_atomico(ruta, archivo)
        except OSError as e:
            raise ErrorSecretos(f"No se pudieron guardar las claves: {e}") from e
        self._datos = dict(datos)
        self._ruta_abierta = ruta

    def actualizar(self, datos):
        if not isinstance(datos, dict):
            raise ValueError("Los secretos deben ser un diccionario.")
        with self._cerrojo:
            self._actualizar_en_cerrojo(datos)

    def guardar_clave(self, clave, valor):
        with self._cerrojo:
            self._sincronizar_ruta()
            if self._llave is None or self._datos is None:
                raise BovedaBloqueada("Desbloquea tus claves guardadas antes de modificarlas.")
            nuevos = {**self._datos, clave: valor}
            self._actualizar_en_cerrojo(nuevos)

    def quitar_clave(self, clave):
        with self._cerrojo:
            self._sincronizar_ruta()
            if self._llave is None or self._datos is None:
                raise BovedaBloqueada("Desbloquea tus claves guardadas antes de modificarlas.")
            nuevos = dict(self._datos)
            nuevos.pop(clave, None)
            self._actualizar_en_cerrojo(nuevos)

    def bloquear(self):
        with self._cerrojo:
            self._llave = None
            self._datos = None
            self._ruta_abierta = None

    def borrar(self):
        with self._cerrojo:
            self._ruta().unlink(missing_ok=True)
            self._llave = None
            self._datos = None
            self._ruta_abierta = None


BOVEDA_IA = Boveda("ia")
