"""Une las partes: la ventana, la biblioteca, el contador y las copias."""

import argparse
import functools
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import VERSION, acceso, actualizar, buscar, copias, estadisticas, generos, jugar, lugares, papelera, poner, servidor, steam
from .base import Base
from .procesos import Mirador, al_frente, cerrar_ventanas
from .servidor import Error

AQUI = Path(__file__).resolve().parent.parent
CADA = 2           # segundos entre una mirada y otra mientras se juega
ANOTAR = 60        # cada cuánto se guarda lo contado
VIGILAR = 5        # cada cuánto se mira si hay un juego abierto por fuera
CADA_VERSION = 4 * 3600  # cada cuánto se busca una versión nueva, además de al abrir
ESTADOS = (None, "jugando", "pendiente", "pausado", "terminado", "abandonado")
AJUSTES = {"idioma": ("es", "en"), "tema": ("sistema", "claro", "oscuro"), "orden": ("nombre", "ultima", "horas"),
           "vista": ("lista", "mural", "vitrina"), "tono": range(360),
           "animar": ("siempre", "frente", "nunca"), "cuadros": ("ahorro", "normal", "alta"), "afuera": (False, True), "inicio": (False, True), "actualizar": (False, True),
           "color": ("juego", "fondo", "propio", "torii", "luna", "ciudad", "reino", "grafito", "medianoche", "oceano", "hielo", "bosque", "retro", "oro", "lava", "atardecer", "sakura", "neon", "uva")}
DE_FABRICA = ("afuera", "inicio")  # vienen activadas: la bienvenida las muestra y las activa al terminar
FONDO_MAX = 40     # megas
PERFIL = "https://github.com/gustavoffc"
CONTACTO = {"github": PERFIL, "reporte": PERFIL + "/memorycard/issues", "novedades": PERFIL + "/memorycard/releases"}


def buscar_edge():
    for raiz in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        ruta = Path(os.environ.get(raiz, ""), "Microsoft/Edge/Application/msedge.exe")
        if ruta.is_file():
            return ruta
    return None


