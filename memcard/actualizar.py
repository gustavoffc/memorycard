"""Las versiones nuevas: las baja de GitHub, las revisa y las instala antes de que el programa se abra.

No usa ninguna otra parte del programa: tiene que poder terminar una instalación que se cortó por la mitad."""

import hashlib
import io
import json
import msvcrt
import os
import re
import subprocess
import sys
import time
import zipfile
from contextlib import contextmanager
from pathlib import Path

from . import VERSION

AQUI = Path(__file__).resolve().parent.parent
ULTIMA = "https://api.github.com/repos/gustavoffc/memorycard/releases/latest"
ARCHIVO = "https://github.com/gustavoffc/memorycard/releases/download/{}/MemoryCard.zip"
MAXIMO = 50 << 20
AJENO = ("datos", "actualizacion")  # lo que es de cada persona no viene nunca en una versión


class Mala(Exception):
    """La versión nueva no está entera, o no es lo que dice ser."""


class SinLugar(Exception):
    """No se pudo escribir en la carpeta del programa."""


def _lugar(nombre=""):
    return AQUI / "actualizacion" / nombre


def de_git():
    """Quien bajó el código con Git puede tener cambios propios: eso no se pisa."""
    return (AQUI / ".git").exists()


def _numeros(version):
    if not re.fullmatch(r"\d+(\.\d+)*", version):
        raise Mala(f"versión {version!r}")
    numeros = [int(n) for n in version.split(".")]
    while numeros and not numeros[-1]:
        numeros.pop()
    return numeros


def mas_nueva(version):
    return _numeros(version) > _numeros(VERSION)


def buscar(abrir):
    """La última publicada, si es más nueva que esta: (su etiqueta, la huella del archivo)."""
    with abrir(ULTIMA) as r:
        crudo = r.read(MAXIMO)
    try:
        datos = json.loads(crudo)
        etiqueta = datos["tag_name"]
        if not mas_nueva(etiqueta.removeprefix("v")):
            return None
        huella = next(a["digest"] for a in datos["assets"] if a["name"] == "MemoryCard.zip")
        return etiqueta, re.fullmatch(r"sha256:([0-9a-f]{64})", huella)[1]
    except (ValueError, LookupError, TypeError, AttributeError, StopIteration) as e:
        raise Mala(f"respuesta de GitHub: {type(e).__name__}") from e


def _leer(datos):
    """{ruta: contenido} de lo que trae el ZIP, sin la carpeta MemoryCard de afuera."""
    archivos = {}
    try:
        with zipfile.ZipFile(io.BytesIO(datos)) as z:
            if sum(i.file_size for i in z.infolist()) > MAXIMO:
                raise Mala("demasiado grande")
            for i in z.infolist():
                if i.is_dir():
                    continue
                afuera, *partes = i.filename.split("/")
                if afuera != "MemoryCard" or not partes or partes[0].lower() in AJENO or not all(re.fullmatch(r"[\w-]([\w.-]*[\w-])?", p, re.ASCII) for p in partes):
                    raise Mala(f"archivo {i.filename!r}")
                archivos["/".join(partes)] = z.read(i)
    except (zipfile.BadZipFile, zipfile.zlib.error, NotImplementedError, RuntimeError, EOFError) as e:
        raise Mala(f"ZIP: {e}") from e
    return archivos


def _version(archivos):
    dice = re.search(rb'^VERSION = "([\d.]+)"', archivos.get("memcard/__init__.py", b""), re.M)
    if not dice:
        raise Mala("no dice qué versión es")
    return dice[1].decode()


