"""Encuentra los juegos que hay en una carpeta. Solo mira: no abre ni cambia nada."""

import collections
import os
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

HONDO = 6
CARPETAS_NO = re.compile(r"^(_?common ?redist|_?redist(ributables?)?|_?bonus|tools?|extras?|artbook.*|soundtrack.*|directx|engine|languages?|support)$", re.I)
PROGRAMAS_NO = re.compile(r"crash|redist|oalinst|unins|setup|prereq|helper|updater|translator|editor|extractor|uploader|"
                          r"installer|patch|artbook|soundtrack|dotnet|dxweb|report|tool", re.I)
DISCOS = {".iso", ".rvz", ".gcm", ".wbfs", ".ciso", ".wia"}
PARTIDAS = {"es": ("Partidas guardadas", "Copias automáticas"), "en": ("Saved games", "Automatic copies")}  # ahí van las copias


def plano(texto):
    """Solo letras y números, sin acentos: para comparar nombres."""
    sin = unicodedata.normalize("NFKD", texto or "")
    return re.sub(r"[^a-z0-9]", "", sin.lower())


def limpiar(nombre):
    """El nombre del juego sin versión ni agregados de quien lo empaquetó."""
    n = nombre.replace("_", " ")
    if " " not in n:
        n = n.replace(".", " ")
    n = re.sub(r"\s(v\d.*|build\b.*|incl\b.*|repack\b.*|steamrip.*)$", "", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip() or nombre


def nombre_de_disco(archivo):
    n = re.split(r"\s*\(", Path(archivo).name)[0]
    n = re.sub(r"(\.nkit)?\.(iso|rvz|gcm|wbfs|ciso|wia)$", "", n, flags=re.I)
    return re.sub(r"^(.*?), The\b", r"The \1", n).strip()


def identificar(nombre):
    texto = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", texto).strip("-") or "juego"


def _recorrer(carpeta, hondo=HONDO):
    """(ruta relativa en partes, tamaño) de cada archivo, hasta cierta profundidad."""
    pila = [(str(carpeta), ())]
    while pila:
        lugar, partes = pila.pop()
        try:
            with os.scandir(lugar) as cosas:
                for c in cosas:
                    if c.is_dir(follow_symlinks=False):
                        if len(partes) < hondo:
                            pila.append((c.path, partes + (c.name,)))
                    elif c.is_file(follow_symlinks=False):
                        yield partes + (c.name,), c
        except OSError:
            continue


def _programa(candidatos, nombre):
    """El que abriría una persona: el menos escondido, el lanzador si hay varios, el que más se parece al nombre."""
    def orden(c):
        partes, medida = c
        tronco = Path(partes[-1]).stem
        igual = SequenceMatcher(None, plano(tronco), plano(nombre)).ratio()
        return len(partes), "launcher" not in tronco.lower(), -round(igual, 2), -medida
    return min(candidatos, key=orden)[0]


def _leer_disco(archivo):
    """(código del juego, número de disco) de un disco de GameCube o Wii."""
    try:
        with open(archivo, "rb") as f:
            cabeza = f.read(0x210)
    except OSError:
        return None
    desde = {b"RVZ": 0x58, b"WIA": 0x58, b"WBF": 0x200, b"CIS": None}.get(cabeza[:3], 0)
    if desde is None:
        return None
    codigo = cabeza[desde:desde + 6]
    return (codigo.decode(), cabeza[desde + 6]) if re.fullmatch(rb"[A-Z0-9]{6}", codigo) else None


def _de_dolphin(emulador, archivos):
    juegos = {}
    for ruta in archivos:
        leido = _leer_disco(ruta)
        if leido:
            juegos.setdefault(leido[0], []).append((leido[1], str(ruta)))
    for codigo, discos in juegos.items():
        discos = [r for _, r in sorted(discos)]
        yield {"id": f"dolphin-{codigo.lower()}", "nombre": nombre_de_disco(discos[0]), "tipo": "dolphin", "carpeta": str(emulador.parent),
               "programa": str(emulador), "steam": None, "extra": {"codigo": codigo, "discos": discos}}


def mirar(carpeta):
    """Los juegos de una carpeta: ninguno, uno, o varios si es un emulador."""
    carpeta = Path(carpeta)
    candidatos, numeros, unity, unreal, discos, emulador = [], collections.Counter(), [], [], [], None
    for partes, c in _recorrer(carpeta):
        nombre = partes[-1].lower()
        punto = os.path.splitext(nombre)[1]
        if punto == ".sys":
            return []  # es un controlador de Windows, no un juego
        if nombre == "dolphin.exe":
            emulador = Path(c.path)
        elif punto in DISCOS:
            discos.append(c.path)
        elif nombre == "steam_appid.txt":
            try:
                numero = re.match(r"\s*(\d+)", Path(c.path).read_text("utf-8", "ignore"))
            except OSError:
                numero = None
            if numero:
                numeros[int(numero[1])] += 1
        if any(CARPETAS_NO.match(p) for p in partes[:-1]):
            continue
        if nombre == "app.info":
            lineas = Path(c.path).read_text("utf-8", "ignore").splitlines()
            if len(lineas) > 1:
                unity.append(lineas[:2])
        elif punto == ".exe":
            if len(partes) > 3 and partes[-3].lower() == "binaries":
                unreal.append(partes[-4])
            if not PROGRAMAS_NO.search(nombre):
                candidatos.append((partes, c.stat().st_size))
    if emulador:
        return list(_de_dolphin(emulador, discos))
    if not candidatos:
        return []
    adentro = {p[0] for p, _ in candidatos if len(p) > 1}
    base = carpeta / adentro.pop() if len(adentro) == 1 and all(len(p) > 1 for p, _ in candidatos) else carpeta
    nombre = limpiar(base.name)
    partes = _programa(candidatos, nombre)
    return [{"id": identificar(nombre), "nombre": nombre, "tipo": "pc", "carpeta": str(base), "programa": str(carpeta.joinpath(*partes)),
             "steam": numeros.most_common(1)[0][0] if numeros else None, "extra": {"unity": unity, "unreal": sorted(set(unreal))}}]


def buscar(raiz, avisar=lambda hechos, total: None):
    raiz = Path(raiz)
    carpetas = sorted(c for c in raiz.iterdir() if c.is_dir() and plano(c.name) not in [plano(n) for n, _ in PARTIDAS.values()])
    juegos = []
    for n, c in enumerate(carpetas):
        avisar(n, len(carpetas))
        juegos += mirar(c)
    return juegos


def horas_de_dolphin(archivo):
    """Lo que Dolphin ya contó por su cuenta, en segundos por código de juego."""
    try:
        texto = Path(archivo).read_text("utf-8", "ignore")
    except OSError:
        return {}
    return {c: int(ms, 16) // 1000 for c, ms in re.findall(r"^(\w{6})\s*=\s*0x([0-9a-f]+)", texto, re.M | re.I)}
