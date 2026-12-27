"""Pone una partida guardada en su lugar. Lo que había se copia aparte y se comprueba antes de tocar nada."""

import hashlib
import json
import os
import re
import shutil
import time
import zipfile
from pathlib import Path

from .copias import FICHA, _huella, _nombre_de_carpeta
from .lugares import archivos, carpetas_de_windows, es_partida

NUEVO = ".mc-nuevo"
USUARIO = re.compile(r"\d{4,}")  # muchos juegos guardan en una carpeta con el número de usuario


class NoSirve(Exception):
    """La copia está dañada o no tiene ninguna partida."""


class SinLugar(Exception):
    """No se sabe dónde va. El motivo es falta_instalar o no_se_donde."""


class DeZip:
    def __init__(self, archivo):
        self.archivo = archivo
        try:
            with zipfile.ZipFile(archivo) as z:
                self.lugares = [(p["ruta"], p["archivo"]) for p in json.loads(z.read(FICHA))["lugares"]]
                self.lista = [(int(n), r) for n, _, r in (x.partition("/") for x in z.namelist() if x != FICHA and not x.endswith("/"))]
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
            raise NoSirve(str(archivo)) from e

    def volcar(self, n, r, a):
        with zipfile.ZipFile(self.archivo) as z, z.open(f"{n}/{r}") as de, open(a, "wb") as hacia:
            shutil.copyfileobj(de, hacia)  # al terminar de leer, zipfile comprueba que no esté dañado


class DeCarpetas:
    """Partidas sueltas en carpetas: las viejas de la persona, o lo que se apartó al poner otra."""

    def __init__(self, partes):
        self.partes = [Path(p["de"]) for p in partes]
        self.lugares = [(p["a"], p.get("archivo", self.partes[n].is_file())) for n, p in enumerate(partes)]
        self.lista = [(n, r.replace(os.sep, "/")) for n, p in enumerate(self.partes) if p.exists() for r, _ in archivos(p)]

    def volcar(self, n, r, a):
        de = self.partes[n] if self.partes[n].is_file() else self.partes[n] / r
        antes = _huella(de)
        shutil.copy2(de, a)
        if _huella(a) != antes:
            raise NoSirve(str(de))


def destinos(fuente, juego, carpetas=None):
    """[{"ruta", "existe", "cambio", "usuario"}]: dónde iría cada parte. `cambio` avisa que ahora el juego usa otro número de usuario."""
    salida = []
    for n, (ruta, _) in enumerate(fuente.lugares):
        if not ruta:
            raise SinLugar("no_se_donde")
        for clave, valor in {**(carpetas or carpetas_de_windows()), "<base>": juego["carpeta"] or ""}.items():
            if ruta.startswith(clave):
                if not valor or (clave == "<base>" and not os.path.isdir(valor)):
                    raise SinLugar("falta_instalar")
                ruta = str(valor) + ruta[len(clave):]
                break
        if ruta.startswith("<") or not os.path.isabs(ruta) or ".." in Path(ruta).parts:
            raise SinLugar("no_se_donde")
        final = Path(os.path.normpath(ruta))
        otro = None if final.exists() else _otro_usuario(final)
        final = otro or final
        usuario = _usuario_de_adentro(fuente, n, final)
        salida.append({"ruta": str(final), "existe": final.exists(), "cambio": bool(otro or usuario), "usuario": usuario})
    return salida


def _usuarios(carpeta):
    return [h.name for h in carpeta.iterdir() if h.is_dir() and USUARIO.fullmatch(h.name)] if carpeta.is_dir() else []


def _usuario_de_adentro(fuente, n, final):
    """[el de la copia, el de ahora] cuando la carpeta del usuario está dentro del lugar y hay una sola de cada lado."""
    copia = {r.split("/")[0] for m, r in fuente.lista if m == n and "/" in r and USUARIO.fullmatch(r.split("/")[0])}
    ahora = _usuarios(final)
    return [*copia, *ahora] if len(copia) == len(ahora) == 1 and copia != set(ahora) else None


def _otro_usuario(ruta):
    """La misma ruta con el número de usuario que usa el juego ahora, si hay uno solo."""
    for n, parte in enumerate(ruta.parts):
        if n and USUARIO.fullmatch(parte):
            madre = Path(*ruta.parts[:n])
            otros = _usuarios(madre)
            return Path(madre, otros[0], *ruta.parts[n + 1:]) if len(otros) == 1 and otros[0] != parte else None
    return None


def poner(fuente, destinos, juego, destino, vaciar=False):
    """Pone la partida donde dice `destinos` y devuelve dónde quedó lo que había: {"cuando", "partes"}. Si algo falla, deja todo como estaba."""
    if not vaciar and not any(es_partida(r) for _, r in fuente.lista):
        raise NoSirve(juego["nombre"])
    lugares = [Path(d["ruta"]) for d in destinos]
    suelto = [archivo for _, archivo in fuente.lugares]
    ahora = time.time()
    aparte = _carpeta_nueva(Path(destino, _nombre_de_carpeta(juego["nombre"]), "Antes de poner " + time.strftime("%Y-%m-%d %H.%M.%S", time.localtime(ahora))))
    nuevos, habia, cambiados = [], [], []
    try:
        for n, r in fuente.lista:  # 1: todo lo nuevo al lado de su lugar, sin pisar nada
            va = r
            if destinos[n].get("usuario") and r.startswith(destinos[n]["usuario"][0] + "/"):
                va = destinos[n]["usuario"][1] + r[len(destinos[n]["usuario"][0]):]
            final = lugares[n] if suelto[n] else lugares[n] / va
            if not suelto[n] and lugares[n] not in Path(os.path.normpath(final)).parents:
                raise NoSirve(r)
            final.parent.mkdir(parents=True, exist_ok=True)
            medio = final.with_name(final.name + NUEVO)
            nuevos.append((medio, final))
            fuente.volcar(n, r, medio)
        for n, lugar in enumerate(lugares):  # 2: lo que había, copiado aparte y comprobado
            for r, ruta in archivos(lugar) if lugar.exists() else []:
                if not r.endswith(NUEVO):
                    copia = aparte / str(n) / r
                    copia.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ruta, copia)
                    if _huella(copia) != _huella(ruta):
                        raise OSError(f"No se pudo copiar {ruta}")
                    habia.append((copia, ruta))
        quedan = {os.path.normcase(final) for _, final in nuevos}
        for copia, ruta in habia:  # 3: recién ahora se cambia; lo que sobra ya está aparte
            if os.path.normcase(ruta) not in quedan:
                cambiados.append((copia, ruta))
                ruta.unlink()
        for medio, final in nuevos:
            cambiados.append((next((c for c, r in habia if r == final), None), final))
            os.replace(medio, final)
    except BaseException:
        for copia, ruta in cambiados:
            if copia:
                shutil.copy2(copia, ruta)
            else:
                ruta.unlink(missing_ok=True)  # lo acababa de poner este mismo intento
        for medio, _ in nuevos:
            medio.unlink(missing_ok=True)
        raise
    return {"cuando": ahora, "partes": [{"de": str(aparte / str(n) / lugar.name if suelto[n] else aparte / str(n)), "a": str(lugar), "archivo": suelto[n]}
                                        for n, lugar in enumerate(lugares)]}


def _carpeta_nueva(ruta):
    final, vuelta = ruta, 1
    while final.exists():
        vuelta += 1
        final = ruta.with_name(f"{ruta.name} ({vuelta})")
    return final
