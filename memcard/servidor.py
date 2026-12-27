"""La pantalla local: atiende solo a esta computadora y solo a su propia ventana."""

import json
import mimetypes
import secrets
import traceback
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

WEB = Path(__file__).resolve().parent.parent / "web"
PERMISOS = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


class Error(Exception):
    """Algo que se le explica a la persona. `clase` es la clave del texto en la pantalla."""

    def __init__(self, clase, **datos):
        super().__init__(clase)
        self.clase, self.datos = clase, datos


def crear(programa, puerto=0, clave=None):
    clave = clave or secrets.token_urlsafe(24)

    class Atender(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_):
            pass

        def responder(self, codigo, cuerpo=b"", tipo="text/plain; charset=utf-8", **extra):
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            for nombre, valor in {"Content-Security-Policy": PERMISOS, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                                  "Cross-Origin-Resource-Policy": "same-origin", "Cache-Control": "no-store", **extra}.items():
                self.send_header(nombre.replace("_", "-"), valor)
            self.end_headers()
            self.wfile.write(cuerpo)

        def en_json(self, datos, codigo=200):
            self.responder(codigo, json.dumps(datos, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def es_de_aca(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def tiene_clave(self):
            galleta = SimpleCookie(self.headers.get("Cookie", "")).get("mc")
            return bool(galleta) and secrets.compare_digest(galleta.value, clave)

        def archivo(self, raiz, pedido, **extra):
            ruta = (raiz / pedido).resolve()
            if not ruta.is_relative_to(raiz.resolve()) or not ruta.is_file():
                return self.responder(404)
            tipo = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
            if ruta.suffix == ".js":
                tipo = "text/javascript"  # el registro de Windows a veces dice otra cosa
            self.responder(200, ruta.read_bytes(), tipo + ("; charset=utf-8" if tipo.startswith("text") else ""), **extra)

        def do_GET(self):
            url = urlsplit(self.path)
            if not self.es_de_aca():
                return self.responder(403)
            if url.path == "/":
                k = parse_qs(url.query).get("k", [""])[0]
                if secrets.compare_digest(k.encode(), clave.encode()):
                    return self.responder(303, Location="/", Set_Cookie=f"mc={clave}; HttpOnly; SameSite=Strict; Path=/")
                return self.archivo(WEB, "index.html") if self.tiene_clave() else self.responder(403)
            if url.path.startswith("/web/"):
                return self.archivo(WEB, unquote(url.path[5:]))
            if not self.tiene_clave():
                return self.responder(403)
            if url.path.startswith("/arte/"):
                return self.archivo(programa.arte, unquote(url.path[6:]), Cache_Control="max-age=31536000, immutable")
            if url.path.startswith("/temas/"):
                return self.archivo(programa.temas, unquote(url.path[7:]))
            if url.path.startswith("/api/"):
                return self.llamar(url.path[5:], {c: v[0] for c, v in parse_qs(url.query).items()}, programa.consultas)
            self.responder(404)

        def do_POST(self):
            largo = int(self.headers.get("Content-Length") or 0)
            if largo > 1 << 20:
                self.close_connection = True
                return self.responder(413)
            cuerpo = self.rfile.read(largo)
            propio = self.headers.get("Origin") == f"http://127.0.0.1:{self.server.server_port}"
            if not (self.es_de_aca() and propio and self.tiene_clave()):
                return self.responder(403)
            try:
                datos = json.loads(cuerpo or b"{}")
            except ValueError:
                datos = None
            if not isinstance(datos, dict):
                return self.responder(400)
            self.llamar(urlsplit(self.path).path.removeprefix("/api/"), datos, programa.acciones)

        def llamar(self, nombre, datos, tabla):
            if nombre not in tabla:
                return self.responder(404)
            try:
                self.en_json(tabla[nombre](**datos))
            except Error as e:
                self.en_json({"error": e.clase, **e.datos}, 409)
            except TypeError:
                traceback.print_exc()
                self.responder(400)
            except Exception as e:  # la ventana tiene que poder decir qué pasó
                traceback.print_exc()
                self.en_json({"error": "inesperado", "detalle": f"{type(e).__name__}: {e}"}, 500)

    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Atender)
    servidor.daemon_threads = True
    servidor.clave = clave
    return servidor
