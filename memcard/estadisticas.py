"""Cuentas sobre las sesiones: horas por día, mes y año, veces, rachas y resúmenes semanal, mensual y anual.

Una sesión que cruza la medianoche se reparte entre los dos días. Las veces cuentan en el momento en que se abrió el juego.
"""

from collections import defaultdict
from datetime import date, datetime, timedelta


def trozos(sesion):
    """[(fecha, hora del día, segundos)]: el tiempo jugado, repartido por hora de reloj."""
    a, fin = sesion["inicio"], max(sesion["fin"], sesion["inicio"] + 1)
    parte, salida = sesion["abierto"] / (fin - a), []  # si la computadora estuvo suspendida se jugó menos de lo que pasó
    while a < fin:
        d = datetime.fromtimestamp(a)
        sigue = (d.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).timestamp()
        sigue = min(sigue if sigue > a else a + 3600, fin)  # el cambio de hora puede dejar una hora repetida
        salida.append((d.date(), d.hour, (sigue - a) * parte))
        a = sigue
    return salida


def _dia(seg):
    return datetime.fromtimestamp(seg).date()


def _mas_un_mes(d):
    return date(d.year + d.month // 12, d.month % 12 + 1, 1)


def periodo(por, cuando, hoy):
    """(desde, hasta sin incluir, claves de las columnas).

    `cuando` es un día cualquiera de la semana, 2026-12 para ver ese mes por día y 2026 para ver ese año por mes."""
    if por == "semana":
        desde = date.fromisoformat(cuando) if cuando else hoy
        desde -= timedelta(desde.weekday())  # las semanas empiezan el lunes
        return desde, desde + timedelta(7), [(desde + timedelta(n)).isoformat() for n in range(7)]
    if por == "dia":
        desde = date.fromisoformat(f"{cuando}-01") if cuando else hoy.replace(day=1)
        hasta = _mas_un_mes(desde)
        return desde, hasta, [(desde + timedelta(n)).isoformat() for n in range((hasta - desde).days)]
    if por == "mes":
        anio = int(cuando) if cuando else hoy.year
        return date(anio, 1, 1), date(anio + 1, 1, 1), [f"{anio:04}-{m:02}" for m in range(1, 13)]
    raise ValueError(por)


LARGO = {"semana": 10, "dia": 10, "mes": 7, "anio": 4}  # cuántas letras de 2026-12-27 nombran la columna


def rachas(dias, hoy):
    """(la de ahora, la más larga). La de ahora sigue viva si se jugó hoy o ayer."""
    mayor = larga = 0
    antes = None
    for d in sorted(dias):
        larga = larga + 1 if antes and d - antes == timedelta(1) else 1
        mayor, antes = max(mayor, larga), d
    return (larga if antes and hoy - antes <= timedelta(1) else 0), mayor


def contar(sesiones, por, cuando=None, hoy=None):
    """Todo lo que muestra la pantalla para un período. Lanza ValueError si el período no existe."""
    hoy = hoy or date.today()
    primero = min((_dia(s["inicio"]) for s in sesiones), default=hoy)
    if por == "anio":
        desde, hasta = date(primero.year, 1, 1), date(max(hoy.year, primero.year) + 1, 1, 1)
        claves = [f"{a:04}" for a in range(desde.year, hasta.year)]
    else:
        desde, hasta, claves = periodo(por, cuando, hoy)
    columnas = {c: {"clave": c, "s": 0, "veces": 0, "juegos": defaultdict(float)} for c in claves}
    juegos = defaultdict(lambda: {"s": 0, "veces": 0})
    dias, horas, semana, empezadas = defaultdict(float), [0] * 24, [0] * 7, []
    for s in sesiones:
        for d, hora, seg in trozos(s):
            if desde <= d < hasta and seg:
                c = columnas[d.isoformat()[:LARGO[por]]]
                c["s"] += seg
                c["juegos"][s["juego"]] += seg
                juegos[s["juego"]]["s"] += seg
                dias[d] += seg
                horas[hora] += seg
                semana[d.weekday()] += seg
        if desde <= (d := _dia(s["inicio"])) < hasta:
            columnas[d.isoformat()[:LARGO[por]]]["veces"] += 1
            juegos[s["juego"]]["veces"] += 1
            empezadas.append(s)
    larga = max(empezadas, key=lambda s: s["abierto"], default=None)
    mejor = max(dias, key=dias.get, default=None)
    return {
        "por": por, "clave": _nombre(por, desde), "desde": desde.isoformat(), "hasta": (hasta - timedelta(1)).isoformat(),
        "antes": _nombre(por, desde - timedelta(1)) if por != "anio" and desde > primero else None,
        "despues": _nombre(por, hasta) if por != "anio" and hasta <= hoy else None,
        "columnas": [{**c, "juegos": _primeros(c["juegos"], 3)} for c in columnas.values()],
        "total": sum(dias.values()), "veces": len(empezadas), "dias": len(dias),
        "promedio": sum(s["abierto"] for s in empezadas) / len(empezadas) if empezadas else 0,
        "larga": {"juego": larga["juego"], "s": larga["abierto"], "cuando": larga["inicio"]} if larga else None,
        "mejor_dia": {"dia": mejor.isoformat(), "s": dias[mejor]} if mejor else None,
        "juegos": sorted(({"id": i, **d} for i, d in juegos.items()), key=lambda d: (-d["s"], d["id"])),
        "horas": horas, "semana": semana, "racha": rachas({d for s in sesiones for d, _, seg in trozos(s) if seg}, hoy)[0], "racha_mayor": rachas(dias, hoy)[1],
        "hay": bool(sesiones),
    }


def _nombre(por, d):
    """Cómo se llama el período que contiene ese día."""
    return {"semana": (d - timedelta(d.weekday())).isoformat(), "dia": f"{d.year:04}-{d.month:02}", "mes": f"{d.year:04}", "anio": ""}[por]


def _primeros(juegos, cuantos):
    return [{"id": i, "s": s} for i, s in sorted(juegos.items(), key=lambda x: (-x[1], x[0]))[:cuantos]]


RESUMENES = {"semana": "semana", "mes": "dia", "anio": "mes"}  # cómo se parte cada resumen en columnas


def resumir(sesiones, largo="anio", cuando=None, hoy=None):
    """El resumen de una semana, un mes o un año. Sin `cuando`, el último en el que se jugó."""
    hoy = hoy or date.today()
    if largo not in RESUMENES:
        raise ValueError(largo)
    por = RESUMENES[largo]
    dias, primera = defaultdict(float), {}
    for s in sesiones:
        primera[s["juego"]] = min(primera.get(s["juego"], s["inicio"]), s["inicio"])
        for d, _, seg in trozos(s):
            dias[d] += seg
    r = contar(sesiones, por, cuando or _nombre(por, max((d for d, seg in dias.items() if seg), default=hoy)), hoy)
    desde, hasta = date.fromisoformat(r["desde"]), date.fromisoformat(r["hasta"])
    previo = periodo(por, _nombre(por, desde - timedelta(1)), hoy)[0] if r["antes"] else desde
    return {**r, "largo": largo, "calendario": {d.isoformat(): seg for d, seg in sorted(dias.items()) if desde <= d <= hasta and seg},
            "anterior": sum(seg for d, seg in dias.items() if previo <= d < desde), "estrenados": sum(desde <= _dia(p) <= hasta for p in primera.values())}


def de_un_juego(sesiones, hoy=None):
    """La historia de un juego: primera vez, sesiones y los últimos doce meses."""
    hoy = hoy or date.today()
    if not sesiones:
        return None
    meses, m = [], date(hoy.year - 1, hoy.month, 1)
    for _ in range(12):
        m = _mas_un_mes(m)
        meses.append(f"{m:%Y-%m}")
    por_mes, veces = defaultdict(float), defaultdict(int)
    for s in sesiones:
        veces[f"{_dia(s['inicio']):%Y-%m}"] += 1
        for d, _, seg in trozos(s):
            por_mes[f"{d:%Y-%m}"] += seg
    larga = max(sesiones, key=lambda s: s["abierto"])
    return {"primera": min(s["inicio"] for s in sesiones), "promedio": sum(s["abierto"] for s in sesiones) / len(sesiones),
            "larga": {"s": larga["abierto"], "cuando": larga["inicio"]}, "columnas": [{"clave": c, "s": por_mes[c], "veces": veces[c], "juegos": []} for c in meses]}
