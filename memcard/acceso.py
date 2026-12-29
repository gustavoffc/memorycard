"""El acceso directo con el logo. Un .pyw no puede llevar ícono propio, pero un acceso directo sí."""

import ctypes
import subprocess
import sys
import winreg
from ctypes import HRESULT, POINTER, byref, c_int, c_long, c_ubyte, c_ulong, c_void_p, c_wchar_p
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
NOMBRE = "MemoryCard.lnk"
_ole = ctypes.WinDLL("ole32")
_shell = ctypes.WinDLL("shell32")


class _Guid(ctypes.Structure):
    _fields_ = [("datos", c_ubyte * 16)]


def _guid(texto):
    g = _Guid()
    _ole.CLSIDFromString(c_wchar_p(texto), byref(g))
    return g


_ole.CoCreateInstance.argtypes, _ole.CoCreateInstance.restype = (c_void_p, c_void_p, c_ulong, c_void_p, c_void_p), HRESULT
_ole.CoInitializeEx.argtypes, _ole.CoInitializeEx.restype = (c_void_p, c_ulong), c_long
_ole.CoTaskMemFree.argtypes = (c_void_p,)
_shell.SHGetKnownFolderPath.argtypes, _shell.SHGetKnownFolderPath.restype = (c_void_p, c_ulong, c_void_p, POINTER(c_void_p)), HRESULT
_ESCRITORIO, _INICIO, _ARRANQUE = "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}", "{A77F5D77-2E2B-44C3-A6A2-ABA601054A51}", "{B97D20BB-F46A-4C97-BA10-5E3608430854}"
_LNK, _ENLACE, _ARCHIVO = "{00021401-0000-0000-C000-000000000046}", "{000214F9-0000-0000-C000-000000000046}", "{0000010B-0000-0000-C000-000000000046}"
_DESCRIPCION, _CARPETA, _DATOS, _ICONO, _PROGRAMA, _GUARDAR = 7, 9, 11, 17, 20, 6  # lugar de cada función en la lista de Windows


def _llamar(objeto, lugar, tipos, *datos, devuelve=HRESULT):
    funciones = ctypes.cast(ctypes.cast(objeto, POINTER(c_void_p))[0], POINTER(c_void_p))
    return ctypes.WINFUNCTYPE(devuelve, c_void_p, *tipos)(funciones[lugar])(objeto, *datos)


def _carpeta(cual):
    ruta = c_void_p()
    try:
        _shell.SHGetKnownFolderPath(byref(_guid(cual)), 0, None, byref(ruta))
        return Path(ctypes.wstring_at(ruta))
    finally:
        _ole.CoTaskMemFree(ruta)


def _de_la_tienda():
    """El Python de la tienda de Microsoft no puede escribir en el menú Inicio: Windows lo desvía a una copia que nadie ve."""
    return "\\windowsapps\\" in sys.executable.lower()


def carpetas():
    lugares = {"escritorio": _ESCRITORIO} if _de_la_tienda() else {"escritorio": _ESCRITORIO, "inicio": _INICIO}
    return {que: _carpeta(cual) for que, cual in lugares.items()}


def guardar(archivo, *opciones):
    """Escribe un acceso directo a este programa. Lanza OSError si Windows no deja."""
    sin_consola = Path(sys.executable).with_name("pythonw.exe")
    listo = _ole.CoInitializeEx(None, 2) >= 0
    enlace, disco = c_void_p(), c_void_p()
    try:
        _ole.CoCreateInstance(byref(_guid(_LNK)), None, 1, byref(_guid(_ENLACE)), byref(enlace))
        for lugar, texto in ((_PROGRAMA, sin_consola if sin_consola.is_file() else sys.executable), (_DATOS, f'"{AQUI / "MemoryCard.pyw"}" {subprocess.list2cmdline(opciones)}'.strip()),
                             (_CARPETA, AQUI), (_DESCRIPCION, "MemoryCard")):
            _llamar(enlace, lugar, (c_wchar_p,), str(texto))
        _llamar(enlace, _ICONO, (c_wchar_p, c_int), str(AQUI / "web" / "icono.ico"), 0)
        _llamar(enlace, 0, (c_void_p, c_void_p), byref(_guid(_ARCHIVO)), byref(disco))
        _llamar(disco, _GUARDAR, (c_wchar_p, c_int), str(archivo), 1)
    finally:
        for objeto in (disco, enlace):
            if objeto:
                _llamar(objeto, 2, (), devuelve=c_ulong)
        if listo:
            _ole.CoUninitialize()


def arranque():
    """El acceso directo que abre el programa junto con Windows. None si este Python no puede ponerlo."""
    return None if _de_la_tienda() else _carpeta(_ARRANQUE) / NOMBRE


def con_windows(si, *opciones):
    """Lo pone o lo saca. Devuelve si pudo."""
    lugar = arranque()
    try:
        if lugar and si:
            guardar(lugar, *opciones)
        elif lugar:
            lugar.unlink(missing_ok=True)
    except OSError:
        return False
    return bool(lugar)


def frenado():
    """Windows deja deshabilitar cada programa de inicio desde su propia Configuración, y eso se respeta."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder") as k:
            return bool(winreg.QueryValueEx(k, NOMBRE)[0][0] & 1)
    except (OSError, LookupError, TypeError):
        return False


def crear():
    """Lo pone en el escritorio y en el menú Inicio. Devuelve en cuáles pudo."""
    puestos = []
    for que, carpeta in carpetas().items():
        try:
            guardar(carpeta / NOMBRE)
            puestos.append(que)
        except OSError:
            continue
    return puestos
