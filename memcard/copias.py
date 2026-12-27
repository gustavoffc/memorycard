"""Copia las partidas y comprueba que la copia sirva. Nunca toca los originales."""

import hashlib
import json
import os
import re
import shutil
import time
import zipfile
from pathlib import Path

from .lugares import archivos, carpetas_de_windows, es_partida, simbolizar

VERSIONES = 5
VERSIONES_PESADO = 2
PESADO = 500 << 20
FICHA = "memory-card.json"
_NUBE_CERRADA = {362, 389, 394, 395, 397, 404, 426}  # errores de Windows cuando el archivo está solo en la nube


class SinPartida(Exception):
    """No hay ningún archivo con progreso en los lugares conocidos."""


class SoloEnNube(Exception):
    """La partida está en OneDrive y no bajada a esta computadora."""


class Cambiando(Exception):
    """El juego sigue escribiendo la partida."""


def _huella(ruta):
    try:
        with open(ruta, "rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()
    except OSError as e:
        if getattr(e, "winerror", None) in _NUBE_CERRADA or (e.errno == 22 and os.stat(ruta).st_file_attributes & 0x401000):
            raise SoloEnNube(str(ruta)) from e
        raise


def _nombre_de_carpeta(nombre):
    return re.sub(r'[<>:"/\\|?*]', "", nombre).strip(" .") or "Juego"


def _juntar(lugares):
    """[(número de lugar, nombre relativo, ruta, huella)] de todo lo que hay que copiar."""
    lista = [(n, r, ruta) for n, lugar in enumerate(lugares) for r, ruta in archivos(lugar)]
    if not any(es_partida(r) for _, r, _ in lista):
        raise SinPartida()
    return [(n, r, ruta, _huella(ruta)) for n, r, ruta in sorted(lista)]


def _comprobar(archivo, lista):
    """Vuelve a leer la copia entera y la compara con lo que se quiso guardar."""
    with zipfile.ZipFile(archivo) as z:
        for n, r, _, huella in lista:
            with z.open(f"{n}/{r.replace(os.sep, '/')}") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != huella:
                    raise Cambiando(r)


def copiar(juego, lugares, destino, base, ahora=None):
    """Guarda una versión nueva si la partida cambió. Devuelve {"nueva": bool, "cuando": ...}."""
    for intento in range(3):
        try:
            return _copiar(juego, lugares, Path(destino), base, ahora or time.time())
        except (Cambiando, FileNotFoundError):
            if intento == 2:
                raise
            time.sleep(.5)


def _copiar(juego, lugares, destino, base, ahora):
    lista = _juntar(lugares)
    huella = hashlib.sha256(json.dumps([(n, r, h) for n, r, _, h in lista]).encode()).hexdigest()
    previas = [c for c in base.copias(juego["id"]) if os.path.exists(c["archivo"])]
    if previas and previas[0]["huella"] == huella:
        return {"nueva": False, "cuando": previas[0]["cuando"]}
    carpeta = destino / _nombre_de_carpeta(juego["nombre"])
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = time.strftime("%Y-%m-%d %H.%M.%S", time.localtime(ahora))
    final, vuelta = carpeta / f"{nombre}.zip", 1
    while final.exists():
        vuelta += 1
        final = carpeta / f"{nombre} ({vuelta}).zip"
    a_medias = final.with_suffix(".a-medias")
    windows = carpetas_de_windows()
    ficha = {"juego": juego["nombre"], "steam": juego["steam"], "cuando": ahora,
             "lugares": [{"ruta": simbolizar(p, juego["carpeta"] or "?", windows), "archivo": Path(p).is_file()} for p in lugares]}
    try:
        with zipfile.ZipFile(a_medias, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
            z.writestr(FICHA, json.dumps(ficha, ensure_ascii=False, indent=1))
            for n, r, ruta, _ in lista:
                z.write(ruta, f"{n}/{r}")
        _comprobar(a_medias, lista)
        os.replace(a_medias, final)
    finally:
        a_medias.unlink(missing_ok=True)
    base.agregar_copia(juego["id"], ahora, str(final), final.stat().st_size, huella, len(lista))
    return {"nueva": True, "cuando": ahora}


def sobrantes(id, base):
    """Las versiones viejas que se pueden sacar si la persona lo pide. Nunca incluye la más nueva."""
    copias = base.copias(id)
    return copias[VERSIONES_PESADO if sum(c["bytes"] for c in copias) > PESADO else VERSIONES:]


def _indice(archivo):
    """Qué hay en el zip y la suma de control de cada cosa. Se lee solo el índice, así que es rápido con cualquier tamaño."""
    try:
        with zipfile.ZipFile(archivo) as z:
            return [(i.filename, i.file_size, i.CRC) for i in z.infolist()]
    except zipfile.BadZipFile:
        return None


def espejar(copia, juego, segunda):
    """Deja la última versión también en la segunda carpeta. Ocupa siempre una sola por juego. Devuelve si hizo falta."""
    origen, final = Path(copia["archivo"]), Path(segunda, "MemoryCard", _nombre_de_carpeta(juego["nombre"]) + ".zip")
    if final.exists() and final.stat().st_size == copia["bytes"] and _indice(final) == _indice(origen):
        return False
    if not Path(segunda).is_dir():
        raise FileNotFoundError(segunda)  # pendrive desconectado: no se inventa la carpeta en otro lado
    final.parent.mkdir(exist_ok=True)
    a_medias = final.with_suffix(".a-medias")
    try:
        shutil.copy2(origen, a_medias)
        if _huella(a_medias) != _huella(origen):
            raise OSError(f"La copia en {segunda} no quedó igual")
        os.replace(a_medias, final)
    finally:
        a_medias.unlink(missing_ok=True)
    return True