def preparar(etiqueta, huella, abrir):
    """Baja la versión, la revisa entera y la deja lista para instalar. Devuelve cuál es."""
    with abrir(ARCHIVO.format(etiqueta)) as r:
        datos = r.read(MAXIMO + 1)
    if hashlib.sha256(datos).hexdigest() != huella:
        raise Mala("la huella no coincide")
    archivos = _leer(datos)
    version = _version(archivos)
    if version != etiqueta.removeprefix("v"):  # si no, después de instalarla se la vería otra vez como nueva
        raise Mala(f"dice ser la {version} y se publicó como {etiqueta}")
    if not {"MemoryCard.pyw", "memcard/principal.py", "web/index.html"} <= archivos.keys():
        raise Mala("faltan archivos")
    for ruta, contenido in archivos.items():
        if ruta.endswith((".py", ".pyw")):
            try:
                compile(contenido, ruta, "exec")
            except (SyntaxError, ValueError) as e:
                raise Mala(f"{ruta} no funciona con este Python") from e
    try:
        _escribir(_lugar("nueva.zip"), datos)
    except OSError as e:
        raise SinLugar(str(e)) from e
    return version


def lista():
    """La versión que está preparada, si sigue siendo más nueva que esta."""
    try:
        version = _version(_leer(_lugar("nueva.zip").read_bytes()))
        return version if mas_nueva(version) and not de_git() else None
    except (OSError, Mala):
        return None


def descartar():
    _lugar("nueva.zip").unlink(missing_ok=True)


def _tiene(ruta, datos):
    return ruta.is_file() and ruta.read_bytes() == datos


def _escribir(ruta, datos):
    """El archivo queda con lo viejo o con lo nuevo, nunca por la mitad."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    a_medias = ruta.with_name(ruta.name + ".a-medias")
    try:
        a_medias.write_bytes(datos)
        for falta in range(4, -1, -1):
            try:
                return os.replace(a_medias, ruta)
            except PermissionError:  # un antivirus puede tenerlo abierto un instante
                if not falta:
                    raise
                time.sleep(.2)
    finally:
        a_medias.unlink(missing_ok=True)


@contextmanager
def _de_a_uno():
    """Un doble clic de más abre el programa dos veces: la segunda espera a que termine la primera."""
    with open(_lugar("turno"), "w") as f:
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def _volver(anterior, creados):
    with zipfile.ZipFile(anterior) as z:
        for ruta in z.namelist():
            if not _tiene(AQUI / ruta, z.read(ruta)):  # el que está trabado no llegó a cambiar
                _escribir(AQUI / ruta, z.read(ruta))
    for ruta in creados:
        (AQUI / ruta).unlink(missing_ok=True)


def instalar():
    """Cambia los archivos del programa por los nuevos. Si uno no se puede cambiar, vuelve a dejar todo como estaba.
    Los reemplazados quedan en anterior.zip."""
    nueva, anterior, marca = _lugar("nueva.zip"), _lugar("anterior.zip"), _lugar("sin-terminar.json")
    with _de_a_uno():
        if not nueva.is_file():
            return  # ya la instaló el otro
        archivos = _leer(nueva.read_bytes())
        if not marca.exists():
            cambian = [r for r, d in archivos.items() if (AQUI / r).is_file() and not _tiene(AQUI / r, d)]
            with zipfile.ZipFile(anterior, "w", zipfile.ZIP_DEFLATED) as z:
                for ruta in cambian:
                    z.write(AQUI / ruta, ruta)
            _escribir(marca, json.dumps([r for r in archivos if not (AQUI / r).exists()]).encode())
        try:
            for ruta, datos in archivos.items():
                if not _tiene(AQUI / ruta, datos):
                    _escribir(AQUI / ruta, datos)
        except OSError:
            _volver(anterior, json.loads(marca.read_bytes()))
            marca.unlink()
            nueva.unlink()
            raise
        marca.unlink()
        nueva.unlink()


def terminar():
    """Si la computadora se apagó en medio de una instalación, la completa. Devuelve si lo hizo."""
    marca = _lugar("sin-terminar.json")
    if not marca.exists():
        return False
    try:
        instalar()
    except (OSError, Mala):
        pass  # se abre con lo que haya
    return not marca.exists()


def abrir_de_nuevo(*opciones):
    """En otro proceso, para que no queden partes de la versión vieja en memoria."""
    subprocess.Popen([sys.executable, str(AQUI / "MemoryCard.pyw"), *opciones])