def elegir(que, titulo, desde=""):
    """Abre el cuadro de Windows para elegir un archivo o una carpeta. Va en otro proceso para no trabar la pantalla."""
    tipos = {"carpeta": "d.askdirectory(title=a[1], initialdir=a[2])",
             "programa": "d.askopenfilename(title=a[1], initialdir=a[2], filetypes=[('Programas', '*.exe *.bat *.lnk'), ('Todos', '*.*')])",
             "imagen": "d.askopenfilename(title=a[1], initialdir=a[2], filetypes=[('Imágenes', '*.png *.jpg *.jpeg *.webp *.gif')])"}
    codigo = ("import sys, tkinter as t, tkinter.filedialog as d; a = sys.argv; v = t.Tk(); v.withdraw(); v.attributes('-topmost', True); "
              f"sys.stdout.buffer.write(({tipos[que]} or '').encode())")
    r = subprocess.run([sys.executable, "-c", codigo, titulo, desde], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return os.path.normpath(r.stdout.decode()) if r.stdout else None


def _dentro(ruta, de, igual=False):
    a, b = (os.path.normcase(os.path.abspath(x)) for x in (ruta, de))
    return a.startswith(os.path.join(b, "")) or (igual and a == b)


def _pesar(ruta):
    return os.path.getsize(ruta) if os.path.isfile(ruta) else sum(os.path.getsize(os.path.join(d, n)) for d, _, nombres in os.walk(ruta) for n in nombres)


class Programa:
    def __init__(self, datos, con_ventana=True):
        self.datos = Path(datos)
        self.datos.mkdir(parents=True, exist_ok=True)
        self.arte = self.datos / "arte"
        self.temas = self.datos / "temas"  # temas animados propios de cada persona: no son parte del programa
        self.base = Base(self.datos / "memory-card.db")
        self.indice = lugares.Indice(self.datos / "lista-partidas.json.gz", steam.abrir)
        self.con_ventana, self.ventana, self.url = con_ventana, None, ""
        self.tarea = None      # lo que se está haciendo: {"que", "hechos", "total"}
        self.jugando = None    # {"id", "desde", "abierto", "estado"}
        self.avisos = []       # lo que hay que contarle a la persona, en orden
        self.visto = 0         # hasta qué aviso ya se mostró, aunque la ventana se cierre y se vuelva a abrir
        self.partidas = {}     # id → {"estado", "lugares"}
        self.segunda_falta = False  # ya se avisó que la segunda carpeta no está
        self.afuera = bool(self.base.ajuste("afuera"))  # contar también los juegos que se abren sin MemoryCard
        self.salir = False     # le deja el lugar a una versión más nueva
        self.relanzar = None   # con qué opciones se abre de nuevo al salir
        self.version_lista, self.buscado = None, float("-inf")  # la que ya se bajó, y cuándo se buscó por última vez
        self._version = threading.Lock()
        antes = self.base.ajuste("version")
        if antes != VERSION:
            self.base.ajustar("version", VERSION)
            if antes:
                self.avisar("actualizado", version=VERSION)
        self._turno, self._lugar = threading.Lock(), threading.Lock()
        self.consultas = {"todo": self.todo, "estado": self.estado, "steam": self.buscar_en_steam, "copias": self.ver_copias, "destino": self.ver_destino, "borrado": self.ver_borrado,
                          "estadisticas": self.ver_estadisticas, "resumen": self.ver_resumen, "historia": self.ver_historia}
        self.acciones = {"buscar": self.buscar, "jugar": self.jugar, "copiar": self.copiar, "juego": self.cambiar, "ajustes": self.ajustar,
                         "carpeta": self.elegir_carpeta, "programa": self.elegir_programa, "imagen": self.elegir_imagen, "lugar": self.elegir_lugar,
                         "poner": self.poner, "deshacer": self.deshacer, "borrar": self.borrar, "limpiar": self.limpiar, "segunda": self.elegir_segunda, "abrir": self.abrir, "agregar": self.agregar, "fondo": self.elegir_fondo,
                         "bienvenida": self.recibir, "contacto": self.contactar, "acceso": self.crear_acceso,
                         "version": self.buscar_version, "reiniciar": self.reiniciar}

    # lo que se muestra

    def todo(self):
        juegos = [j for j in self.base.juegos() if not j["oculto"]]
        for j in juegos:
            j["guardado"] = self.partidas.get(j["id"], {"estado": "mirando", "lugares": []})
        return {"juegos": juegos, "ajustes": self._ajustes(), "visto": self.visto, "tarea": self.tarea, "jugando": self.jugando}

    def personales(self):
        return sorted(a.stem for a in self.temas.glob("*.js") if re.fullmatch(r"[a-z0-9-]+", a.stem) and a.stem not in AJUSTES["color"])

    def _idioma(self):
        return self.base.ajuste("idioma") or "en"

    def _ajustes(self):
        a = {"idioma": self._idioma(), "tema": "sistema", "orden": "nombre", "vista": "lista", "color": "juego", "tono": 275, "animar": "frente", "cuadros": "normal", "actualizar": True,
             **dict.fromkeys(DE_FABRICA, not self.base.ajuste("recibido")),  # en una biblioteca de antes siguen como estaban
             **{c: v for c in AJUSTES if (v := self.base.ajuste(c)) is not None}}
        personales = self.personales()
        if a["color"] not in (*AJUSTES["color"], *personales):
            a["color"] = "juego"  # se borró ese tema
        return {**a, "version": VERSION, "version_lista": self.version_lista, "de_git": actualizar.de_git(), "bienvenida": not self.base.ajuste("recibido"), "personales": personales, "fondo": self.base.ajuste("fondo"), "carpeta": self.base.ajuste("carpeta"), "destino": str(self.destino() or ""),
                "segunda": (segunda := self.base.ajuste("segunda")), "segunda_esta": bool(segunda) and os.path.isdir(segunda)}

    def estado(self, desde="0"):
        self.visto = max(self.visto, int(desde))
        return {"tarea": self.tarea, "jugando": self.jugando, "avisos": [a for a in self.avisos if a["n"] > int(desde)]}

    def avisar(self, clase, **datos):
        self.avisos = [*self.avisos[-19:], {"n": (self.avisos[-1]["n"] if self.avisos else 0) + 1, "clase": clase, **datos}]

    def ver_copias(self, id):
        """Las copias propias y las partidas viejas que la persona ya tenía guardadas."""
        copias_ = [{"cual": f"c{c['id']}", "cuando": c["cuando"], "bytes": c["bytes"], "cuantos": c["cuantos"], "esta": os.path.exists(c["archivo"])} for c in self.base.copias(id)]
        viejas = [{"cual": f"v{n}", "cuando": v["cuando"], "bytes": v["bytes"], "cuantos": v["cuantos"], "esta": all(os.path.exists(p["de"]) for p in v["partes"]),
                   "nota": v.get("nota")} for n, v in enumerate(self._juego(id)["extra"].get("viejas", []))]
        return {"copias": copias_, "viejas": viejas}

    def _fuente(self, j, cual):
        try:
            if cual[0] == "v":
                return poner.DeCarpetas(j["extra"]["viejas"][int(cual[1:])]["partes"])
            return poner.DeZip(next(c["archivo"] for c in self.base.copias(j["id"]) if c["id"] == int(cual[1:])))
        except (StopIteration, LookupError, ValueError, TypeError) as e:
            raise Error("no_existe") from e
        except poner.NoSirve as e:
            raise Error("copia_mala") from e

    def ver_destino(self, id, cual):
        """Dónde iría esa partida. No toca nada: es para mostrarlo antes de confirmar."""
        j = self._juego(id)
        try:
            return {"lugares": poner.destinos(self._fuente(j, cual), j)}
        except poner.SinLugar as e:
            raise Error(str(e)) from e

    def ver_estadisticas(self, por="dia", cuando=None):
        try:
            datos = estadisticas.contar(self.base.sesiones(), por, cuando)
        except (ValueError, OverflowError) as e:
            raise Error("dato_invalido", campo="periodo") from e
        return {**datos, "previas": sum(j["previas"] for j in self.base.juegos() if not j["oculto"])}

    def ver_resumen(self, largo="anio", cuando=None):
        try:
            return estadisticas.resumir(self.base.sesiones(), largo, cuando)
        except (ValueError, OverflowError) as e:
            raise Error("dato_invalido", campo="periodo") from e

    def ver_historia(self, id):
        return {"historia": estadisticas.de_un_juego(self.base.sesiones(self._juego(id)["id"]))}

    def _juego(self, id):
        j = self.base.juego(id)
        if not j:
            raise Error("no_existe")
        return j

    def destino(self):
        """Las copias van al lado de los juegos, en su propia carpeta, sin mezclarse con lo que ya haya."""
        raiz = self.base.ajuste("carpeta")
        if not raiz:
            return None
        ya = next((c for c in buscar.PARTIDAS.values() if Path(raiz, c[0]).is_dir()), None)  # cambiar de idioma no cambia de carpeta
        return Path(raiz, *(ya or buscar.PARTIDAS[self._idioma()]))

    # tareas largas, de a una

    def _de_fondo(self, que, hacer):
        if not self._turno.acquire(blocking=False):
            raise Error("ocupado")
        self.tarea = {"que": que, "hechos": 0, "total": 0}

        def correr():
            try:
                hacer()
            except Exception as e:
                traceback.print_exc()
                self.avisar("inesperado", detalle=f"{type(e).__name__}: {e}")
            finally:
                self.tarea = None
                self._turno.release()
        threading.Thread(target=correr, daemon=True).start()
        return {}

    def _va(self, hechos, total):
        self.tarea = {**(self.tarea or {"que": ""}), "hechos": hechos, "total": total}

    # biblioteca

    def buscar(self):
        raiz = self.base.ajuste("carpeta")
        if not raiz:
            raise Error("sin_carpeta")
        if not os.path.isdir(raiz):
            raise Error("carpeta_no_esta", carpeta=raiz)  # disco desconectado: no se marca nada como borrado
        return self._de_fondo("buscar", lambda: self._buscar(raiz))

    def _buscar(self, raiz):
        conocidos, nuevos = self.base.juegos(), 0
        for j in buscar.buscar(raiz, self._va):
            if j["tipo"] == "pc" and not j["steam"]:
                ya = next((c for c in conocidos if self._es_el_mismo(c, j)), None)
                j["steam"] = ya["steam"] if ya else self._sin_red(steam.adivinar, j["nombre"])
            ya = next((c for c in conocidos if self._es_el_mismo(c, j)), None)
            if ya:
                programa = ya["programa"] if ya["programa"] and os.path.exists(ya["programa"]) else j["programa"]
                self.base.guardar(ya["id"], carpeta=j["carpeta"], programa=programa, extra={**ya["extra"], **j["extra"]}, presente=1)
            else:
                id = j.pop("id")
                while self.base.juego(id):
                    id += "-2"
                self.base.guardar(id, **j, agregado=time.time(), nuevo=int(bool(conocidos)))  # la primera vez son todos nuevos: no hace falta decirlo
                nuevos += 1
        for j in self.base.juegos():
            esta = bool(j["programa"]) and all(map(os.path.exists, [j["programa"], *j["extra"].get("discos", [])]))
            if j["presente"] != esta:
                self.base.guardar(j["id"], presente=int(esta))
        self._completar()
        self._poner_generos()
        self._horas_de_dolphin()
        self._sin_red(self.indice.poner_al_dia)
        self.mirar_partidas()
        self.avisar("busqueda", nuevos=nuevos)

    @staticmethod
    def _es_el_mismo(a, b):
        return (os.path.normcase(a["carpeta"] or "") == os.path.normcase(b["carpeta"]) and a["tipo"] == "pc" == b["tipo"]) \
            or bool(a["steam"] and a["steam"] == b["steam"]) or a["id"] == b["id"]

    def _sin_red(self, hacer, *datos):
        try:
            return hacer(*datos)
        except (OSError, ValueError, KeyError):
            traceback.print_exc()
            if not any(a["clase"] == "sin_red" for a in self.avisos[-3:]):
                self.avisar("sin_red")
            return None

    def _completar(self, solo=None):
        """Trae ficha e imágenes de los que no las tengan."""
        faltan = [j for j in self.base.juegos() if (j["id"] == solo if solo else not j["oculto"] and not j["arte"].get("portada"))]
        de_steam = [j for j in faltan if j["steam"]]
        datos = self._sin_red(steam.fichas, [j["steam"] for j in de_steam]) or {}
        bajadas = []
        for j in de_steam:
            f = datos.get(j["steam"])
            if f:
                cambios = {c: f[c] for c in ("es", "en", "estudio", "anio")}
                if j["nuevo"] or solo or not j["en"]:
                    cambios["nombre"] = f["nombre"]
                self.base.guardar(j["id"], **cambios)
                bajadas += [(j["id"], tipo, [url]) for tipo, url in f["arte"].items() if url]
        bajadas += [(j["id"], "portada", steam.tapas_de_consola(j["extra"]["codigo"])) for j in faltan if j["tipo"] == "dolphin"]
        self.tarea = {"que": "imagenes", "hechos": 0, "total": len(bajadas)}
        listas = []

        def bajar(pedido):
            id, tipo, urls = pedido
            archivo = next((a for u in urls if (a := steam.bajar(u, self.arte / id, tipo))), None)
            listas.append(1)
            self._va(len(listas), len(bajadas))
            return id, tipo, archivo
        with ThreadPoolExecutor(6) as varios:
            for id, tipo, archivo in varios.map(bajar, bajadas):
                if archivo:
                    self._poner_arte(id, tipo, archivo)

    def _poner_generos(self):
        """Pide los géneros que falten. Los que eligió la persona no se tocan."""
        faltan = [j for j in self.base.juegos() if j["steam"] and j["generos"] is None and not j["oculto"]]
        hallados = self._sin_red(steam.generos_de, [j["steam"] for j in faltan]) if faltan else None
        for j in faltan:
            if hallados and j["steam"] in hallados and self.base.juego(j["id"])["generos"] is None:
                self.base.guardar(j["id"], generos=hallados[j["steam"]])

    def al_abrir(self):
        if self._con_windows() and (lugar := acceso.arranque()) and lugar.is_file():
            acceso.con_windows(True, *self._al_arrancar())  # por si la carpeta del programa cambió de lugar
        self.mirar_partidas()
        self._poner_generos()

    def _poner_arte(self, id, tipo, archivo):
        self.base.guardar(id, arte={**self.base.juego(id)["arte"], tipo: archivo})

    def _horas_de_dolphin(self):
        horas = {}
        for usuario in (lugares.carpetas_de_windows()["<winDocuments>"], os.environ["APPDATA"]):
            horas = {**buscar.horas_de_dolphin(Path(usuario, "Dolphin Emulator/Config/TimePlayed.ini")), **horas}
        for j in self.base.juegos():
            if j["tipo"] == "dolphin" and not j["veces"] and not j["previas"] and horas.get(j["extra"]["codigo"]):
                self.base.guardar(j["id"], previas=horas[j["extra"]["codigo"]])

    def agregar(self):
        programa = elegir("programa", "MemoryCard", self.base.ajuste("carpeta") or "")
        if not programa:
            return {}
        carpeta = Path(programa).parent
        repetido = next((j for j in self.base.juegos() if os.path.normcase(j["programa"] or "") == os.path.normcase(programa)), None)
        if repetido:
            self.base.guardar(repetido["id"], oculto=0)
            return {"id": repetido["id"]}
        nombre = buscar.limpiar(carpeta.name)
        id = buscar.identificar(nombre)
        while self.base.juego(id):
            id += "-2"
        self.base.guardar(id, nombre=nombre, carpeta=str(carpeta), programa=programa, agregado=time.time(), steam=self._sin_red(steam.adivinar, nombre))
        self._de_fondo("imagenes", lambda: (self._completar(id), self.mirar_partidas(id)))
        return {"id": id}

    def buscar_en_steam(self, q):
        try:
            return steam.buscar(q)[:8] if q.strip() else []
        except OSError as e:
            raise Error("sin_red") from e

    def cambiar(self, id, **cambios):
        """Lo que la persona corrige de un juego."""
        j = self._juego(id)
        permitido = {"nombre": str, "steam": (int, type(None)), "estado": (str, type(None)), "previas": int, "oculto": int, "nuevo": int, "generos": (list, type(None))}
        for c, v in cambios.items():
            if c not in permitido or not isinstance(v, permitido[c]):
                raise Error("dato_invalido", campo=c)
        if cambios.get("estado") not in ESTADOS or not cambios.get("nombre", "x").strip() or cambios.get("previas", 0) < 0:
            raise Error("dato_invalido", campo="juego")
        otro = bool(cambios.get("steam")) and cambios["steam"] != j["steam"]
        if "generos" in cambios:  # sin lista: que vuelvan los de Steam
            try:
                cambios["generos"] = cambios["generos"] if cambios["generos"] is None else generos.limpiar(cambios["generos"])
            except ValueError as e:
                raise Error("dato_invalido", campo="generos") from e
            cambios["extra"] = {**j["extra"], "generos_a_mano": cambios["generos"] is not None}
        elif otro and not j["extra"].get("generos_a_mano"):
            cambios["generos"] = None
        self.base.guardar(id, **{**cambios, "nuevo": 0})
        if otro:
            self._de_fondo("imagenes", lambda: (self._completar(id), self._poner_generos(), self.mirar_partidas(id)))
        elif "generos" in cambios and cambios["generos"] is None:
            self._poner_generos()
        return {}

    def elegir_programa(self, id):
        j = self._juego(id)
        ruta = elegir("programa", j["nombre"], j["carpeta"] or "")
        if ruta:
            dentro = j["carpeta"] and os.path.normcase(ruta).startswith(os.path.normcase(os.path.join(j["carpeta"], "")))
            self.base.guardar(id, programa=ruta, presente=1, **({} if dentro else {"carpeta": os.path.dirname(ruta)}))
        return {}

    def elegir_imagen(self, id, tipo):
        if tipo not in ("fondo", "portada", "logo"):
            raise Error("dato_invalido", campo="tipo")
        self._juego(id)
        ruta = elegir("imagen", "MemoryCard")
        if ruta:
            archivo = steam.guardar_imagen(Path(ruta).read_bytes(), self.arte / id, tipo)
            if not archivo:
                raise Error("no_es_imagen")
            self._poner_arte(id, tipo, archivo)
        return {}

    def abrir(self, id, que):
        j = self._juego(id)
        ruta = {"juego": j["carpeta"], "copias": next((os.path.dirname(c["archivo"]) for c in self.base.copias(id)), None),
                "partida": next(iter(self.partidas.get(id, {}).get("lugares", [])), None)}.get(que)
        if ruta and os.path.isfile(ruta):
            ruta = os.path.dirname(ruta)
        if not ruta or not os.path.isdir(ruta):
            raise Error("carpeta_no_esta", carpeta=ruta or "")
        os.startfile(ruta)
        return {}

    def ajustar(self, **cambios):
        for c, v in cambios.items():
            if v not in AJUSTES.get(c, ()) and not (c == "color" and v in self.personales()):
                raise Error("dato_invalido", campo=c)
            self.base.ajustar(c, v)
        if "afuera" in cambios:
            self.afuera = cambios["afuera"]
        if "afuera" in cambios or "inicio" in cambios:
            pudo = acceso.con_windows(si := self._con_windows(), *self._al_arrancar())
            if si and not pudo:
                self.avisar("sin_arranque")
            elif si and acceso.frenado():
                self.avisar("arranque_frenado")
        if "actualizar" in cambios:
            self.buscado = float("-inf")
            if not cambios["actualizar"]:
                actualizar.descartar()
                self.version_lista = None
        return {}

    def _con_windows(self):
        return self.afuera or self.base.ajuste("inicio", False)

    def _al_arrancar(self):
        """Con «Abrir con Windows» se ve la ventana. Si solo hay que contar los juegos abiertos por fuera, no."""
        return self._opciones(*([] if self.base.ajuste("inicio") else ["--segundo-plano"]))

    def _opciones(self, *mas):
        return [*mas, *([] if self.datos.resolve() == AQUI / "datos" else ["--datos", str(self.datos.resolve())])]

    # versiones nuevas

    def buscar_version(self):
        """La baja y la deja lista. La instala main() la próxima vez que se abre el programa."""
        if actualizar.de_git():
            raise Error("version_git")
        with self._version:
            try:
                hallada = actualizar.buscar(steam.abrir)
                if hallada and hallada[0].removeprefix("v") != self.version_lista:
                    self.version_lista = actualizar.preparar(*hallada, steam.abrir)
            except actualizar.Mala as e:
                traceback.print_exc()
                raise Error("version_mala") from e
            except actualizar.SinLugar as e:
                raise Error("version_carpeta") from e
            except (OSError, http.client.HTTPException) as e:
                raise Error("version_red") from e
        return {"lista": self.version_lista}

    def _buscar_sola(self):
        antes = self.version_lista
        try:
            lista = self.buscar_version()["lista"]
        except Error:
            return  # sin internet o a medio publicar: se busca otra vez más tarde
        if not self.base.ajuste("actualizar", True):  # se apagó mientras bajaba
            actualizar.descartar()
            self.version_lista = None
        elif lista != antes:
            self.avisar("version_lista", version=lista)

    def mirar_version(self):
        """En segundo plano el programa puede pasar semanas sin cerrarse: si nadie lo está usando, se reinicia solo para instalarla."""
        if self.version_lista:
            if self.afuera and not (self.ventana_abierta() or self.jugando or self.tarea) and buscar_edge():
                self._reabrir("--segundo-plano")
        elif self.base.ajuste("actualizar", True) and not self.jugando and not actualizar.de_git() and time.monotonic() - self.buscado > CADA_VERSION:
            self.buscado = time.monotonic()
            threading.Thread(target=self._buscar_sola, daemon=True).start()

    def reiniciar(self):
        if not self.version_lista:
            raise Error("dato_invalido", campo="version")
        if self.jugando or self.tarea:
            raise Error("jugando" if self.jugando else "ocupado")
        self._reabrir()
        self.cerrar_ventana()
        return {}

    def _reabrir(self, *mas):
        self.relanzar = self._opciones(*mas)
        self.salir = True

    def recibir(self):
        """La bienvenida ya se vio: no aparece más. Activa lo que viene activado, menos lo que se haya apagado ahí."""
        if not self.base.ajuste("recibido"):
            self.base.ajustar("recibido", True)
            if faltan := {c: True for c in DE_FABRICA if self.base.ajuste(c) is None}:
                self.ajustar(**faltan)
        return {}

    def contactar(self, que):
        if que not in CONTACTO:
            raise Error("dato_invalido", campo="que")
        webbrowser.open(CONTACTO[que])
        return {}

    def crear_acceso(self):
        puestos = acceso.crear()
        if not puestos:
            raise Error("acceso")
        return {"puestos": puestos}

    def elegir_fondo(self, quitar=False):
        """Copia la imagen a los datos del programa: si después se mueve o se borra la original, el fondo sigue."""
        lugar = self.arte / "_fondo"
        if quitar:
            for vieja in lugar.glob("fondo-*"):
                vieja.unlink(missing_ok=True)
            self.base.ajustar("fondo", None)
            if self.base.ajuste("color") == "fondo":
                self.base.ajustar("color", "juego")
            return {}
        ruta = elegir("imagen", "MemoryCard")
        if not ruta:
            return {}
        if (pesa := os.path.getsize(ruta)) > FONDO_MAX << 20:
            raise Error("fondo_pesado", mb=round(pesa / 2**20), tope=FONDO_MAX)
        archivo = steam.guardar_imagen(Path(ruta).read_bytes(), lugar, "fondo")
        if not archivo:
            raise Error("no_es_imagen")
        self.base.ajustar("fondo", archivo)
        self.base.ajustar("color", "fondo")
        return {}

    def elegir_carpeta(self):
        ruta = elegir("carpeta", "MemoryCard", self.base.ajuste("carpeta") or "")
        if ruta:
            self.base.ajustar("carpeta", ruta)
            self.buscar()
        return {"elegida": bool(ruta)}

    # partidas

    def mirar_partidas(self, solo=None):
        """Dónde guarda cada juego y si se puede leer desde esta compu."""
        carpetas = lugares.carpetas_de_windows()
        nombres = functools.cache(lambda: lugares.por_nombre(carpetas))
        for j in self.base.juegos():
            if solo in (None, j["id"]) and not j["oculto"]:
                hallados = lugares.lugares(j, self.indice, carpetas, nombres)
                nube = any(ruta.stat().st_file_attributes & 0x401000 for p in hallados for _, ruta in lugares.archivos(p))
                self.partidas[j["id"]] = {"estado": "nube" if nube else "bien" if hallados else "no_se", "lugares": [str(p) for p in hallados]}
        self.indice.soltar()

    def _copiar_uno(self, id):
        """nueva, igual, nube, no_se, sin_carpeta o fallo."""
        self.mirar_partidas(id)
        j, destino = self.base.juego(id), self.destino()
        if not destino or not destino.parent.parent.is_dir():
            return "sin_carpeta"
        try:
            como = "nueva" if copias.copiar(j, self.partidas[id]["lugares"], destino, self.base)["nueva"] else "igual"
            self._espejar(j)
            return como
        except copias.SinPartida:
            return "no_se"
        except copias.SoloEnNube:
            self.partidas[id]["estado"] = "nube"
            return "nube"
        except (copias.Cambiando, OSError):
            traceback.print_exc()
            return "fallo"

    def copiar(self, id=None):
        ids = [self._juego(id)["id"]] if id else [j["id"] for j in self.base.juegos() if not j["oculto"] and (j["presente"] or self.partidas.get(j["id"], {}).get("lugares"))]
        if self.jugando and (not id or id == self.jugando["id"]):
            raise Error("jugando")

        def hacer():
            cuenta = {}
            for n, uno in enumerate(ids):
                self._va(n, len(ids))
                como = self._copiar_uno(uno)
                cuenta[como] = cuenta.get(como, 0) + 1
            self.avisar("copia_uno" if id else "copia_todas", juego=self.base.juego(id)["nombre"] if id else None, como=como if id else None, cuenta=cuenta)
        return self._de_fondo("copiar", hacer)

    def poner(self, id, cual):
        j = self._juego(id)
        return self._poner(j, self._fuente(j, cual), self.ver_destino(id, cual)["lugares"], "puesta")

    def deshacer(self, id):
        """Vuelve a como estaba antes de poner la última partida. Lo que se saca también queda aparte."""
        j = self._juego(id)
        antes = j["extra"].get("puesta")
        if not antes:
            raise Error("no_existe")
        return self._poner(j, poner.DeCarpetas(antes["partes"]), [{"ruta": p["a"]} for p in antes["partes"]], "deshecha", vaciar=True)

    def _poner(self, j, fuente, lugares_, clase, vaciar=False):
        destino = self.destino()
        if not destino or not destino.parent.parent.is_dir():
            raise Error("sin_carpeta")
        self._que_este_cerrado(j)

        def hacer():
            try:
                antes = poner.poner(fuente, lugares_, j, destino, vaciar)
            except poner.NoSirve:
                return self.avisar("copia_mala")
            except copias.SoloEnNube:
                return self.avisar("copia_en_nube")
            except OSError as e:
                traceback.print_exc()
                return self.avisar("no_se_pudo_poner", detalle=e.strerror or str(e))
            self.base.guardar(j["id"], extra={**self.base.juego(j["id"])["extra"], "puesta": None if vaciar else antes})
            self.mirar_partidas(j["id"])
            self.avisar(clase, juego=j["nombre"])
        return self._de_fondo("poner", hacer)

    def _que_este_cerrado(self, j):
        if self.jugando or (j["carpeta"] and j["programa"] and jugar.del_juego(Mirador().rutas(), j)):
            raise Error("juego_abierto")

    # segunda carpeta: opcional, para tener la última partida de cada juego en otro disco o en la nube

    def _espejar(self, j):
        segunda, ultimas = self.base.ajuste("segunda"), self.base.copias(j["id"])
        if not segunda or not ultimas or not os.path.exists(ultimas[0]["archivo"]):
            return False
        try:
            hizo = copias.espejar(ultimas[0], j, segunda)
            self.segunda_falta = False
            return hizo
        except (OSError, copias.SoloEnNube):
            traceback.print_exc()
            if not self.segunda_falta:
                self.segunda_falta = True
                self.avisar("segunda_falta", carpeta=segunda)
            return False

    def elegir_segunda(self, quitar=False):
        """Al dejar de usarla no se borra nada de lo que ya tiene."""
        if quitar:
            self.base.ajustar("segunda", None)
            return {}
        ruta = elegir("carpeta", "MemoryCard", self.base.ajuste("segunda") or "")
        if not ruta:
            return {}
        if self.destino() and _dentro(ruta, self.destino()):
            raise Error("segunda_misma")
        juegos = [j for j in self.base.juegos() if j["copias"]]
        pesa = sum(j["ultima_copia"] for j in juegos)
        if shutil.disk_usage(ruta).free < pesa * 1.1:
            raise Error("segunda_sin_lugar")

        def hacer():
            self.base.ajustar("segunda", ruta)
            self.segunda_falta = False
            for n, j in enumerate(juegos):
                self._va(n, len(juegos))
                self._espejar(j)
            if not self.segunda_falta:
                self.avisar("segunda_lista", carpeta=ruta)
        return self._de_fondo("segunda", hacer)

    # borrar: siempre a la papelera, nunca para siempre

    def limpiar(self):
        """Saca las versiones viejas de las copias. Solo si la persona lo pide."""
        sobran = [c for j in self.base.juegos() for c in copias.sobrantes(j["id"], self.base)]

        def hacer():
            estan = [c["archivo"] for c in sobran if os.path.exists(c["archivo"])]
            try:
                if estan and papelera.entra(estan[0], sum(map(os.path.getsize, estan))) == "no_entra":
                    raise papelera.NoFue("no entra")
                if estan:
                    papelera.tirar(estan)
            except papelera.NoFue as e:
                return self.avisar("no_se_pudo_borrar", detalle=str(e))
            for c in sobran:
                self.base.borrar_copia(c["id"])
            self.avisar("limpio", cuantas=len(sobran))
        return self._de_fondo("borrar", hacer)

    def _que_borrar(self, j):
        """Las rutas que son solo de este juego. Ante la duda no borra: que lo haga la persona desde Windows."""
        raiz = self.base.ajuste("carpeta")
        rutas = j["extra"].get("discos") if j["tipo"] == "dolphin" else [j["carpeta"]]
        if not j["presente"] or not raiz or not rutas or not all(r and os.path.exists(r) for r in rutas):
            raise Error("borrar_no_esta")
        for r in rutas:
            if not _dentro(r, raiz) or os.path.realpath(r) != os.path.realpath(raiz) + os.path.abspath(r)[len(os.path.abspath(raiz)):]:
                raise Error("borrar_afuera")  # está en otro lado, es la carpeta de todos los juegos o es un acceso a otra carpeta
            if any(_dentro(r, Path(raiz, n), igual=True) for n, _ in buscar.PARTIDAS.values()):
                raise Error("borrar_afuera")
            for otro in self.base.juegos():
                suyas = [otro["carpeta"], otro["programa"], *otro["extra"].get("discos", [])]
                if otro["id"] != j["id"] and any(s and _dentro(s, r, igual=True) for s in suyas):
                    raise Error("borrar_compartida", otro=otro["nombre"])
        return rutas

    def ver_borrado(self, id):
        """Qué se borraría, cuánto pesa y si la partida está a salvo. No toca nada."""
        j = self._juego(id)
        rutas = self._que_borrar(j)
        self.mirar_partidas(id)
        pesa = sum(map(_pesar, rutas))
        return {"rutas": rutas, "bytes": pesa, "papelera": papelera.entra(rutas[0], pesa), "partida": self.partidas.get(id, {}).get("estado", "no_se")}

    def borrar(self, id, sin_copia=None):
        """Primero copia la partida y la comprueba; recién ahí manda el juego a la papelera.

        `sin_copia` dice qué aviso aceptó la persona (no_se o nube). Si falla por otra cosa, no se borra."""
        j = self._juego(id)
        rutas = self._que_borrar(j)
        self._que_este_cerrado(j)

        def hacer():
            como = self._copiar_uno(id)
            if como in ("nueva", "igual"):
                try:
                    ultima = self.base.copias(id)[0]
                    with zipfile.ZipFile(ultima["archivo"]) as z:
                        como = "fallo" if z.testzip() else como
                except (OSError, zipfile.BadZipFile):
                    como = "fallo"
            if como not in ("nueva", "igual") and (como not in ("no_se", "nube") or como != sin_copia):
                return self.avisar("borrar_sin_copia", juego=j["nombre"])
            try:
                self._que_este_cerrado(j)
                if papelera.entra(rutas[0], sum(map(_pesar, rutas))) == "no_entra":
                    return self.avisar("borrar_no_entra", juego=j["nombre"])
                papelera.tirar(rutas)
            except Error:
                return self.avisar("juego_abierto")
            except papelera.NoFue as e:
                return self.avisar("no_se_pudo_borrar", detalle=str(e))
            finally:
                self.base.guardar(id, presente=int(all(map(os.path.exists, rutas))))
            self.mirar_partidas(id)
            self.avisar("borrado", juego=j["nombre"])
        return self._de_fondo("borrar", hacer)

    def elegir_lugar(self, id, quitar=False):
        j = self._juego(id)
        ruta = None if quitar else elegir("carpeta", j["nombre"], os.environ["LOCALAPPDATA"])
        if ruta or quitar:
            if ruta and not lugares.tiene_partida(ruta):
                raise Error("carpeta_sin_partida")
            self.base.guardar(id, lugares=[ruta] if ruta else [])
            self.mirar_partidas(id)
        return {}

    # jugar

    def jugar(self, id, disco=0):
        j = self._juego(id)
        if not self.jugando and (not j["programa"] or not os.path.exists(j["programa"])):
            raise Error("programa_no_esta")
        if not self._ocupar(j):
            raise Error("jugando")
        try:
            jugar.abrir(j["programa"], jugar.argumentos(j, disco))
        except jugar.NoAbre as e:
            self.jugando = None
            raise Error("no_abre", codigo=e.codigo) from e
        threading.Thread(target=self._contar, args=(j,), daemon=True).start()
        return {}

    def _ocupar(self, j):
        """Se cuenta un juego por vez."""
        with self._lugar:
            if self.jugando:
                return False
            self.jugando = {"id": j["id"], "nombre": j["nombre"], "abierto": 0, "estado": "abriendo"}
            return True

    def vigilar(self):
        """Mientras esté activado, cuenta los juegos que se abren sin MemoryCard."""
        mirador, abierta = Mirador(), False
        while True:
            time.sleep(VIGILAR)
            if abierta and not self.ventana_abierta() and not self.tarea:
                self.indice.soltar()
            abierta = self.ventana_abierta()
            if self.con_ventana:
                self.mirar_version()
            if self.afuera and not self.jugando:
                self.mirar_afuera(mirador)

    def mirar_afuera(self, mirador):
        try:
            j = jugar.por_fuera(mirador.rutas(), self.base.juegos(), self.base.ajuste("carpeta"))
        except OSError:
            return  # Windows no dio la lista: se vuelve a mirar enseguida
        if j and self._ocupar(j):
            self._contar(j, afuera=True)

    def _contar(self, j, afuera=False):
        id, mirador, cuenta, sesion, anotado = j["id"], Mirador(), jugar.Cuenta(time.monotonic()), None, 0
        final = "terminado"
        try:
            while True:
                rutas = mirador.rutas()
                pids = jugar.del_juego(rutas, j)
                como = cuenta.pulso(time.monotonic(), bool(pids), al_frente() in pids, jugar.launcher_abierto(rutas, j))
                if pids and sesion is None:
                    sesion = self.base.empezar_sesion(id, time.time())
                    self.base.guardar(id, nuevo=0, **({"estado": "jugando"} if j["estado"] in (None, "pendiente", "pausado") else {}))
                    if not afuera:
                        self.cerrar_ventana()
                        self.indice.soltar()
                self.jugando = {**self.jugando, "abierto": cuenta.abierto, "estado": "jugando" if sesion else "abriendo"}
                if sesion and cuenta.abierto - anotado >= ANOTAR:
                    anotado = cuenta.abierto
                    self.base.anotar_sesion(sesion, time.time(), cuenta.abierto, cuenta.frente)
                if como in ("terminado", "no_abrio"):
                    final = como
                    break
                time.sleep(CADA)
            if sesion:
                self.base.anotar_sesion(sesion, time.time(), cuenta.abierto, cuenta.frente)
        except Exception as e:
            traceback.print_exc()
            self.avisar("inesperado", detalle=f"{type(e).__name__}: {e}")
        como = self._copiar_uno(id) if sesion else None
        if not afuera or self.ventana_abierta() or como in ("fallo", "nube"):  # sin ventana, solo se guarda para después lo que salió mal
            self.avisar("sesion" if final == "terminado" else "no_abrio", juego=j["nombre"], abierto=cuenta.abierto, como=como)
        if not afuera:
            self.abrir_ventana()
        self.jugando = None

    # ventana

    def ventana_abierta(self):
        return self.ventana is not None and self.ventana.poll() is None

    def abrir_ventana(self):
        if not self.con_ventana or self.ventana_abierta():
            return
        edge = buscar_edge()
        if not edge:
            webbrowser.open(self.url)
            return
        self.ventana = subprocess.Popen([
            str(edge), f"--app={self.url}", f"--user-data-dir={self.datos / 'ventana'}", "--window-size=1320,860", "--no-first-run",
            "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-background-mode", "--disable-component-update",
            "--hide-crash-restore-bubble", "--disable-features=Translate,msEdgeSidebarV2,msHubApps,msStartupBoost"])

    def cerrar_ventana(self):
        if self.ventana_abierta():
            cerrar_ventanas(self.ventana.pid)

    def mostrar(self, renovar=False):
        """Lo pide quien abre el programa otra vez. Si llegó una versión nueva y acá no hay nada en curso, le deja el lugar."""
        if self.salir:
            return {"sale": True}
        if not self.ventana_abierta():
            if renovar and not self.jugando and not self.tarea:
                self.salir = True
                return {"sale": True}
            threading.Thread(target=self.al_abrir, daemon=True).start()
        self.abrir_ventana()
        return {}

    def esperar(self):
        """Sigue vivo mientras haya ventana, juego o copia en curso, o si tiene que contar los juegos abiertos por fuera."""
        while not self.salir:
            time.sleep(.5)
            abierta = self.ventana is None or self.ventana.poll() is None
            if not self.con_ventana or abierta or self.jugando or self.tarea or self.afuera:
                continue
            return


def _firma():
    """Cambia cuando se actualiza el programa."""
    return zlib.crc32(repr([(a.name, a.stat().st_size, int(a.stat().st_mtime)) for a in sorted((AQUI / "memcard").glob("*.py"))]).encode())


def _ya_abierto(archivo, callado=False):
    """Si ya está andando, le pide que muestre la ventana. Si el que anda es de una versión anterior, espera a que le deje el lugar."""
    try:
        d = json.loads(archivo.read_text())
        url = f"http://127.0.0.1:{d['puerto']}"
        cuerpo = None if callado else json.dumps({"renovar": True} if d.get("firma", _firma()) != _firma() else {}).encode()
        pedido = urllib.request.Request(f"{url}/api/{'estado' if callado else 'mostrar'}", cuerpo, {"Cookie": f"mc={d['clave']}", "Origin": url})
        with urllib.request.urlopen(pedido, timeout=3) as r:
            if not json.load(r).get("sale"):
                return True
    except (OSError, ValueError, KeyError):
        return False
    tope = time.monotonic() + 10
    while archivo.exists() and time.monotonic() < tope:
        time.sleep(.1)
    return False


def main():
    opciones = argparse.ArgumentParser(description="MemoryCard")
    opciones.add_argument("--datos", default=AQUI / "datos", help="dónde guardar la biblioteca")
    opciones.add_argument("--puerto", type=int, default=0)
    opciones.add_argument("--sin-ventana", action="store_true", help="para programar: imprime la dirección y no abre nada")
    opciones.add_argument("--segundo-plano", action="store_true", help="para arrancar con Windows: cuenta los juegos abiertos por fuera, sin mostrar la ventana")
    o = opciones.parse_args()
    datos = Path(o.datos)
    datos.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None:  # con doble clic no hay consola: los errores van a un archivo
        sys.stdout = sys.stderr = open(datos / "errores.txt", "w", encoding="utf-8", buffering=1)
    abierto = datos / "abierto.json"
    if not o.sin_ventana and _ya_abierto(abierto, o.segundo_plano):
        return
    sin_instalar = False
    if not o.sin_ventana and actualizar.lista():
        try:
            actualizar.instalar()
            return actualizar.abrir_de_nuevo(*sys.argv[1:])
        except (OSError, actualizar.Mala):
            traceback.print_exc()
            sin_instalar = True
    programa = Programa(datos, not o.sin_ventana)
    if sin_instalar:  # sigue con la versión de siempre, y no insiste enseguida
        programa.avisar("no_actualizo")
        programa.buscado = time.monotonic()
    if o.segundo_plano and not programa.afuera:  # quedó el acceso directo, pero ya se desactivó
        return programa.base.cerrar()
    programa.acciones["mostrar"] = programa.mostrar
    s = servidor.crear(programa, o.puerto)
    programa.url = f"http://127.0.0.1:{s.server_port}/?k={s.clave}"
    abierto.write_text(json.dumps({"puerto": s.server_port, "clave": s.clave, "firma": _firma()}))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    if o.sin_ventana:
        print(programa.url, flush=True)
    if not o.segundo_plano:
        programa.abrir_ventana()
        threading.Thread(target=programa.al_abrir, daemon=True).start()
    threading.Thread(target=programa.vigilar, daemon=True).start()
    try:
        programa.esperar()
    except KeyboardInterrupt:
        pass
    finally:
        abierto.unlink(missing_ok=True)
        s.shutdown()
        programa.base.cerrar()
    if programa.relanzar is not None:
        if programa.ventana:
            try:
                programa.ventana.wait(10)  # si la vieja no terminó de cerrarse, la nueva se cierra con ella
            except subprocess.TimeoutExpired:
                pass
        actualizar.abrir_de_nuevo(*programa.relanzar)
