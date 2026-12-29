"""Pruebas. Usan carpetas inventadas: nunca tocan partidas ni juegos de verdad.   python pruebas.py"""

import hashlib
import http.client
import io
import json
import os
import subprocess
import sys
import sqlite3
import tempfile
import threading
import time
import unittest
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock

from memcard import VERSION, acceso, actualizar, buscar, copias, estadisticas, generos, jugar, lugares, poner, principal, procesos, servidor, steam
from memcard.base import Base


class ConCarpeta(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)

    def crear(self, ruta, datos=b"x"):
        r = self.t / ruta
        r.parent.mkdir(parents=True, exist_ok=True)
        r.write_bytes(datos if isinstance(datos, bytes) else datos.encode())
        return r


class Buscar(ConCarpeta):
    def test_nombre_limpio(self):
        for sucio, limpio in {"Rain.World.v1.9.07b.Incl.ALL.DLC": "Rain World", "OMORI.Build.8879120": "OMORI", "Expedition 33": "Expedition 33",
                              "The.NOexistenceN.of.you.AND.me": "The NOexistenceN of you AND me", "Yunyun_Syndrome": "Yunyun Syndrome",
                              "Grand Theft Auto V": "Grand Theft Auto V"}.items():
            self.assertEqual(buscar.limpiar(sucio), limpio)

    def test_ignora_instaladores_y_encuentra_el_numero(self):
        self.crear("j/a/_CommonRedist/oalinst.exe", b"x" * 900)
        self.crear("j/a/Mi Juego/Juego.exe")
        self.crear("j/a/Mi Juego/UnityCrashHandler64.exe", b"x" * 900)
        self.crear("j/a/Mi Juego/tools/Editor/Cosa.exe")
        self.crear("j/a/Mi Juego/datos/steam_appid.txt", "4321\n")
        self.crear("j/a/Mi Juego/Juego_Data/app.info", "Estudio\nMi Juego")
        [j] = buscar.buscar(self.t / "j")
        self.assertEqual((j["nombre"], Path(j["programa"]).name, j["steam"], Path(j["carpeta"]).name), ("Mi Juego", "Juego.exe", 4321, "Mi Juego"))
        self.assertEqual(j["extra"]["unity"], [["Estudio", "Mi Juego"]])

    def test_prefiere_el_lanzador_entre_iguales(self):
        for r in ("Cap3/Cap3.exe", "Launcher/launcher.exe", "Cap4/Cap4.exe", "Cap4/Pro/Binaries/Win64/Pro-Win64-Shipping.exe"):
            self.crear(f"j/p/Un Juego/{r}")
        [j] = buscar.buscar(self.t / "j")
        self.assertEqual(Path(j["programa"]).name, "launcher.exe")
        self.assertEqual(j["extra"]["unreal"], ["Pro"])

    def test_lo_que_no_es_juego(self):
        self.crear("j/driver/setup64/algo.exe")
        self.crear("j/driver/x/algo.sys")
        self.crear("j/claves/prod.keys")
        self.crear("j/Partidas guardadas/Juego/juego.exe")
        self.assertEqual(buscar.buscar(self.t / "j"), [])

    def test_discos_de_dolphin(self):
        def disco(codigo, n):
            return codigo + bytes([n]) + b"\0" * 0x300
        self.crear("j/d/Dolphin-x64/Dolphin.exe")
        self.crear("j/d/Dolphin-x64/r/Cosa, The - Dos (USA) (Disc 2).iso", disco(b"GXXE01", 1))
        self.crear("j/d/Dolphin-x64/r/Cosa, The - Dos (USA) (Disc 1).nkit.iso", disco(b"GXXE01", 0))
        self.crear("j/d/Dolphin-x64/r/Otro (Europe).rvz", b"RVZ\1" + b"\0" * 0x54 + disco(b"SXXP01", 0))
        a, b = sorted(buscar.buscar(self.t / "j"), key=lambda j: j["id"])
        self.assertEqual((a["nombre"], [Path(d).name[-12:] for d in a["extra"]["discos"]]), ("The Cosa - Dos", ["c 1).nkit.iso"[1:], "(Disc 2).iso"]))
        self.assertEqual((b["nombre"], b["extra"]["codigo"]), ("Otro", "SXXP01"))

    def test_horas_de_dolphin(self):
        a = self.crear("TimePlayed.ini", "[TimePlayed]\nGXXE01 = 0x000000000436e567\n")
        self.assertEqual(buscar.horas_de_dolphin(a), {"GXXE01": 70706})
        self.assertEqual(buscar.horas_de_dolphin(self.t / "no"), {})


LISTA = """\
Juego Uno:
  files:
    "<base>/Uno.exe":
      when:
        - os: windows
    "<base>/www/save":
      tags:
        - save
    "<winLocalAppData>/Uno/Config":
      tags:
        - config
    "<winDocuments>/Uno/<storeUserId>":
      tags:
        - config
        - save
    "<home>/Library/Uno":
      tags:
        - save
  steam:
    id: 11
Sin Numero:
  files:
    "<base>/x":
      tags:
        - save
"""


class Lugares(ConCarpeta):
    def setUp(self):
        super().setUp()
        casa = self.t / "casa"
        self.c = {"<winLocalAppDataLow>": str(casa / "Low"), "<winLocalAppData>": str(casa / "Local"), "<winAppData>": str(casa / "Roaming"),
                  "<winDocuments>": str(casa / "Doc"), "<winPublic>": str(casa / "Pub"), "<winProgramData>": str(casa / "PD"), "<home>": str(casa)}
        self.indice = mock.Mock(rutas=lambda n: lugares.hacer_indice(LISTA.splitlines(True)).get(n, []))

    def juego(self, **k):
        return {"id": "uno", "nombre": "Juego Uno", "tipo": "pc", "carpeta": str(self.t / "j/Uno"), "programa": str(self.t / "j/Uno/Uno.exe"),
                "steam": None, "extra": {}, "lugares": [], **k}

    def ver(self, **k):
        return [str(p.relative_to(self.t)).replace("\\", "/") for p in lugares.lugares(self.juego(**k), self.indice, self.c)]

    def test_lista_publica(self):
        self.assertEqual(lugares.hacer_indice(LISTA.splitlines(True)), {11: ["<base>/www/save", "<winDocuments>/Uno/<storeUserId>"]})
        self.crear("j/Uno/www/save/file1.rpgsave")
        self.crear("casa/Doc/Uno/7656/a.sav")
        self.assertEqual(sorted(self.ver(steam=11)), ["casa/Doc/Uno/7656", "j/Uno/www/save"])

    def test_copias_que_no_son_de_steam(self):
        self.crear("casa/Pub/Documents/Steam/RUNE/77/save000.sav")
        self.crear("casa/Roaming/GSE Saves/77/achievements.json")
        self.assertEqual(self.ver(steam=77), ["casa/Pub/Documents/Steam/RUNE/77"])

    def test_motores(self):
        self.crear("casa/Low/Estudio/Cosa/slot1.dat")
        self.crear("casa/Local/Proy/Saved/SaveGames/1.sav")
        self.assertEqual(self.ver(extra={"unity": [["Estudio", "Cosa"]], "unreal": ["Proy"]}), ["casa/Low/Estudio/Cosa", "casa/Local/Proy/Saved/SaveGames"])

    def test_por_nombre_solo_si_no_hay_otra(self):
        self.crear("casa/Local/Juego Uno/perfil.dat")
        self.assertEqual(self.ver(), ["casa/Local/Juego Uno"])
        self.crear("j/Uno/www/save/file1.rpgsave")
        self.assertEqual(self.ver(steam=11), ["j/Uno/www/save"])

    def test_el_elegido_manda(self):
        self.crear("j/Uno/www/save/file1.rpgsave")
        r = self.crear("otro/lugar/a.sav").parent
        self.assertEqual(self.ver(steam=11, lugares=[str(r)]), ["otro/lugar"])

    def test_registros_y_ajustes_no_son_partida(self):
        for r in ("Player.log", "Player-prev.log", "GPUCache/data_0", "Crashes/x/a.sav", "options.ini", "achievements.json", "config.rpgsave", "settings.dat"):
            self.assertFalse(lugares.es_partida(r), r)
        for r in ("sav", "file1.rpgsave", "filech1_0", "0001.png", "76/SaveGameData_0.sav", "save_slot0"):
            self.assertTrue(lugares.es_partida(r), r)
        self.crear("casa/Low/Estudio/Cosa/Player.log")
        self.assertEqual(self.ver(extra={"unity": [["Estudio", "Cosa"]]}), [])

    def test_dolphin(self):
        self.crear("casa/Doc/Dolphin Emulator/GC/USA/Card A/01-GXXE-uno.gci")
        self.crear("casa/Doc/Dolphin Emulator/GC/USA/Card A/01-GYYE-otro.gci")
        self.crear("casa/Doc/Dolphin Emulator/Wii/title/00010000/53585850/data/s.dat")
        self.assertEqual(self.ver(tipo="dolphin", extra={"codigo": "GXXE01"}), ["casa/Doc/Dolphin Emulator/GC/USA/Card A/01-GXXE-uno.gci"])
        self.assertEqual(self.ver(tipo="dolphin", extra={"codigo": "SXXP01"}), ["casa/Doc/Dolphin Emulator/Wii/title/00010000/53585850/data"])

    def test_siempre_en_el_mismo_orden(self):
        codigo = "from memcard import lugares; from pathlib import Path; print([p.name for p in lugares._sin_repetir(Path('C:/a', c) for c in 'dcba')])"
        for semilla in "123456":
            r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": semilla}, cwd=Path(__file__).parent)
            self.assertEqual(r.stdout.strip(), "['a', 'b', 'c', 'd']")

    def test_simbolizar_ida_y_vuelta(self):
        r = self.crear("casa/Low/E/C/a.sav")
        s = lugares.simbolizar(r, self.t / "j", self.c)
        self.assertEqual((s, lugares.concretar(s, self.t / "j", self.c)), ("<winLocalAppDataLow>/E/C/a.sav", [r]))


