"""Abre un juego y cuenta cuánto se juega."""

import ctypes
import os
import re
import subprocess

from .buscar import PROGRAMAS_NO

ESPERA = 120  # segundos para que el juego aparezca
RELEVO = 12   # segundos sin ningún programa: algunos se cierran y abren otro
HUECO = 30    # si pasó más que esto entre dos miradas, la compu estuvo suspendida
NO_CUENTAN = re.compile(r"crash|report|redist|webhelper|cefprocess|updater", re.I)


class NoAbre(Exception):
    def __init__(self, codigo):
        super().__init__(f"Windows no abrió el juego (código {codigo})")
        self.codigo = codigo


class Cuenta:
    def __init__(self, ahora):
        self.abierto = self.frente = 0.0
        self._inicio, self._antes, self._visto = ahora, None, None

    def pulso(self, ahora, vivo, al_frente, launcher=False):
        """Se llama cada tanto. Devuelve esperando, jugando, terminado o no_abrio."""
        if launcher and self._visto is None:
            self._inicio = ahora - ESPERA + RELEVO  # mientras elige en el launcher se espera; si lo cierra sin jugar, se corta enseguida
        if vivo:
            if self._antes is not None and ahora - self._antes <= HUECO:
                self.abierto += ahora - self._antes
                if al_frente:
                    self.frente += ahora - self._antes
            self._antes = self._visto = ahora
            return "jugando"
        self._antes = None
        if self._visto is None:
            return "no_abrio" if ahora - self._inicio > ESPERA else "esperando"
        return "terminado" if ahora - self._visto > RELEVO else "esperando"


def del_juego(rutas, juego):
    """Los programas abiertos que son de este juego."""
    if juego["tipo"] == "dolphin":
        mio = os.path.normcase(juego["programa"])
        return {pid for pid, r in rutas.items() if os.path.normcase(r) == mio}
    if juego.get("extra", {}).get("cuenta"):  # se abre desde un launcher: cuenta el juego y no el rato en el launcher
        mios = [os.path.normcase(c) for c in juego["extra"]["cuenta"]]
        return {pid for pid, r in rutas.items() if any((n := os.path.normcase(r)) == c or n.startswith(os.path.join(c, "")) for c in mios)}
    carpeta = os.path.normcase(os.path.join(juego["carpeta"], ""))
    return {pid for pid, r in rutas.items() if os.path.normcase(r).startswith(carpeta) and not NO_CUENTAN.search(os.path.basename(r))}


def por_fuera(rutas, juegos, raiz):
    """Qué juego está abierto sin que lo haya abierto MemoryCard, o None.

    Es más exigente que del_juego: no hay un clic en Jugar que diga cuál es. Un emulador abierto no dice qué juego corre,
    así que no cuenta. Fuera de la carpeta de juegos solo vale el programa exacto, porque al lado puede haber cualquier cosa.
    """
    abiertos = {os.path.normcase(r) for r in rutas.values()}
    claros = [r for r in abiertos if not (NO_CUENTAN.search(n := os.path.basename(r)) or PROGRAMAS_NO.search(n))]
    raiz, mejor = os.path.normcase(os.path.join(raiz, "")) if raiz else None, (0, None)
    for j in juegos:
        if j["tipo"] == "dolphin" or not j["presente"] or j["oculto"] or not j["programa"]:
            continue
        carpeta = os.path.normcase(os.path.join(j["carpeta"] or "", ""))
        if j["extra"].get("cuenta"):
            esta = bool(del_juego(rutas, j))
        else:
            esta = os.path.normcase(j["programa"]) in abiertos or (
                raiz and carpeta.startswith(raiz) and carpeta != raiz and any(r.startswith(carpeta) for r in claros))
        if esta and len(carpeta) >= mejor[0]:  # si una carpeta está dentro de otra, es el de más adentro
            mejor = len(carpeta), j
    return mejor[1]


def launcher_abierto(rutas, juego):
    return bool(juego.get("extra", {}).get("cuenta")) and os.path.normcase(juego["programa"]) in {os.path.normcase(r) for r in rutas.values()}


def argumentos(juego, disco=0):
    if juego["tipo"] == "dolphin":
        discos = juego["extra"]["discos"]
        return ["-b", "-e", discos[min(max(disco, 0), len(discos) - 1)]]
    return []


def abrir(programa, argumentos=()):
    """Lo abre como si se le hiciera doble clic, así Windows puede pedir permiso si el juego lo necesita."""
    shell = ctypes.WinDLL("shell32")
    shell.ShellExecuteW.restype = ctypes.c_ssize_t
    codigo = shell.ShellExecuteW(None, "open", programa, subprocess.list2cmdline(argumentos) or None, os.path.dirname(programa), 1)
    if codigo <= 32:
        raise NoAbre(codigo)
