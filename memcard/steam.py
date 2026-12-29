"""Nombre, descripción e imágenes. Sale solo el nombre o el número del juego, sin cuenta ni clave."""

import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

from . import VERSION, generos
from .buscar import plano

ARTE = "https://shared.steamstatic.com/store_item_assets/"
IMAGENES = {b"\xff\xd8\xff": ".jpg", b"\x89PN": ".png", b"RIF": ".webp", b"GIF": ".gif"}


def abrir(url, espera=20):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": f"MemoryCard/{VERSION}"}), timeout=espera)


def _json(url):
    with abrir(url) as r:
        return json.load(r)


def parecido(a, b):
    a, b = plano(a), plano(b)
    return bool(a and b) and (a in b or b in a or SequenceMatcher(None, a, b).ratio() > .75)


def buscar(nombre):
    nombre = re.sub(r"[^\w\s']+", " ", nombre)  # con guiones o dos puntos, Steam no encuentra nada
    datos = _json("https://store.steampowered.com/api/storesearch/?cc=us&l=en&term=" + urllib.parse.quote(nombre))
    return [{"steam": j["id"], "nombre": j["name"]} for j in datos.get("items", []) if j.get("type", "app") == "app"]


def adivinar(nombre):
    """El número de Steam del primer resultado, si de verdad se parece."""
    return next((j["steam"] for j in buscar(nombre)[:1] if parecido(nombre, j["nombre"])), None)


def _pedir(numeros, idioma):
    pedido = {"ids": [{"appid": n} for n in numeros], "context": {"language": idioma, "country_code": "US"},
              "data_request": {"include_assets": True, "include_basic_info": True, "include_release": True, "include_tag_count": 20}}
    datos = _json("https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json=" + urllib.parse.quote(json.dumps(pedido)))
    return {j["appid"]: j for j in datos["response"].get("store_items", []) if j.get("name")}


def fichas(numeros):
    if not numeros:
        return {}
    es, en, salida = _pedir(numeros, "latam"), _pedir(numeros, "english"), {}
    for n, j in en.items():
        arte = j.get("assets", {})
        molde = arte.get("asset_url_format", "")

        def url(*claves):
            return next((ARTE + molde.replace("${FILENAME}", arte[c]) for c in claves if arte.get(c)), None)
        fecha = j.get("release", {}).get("steam_release_date")
        estudios = j.get("basic_info", {}).get("developers") or [{}]
        salida[n] = {"nombre": j["name"], "en": j.get("basic_info", {}).get("short_description", ""),
                     "es": es.get(n, {}).get("basic_info", {}).get("short_description", ""),
                     "estudio": estudios[0].get("name"), "anio": time.gmtime(fecha).tm_year if fecha else None,
                     "arte": {"fondo": url("library_hero", "library_hero_2x"), "portada": url("library_capsule_2x", "library_capsule"),
                              "logo": f"{ARTE}steam/apps/{n}/logo.png"}}
    for n, f in salida.items():
        if not f["en"]:  # a algunos juegos viejos les falta acá, pero está en la otra lista
            f["es"], f["en"] = _descripcion(n, "latam"), _descripcion(n, "english")
    return salida


def generos_de(numeros):
    """{número: géneros}. Los que Steam no conoce no aparecen."""
    return {n: generos.de_etiquetas([e["tagid"] for e in j.get("tags", [])]) for n, j in (_pedir(numeros, "english") if numeros else {}).items()}


def _descripcion(numero, idioma):
    datos = _json(f"https://store.steampowered.com/api/appdetails?appids={numero}&l={idioma}")[str(numero)]
    return html.unescape(datos.get("data", {}).get("short_description", ""))


def tapas_de_consola(codigo):
    """Las tapas de GameCube y Wii que publica GameTDB, de la más grande a la más chica. La primera es la caja
    entera, abierta: la pantalla muestra solo el lado derecho, que es la tapa."""
    region = {"E": "US", "J": "JA", "K": "KO"}.get(codigo[3], "EN")
    return [f"https://art.gametdb.com/wii/{tamano}/{r}/{codigo}.{punto}" for r in dict.fromkeys((region, "EN", "US"))
            for tamano, punto in (("coverfullHQ", "png"), ("coverHQ", "png"), ("coverM", "png"), ("coverM", "jpg"), ("cover", "png"))]


def bajar(url, carpeta, nombre):
    """Baja una imagen y devuelve el nombre del archivo, o nada si no existe o no es una imagen."""
    try:
        with abrir(url) as r:
            datos = r.read(20 << 20)
    except (urllib.error.URLError, OSError):
        return None
    return guardar_imagen(datos, carpeta, nombre)


def guardar_imagen(datos, carpeta, nombre):
    punto = IMAGENES.get(datos[:3])
    if not punto:
        return None
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    a_medias = carpeta / f"{nombre}.a-medias"
    a_medias.write_bytes(datos)
    for vieja in carpeta.glob(f"{nombre}-*"):
        vieja.unlink(missing_ok=True)
    final = carpeta / f"{nombre}-{time.time_ns() // 1_000_000:x}{punto}"  # nombre nuevo: el navegador no muestra la anterior
    os.replace(a_medias, final)
    return final.name