class Copias(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.base = Base(self.t / "b.db")
        self.addCleanup(self.base.cerrar)
        self.base.guardar("uno", nombre="Uno: el juego?")
        self.j = {"id": "uno", "nombre": "Uno: el juego?", "steam": 1, "carpeta": str(self.t / "j")}
        self.partida = self.crear("p/a.sav", "uno")
        self.reloj = 1_700_000_000

    def copiar(self):
        self.reloj += 60
        return copias.copiar(self.j, [self.t / "p"], self.t / "c", self.base, self.reloj)["nueva"]

    def test_copia_y_no_repite(self):
        self.crear("p/Player.log")
        self.assertTrue(self.copiar())
        self.assertFalse(self.copiar())
        self.partida.write_text("dos")
        self.assertTrue(self.copiar())
        [nueva, vieja] = self.base.copias("uno")
        with zipfile.ZipFile(nueva["archivo"]) as z:
            self.assertEqual((z.read("0/a.sav"), sorted(z.namelist())), (b"dos", ["0/a.sav", copias.FICHA]))
        self.assertEqual(Path(vieja["archivo"]).parent.name, "Uno el juego")
        self.assertEqual(self.partida.read_text(), "dos")

    def test_si_borraron_la_copia_la_hace_de_nuevo(self):
        self.copiar()
        os.remove(self.base.copias("uno")[0]["archivo"])
        self.assertTrue(self.copiar())

    def test_no_borra_copias_por_su_cuenta(self):
        for n in range(8):
            self.partida.write_text(str(n))
            self.copiar()
        self.assertEqual((len(self.base.copias("uno")), len(list((self.t / "c").rglob("*.zip")))), (8, 8))

    def test_sobrantes_deja_cinco_o_dos_y_nunca_la_ultima(self):
        for n in range(8):
            self.partida.write_text(str(n))
            self.copiar()
        lista = [c["id"] for c in self.base.copias("uno")]
        self.assertEqual([c["id"] for c in copias.sobrantes("uno", self.base)], lista[5:])
        with mock.patch.object(copias, "PESADO", 1):
            self.assertEqual([c["id"] for c in copias.sobrantes("uno", self.base)], lista[2:])

    def test_segunda_carpeta_guarda_solo_la_ultima(self):
        segunda = self.t / "usb"
        for n, hizo in (("uno", True), ("uno", False), ("dos", True)):
            self.partida.write_text(n)
            self.copiar()
            if not segunda.exists():
                with self.assertRaises(FileNotFoundError):
                    copias.espejar(self.base.copias("uno")[0], self.j, segunda)
                segunda.mkdir()
            self.assertEqual(copias.espejar(self.base.copias("uno")[0], self.j, segunda), hizo)
        [z] = segunda.rglob("*.*")
        z.write_bytes(bytes(z.stat().st_size))  # del mismo tamaño pero arruinada: se vuelve a hacer
        self.assertTrue(copias.espejar(self.base.copias("uno")[0], self.j, segunda))
        with zipfile.ZipFile(z) as z:
            self.assertEqual(z.read("0/a.sav"), b"dos")

    def test_sin_partida(self):
        self.partida.rename(self.t / "p/options.ini")
        with self.assertRaises(copias.SinPartida):
            self.copiar()
        self.assertFalse((self.t / "c").exists())

    def test_solo_en_la_nube(self):
        error = OSError(22, "nube")
        error.winerror = 362
        with mock.patch.object(copias.hashlib, "file_digest", side_effect=error), self.assertRaises(copias.SoloEnNube):
            self.copiar()
        self.assertEqual(self.base.copias("uno"), [])

    def test_si_cambia_mientras_copia_no_queda_a_medias(self):
        normal, veces = copias._comprobar, []

        def cambia(archivo, lista):
            veces.append(1)
            if len(veces) == 1:
                self.partida.write_text("nueva")
                raise copias.Cambiando("a.sav")
            normal(archivo, lista)
        with mock.patch.object(copias, "_comprobar", cambia), mock.patch.object(copias.time, "sleep"):
            self.assertTrue(self.copiar())
        [c] = self.base.copias("uno")
        with zipfile.ZipFile(c["archivo"]) as z:
            self.assertEqual(z.read("0/a.sav"), b"nueva")
        self.assertEqual(list((self.t / "c").rglob("*.a-medias")), [])

    def test_no_acepta_una_copia_danada(self):
        with mock.patch.object(copias.zipfile.ZipFile, "write", lambda z, r, n: z.writestr(n, b"roto")), mock.patch.object(copias.time, "sleep"):
            with self.assertRaises(copias.Cambiando):
                self.copiar()
        self.assertEqual((self.base.copias("uno"), list((self.t / "c").rglob("*.*"))), ([], []))


class Poner(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.base = Base(self.t / "b.db")
        self.addCleanup(self.base.cerrar)
        self.base.guardar("uno", nombre="Uno")
        self.j = {"id": "uno", "nombre": "Uno", "steam": 1, "carpeta": str(self.t / "j"), "tipo": "pc", "extra": {}}
        self.win = {"<winAppData>": str(self.t / "app")}
        self.crear("app/Uno/a.sav", "vieja")
        self.crear("app/Uno/sub/b.sav", "b vieja")
        with mock.patch.object(copias, "carpetas_de_windows", return_value=self.win):
            copias.copiar(self.j, [self.t / "app/Uno"], self.t / "c", self.base)
        self.fuente = poner.DeZip(self.base.copias("uno")[0]["archivo"])

    def estado(self, donde="app/Uno"):
        r = self.t / donde
        return {str(p.relative_to(r)).replace("\\", "/"): p.read_text() for p in r.rglob("*") if p.is_file()}

    def poner(self, fuente=None, **mas):
        fuente = fuente or self.fuente
        return poner.poner(fuente, poner.destinos(fuente, self.j, self.win), self.j, self.t / "c", **mas)

    def test_pone_y_deshace_sin_perder_nada(self):
        self.crear("app/Uno/a.sav", "nueva")
        self.crear("app/Uno/c.sav", "de ahora")
        self.crear("app/Uno/Player.log", "registro")
        antes = self.poner()
        self.assertEqual(self.estado(), {"a.sav": "vieja", "sub/b.sav": "b vieja", "Player.log": "registro"})
        self.assertEqual({p.read_text() for p in (self.t / "c").rglob("*.sav")}, {"nueva", "de ahora", "b vieja"})
        poner.poner(poner.DeCarpetas(antes["partes"]), [{"ruta": p["a"]} for p in antes["partes"]], self.j, self.t / "c", vaciar=True)
        self.assertEqual(self.estado(), {"a.sav": "nueva", "sub/b.sav": "b vieja", "c.sav": "de ahora", "Player.log": "registro"})

    def test_juego_recien_instalado_sin_partida(self):
        (self.t / "app").rename(self.t / "app-vieja")
        antes = self.poner()
        self.assertEqual(self.estado(), {"a.sav": "vieja", "sub/b.sav": "b vieja"})
        poner.poner(poner.DeCarpetas(antes["partes"]), [{"ruta": p["a"]} for p in antes["partes"]], self.j, self.t / "c", vaciar=True)
        self.assertEqual(self.estado(), {})

    def test_si_falla_en_el_medio_queda_como_estaba(self):
        self.crear("app/Uno/a.sav", "nueva")
        self.crear("app/Uno/c.sav", "de ahora")
        antes, normal, veces = self.estado(), os.replace, []

        def falla(a, b):
            veces.append(1)
            if len(veces) == 2:
                raise PermissionError("en uso")
            normal(a, b)
        with mock.patch.object(poner.os, "replace", falla), self.assertRaises(PermissionError):
            self.poner()
        self.assertEqual(self.estado(), antes)

    def test_copia_danada_no_toca_nada(self):
        antes = self.estado()
        with mock.patch.object(poner.DeZip, "volcar", side_effect=zipfile.BadZipFile), self.assertRaises(zipfile.BadZipFile):
            self.poner()
        self.assertEqual(self.estado(), antes)
        with self.assertRaises(poner.NoSirve):
            poner.DeZip(self.crear("rota.zip", "no es un zip"))

    def test_otro_numero_de_usuario(self):
        vieja = self.crear("viejas/Dos/slot.sav", "x").parent
        f = poner.DeCarpetas([{"de": str(vieja), "a": "<winAppData>/Dos/76561190000000001/save"}])
        self.assertEqual([(Path(d["ruta"]).parts[-3:], d["cambio"]) for d in poner.destinos(f, self.j, self.win)], [(("Dos", "76561190000000001", "save"), False)])
        self.crear("app/Dos/76561190000000002/save/slot.sav", "y")
        [d] = poner.destinos(f, self.j, self.win)
        self.assertEqual((Path(d["ruta"]).parts[-2:], d["cambio"], d["existe"]), (("76561190000000002", "save"), True, True))
        self.crear("app/Dos/76561190000000003/save/slot.sav", "z")
        self.assertFalse(poner.destinos(f, self.j, self.win)[0]["cambio"])

    def test_el_numero_de_usuario_adentro_de_la_carpeta(self):
        self.crear("viejas/Dos/76561190000000001/slot.sav", "de 2023")
        self.crear("viejas/Dos/ajustes.sav", "comun")
        self.crear("app/Dos/76561190000000002/slot.sav", "de hoy")
        f = poner.DeCarpetas([{"de": str(self.t / "viejas/Dos"), "a": "<winAppData>/Dos"}])
        self.assertTrue(poner.destinos(f, self.j, self.win)[0]["cambio"])
        antes = self.poner(f)
        self.assertEqual(self.estado("app/Dos"), {"76561190000000002/slot.sav": "de 2023", "ajustes.sav": "comun"})
        poner.poner(poner.DeCarpetas(antes["partes"]), [{"ruta": p["a"]} for p in antes["partes"]], self.j, self.t / "c", vaciar=True)
        self.assertEqual(self.estado("app/Dos"), {"76561190000000002/slot.sav": "de hoy"})

    def test_cuando_no_se_sabe_donde_va(self):
        for a, motivo in ((None, "no_se_donde"), ("<base>/save", "falta_instalar"), ("<raro>/x", "no_se_donde"), ("<winAppData>/../../x", "no_se_donde")):
            with self.assertRaises(poner.SinLugar) as e:
                poner.destinos(poner.DeCarpetas([{"de": str(self.t), "a": a}]), self.j, self.win)
            self.assertEqual(str(e.exception), motivo)

    def test_un_solo_archivo(self):
        f = poner.DeCarpetas([{"de": str(self.crear("viejas/x.gci", "memoria")), "a": "<winAppData>/Card A/x.gci"}])
        self.poner(f)
        self.assertEqual(self.estado("app/Card A"), {"x.gci": "memoria"})

    def test_las_viejas_no_se_tocan(self):
        vieja = self.crear("viejas/Uno/a.sav", "de 2023").parent
        self.poner(poner.DeCarpetas([{"de": str(vieja), "a": "<winAppData>/Uno"}]))
        self.assertEqual((self.estado(), self.estado("viejas/Uno")), ({"a.sav": "de 2023"}, {"a.sav": "de 2023"}))


class Jugar(unittest.TestCase):
    def contar(self, pulsos):
        c = jugar.Cuenta(0)
        return c, [c.pulso(*p) for p in pulsos]

    def test_cuenta_abierto_y_al_frente(self):
        c, e = self.contar([(2, 0, 0), (4, 1, 1), (6, 1, 1), (8, 1, 0), (10, 0, 0), (30, 0, 0)])
        self.assertEqual((c.abierto, c.frente, e[0], e[-2], e[-1]), (4, 2, "esperando", "esperando", "terminado"))

    def test_un_programa_que_abre_otro_es_una_sola_sesion(self):
        c, e = self.contar([(2, 1, 1), (4, 1, 1), (6, 0, 0), (14, 0, 0), (16, 1, 1), (18, 1, 1)])
        self.assertEqual((c.abierto, "terminado" in e), (4, False))

    def test_suspendida_no_cuenta(self):
        c, _ = self.contar([(2, 1, 1), (4, 1, 1), (9000, 1, 1), (9002, 1, 1)])
        self.assertEqual(c.abierto, 4)

    def test_no_abrio(self):
        self.assertEqual(self.contar([(60, 0, 0), (121, 0, 0)])[1], ["esperando", "no_abrio"])

    def test_con_launcher_espera_y_cuenta_solo_el_juego(self):
        c = jugar.Cuenta(0)
        e = [c.pulso(a, vivo, vivo, launcher) for a, vivo, launcher in ((2, 0, 1), (900, 0, 1), (902, 1, 1), (904, 1, 1), (906, 0, 1), (920, 0, 1))]
        self.assertEqual((e, c.abierto), (["esperando", "esperando", "jugando", "jugando", "esperando", "terminado"], 2))
        c = jugar.Cuenta(0)
        self.assertEqual([c.pulso(a, 0, 0, l) for a, l in ((500, 1), (505, 0), (513, 0))], ["esperando", "esperando", "no_abrio"])
        j = {"tipo": "pc", "carpeta": r"D:\L", "programa": r"D:\L\lanza.exe", "extra": {"cuenta": [r"D:\L\juego.exe", r"C:\Datos\Versiones"]}}
        rutas = {1: r"D:\L\Lanza.exe", 2: r"d:\l\juego.exe", 3: r"C:\datos\versiones\7\juego.exe", 4: r"C:\Datos\Versiones 2\x.exe"}
        self.assertEqual((jugar.del_juego(rutas, j), jugar.launcher_abierto(rutas, j), jugar.launcher_abierto({}, j)), ({2, 3}, True, False))

    def test_que_programas_son_del_juego(self):
        j = {"tipo": "pc", "carpeta": r"D:\J\Uno", "programa": r"D:\J\Uno\Uno.exe"}
        rutas = {1: r"d:\j\uno\bin\Otro.exe", 2: r"D:\J\Uno\UnityCrashHandler64.exe", 3: r"D:\J\Uno 2\Uno.exe", 4: r"C:\x.exe"}
        self.assertEqual(jugar.del_juego(rutas, j), {1})
        d = {"tipo": "dolphin", "programa": r"D:\D\Dolphin.exe", "extra": {"discos": ["a b.iso", "c.iso"]}}
        self.assertEqual(jugar.del_juego({1: r"D:\D\Dolphin.exe", 2: r"D:\D\Otro.exe"}, d), {1})
        self.assertEqual(jugar.argumentos(d, 1), ["-b", "-e", "c.iso"])
        self.assertEqual(jugar.argumentos(d, 9)[-1], "c.iso")

    def test_que_juego_se_abrio_por_fuera(self):
        def j(id, carpeta, programa, **mas):
            return {"id": id, "tipo": "pc", "carpeta": carpeta, "programa": programa, "presente": 1, "oculto": 0, "extra": {}, **mas}
        juegos = [j("uno", r"D:\J\Uno", r"D:\J\Uno\Uno.exe"), j("adentro", r"D:\J\Uno\Extra\Dos", r"D:\J\Uno\Extra\Dos\dos.exe"), j("suelto", r"D:\J", r"D:\J\suelto.exe"),
                  j("agregado", r"C:\Escritorio", r"C:\Escritorio\a.exe"), j("editor", r"D:\J\Ed", r"D:\J\Ed\RPG Editor.exe"), j("oculto", r"D:\J\O", r"D:\J\O\o.exe", oculto=1),
                  j("ausente", r"D:\J\A", r"D:\J\A\a.exe", presente=0), j("disco", r"D:\J\Dolphin", r"D:\J\Dolphin\Dolphin.exe", tipo="dolphin"),
                  j("lanzado", r"D:\L", r"D:\L\lanza.exe", extra={"cuenta": [r"C:\V\juego.exe"]}), j("sin", None, None)]
        for ruta, id in {r"d:\j\uno\bin\Win64\Uno-Shipping.exe": "uno", r"D:\J\Uno\Extra\Dos\dos.exe": "adentro", r"D:\J\Uno 2\x.exe": None, r"D:\J\Uno\unins000.exe": None,
                         r"D:\J\Uno\UnityCrashHandler64.exe": None, r"D:\J\suelto.exe": "suelto", r"D:\J\otro.exe": None, r"C:\Escritorio\a.exe": "agregado",
                         r"C:\Escritorio\b\b.exe": None, r"D:\J\Ed\RPG Editor.exe": "editor", r"D:\J\O\o.exe": None, r"D:\J\A\a.exe": None, r"D:\J\Dolphin\Dolphin.exe": None,
                         r"D:\L\lanza.exe": None, r"C:\V\juego.exe": "lanzado"}.items():
            with self.subTest(ruta):
                self.assertEqual((jugar.por_fuera({7: r"C:\Windows\explorer.exe", 8: ruta}, juegos, r"D:\J") or {}).get("id"), id)
        self.assertIsNone(jugar.por_fuera({8: r"D:\J\Uno\bin\x.exe"}, juegos, None))

    def test_se_ve_este_mismo_programa(self):
        rutas = procesos.Mirador().rutas()
        self.assertTrue(rutas[os.getpid()].lower().endswith(".exe"))
        self.assertTrue(os.path.exists(rutas[os.getpid()]))


class Datos(ConCarpeta):
    def test_sumas(self):
        b = Base(self.t / "b.db")
        self.addCleanup(b.cerrar)
        b.guardar("a", nombre="Á", previas=100, extra={"x": 1})
        for inicio, abierto in ((10, 50), (500, 25)):
            b.anotar_sesion(b.empezar_sesion("a", inicio), inicio + abierto, abierto, abierto / 2)
        j = b.juego("a")
        self.assertEqual((j["total"], j["veces"], j["ultima"], j["extra"], j["frente"]), (175, 2, 525, {"x": 1}, 37.5))
        b.ajustar("tema", "claro")
        self.assertEqual((b.ajuste("tema"), b.ajuste("no", 3)), ("claro", 3))


class Estadisticas(unittest.TestCase):
    HOY = date(2026, 12, 27)

    def sesion(self, cuando, minutos, juego="a", jugado=None):
        inicio = datetime.fromisoformat(cuando).timestamp()
        return {"juego": juego, "inicio": inicio, "fin": inicio + minutos * 60, "abierto": (minutos if jugado is None else jugado) * 60, "frente": 0}

    def contar(self, sesiones, *que):
        return estadisticas.contar(sesiones, *que, hoy=self.HOY)

    def minutos(self, columnas):
        return {c["clave"]: round(c["s"] / 60) for c in columnas if c["s"]}

    def test_la_medianoche_reparte_entre_dos_dias_meses_y_anios(self):
        s = [self.sesion("2025-12-31T23:00", 180)]
        self.assertEqual(self.minutos(self.contar(s, "dia", "2025-12")["columnas"]), {"2025-12-31": 60})
        enero = self.contar(s, "dia", "2026-01")
        self.assertEqual((self.minutos(enero["columnas"]), enero["veces"], enero["promedio"]), ({"2026-01-01": 120}, 0, 0))
        self.assertEqual(self.minutos(self.contar(s, "anio")["columnas"]), {"2025": 60, "2026": 120})

    def test_suspendida_reparte_solo_lo_jugado(self):
        r = self.contar([self.sesion("2026-12-10T20:00", 240, jugado=60)], "dia", "2026-12")
        self.assertEqual((round(r["total"] / 60), [round(x / 60) for x in r["horas"][19:25]]), (60, [0, 15, 15, 15, 15]))

    def test_cuentas_de_un_periodo(self):
        s = [self.sesion("2026-11-30T10:00", 30), self.sesion("2026-12-05T21:00", 60), self.sesion("2026-12-05T23:00", 30, "b"), self.sesion("2026-12-06T21:00", 120)]
        r = self.contar(s, "dia")
        self.assertEqual((round(r["total"] / 60), r["veces"], r["dias"], round(r["promedio"] / 60), len(r["columnas"])), (210, 3, 2, 70, 31))
        self.assertEqual([(j["id"], round(j["s"] / 60), j["veces"]) for j in r["juegos"]], [("a", 180, 2), ("b", 30, 1)])
        self.assertEqual((r["larga"]["s"], r["mejor_dia"]["dia"], [round(x / 60) for x in r["semana"]]), (7200, "2026-12-06", [0, 0, 0, 0, 0, 90, 120]))
        self.assertEqual([x["id"] for x in r["columnas"][4]["juegos"]], ["a", "b"])
        self.assertEqual((r["antes"], r["despues"], r["clave"]), ("2026-11", None, "2026-12"))
        self.assertEqual([(x["antes"], x["despues"]) for x in (self.contar(s, "dia", "2026-11"), self.contar(s, "mes"), self.contar(s, "anio"))], [(None, "2026-12"), (None, None), (None, None)])
        self.assertAlmostEqual(sum(r["horas"]), r["total"], 3)

    def test_por_mes_suma_lo_mismo_que_por_dia(self):
        s = [self.sesion(f"2026-{m:02}-{d:02}T22:30", 45 * m, "ab"[d % 2]) for m in range(1, 13) for d in (1, 14, 28) if (m, d) != (12, 28)]
        for c in self.contar(s, "mes", "2026")["columnas"]:
            r = self.contar(s, "dia", c["clave"])
            self.assertAlmostEqual(r["total"], c["s"], 3)
            self.assertEqual(r["veces"], c["veces"])

    def test_rachas(self):
        d = lambda *n: {self.HOY - timedelta(x) for x in n}
        for dias, sale in ((d(), (0, 0)), (d(0), (1, 1)), (d(1, 2), (2, 2)), (d(2, 3, 4), (0, 3)), (d(0, 1, 5, 6, 7, 8), (2, 4))):
            self.assertEqual(estadisticas.rachas(dias, self.HOY), sale)

    def test_sin_sesiones(self):
        for por in ("dia", "mes", "anio"):
            r = self.contar([], por)
            self.assertEqual((r["hay"], r["total"], r["veces"], r["larga"], r["mejor_dia"], r["antes"], r["racha"]), (False, 0, 0, None, None, None, 0))
        r = estadisticas.resumir([], hoy=self.HOY)
        self.assertEqual((r["clave"], r["calendario"], r["anterior"], r["antes"]), ("2026", {}, 0, None))
        self.assertIsNone(estadisticas.de_un_juego([], self.HOY))

    def test_resumen_anual(self):
        s = [self.sesion("2025-06-01T10:00", 60, "z"), self.sesion("2026-03-01T10:00", 90), self.sesion("2026-03-02T10:00", 30, "b"), self.sesion("2026-12-20T10:00", 45, "c")]
        r = estadisticas.resumir(s, hoy=self.HOY)
        self.assertEqual((r["clave"], r["antes"], r["despues"], round(r["total"] / 60), r["anterior"], r["estrenados"], r["racha_mayor"], r["racha"]), ("2026", "2025", None, 165, 3600, 3, 2, 0))
        self.assertEqual(list(r["calendario"]), ["2026-03-01", "2026-03-02", "2026-12-20"])
        self.assertEqual(estadisticas.resumir(s, "anio", "2025", self.HOY)["estrenados"], 1)

    def test_resumen_mensual_y_semanal(self):
        s = [self.sesion("2026-11-10T10:00", 20), self.sesion("2026-12-14T10:00", 40), self.sesion("2026-12-20T23:30", 60), self.sesion("2026-12-22T10:00", 50, "b")]
        r = estadisticas.resumir(s, "mes", hoy=self.HOY)
        self.assertEqual((r["clave"], r["antes"], round(r["total"] / 60), round(r["anterior"] / 60), r["estrenados"], len(r["columnas"])), ("2026-12", "2026-11", 150, 20, 1, 31))
        r = estadisticas.resumir(s, "semana", hoy=self.HOY)  # la medianoche del domingo reparte entre dos semanas
        self.assertEqual((r["clave"], r["desde"], r["hasta"], round(r["total"] / 60), round(r["anterior"] / 60), r["veces"]), ("2026-12-21", "2026-12-21", "2026-12-27", 80, 70, 1))
        self.assertEqual(estadisticas.resumir(s, "semana", "2026-12-17", self.HOY)["clave"], "2026-12-14")
        vieja = estadisticas.resumir(s, "semana", "2026-11-09", self.HOY)
        self.assertEqual((vieja["antes"], vieja["despues"], vieja["anterior"]), (None, "2026-11-16", 0))
        with self.assertRaises(ValueError):
            estadisticas.resumir(s, "siglo", hoy=self.HOY)

    def test_historia_de_un_juego(self):
        r = estadisticas.de_un_juego([self.sesion("2025-12-31T10:00", 60), self.sesion("2026-01-31T23:30", 60), self.sesion("2026-12-01T10:00", 30)], self.HOY)
        self.assertEqual((r["columnas"][0]["clave"], r["columnas"][-1]["clave"], self.minutos(r["columnas"])), ("2026-01", "2026-12", {"2026-01": 30, "2026-02": 30, "2026-12": 30}))
        self.assertEqual((r["promedio"], r["larga"]["s"]), (3000, 3600))


class Steam(ConCarpeta):
    def test_parecido(self):
        self.assertTrue(steam.parecido("Expedition 33", "Clair Obscur: Expedition 33"))
        self.assertFalse(steam.parecido("The Last Story", "Borderlands 4 - Story Pack 2"))

    def test_solo_guarda_imagenes(self):
        self.assertIsNone(steam.guardar_imagen(b"<html>", self.t, "fondo"))
        a = steam.guardar_imagen(b"\x89PNG", self.t, "fondo")
        b = steam.guardar_imagen(b"\xff\xd8\xff", self.t, "fondo")
        self.assertEqual(([p.name for p in self.t.iterdir()], a[-4:]), ([b], ".png"))


class Generos(ConCarpeta):
    def test_de_etiquetas(self):
        self.assertEqual(generos.de_etiquetas([4325, 1684, 122, 4434, 21]), ["turnos", "fantasia", "rol", "jrpg", "aventura"])
        self.assertEqual(generos.de_etiquetas([4231, 19, 122]), ["accion", "rol"])  # rol de acción vale por los dos
        self.assertEqual((generos.de_etiquetas([]), generos.de_etiquetas([12095, 4182])), ([], []))
        self.assertEqual(generos.de_etiquetas([1] * 15 + [19]), [])  # muy abajo ya no cuenta
        self.assertLessEqual(len(generos.de_etiquetas([n for g in generos.DE_STEAM.values() for n in g])), generos.TOPE)

    def test_limpiar(self):
        self.assertEqual(generos.limpiar(["rol", "  Isekai  raro ", "ISEKAI RARO", "", "x" * 80]), ["rol", "Isekai raro", "x" * 30])
        for malo in ("rol", [1], None, {}):
            with self.assertRaises(ValueError):
                generos.limpiar(malo)

    def test_una_biblioteca_vieja_suma_la_columna(self):
        vieja = sqlite3.connect(self.t / "b.db")
        vieja.execute("create table juegos(id text primary key, nombre text not null, tipo text default 'pc', carpeta text, programa text, steam integer, estado text, es text, en text, estudio text, anio integer, "
                      "previas integer default 0, agregado real, presente integer default 1, oculto integer default 0, nuevo integer default 1, extra text default '{}', lugares text default '[]', arte text default '{}')")
        vieja.execute("insert into juegos(id, nombre) values('uno', 'Uno')")
        vieja.commit()
        vieja.close()
        for _ in range(2):
            b = Base(self.t / "b.db")
            self.addCleanup(b.cerrar)
            self.assertIsNone(b.juego("uno")["generos"])
        b.guardar("uno", generos=["rol"])
        self.assertEqual(b.juego("uno")["generos"], ["rol"])


class Acceso(ConCarpeta):
    def test_guarda_uno_que_windows_entiende(self):
        archivo = self.t / "Ñandú é/MemoryCard.lnk"
        archivo.parent.mkdir()
        for _ in range(2):  # la segunda vez lo reemplaza
            acceso.guardar(archivo)
        crudo = archivo.read_bytes()
        for texto in ("MemoryCard.pyw", str(acceso.AQUI / "web" / "icono.ico"), "pythonw.exe"):
            self.assertIn(texto.encode("utf-16-le"), crudo)
        with self.assertRaises(OSError):
            acceso.guardar(self.t / "no está/x.lnk")

    def test_dice_donde_pudo(self):
        (self.t / "a").mkdir()
        with mock.patch.object(acceso, "carpetas", return_value={"escritorio": self.t / "no está", "inicio": self.t / "a"}):
            self.assertEqual((acceso.crear(), (self.t / "a/MemoryCard.lnk").is_file()), (["inicio"], True))

    def test_arrancar_con_windows(self):
        lugar = self.t / "MemoryCard.lnk"
        with mock.patch.object(acceso, "arranque", return_value=lugar):
            self.assertEqual((acceso.con_windows(True, "--segundo-plano", "--datos", r"C:\Mis cosas"), lugar.is_file()), (True, True))
            self.assertIn('--segundo-plano --datos "C:\\Mis cosas"'.encode("utf-16-le"), lugar.read_bytes())
            self.assertEqual((acceso.con_windows(False), lugar.exists(), acceso.con_windows(False)), (True, False, True))
        with mock.patch.object(acceso, "arranque", return_value=None):
            self.assertFalse(acceso.con_windows(True))
        self.assertEqual(acceso.arranque().parent.name, "Startup")

    def test_respeta_si_windows_lo_deshabilito(self):
        for dice, frenado in ((b"\x02" + bytes(11), False), (b"\x03" + bytes(11), True), (b"", False)):
            with mock.patch.object(acceso.winreg, "OpenKey"), mock.patch.object(acceso.winreg, "QueryValueEx", return_value=(dice, 3)):
                self.assertEqual(acceso.frenado(), frenado, dice)
        with mock.patch.object(acceso.winreg, "OpenKey", side_effect=FileNotFoundError):
            self.assertFalse(acceso.frenado())

    def test_el_python_de_la_tienda_no_usa_el_menu_inicio(self):
        self.assertEqual(sorted(acceso.carpetas()), ["escritorio", "inicio"])
        with mock.patch.object(acceso.sys, "executable", r"C:\Users\x\AppData\Local\Microsoft\WindowsApps\Python\python.exe"):
            self.assertEqual(sorted(acceso.carpetas()), ["escritorio"])

    def test_el_navegador_no_ofrece_traducir(self):
        pagina = (acceso.AQUI / "web/index.html").read_text(encoding="utf-8")
        for marca in ('translate="no"', '<meta name="google" content="notranslate">'):
            self.assertIn(marca, pagina)

    def test_el_icono_tiene_todos_los_tamanos(self):
        datos = (acceso.AQUI / "web/icono.ico").read_bytes()
        n = int.from_bytes(datos[4:6], "little")
        self.assertEqual([datos[6 + 16 * k] or 256 for k in range(n)], [16, 20, 24, 32, 40, 48, 64, 128, 256])


class Actualizar(ConCarpeta):
    """Una instalación inventada y un GitHub inventado: nunca toca el programa de verdad."""

    def setUp(self):
        super().setUp()
        for quien, que in ((actualizar, "AQUI"), (principal, "AQUI")):
            p = mock.patch.object(quien, que, self.t)
            p.start()
            self.addCleanup(p.stop)
        self.viejo = {"MemoryCard.pyw": b"viejo", "LICENSE": b"igual", "memcard/__init__.py": f'VERSION = "{VERSION}"'.encode(), "memcard/principal.py": b"a = 1", "web/index.html": b"<p>viejo"}
        for ruta, datos in {**self.viejo, "datos/memory-card.db": b"mis horas", "web/temas/mio.js": b"propio"}.items():
            self.crear(ruta, datos)
        self.nuevo = {**self.viejo, "MemoryCard.pyw": b"nuevo = 1", "memcard/__init__.py": b'"""x"""\nVERSION = "9.1"  # nota', "memcard/principal.py": b"a = 2", "memcard/mas/otro.py": b"b = 1", "web/index.html": b"<p>nuevo"}

    def zip(self, archivos=None, afuera="MemoryCard/"):
        m = io.BytesIO()
        with zipfile.ZipFile(m, "w") as z:
            z.mkdir("MemoryCard")
            for ruta, datos in (self.nuevo if archivos is None else archivos).items():
                z.writestr(afuera + ruta, datos)
        return m.getvalue()

    def github(self, datos, etiqueta="v9.1", **cambios):
        ficha = {"tag_name": etiqueta, "assets": [{"name": "otro.txt", "digest": None}, {"name": "MemoryCard.zip", "digest": "sha256:" + hashlib.sha256(datos).hexdigest()}], **cambios}
        self.pedido = []

        def abrir(url, espera=20):
            self.pedido.append(url)
            return io.BytesIO(json.dumps(ficha).encode() if url == actualizar.ULTIMA else datos)
        return abrir

    def preparar(self, datos, etiqueta="v9.1"):
        abrir = self.github(datos, etiqueta)
        return actualizar.preparar(*actualizar.buscar(abrir), abrir)

    def ahora(self):
        return {r: (self.t / r).read_bytes() if (self.t / r).is_file() else None for r in {**self.viejo, **self.nuevo}}

    def test_la_version_del_programa_se_entiende(self):
        self.assertRegex(VERSION, r"^\d+(\.\d+)+$")
        with mock.patch.object(actualizar, "VERSION", "1.4"):
            for otra, si in (("1.4", False), ("1.4.0", False), ("1.3.1", False), ("1.4.1", True), ("1.10", True), ("2", True)):
                self.assertEqual(actualizar.mas_nueva(otra), si, otra)

    def test_baja_revisa_e_instala(self):
        self.assertEqual((self.preparar(self.zip()), actualizar.lista()), ("9.1", "9.1"))
        self.assertEqual(self.pedido, [actualizar.ULTIMA, "https://github.com/gustavoffc/memorycard/releases/download/v9.1/MemoryCard.zip"])
        self.assertEqual({r: self.ahora()[r] for r in self.viejo}, self.viejo)  # hasta instalar no cambia nada
        actualizar.instalar()
        self.assertEqual(self.ahora(), self.nuevo)
        self.assertEqual(((self.t / "datos/memory-card.db").read_bytes(), (self.t / "web/temas/mio.js").read_bytes()), (b"mis horas", b"propio"))
        with zipfile.ZipFile(self.t / "actualizacion/anterior.zip") as z:
            self.assertEqual({r: z.read(r) for r in z.namelist()}, {r: d for r, d in self.viejo.items() if d != self.nuevo[r]})
        self.assertEqual(sorted(a.name for a in (self.t / "actualizacion").iterdir()), ["anterior.zip", "turno"])
        self.assertEqual(list(self.t.rglob("*.a-medias")), [])
        actualizar.instalar()  # el segundo de un doble clic de más no encuentra nada que hacer
        self.assertEqual(self.ahora(), self.nuevo)

    def test_no_baja_lo_que_ya_tiene(self):
        for etiqueta in ("v" + VERSION, "v0.1"):
            self.assertIsNone(actualizar.buscar(self.github(b"", etiqueta)))
        self.assertEqual(len(self.pedido), 1)

    def test_rechaza_lo_que_no_esta_bien(self):
        sin = lambda que: {r: d for r, d in self.nuevo.items() if r != que}
        malos = {"no es un zip": b"hola", "cortado": self.zip()[:-40], "otra carpeta": self.zip(afuera="Otra/"), "sin programa": self.zip(sin("memcard/principal.py")), "sin version": self.zip(sin("memcard/__init__.py")),
                 "otra version": self.zip({**self.nuevo, "memcard/__init__.py": b'VERSION = "9.2"'}), "no compila": self.zip({**self.nuevo, "memcard/principal.py": b"def ("}), "bytes nulos": self.zip({**self.nuevo, "memcard/principal.py": b"\0"})}
        malos |= {r: self.zip({**self.nuevo, r: b"x"}) for r in ("../afuera.txt", "web/../../afuera.txt", "datos/memory-card.db", "Datos/x", "datos./x", "actualizacion/nueva.zip", "C:/afuera.txt", "web\\..\\x", "/afuera.txt", "web/x:y")}
        for que, datos in malos.items():
            with self.subTest(que), self.assertRaises(actualizar.Mala):
                self.preparar(datos)
        with mock.patch.object(actualizar, "MAXIMO", 5), self.assertRaises(actualizar.Mala):
            actualizar._leer(self.zip())
        abrir = self.github(self.zip())
        with self.assertRaises(actualizar.Mala):
            actualizar.preparar("v9.1", "0" * 64, abrir)
        for ficha in ({"tag_name": None}, {"tag_name": "v9.1-beta"}, {"tag_name": "../../x"}, {"assets": []}, {"assets": None}, {"assets": [{"name": "MemoryCard.zip", "digest": None}]}, {"assets": [{"name": "MemoryCard.zip"}]}):
            with self.subTest(ficha), self.assertRaises(actualizar.Mala):
                actualizar.buscar(self.github(b"", **ficha) if "tag_name" not in ficha else self.github(b"", ficha["tag_name"]))
        self.assertEqual((actualizar.lista(), (self.t / "actualizacion").exists()), (None, False))

    def fallar_en(self, cual, veces=99):
        de_verdad, quedan = os.replace, [veces]

        def cambiar(de, a):
            if Path(a) == self.t / cual and quedan[0]:
                quedan[0] -= 1
                raise PermissionError(13, "en uso")
            return de_verdad(de, a)
        return mock.patch.object(actualizar.os, "replace", cambiar)

    def test_si_un_archivo_no_se_puede_cambiar_vuelve_todo(self):
        self.preparar(self.zip())
        with mock.patch.object(actualizar.time, "sleep"), self.fallar_en("web/index.html"), self.assertRaises(PermissionError):
            actualizar.instalar()
        self.assertEqual(self.ahora(), {**self.viejo, "memcard/mas/otro.py": None})
        self.assertEqual((actualizar.lista(), actualizar.terminar(), list(self.t.rglob("*.a-medias"))), (None, False, []))
        self.preparar(self.zip())
        with mock.patch.object(actualizar.time, "sleep") as espera, self.fallar_en("web/index.html", 2):  # solo estaba ocupado un instante
            actualizar.instalar()
        self.assertEqual((self.ahora(), espera.call_count), (self.nuevo, 2))

    def test_termina_lo_que_se_corto_por_la_mitad(self):
        class SeCortoLaLuz(BaseException):
            pass
        for hechos in range(5):
            with self.subTest(hechos):
                for ruta, datos in {**self.viejo, "memcard/mas/otro.py": None}.items():
                    self.crear(ruta, datos) if datos else (self.t / ruta).unlink(missing_ok=True)
                self.preparar(self.zip())
                de_verdad, van = actualizar._escribir, []

                def escribir(ruta, datos):
                    if ruta.parent.name != "actualizacion":
                        if len(van) == hechos:
                            raise SeCortoLaLuz
                        van.append(ruta)
                    de_verdad(ruta, datos)
                with mock.patch.object(actualizar, "_escribir", escribir), self.assertRaises(SeCortoLaLuz):
                    actualizar.instalar()
                self.assertNotEqual(self.ahora(), self.nuevo)
                if hechos == 2:  # al retomarla tampoco se puede: vuelve igual a lo de antes, no a una mezcla
                    with mock.patch.object(actualizar.time, "sleep"), self.fallar_en("web/index.html"):
                        self.assertTrue(actualizar.terminar())
                    self.assertEqual(self.ahora(), {**self.viejo, "memcard/mas/otro.py": None})
                else:
                    self.assertTrue(actualizar.terminar())
                    self.assertEqual(self.ahora(), self.nuevo)
                self.assertFalse(actualizar.terminar())

    def test_sin_el_archivo_no_reinicia_para_siempre(self):
        self.crear("actualizacion/sin-terminar.json", b"[]")
        self.assertFalse(actualizar.terminar())

    def test_no_pisa_una_carpeta_de_git(self):
        self.preparar(self.zip())
        self.crear(".git/HEAD")
        self.assertIsNone(actualizar.lista())

    def test_no_se_puede_escribir_en_la_carpeta(self):
        with mock.patch.object(actualizar, "_escribir", side_effect=PermissionError), self.assertRaises(actualizar.SinLugar):
            self.preparar(self.zip())

    def main(self, *opciones):
        with mock.patch.object(principal.sys, "argv", ["x", "--datos", str(self.t / "datos"), *opciones]), mock.patch.object(actualizar.subprocess, "Popen") as abrir, \
                mock.patch.object(principal, "Programa", side_effect=InterruptedError), mock.patch.object(principal.traceback, "print_exc"):
            try:
                principal.main()
            except InterruptedError:
                return "siguió"
        return abrir.call_args.args[0][1:]

    def test_se_instala_al_abrir(self):
        (self.t / "datos/memory-card.db").unlink()
        self.assertEqual(self.main(), "siguió")
        self.preparar(self.zip())
        self.assertEqual(self.main("--sin-ventana"), "siguió")
        self.assertEqual(self.ahora()["MemoryCard.pyw"], b"viejo")
        self.assertEqual(self.main("--segundo-plano"), [str(self.t / "MemoryCard.pyw"), "--datos", str(self.t / "datos"), "--segundo-plano"])
        self.assertEqual(self.ahora(), self.nuevo)


class Biblioteca(ConCarpeta):
    """El programa entero, sin ventana y sin internet."""

    def setUp(self):
        super().setUp()
        for quien, que in ((steam, "adivinar"), (steam, "bajar"), (steam, "generos_de")):
            p = mock.patch.object(quien, que, return_value=None)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(principal.acceso, "con_windows", return_value=True)  # nunca toca el inicio de Windows de verdad
        self.con_windows = p.start()
        self.addCleanup(p.stop)
        self.crear("j/a/Uno/Uno.exe")
        self.crear("j/b/Dos/Dos.exe")
        self.crear("j/b/Dos/save/slot1.sav")
        self.p = principal.Programa(self.t / "datos", con_ventana=False)
        self.addCleanup(self.p.base.cerrar)
        self.p.indice = mock.Mock(rutas=lambda n: [])
        self.p.base.ajustar("carpeta", str(self.t / "j"))

    def esperar(self, hacer, **k):
        hacer(**k)
        while self.p.tarea or self.p._turno.locked():
            threading.Event().wait(.01)
        self.assertNotIn("inesperado", [a["clase"] for a in self.p.avisos], self.p.avisos)
        return {j["id"]: j for j in self.p.todo()["juegos"]}

    def test_buscar_dos_veces_no_repite_y_respeta_lo_corregido(self):
        self.assertEqual(sorted(self.esperar(self.p.buscar)), ["dos", "uno"])
        self.p.cambiar("uno", nombre="Mi nombre", estado="terminado", previas=3600)
        j = self.esperar(self.p.buscar)
        self.assertEqual((sorted(j), j["uno"]["nombre"], j["uno"]["estado"], j["uno"]["total"], self.p.avisos[-1]["nuevos"]), (["dos", "uno"], "Mi nombre", "terminado", 3600, 0))

    def test_juego_borrado_queda_con_su_historia_y_vuelve(self):
        self.esperar(self.p.buscar)
        self.p.base.anotar_sesion(self.p.base.empezar_sesion("uno", 1), 61, 60, 60)
        (self.t / "j/a").rename(self.t / "afuera")
        j = self.esperar(self.p.buscar)["uno"]
        self.assertEqual((j["presente"], j["total"]), (0, 60))
        (self.t / "afuera").rename(self.t / "j/otra carpeta")
        j = self.esperar(self.p.buscar)
        self.assertEqual((sorted(j), j["uno"]["presente"], j["uno"]["total"]), (["dos", "uno"], 1, 60))

    def test_disco_desconectado_no_borra_nada(self):
        self.esperar(self.p.buscar)
        (self.t / "j").rename(self.t / "k")
        with self.assertRaises(servidor.Error) as e:
            self.p.buscar()
        self.assertEqual((e.exception.clase, [j["presente"] for j in self.p.todo()["juegos"]]), ("carpeta_no_esta", [1, 1]))
        self.p.base.guardar("dos", lugares=[str(self.t / "k/b/Dos/save")])
        self.esperar(self.p.copiar, id="dos")
        self.assertEqual((self.p.avisos[-1]["como"], (self.t / "j").exists()), ("sin_carpeta", False))

    def test_las_carpetas_de_windows_se_leen_una_vez_para_todos_los_juegos(self):
        self.esperar(self.p.buscar)
        with mock.patch.object(lugares.glob, "glob", wraps=lugares.glob.glob) as leer:
            self.p.mirar_partidas()
        pedidas = [c.args[0] for c in leer.call_args_list]
        self.assertTrue(pedidas)
        self.assertEqual(sorted(pedidas), sorted(set(pedidas)))

    def test_copiar_todas(self):
        self.esperar(self.p.buscar)
        self.p.base.guardar("dos", lugares=[str(self.t / "j/b/Dos/save")])
        j = self.esperar(self.p.copiar)
        self.assertEqual((self.p.avisos[-1]["cuenta"], j["dos"]["copias"], j["uno"]["guardado"]["estado"]), ({"nueva": 1, "no_se": 1}, 1, "no_se"))
        self.assertEqual(len(list((self.t / "j/Saved games/Automatic copies/Dos").glob("*.zip"))), 1)

    def test_la_carpeta_de_copias_sigue_al_idioma_y_despues_no_cambia(self):
        self.assertEqual((self.p.todo()["ajustes"]["idioma"], self.p.destino()), ("en", self.t / "j/Saved games/Automatic copies"))  # sin elegir nada, inglés
        self.crear("j/Saved games/Viejo/viejo.exe")
        self.p.base.ajustar("idioma", "es")
        self.assertEqual(self.p.destino(), self.t / "j/Saved games/Automatic copies")
        self.assertEqual(sorted(self.esperar(self.p.buscar)), ["dos", "uno"])  # lo guardado no es un juego
        self.crear("j/Partidas guardadas/a.txt")
        self.assertEqual(self.p.destino(), self.t / "j/Partidas guardadas/Copias automáticas")

    def test_tapas_de_consola_por_region(self):
        self.assertTrue(steam.tapas_de_consola("GZLE01")[0].endswith("/coverfullHQ/US/GZLE01.png"))
        self.assertTrue(steam.tapas_de_consola("SLSP01")[0].endswith("/coverfullHQ/EN/SLSP01.png"))

    def test_vista_elegida_se_guarda(self):
        self.assertEqual(self.p.todo()["ajustes"]["vista"], "lista")
        self.p.ajustar(vista="vitrina")
        self.assertEqual(self.p.todo()["ajustes"]["vista"], "vitrina")
        with self.assertRaises(servidor.Error):
            self.p.ajustar(vista="otra")

    def test_fondo_propio(self):
        foto, texto = self.t / "mi foto ñ.gif", self.t / "nota.png"
        foto.write_bytes(b"GIF89a" + b"x" * 50)
        texto.write_bytes(b"hola")
        with mock.patch.object(principal, "elegir", return_value=str(foto)):
            self.p.elegir_fondo()
        a = self.p.todo()["ajustes"]
        self.assertEqual((a["color"], a["fondo"][-4:], (self.p.arte / "_fondo" / a["fondo"]).read_bytes()), ("fondo", ".gif", foto.read_bytes()))
        with mock.patch.object(principal, "elegir", return_value=None):
            self.p.elegir_fondo()
        for ruta, tope, clase in ((texto, 40, "no_es_imagen"), (foto, 0, "fondo_pesado")):
            with mock.patch.object(principal, "elegir", return_value=str(ruta)), mock.patch.object(principal, "FONDO_MAX", tope), self.assertRaises(servidor.Error) as e:
                self.p.elegir_fondo()
            self.assertEqual(e.exception.clase, clase)
        self.assertEqual(self.p.todo()["ajustes"]["fondo"], a["fondo"])
        self.p.elegir_fondo(quitar=True)
        a = self.p.todo()["ajustes"]
        self.assertEqual((a["color"], a["fondo"], list((self.p.arte / "_fondo").iterdir()), foto.exists()), ("juego", None, [], True))

    def test_poner_una_vieja_y_deshacer(self):
        vieja, ahora = self.crear("viejas/Uno/a.sav", "de 2023"), self.crear("app/Uno/a.sav", "de hoy")
        (self.t / "raiz").mkdir()
        self.p.base.ajustar("carpeta", str(self.t / "raiz"))
        self.p.base.guardar("uno", nombre="Uno", presente=0, extra={"viejas": [{"cuando": 1, "bytes": 7, "cuantos": 1, "partes": [{"de": str(vieja.parent), "a": "<winAppData>/Uno"}]}]})

        def esperar():
            while self.p.tarea:
                time.sleep(.02)
            return self.p.avisos[-1]["clase"]
        with mock.patch.object(poner, "carpetas_de_windows", return_value={"<winAppData>": str(self.t / "app")}):
            [v] = self.p.ver_copias("uno")["viejas"]
            self.assertEqual((v["cual"], v["esta"], self.p.ver_destino("uno", "v0")["lugares"][0]["existe"]), ("v0", True, True))
            self.p.poner("uno", "v0")
            self.assertEqual((esperar(), ahora.read_text(), vieja.read_text()), ("puesta", "de 2023", "de 2023"))
            self.p.deshacer("uno")
            self.assertEqual((esperar(), ahora.read_text()), ("deshecha", "de hoy"))
            for malo in ("v7", "c99", "x", ""):
                with self.assertRaises(servidor.Error, msg=malo):
                    self.p.poner("uno", malo)
            with self.assertRaises(servidor.Error):
                self.p.deshacer("uno")

    def preparar_borrado(self):
        self.crear("raiz/uno/Uno/juego.exe", b"x" * 100)
        self.crear("raiz/uno/Uno/save/a.sav", "progreso")
        self.crear("raiz/Partidas guardadas/vieja/a.sav", "vieja")
        self.p.base.ajustar("carpeta", str(self.t / "raiz"))
        self.p.base.guardar("uno", nombre="Uno", carpeta=str(self.t / "raiz/uno/Uno"), programa=str(self.t / "raiz/uno/Uno/juego.exe"), lugares=[str(self.t / "raiz/uno/Uno/save")])
        self.tirado = []

        def tirar(rutas):  # en las pruebas no se usa la papelera de verdad
            self.tirado += rutas
            for n, r in enumerate(rutas):
                os.rename(r, self.t / f"tirado-{len(self.tirado)}-{n}")
        m = mock.patch.object(principal.papelera, "tirar", side_effect=tirar)
        m.start()
        self.addCleanup(m.stop)

    def aviso(self):
        while self.p.tarea:
            time.sleep(.02)
        return self.p.avisos[-1]["clase"]

    def test_borrar_copia_primero_y_conserva_el_juego_en_la_lista(self):
        self.preparar_borrado()
        v = self.p.ver_borrado("uno")
        self.assertEqual((v["rutas"], v["bytes"], v["papelera"], v["partida"], self.tirado), ([str(self.t / "raiz/uno/Uno")], 108, "entra", "bien", []))
        self.p.borrar("uno")
        self.assertEqual(self.aviso(), "borrado")
        j = self.p.base.juego("uno")
        self.assertEqual((self.tirado, j["presente"], j["copias"]), (v["rutas"], 0, 1))
        with zipfile.ZipFile(self.p.base.copias("uno")[0]["archivo"]) as z:
            self.assertEqual(z.read("0/a.sav"), b"progreso")
        with self.assertRaises(servidor.Error):
            self.p.borrar("uno")

    def test_borrar_sin_copia_pide_que_lo_acepten(self):
        self.preparar_borrado()
        for como, acepta, clase in (("no_se", None, "borrar_sin_copia"), ("nube", "no_se", "borrar_sin_copia"), ("fallo", "fallo", "borrar_sin_copia"),
                                    ("sin_carpeta", "sin_carpeta", "borrar_sin_copia"), ("igual", None, "borrar_sin_copia"), ("no_se", "no_se", "borrado")):
            with mock.patch.object(self.p, "_copiar_uno", return_value=como), mock.patch.object(self.p.base, "copias", return_value=[{"archivo": str(self.crear("rota.zip"))}]):
                self.p.borrar("uno", acepta)
                self.assertEqual((self.aviso(), bool(self.tirado)), (clase, clase == "borrado"), como)

    def test_borrar_no_toca_lo_que_no_entra_ni_lo_abierto(self):
        self.preparar_borrado()
        with mock.patch.object(principal.papelera, "entra", return_value="no_entra"):
            self.p.borrar("uno")
            self.assertEqual((self.aviso(), self.tirado), ("borrar_no_entra", []))
        with mock.patch.object(principal.jugar, "del_juego", return_value={1}), self.assertRaises(servidor.Error):
            self.p.borrar("uno")
        self.assertEqual((self.tirado, self.p.base.juego("uno")["presente"]), ([], 1))

    def test_borrar_solo_lo_que_es_de_ese_juego(self):
        self.preparar_borrado()
        self.crear("afuera/juego.exe")
        self.crear("raiz/dos/Dos/juego.exe")
        self.crear("raiz/Saved games/a.sav")
        self.p.base.guardar("dos", nombre="Dos", carpeta=str(self.t / "raiz/dos/Dos"), programa=str(self.t / "raiz/dos/Dos/juego.exe"))
        for carpeta, motivo in (("raiz", "borrar_afuera"), ("afuera", "borrar_afuera"), ("raiz/../afuera", "borrar_afuera"), ("raiz/Partidas guardadas", "borrar_afuera"),
                                ("raiz/Partidas guardadas/vieja", "borrar_afuera"), ("raiz/Saved games", "borrar_afuera"), ("raiz/dos", "borrar_compartida"), ("raiz/dos/Dos", "borrar_compartida"), ("raiz/nada", "borrar_no_esta")):
            self.p.base.guardar("uno", carpeta=str(self.t / carpeta))
            with self.assertRaises(servidor.Error, msg=carpeta) as e:
                self.p.borrar("uno")
            self.assertEqual(e.exception.args[0], motivo, carpeta)
        self.assertEqual(self.tirado, [])

    def test_borrar_un_juego_de_dolphin_borra_sus_discos_y_no_el_emulador(self):
        self.preparar_borrado()
        exe, uno, otro = self.crear("raiz/d/Dolphin.exe"), self.crear("raiz/d/uno.iso"), self.crear("raiz/d/otro.iso")
        for id, disco in (("w1", uno), ("w2", otro)):
            self.p.base.guardar(id, nombre=id, tipo="dolphin", carpeta=str(exe.parent), programa=str(exe), extra={"codigo": id, "discos": [str(disco)]})
        with mock.patch.object(self.p, "_copiar_uno", return_value="no_se"):
            self.p.borrar("w1", "no_se")
            self.assertEqual(self.aviso(), "borrado")
        self.assertEqual((self.tirado, exe.exists(), otro.exists(), self.p.base.juego("w1")["presente"], self.p.base.juego("w2")["presente"]), ([str(uno)], True, True, 0, 1))

    def test_limpiar_versiones_viejas_solo_a_pedido(self):
        self.preparar_borrado()
        for n in range(7):
            self.crear("raiz/uno/Uno/save/a.sav", str(n))
            self.assertEqual(self.p._copiar_uno("uno"), "nueva")
        self.assertEqual((self.p.base.juego("uno")["copias"], self.tirado), (7, []))
        self.p.limpiar()
        self.assertEqual((self.aviso(), len(self.tirado), self.p.base.juego("uno")["copias"]), ("limpio", 2, 5))

    def test_segunda_carpeta(self):
        self.preparar_borrado()
        self.p._copiar_uno("uno")
        self.assertIsNone(self.p.todo()["ajustes"]["segunda"])
        usb = self.t / "usb"
        usb.mkdir()
        with mock.patch.object(principal, "elegir", return_value=str(usb)):
            self.p.elegir_segunda()
        self.assertEqual((self.aviso(), [z.name for z in usb.rglob("*.zip")]), ("segunda_lista", ["Uno.zip"]))
        usb.rename(self.t / "desconectado")
        for n in range(2):
            self.crear("raiz/uno/Uno/save/a.sav", f"mas {n}")
            self.assertEqual(self.p._copiar_uno("uno"), "nueva")
        self.assertEqual([a["clase"] for a in self.p.avisos].count("segunda_falta"), 1)
        self.assertFalse(usb.exists() or self.p.todo()["ajustes"]["segunda_esta"])
        self.p.elegir_segunda(quitar=True)
        self.assertEqual((self.p.todo()["ajustes"]["segunda"], len(list((self.t / "desconectado").rglob("*.zip")))), (None, 1))
        with mock.patch.object(principal, "elegir", return_value=str(self.p.destino() / "x")), self.assertRaises(servidor.Error):
            self.p.elegir_segunda()

    def test_generos_solos_a_mano_y_de_vuelta(self):
        self.esperar(self.p.buscar)
        self.p.base.guardar("uno", steam=10)
        steam.generos_de.return_value = {10: ["rol", "jrpg"]}
        self.p.al_abrir()
        g = lambda id: self.p.base.juego(id)["generos"]
        self.assertEqual((g("uno"), g("dos")), (["rol", "jrpg"], None))
        self.p.cambiar("uno", generos=["terror", "Isekai"])
        self.p.cambiar("dos", generos=[])
        self.esperar(self.p.buscar)
        self.p.al_abrir()
        self.assertEqual((g("uno"), g("dos")), (["terror", "Isekai"], []))
        self.p.cambiar("uno", generos=None)
        self.assertEqual((g("uno"), self.p.base.juego("uno")["extra"]["generos_a_mano"]), (["rol", "jrpg"], False))
        with self.assertRaises(servidor.Error):
            self.p.cambiar("uno", generos=[1])

    def test_generos_sin_internet_se_piden_otra_vez(self):
        self.esperar(self.p.buscar)
        self.p.base.guardar("uno", steam=10)
        steam.generos_de.side_effect = OSError()
        self.p.al_abrir()
        self.assertIsNone(self.p.base.juego("uno")["generos"])
        steam.generos_de.side_effect = None
        steam.generos_de.return_value = {10: []}
        self.p.al_abrir()
        self.assertEqual(self.p.base.juego("uno")["generos"], [])

    def activar(self, si=True):
        with mock.patch.object(principal.acceso, "con_windows", return_value=True) as w:
            self.p.ajustar(afuera=si)
        return w.call_args.args

    def de_fabrica(self):
        a = self.p.todo()["ajustes"]
        return a["inicio"], a["afuera"], self.p.afuera, self.con_windows.call_count

    def test_vienen_activadas_y_se_activan_al_terminar_la_bienvenida(self):
        self.assertEqual(self.de_fabrica(), (True, True, False, 0))  # se ven marcadas, pero todavía no se tocó nada
        self.p.recibir()
        self.assertEqual(self.de_fabrica(), (True, True, True, 1))
        self.assertEqual(self.con_windows.call_args.args, (True, "--datos", str((self.t / "datos").resolve())))
        self.p.ajustar(inicio=False, afuera=False)
        self.p.recibir()  # volver a verla no las activa de nuevo
        self.assertEqual(self.de_fabrica(), (False, False, False, 2))

    def test_lo_que_se_apaga_en_la_bienvenida_queda_apagado(self):
        self.p.ajustar(afuera=False)
        self.assertEqual(self.de_fabrica()[:3], (True, False, False))
        self.p.recibir()
        self.assertEqual(self.de_fabrica()[:3], (True, False, False))
        self.p.base.ajustar("recibido", None)
        self.p.ajustar(inicio=False)
        veces = self.con_windows.call_count
        self.p.recibir()
        self.assertEqual(self.de_fabrica(), (False, False, False, veces))

    def test_una_biblioteca_de_antes_sigue_como_estaba(self):
        self.p.base.ajustar("recibido", True)
        self.p.recibir()
        self.assertEqual(self.de_fabrica(), (False, False, False, 0))

    def test_por_fuera_se_activa_y_se_apaga(self):
        self.p.base.ajustar("recibido", True)
        self.assertEqual((self.p.todo()["ajustes"]["afuera"], self.p.afuera), (False, False))
        self.assertEqual(self.activar(), (True, "--segundo-plano", "--datos", str((self.t / "datos").resolve())))
        self.assertEqual((self.p.todo()["ajustes"]["afuera"], self.p.afuera), (True, True))
        self.assertEqual((self.activar(False)[0], self.p.afuera), (False, False))
        with mock.patch.object(principal.acceso, "con_windows", return_value=False):
            self.p.ajustar(afuera=True)
            self.assertEqual((self.p.afuera, self.p.avisos[-1]["clase"]), (True, "sin_arranque"))
        with self.assertRaises(servidor.Error):
            self.p.ajustar(afuera="sí")

    def test_abrir_con_windows(self):
        datos = ("--datos", str((self.t / "datos").resolve()))
        self.p.base.ajustar("recibido", True)
        self.assertFalse(self.p.todo()["ajustes"]["inicio"])
        with mock.patch.object(principal.acceso, "con_windows", return_value=True) as w, mock.patch.object(principal.acceso, "frenado", return_value=False) as frenado:
            pasos = (({"inicio": True}, (True, *datos)), ({"afuera": True}, (True, *datos)), ({"inicio": False}, (True, "--segundo-plano", *datos)), ({"afuera": False}, (False, "--segundo-plano", *datos)))
            for cambio, queda in pasos:  # con las dos opciones se ve la ventana; sin ninguna, no arranca
                self.p.ajustar(**cambio)
                self.assertEqual(w.call_args.args, queda, cambio)
            self.p.ajustar(tema="claro")
            self.assertEqual((w.call_count, self.p.avisos), (4, []))
            frenado.return_value = True
            self.p.ajustar(inicio=True)
            self.assertEqual(self.p.avisos[-1]["clase"], "arranque_frenado")
            with mock.patch.object(principal.acceso, "arranque", return_value=self.crear("MemoryCard.lnk")), mock.patch.object(self.p, "mirar_partidas"):
                self.p.al_abrir()  # el acceso directo sigue al programa si cambia de carpeta
            self.assertEqual((w.call_count, w.call_args.args), (6, (True, *datos)))

    def con_version(self, **k):
        """GitHub tiene la 9.1."""
        for quien, que, valor in ((actualizar, "de_git", {"return_value": False}), (actualizar, "buscar", {"return_value": ("v9.1", "h")}), (actualizar, "preparar", {"return_value": "9.1"}), (actualizar, "descartar", {})):
            p = mock.patch.object(quien, que, **{**valor, **k.get(que, {})})
            setattr(self, que, p.start())
            self.addCleanup(p.stop)

    def test_buscar_una_version(self):
        self.con_version()
        a = self.p.todo()["ajustes"]
        self.assertEqual((a["actualizar"], a["version"], a["version_lista"]), (True, VERSION, None))
        self.assertEqual((self.p.buscar_version(), self.p.buscar_version(), self.preparar.call_count), ({"lista": "9.1"}, {"lista": "9.1"}, 1))
        self.assertEqual(self.p.todo()["ajustes"]["version_lista"], "9.1")
        self.p.ajustar(actualizar=False)  # apagarlo también descarta la que estaba esperando
        self.assertEqual((self.descartar.call_count, self.p.todo()["ajustes"]["version_lista"], self.p.todo()["ajustes"]["actualizar"]), (1, None, False))
        self.buscar.return_value = None
        self.assertEqual(self.p.buscar_version(), {"lista": None})

    def test_dice_por_que_no_pudo_buscar(self):
        self.con_version()
        with mock.patch.object(principal.traceback, "print_exc"):
            for falla, clase in ((OSError(), "version_red"), (http.client.IncompleteRead(b""), "version_red"), (actualizar.Mala(), "version_mala"), (actualizar.SinLugar(), "version_carpeta")):
                self.preparar.side_effect = falla
                with self.assertRaises(servidor.Error) as e:
                    self.p.buscar_version()
                self.assertEqual((e.exception.clase, self.p.version_lista), (clase, None))
                self.p._buscar_sola()  # sola no molesta con avisos
        self.assertEqual(self.p.avisos, [])
        self.de_git.return_value = True
        with self.assertRaises(servidor.Error):
            self.p.buscar_version()

    def test_busca_sola_cada_tanto_y_avisa_una_vez(self):
        self.con_version()
        reloj = [1000.]
        with mock.patch.object(principal.time, "monotonic", lambda: reloj[0]), mock.patch.object(principal.threading, "Thread", lambda target, daemon: mock.Mock(start=target)):
            self.p.jugando = {"id": "uno"}
            self.p.mirar_version()
            self.p.jugando = None
            self.p.base.ajustar("actualizar", False)
            self.p.mirar_version()
            self.assertEqual(self.buscar.call_count, 0)  # ni mientras se juega ni apagado
            self.p.ajustar(actualizar=True)
            self.buscar.return_value = None
            for hora in (0, 60, principal.CADA_VERSION + 1):
                reloj[0] = 1000. + hora
                self.p.mirar_version()
            self.assertEqual((self.buscar.call_count, self.p.avisos), (2, []))
            self.buscar.return_value = ("v9.1", "h")
            for _ in range(3):
                reloj[0] += principal.CADA_VERSION + 1
                self.p.mirar_version()
        self.assertEqual((self.buscar.call_count, [(a["clase"], a["version"]) for a in self.p.avisos], self.p.salir), (3, [("version_lista", "9.1")], False))

    def test_en_segundo_plano_se_reinicia_solo_si_nadie_lo_usa(self):
        self.con_version()
        self.p.buscar_version()
        with mock.patch.object(principal, "buscar_edge", return_value="edge"):
            self.p.mirar_version()
            self.assertFalse(self.p.salir)  # sin contar por fuera, se cierra con la ventana
            self.p.afuera = True
            for ocupado in ({"jugando": {"id": "uno"}}, {"tarea": {"que": "copiar"}}, {"ventana": mock.Mock(poll=lambda: None)}):
                with mock.patch.multiple(self.p, **ocupado):
                    self.p.mirar_version()
                    self.assertFalse(self.p.salir, ocupado)
            self.p.mirar_version()
        self.assertEqual((self.p.salir, self.p.relanzar), (True, ["--segundo-plano", "--datos", str((self.t / "datos").resolve())]))
        with mock.patch.object(self.p, "abrir_ventana") as abrir:
            self.assertEqual((self.p.mostrar(), abrir.called), ({"sale": True}, False))  # si justo la abren, espera a la nueva

    def test_reiniciar_para_instalar(self):
        self.con_version()
        with self.assertRaises(servidor.Error):
            self.p.reiniciar()
        self.p.buscar_version()
        with mock.patch.object(self.p, "cerrar_ventana") as cerrar:
            self.p.jugando = {"id": "uno"}
            with self.assertRaises(servidor.Error):
                self.p.reiniciar()
            self.assertEqual((self.p.salir, cerrar.called), (False, False))
            self.p.jugando = None
            self.p.reiniciar()
        self.assertEqual((self.p.salir, cerrar.called, self.p.relanzar), (True, True, ["--datos", str((self.t / "datos").resolve())]))

    def test_cuenta_que_se_actualizo(self):
        self.assertEqual(self.p.avisos, [])  # la primera vez no hay nada que contar
        self.p.base.ajustar("version", "0.9")
        for avisos in ([("actualizado", VERSION)], []):
            otro = principal.Programa(self.t / "datos", con_ventana=False)
            self.addCleanup(otro.base.cerrar)
            self.assertEqual([(a["clase"], a["version"]) for a in otro.avisos], avisos)

    def test_cuenta_un_juego_abierto_por_fuera(self):
        self.esperar(self.p.buscar)
        self.p.base.guardar("dos", lugares=[str(self.t / "j/b/Dos/save")])
        dos, visto = str(self.t / "j/b/Dos/Dos.exe"), []
        reloj = iter(range(0, 10 ** 6, 5))

        def rutas():
            visto.append(self.p.jugando and self.p.jugando["id"])
            return {99: dos} if len(visto) < 6 else {}
        with mock.patch.object(principal, "Mirador") as m, mock.patch.object(principal.time, "sleep"), mock.patch.object(principal.time, "monotonic", lambda: next(reloj)), \
                mock.patch.object(self.p, "abrir_ventana") as abrir, mock.patch.object(self.p, "cerrar_ventana") as cerrar:
            m.return_value.rutas = rutas
            self.p.mirar_afuera(m.return_value)
        j = self.p.base.juego("dos")
        self.assertEqual((visto[0], visto[1], j["veces"], j["total"], j["estado"], self.p.jugando), (None, "dos", 1, 15, "jugando", None))
        self.assertFalse(abrir.called or cerrar.called)  # la ventana no se toca
        self.assertEqual(len(self.p.base.copias("dos")), 1)
        self.assertNotIn("sesion", [a["clase"] for a in self.p.avisos])

    def test_un_juego_por_vez(self):
        self.esperar(self.p.buscar)
        self.assertTrue(self.p._ocupar(self.p.base.juego("uno")))
        m = mock.Mock(rutas=lambda: {99: str(self.t / "j/b/Dos/Dos.exe")})
        self.p.mirar_afuera(m)
        self.assertEqual((self.p.jugando["id"], self.p.base.juego("dos")["veces"]), ("uno", 0))
        with self.assertRaises(servidor.Error):
            self.p.jugar("dos")

    def test_le_deja_el_lugar_a_una_version_nueva(self):
        with mock.patch.object(self.p, "al_abrir"), mock.patch.object(self.p, "abrir_ventana") as abrir:
            self.assertEqual((self.p.mostrar(), self.p.salir, abrir.call_count), ({}, False, 1))
            self.p.jugando = {"id": "uno"}
            self.assertEqual((self.p.mostrar(renovar=True), self.p.salir), ({}, False))
            self.p.jugando = None
            with mock.patch.object(self.p, "ventana_abierta", return_value=True):
                self.assertEqual((self.p.mostrar(renovar=True), self.p.salir), ({}, False))
            self.assertEqual((self.p.mostrar(renovar=True), self.p.salir), ({"sale": True}, True))
        self.p.esperar()  # termina

    def test_acceso_directo(self):
        for puestos in (["escritorio", "inicio"], ["inicio"]):
            with mock.patch.object(principal.acceso, "crear", return_value=puestos):
                self.assertEqual(self.p.crear_acceso(), {"puestos": puestos})
        with mock.patch.object(principal.acceso, "crear", return_value=[]), self.assertRaises(servidor.Error):
            self.p.crear_acceso()

    def test_estadisticas_desde_el_programa(self):
        b = self.p.base
        for id, oculto in (("uno", 0), ("no-es-juego", 1)):
            b.guardar(id, nombre=id, oculto=oculto, previas=3600)
            b.anotar_sesion(b.empezar_sesion(id, time.time() - 60), time.time(), 60, 60)
        r = self.p.ver_estadisticas("anio")
        self.assertEqual((round(r["total"]), r["veces"], r["previas"], [j["id"] for j in r["juegos"]]), (60, 1, 3600, ["uno"]))
        self.assertEqual((self.p.ver_resumen()["veces"], round(self.p.ver_historia("uno")["historia"]["promedio"])), (1, 60))
        for malo in (("x",), ("dia", "2026-13"), ("dia", "2026"), ("mes", "hola"), ("mes", "0"), ("mes", "99999")):
            with self.assertRaises(servidor.Error, msg=malo):
                self.p.ver_estadisticas(*malo)
        with self.assertRaises(servidor.Error):
            self.p.ver_resumen("semana", "ayer")

    def test_bienvenida_una_sola_vez_y_contacto(self):
        self.assertTrue(self.p.todo()["ajustes"]["bienvenida"])
        self.p.recibir()
        self.assertFalse(self.p.todo()["ajustes"]["bienvenida"])
        with mock.patch.object(principal.webbrowser, "open") as abrir:
            self.p.contactar("reporte")
            with self.assertRaises(servidor.Error):
                self.p.contactar("https://otro.sitio")
        abrir.assert_called_once_with(principal.CONTACTO["reporte"])

    def test_temas_y_color(self):
        self.p.ajustar(color="lava", tono=0)
        a = self.p.todo()["ajustes"]
        self.assertEqual((a["color"], a["tono"], a["personales"]), ("lava", 0, []))
        for malo in ({"color": "mio"}, {"tono": 360}, {"tono": "1"}):
            with self.assertRaises(servidor.Error, msg=malo):
                self.p.ajustar(**malo)

    def test_tema_personal_aparece_y_si_se_borra_vuelve_al_del_juego(self):
        self.crear("datos/temas/mio.js")
        self.crear("datos/temas/Nombre Raro.js")
        self.p.ajustar(color="mio")
        self.assertEqual((self.p.todo()["ajustes"]["color"], self.p.todo()["ajustes"]["personales"]), ("mio", ["mio"]))
        (self.t / "datos/temas/mio.js").unlink()
        self.assertEqual(self.p.todo()["ajustes"]["color"], "juego")

    def test_no_acepta_datos_raros(self):
        self.esperar(self.p.buscar)
        for malo in ({"programa": "x.exe"}, {"nombre": " "}, {"estado": "otro"}, {"previas": -1}, {"steam": "1"}):
            with self.assertRaises(servidor.Error, msg=malo):
                self.p.cambiar("uno", **malo)
        with self.assertRaises(servidor.Error):
            self.p.ajustar(carpeta="C:/")


class Servidor(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.crear("arte/uno/a.png")
        self.crear("secreto.txt")
        p = mock.Mock(arte=self.t / "arte", consultas={"todo": lambda: {"ok": 1}}, acciones={"jugar": lambda id: {"id": id}})
        self.s = servidor.crear(p)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)
        self.yo = f"127.0.0.1:{self.s.server_port}"

    def pedir(self, metodo, ruta, cuerpo=None, **cabezas):
        c = http.client.HTTPConnection(self.yo)
        c.request(metodo, ruta, cuerpo, {"Cookie": f"mc={self.s.clave}", "Origin": f"http://{self.yo}", **cabezas})
        r = c.getresponse()
        r.cuerpo = r.read()
        c.close()
        return r

    def test_entra_con_la_clave(self):
        r = self.pedir("GET", f"/?k={self.s.clave}", Cookie="")
        self.assertEqual(r.status, 303)
        self.assertIn("SameSite=Strict", r.headers["Set-Cookie"])
        self.assertEqual(json.loads(self.pedir("GET", "/api/todo").cuerpo), {"ok": 1})
        self.assertEqual(json.loads(self.pedir("POST", "/api/jugar", '{"id":"x"}').cuerpo), {"id": "x"})
        self.assertEqual(self.pedir("GET", "/arte/uno/a.png").status, 200)

    def test_rechaza_a_los_demas(self):
        self.assertEqual(self.pedir("GET", "/", Cookie="").status, 403)
        self.assertEqual(self.pedir("GET", "/?k=mal", Cookie="").status, 403)
        self.assertEqual(self.pedir("GET", "/api/todo", Cookie="mc=mal").status, 403)
        self.assertEqual(self.pedir("GET", "/api/todo", Host="malo.com").status, 403)
        self.assertEqual(self.pedir("POST", "/api/jugar", '{"id":"x"}', Origin="http://malo.com").status, 403)
        self.assertEqual(self.pedir("GET", "/api/jugar?id=x").status, 404)
        self.assertEqual(self.pedir("POST", "/api/jugar", "[]").status, 400)

    def test_no_sale_de_su_carpeta(self):
        for r in ("/arte/../secreto.txt", "/arte/..%2Fsecreto.txt", "/web/../memcard/base.py", "/web/..%5Cpruebas.py"):
            self.assertEqual(self.pedir("GET", r).status, 404, r)


if __name__ == "__main__":
    unittest.main()
