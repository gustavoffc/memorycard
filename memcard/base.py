"""Todo lo que el programa recuerda, en un solo archivo SQLite."""

import json
import sqlite3
import threading

TABLAS = """
create table if not exists juegos(
  id text primary key, nombre text not null, tipo text not null default 'pc', carpeta text, programa text,
  steam integer, estado text, es text, en text, estudio text, anio integer,
  previas integer not null default 0, agregado real, presente integer not null default 1,
  oculto integer not null default 0, nuevo integer not null default 1,
  extra text not null default '{}', lugares text not null default '[]', arte text not null default '{}', generos text);
create table if not exists sesiones(
  id integer primary key, juego text not null, inicio real not null, fin real not null,
  abierto real not null default 0, frente real not null default 0);
create table if not exists copias(
  id integer primary key, juego text not null, cuando real not null, archivo text not null,
  bytes integer not null, huella text not null, cuantos integer not null);
create table if not exists ajustes(clave text primary key, valor text not null);
create index if not exists sesiones_juego on sesiones(juego, inicio);
create index if not exists copias_juego on copias(juego, cuando);
"""
EN_JSON = ("extra", "lugares", "arte", "generos")  # generos vacío: todavía no se buscaron


class Base:
    def __init__(self, archivo):
        self._c = sqlite3.connect(archivo, check_same_thread=False, isolation_level=None)
        self._c.row_factory = sqlite3.Row
        self._turno = threading.RLock()
        with self._turno:
            self._c.executescript(TABLAS)
            if "generos" not in [f["name"] for f in self._c.execute("pragma table_info(juegos)")]:
                self._c.execute("alter table juegos add column generos text")  # bibliotecas de antes de los géneros

    def cerrar(self):
        with self._turno:
            self._c.close()

    def hacer(self, sql, *datos):
        with self._turno:
            return self._c.execute(sql, datos).lastrowid

    def filas(self, sql, *datos):
        with self._turno:
            return [dict(f) for f in self._c.execute(sql, datos)]

    # juegos

    def juegos(self):
        """Todos los juegos con sus horas, veces y copias ya sumadas."""
        lista = self.filas("""
            select j.*, coalesce(s.abierto, 0) + j.previas as total, coalesce(s.frente, 0) as frente,
                   coalesce(s.veces, 0) as veces, s.ultima, coalesce(c.copias, 0) as copias, c.copiado,
                   coalesce(c.bytes, 0) as bytes, coalesce(u.bytes, 0) as ultima_copia
            from juegos j
            left join (select juego, sum(abierto) abierto, sum(frente) frente, count(*) veces, max(fin) ultima
                       from sesiones group by juego) s on s.juego = j.id
            left join (select juego, count(*) copias, max(cuando) copiado, sum(bytes) bytes
                       from copias group by juego) c on c.juego = j.id
            left join copias u on u.id = (select id from copias where juego = j.id order by cuando desc, id desc limit 1)
            order by j.nombre collate nocase""")
        for j in lista:
            for campo in EN_JSON:
                j[campo] = json.loads(j[campo] or "null")
        return lista

    def juego(self, id):
        return next((j for j in self.juegos() if j["id"] == id), None)

    def guardar(self, id, **campos):
        """Crea el juego o cambia solo los campos que se pasan."""
        for campo in EN_JSON:
            if campo in campos:
                campos[campo] = json.dumps(campos[campo], ensure_ascii=False)
        with self._turno:
            if not self.filas("select 1 from juegos where id = ?", id):
                self.hacer("insert into juegos(id, nombre) values(?, ?)", id, campos.get("nombre", id))
            if campos:
                self.hacer(f"update juegos set {', '.join(f'{c} = ?' for c in campos)} where id = ?", *campos.values(), id)

    # sesiones

    def empezar_sesion(self, juego, cuando):
        return self.hacer("insert into sesiones(juego, inicio, fin) values(?, ?, ?)", juego, cuando, cuando)

    def anotar_sesion(self, sesion, fin, abierto, frente):
        self.hacer("update sesiones set fin = ?, abierto = ?, frente = ? where id = ?", fin, abierto, frente, sesion)

    def borrar_sesion(self, sesion):
        self.hacer("delete from sesiones where id = ?", sesion)

    def sesiones(self, juego=None):
        """Las de los juegos que se ven, de la más vieja a la más nueva."""
        return self.filas("""select s.* from sesiones s join juegos j on j.id = s.juego
            where not j.oculto and (? is null or s.juego = ?) order by s.inicio""", juego, juego)

    # copias

    def copias(self, juego):
        return self.filas("select * from copias where juego = ? order by cuando desc, id desc", juego)

    def agregar_copia(self, juego, cuando, archivo, bytes, huella, cuantos):
        return self.hacer("insert into copias(juego, cuando, archivo, bytes, huella, cuantos) values(?, ?, ?, ?, ?, ?)",
                          juego, cuando, archivo, bytes, huella, cuantos)

    def borrar_copia(self, id):
        self.hacer("delete from copias where id = ?", id)

    # ajustes

    def ajuste(self, clave, si_no=None):
        f = self.filas("select valor from ajustes where clave = ?", clave)
        return json.loads(f[0]["valor"]) if f else si_no

    def ajustar(self, clave, valor):
        self.hacer("insert or replace into ajustes values(?, ?)", clave, json.dumps(valor, ensure_ascii=False))
