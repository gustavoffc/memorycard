"""Averigua dónde deja la partida cada juego.

En orden: lo que eligió la persona, la lista pública de Ludusavi, las carpetas que usan las versiones que no
son de Steam, lo que el motor del juego usa siempre, y por último una carpeta que se llame como el juego.
"""

import glob
import gzip
import json
import os
import re
import time
import winreg
from pathlib import Path

from .buscar import plano

LISTA = "https://raw.githubusercontent.com/mtkennerly/ludusavi-manifest/master/data/manifest.yaml"
BASURA = re.compile(r"(^|[\\/])(crash\w*|crash_dumps|logs?|cache|gpucache|code cache|shadercache|unity|analytics|blob_storage)([\\/]|$)"
                    r"|\.(log|dmp|mdmp|upipelinecache|ushaderprecache|tmp|url)$|(^|[\\/])(log|player-prev)\.\w+$", re.I)
SOLO_AJUSTES = re.compile(r"^(achievements?|leaderboards|filemappings|playtime|steam_autocloud|settings?|options?|config|graphic\w*|"
                          r"localoptions|gameusersettings|enhancedinput\w*|inputrebinding|configs?|prefs)\b.*$|\.(ini|cfg|xml|vdf)$", re.I)
# Huecos conocidos de la lista pública.
SUMADOS = {235460: ["<winDocuments>/MGR/SaveData"], 2507620: ["<winDocuments>/My Games/mages_steam/5toubun2"]}
SIN_STEAM = ("<winAppData>/GSE Saves/{}", "<winAppData>/Goldberg SteamEmu Saves/{}", "<winAppData>/SmartSteamEmu/{}",
             "<winPublic>/Documents/Steam/RUNE/{}", "<winPublic>/Documents/Steam/CODEX/{}", "<winPublic>/Documents/EMPRESS/{}",
             "<winPublic>/Documents/OnlineFix/{}")


def carpetas_de_windows():
    casa = os.environ["USERPROFILE"]
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            documentos = os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0])
    except OSError:
        documentos = os.path.join(casa, "Documents")
    return {"<winLocalAppDataLow>": os.path.join(casa, "AppData", "LocalLow"), "<winLocalAppData>": os.environ["LOCALAPPDATA"],
            "<winAppData>": os.environ["APPDATA"], "<winDocuments>": documentos, "<winPublic>": os.environ["PUBLIC"],
            "<winProgramData>": os.environ["PROGRAMDATA"], "<home>": casa}


def hacer_indice(lineas):
    """De la lista pública (YAML, 18 MB) saca solo {número de Steam: [rutas de partida en Windows]}."""
    indice, numero, rutas, seccion, ultima = {}, None, [], None, None

    def cerrar():
        buenas = [r for r, es in rutas if es and "/Library/" not in r and "/Packages/" not in r and not r.startswith("<xdg")]
        if numero and buenas:
            indice[numero] = buenas
    for linea in lineas:
        if linea[0] not in " \n-#":
            cerrar()
            numero, rutas, seccion, ultima = None, [], None, None
        elif re.match(r"  \w+:", linea):
            seccion = linea.strip().split(":")[0]
        elif seccion == "files":
            ruta = re.match(r'    "?(<.*?)"?:\s*$', linea)
            if ruta:
                ultima = [ruta[1], False]
                rutas.append(ultima)
            elif ultima and linea.strip() == "- save":
                ultima[1] = True
        elif seccion == "steam" and (n := re.match(r"    id: (\d+)", linea)):
            numero = int(n[1])
    cerrar()
    return indice


class Indice:
    """La lista pública, guardada en la compu y renovada una vez por mes."""

    def __init__(self, archivo, abrir):
        self.archivo, self.abrir, self._datos = Path(archivo), abrir, None

    def poner_al_dia(self):
        if self.archivo.exists() and time.time() - self.archivo.stat().st_mtime < 30 * 86400:
            return
        with self.abrir(LISTA) as r:
            datos = hacer_indice(linea.decode("utf-8", "replace") for linea in r)
        nuevo = self.archivo.with_suffix(".nuevo")
        nuevo.write_bytes(gzip.compress(json.dumps(datos).encode()))
        nuevo.replace(self.archivo)
        self._datos = None

    def rutas(self, numero):
        datos = self._datos  # otro hilo puede soltarla en el medio
        if datos is None:
            try:
                datos = self._datos = json.loads(gzip.decompress(self.archivo.read_bytes()))
            except (OSError, ValueError):
                return []
        return datos.get(str(numero), [])

    def soltar(self):
        self._datos = None  # mientras se juega no hace falta tenerla en memoria


def es_basura(relativa):
    return bool(BASURA.search(str(relativa)))


def es_partida(relativa):
    """Verdadero si el archivo guarda progreso, y no solo ajustes, logros o registros."""
    return not es_basura(relativa) and not SOLO_AJUSTES.search(Path(relativa).name)


