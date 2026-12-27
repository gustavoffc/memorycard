"""Los géneros de un juego, a partir de las etiquetas que votan los jugadores en Steam."""

# género: números de las etiquetas de Steam que lo indican. Los nombres que se ven están en web/textos.js
DE_STEAM = {
    "accion": (19, 4106, 4231, 1646, 4777), "aventura": (21, 4106), "rol": (122, 4231, 10695, 4474), "jrpg": (4434,),
    "fantasia": (1684, 4604), "cienciaficcion": (3942, 4115), "terror": (1667, 1721, 3978), "misterio": (5716, 5613),
    "disparos": (1774, 1663, 3814, 4637), "pelea": (1743, 4736, 6506, 4158), "sigilo": (1687,), "supervivencia": (1662,),
    "mundoabierto": (1695,), "plataformas": (1625, 5379, 5395), "puzles": (1664, 5537), "estrategia": (9, 1741, 1676, 1645),
    "turnos": (4325, 1741), "simulacion": (599, 87918, 10235, 4328), "visual": (3799, 11014), "roguelike": (1716, 3959, 42804),
    "soulslike": (29482,), "metroidvania": (1628,), "ritmo": (1752,), "cartas": (1666, 32322), "carreras": (699,), "deportes": (701,),
}
PESAN = 15  # Steam las manda de la más votada a la menos: las últimas ya no describen al juego
TOPE = 6


def de_etiquetas(etiquetas):
    """Los géneros más votados, sin repetir y en orden."""
    salida = [g for e in etiquetas[:PESAN] for g, numeros in DE_STEAM.items() if e in numeros]
    return list(dict.fromkeys(salida))[:TOPE]


def limpiar(lista):
    """Lo que eligió la persona: textos cortos, sin repetir. Lanza ValueError si no es una lista de textos."""
    if not isinstance(lista, list) or not all(isinstance(g, str) for g in lista):
        raise ValueError("géneros")
    unicos = {}
    for g in (" ".join(g.split())[:30] for g in lista):
        if g:
            unicos.setdefault(g.casefold(), g)
    return list(unicos.values())[:20]