def archivos(lugar):
    """(nombre relativo, ruta) de lo que vale la pena copiar de un lugar."""
    lugar = Path(lugar)
    if lugar.is_file():
        return [(lugar.name, lugar)]
    salida = []
    for d, carpetas, nombres in os.walk(lugar):
        for n in nombres:
            ruta = Path(d) / n
            relativa = ruta.relative_to(lugar)
            if not es_basura(relativa):
                salida.append((str(relativa), ruta))
    return salida


def tiene_partida(lugar):
    return any(es_partida(r) for r, _ in archivos(lugar))


def concretar(ruta, base, carpetas):
    """Las rutas que existen de verdad para una ruta con comodines como <winDocuments> o <storeUserId>."""
    for clave, valor in {**carpetas, "<base>": base}.items():
        if ruta.startswith(clave):
            ruta = glob.escape(str(valor)) + ruta[len(clave):]
            break
    else:
        return []
    ruta = ruta.replace("<storeUserId>", "*").replace("<osUserName>", glob.escape(os.environ.get("USERNAME", "")))
    return [] if "<" in ruta else [Path(p) for p in glob.glob(os.path.normpath(ruta))]


def simbolizar(ruta, base, carpetas):
    """Al revés: guarda la ruta de forma que sirva en otra computadora."""
    ruta = str(ruta)
    for clave, valor in sorted({**carpetas, "<base>": base}.items(), key=lambda c: -len(str(c[1]))):
        if ruta.lower().startswith(str(valor).lower() + os.sep):
            return clave + ruta[len(str(valor)):].replace("\\", "/")
    return ruta


def por_nombre(carpetas):
    """{nombre sin adornos: carpetas que se llaman así}, de los lugares donde los juegos suelen guardar."""
    raices = [carpetas["<winLocalAppData>"], carpetas["<winAppData>"], carpetas["<winLocalAppDataLow>"], carpetas["<winDocuments>"],
              os.path.join(carpetas["<winDocuments>"], "My Games"), os.path.join(carpetas["<home>"], "Saved Games")]
    salida = {}
    for raiz in raices:
        for hijo in glob.glob(os.path.join(glob.escape(raiz), "*", "")) + glob.glob(os.path.join(glob.escape(raiz), "*", "*", "")):
            salida.setdefault(plano(os.path.basename(hijo.rstrip("\\/"))), []).append(Path(hijo))
    return salida


def _por_nombre(juego, nombres):
    tronco = re.sub(r"([_ -](steam|win64|shipping|game))+$", "", Path(juego["programa"] or "").stem, flags=re.I)
    claves = {plano(x) for x in (juego["nombre"], Path(juego["carpeta"] or "").name, tronco)}
    return [p for c in claves if len(c) >= 5 for p in nombres.get(c, [])]


def _sin_repetir(rutas):
    """Saca repetidos y lo que ya está adentro de otro lugar."""
    salida = []
    for r in sorted({Path(os.path.normpath(r)) for r in rutas}, key=lambda r: (len(r.parts), str(r).lower())):  # siempre en el mismo orden, o parecería que la partida cambió
        if not any(r == s or s in r.parents for s in salida):
            salida.append(r)
    return salida


def lugares(juego, indice, carpetas=None, nombres=None):
    """`nombres` da lo mismo que por_nombre: quien mira muchos juegos lo pasa para leer esas carpetas una sola vez."""
    carpetas = carpetas or carpetas_de_windows()
    base = juego["carpeta"] or ""
    if juego["lugares"]:
        return [p for r in juego["lugares"] for p in ([Path(r)] if os.path.exists(r) else [])]
    if juego["tipo"] == "dolphin":
        return _de_dolphin(juego, carpetas)
    rutas, numero = [], juego["steam"]
    if numero:
        rutas = [*indice.rutas(numero), *SUMADOS.get(numero, []), *(r.format(numero) for r in SIN_STEAM)]
    for proyecto in juego["extra"].get("unreal", []):
        rutas.append(f"<winLocalAppData>/{proyecto}/Saved/SaveGames")
    for empresa, producto in juego["extra"].get("unity", []):
        rutas.append(f"<winLocalAppDataLow>/{empresa}/{producto}")
    halladas = [p for r in rutas for p in concretar(r, base, carpetas)]
    if not any(tiene_partida(p) for p in halladas):
        halladas += _por_nombre(juego, nombres() if nombres else por_nombre(carpetas))
    return _sin_repetir(p for p in halladas if tiene_partida(p))


def _de_dolphin(juego, carpetas):
    """GameCube guarda un archivo por partida, con el código del juego en el nombre; Wii, una carpeta por juego."""
    codigo = juego["extra"]["codigo"]
    salida = []
    for usuario in (Path(carpetas["<winDocuments>"], "Dolphin Emulator"), Path(carpetas["<winAppData>"], "Dolphin Emulator"), Path(juego["carpeta"], "User")):
        salida += usuario.glob(f"GC/*/Card */*-{codigo[:4]}-*.gci")
        salida += usuario.glob(f"Wii/title/*/{codigo[:4].encode().hex()}/data")
    return _sin_repetir(salida)
