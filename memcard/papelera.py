"""Manda cosas a la papelera de Windows. Nunca borra para siempre: si algo no entra, no lo toca."""

import ctypes
import os
import shutil
import winreg
from ctypes import Structure, byref, c_int, c_longlong, c_uint, c_ushort, c_void_p, c_wchar_p, sizeof

_shell = ctypes.WinDLL("shell32")
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_AJUSTES = r"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume"
# deshacer se puede (0x40), sin preguntar de nuevo (0x10), sin ventanas (0x4 y 0x400), y si fuera a borrar para siempre que Windows pregunte (0x4000)
_COMO = 0x40 | 0x10 | 0x4 | 0x400 | 0x4000


class NoFue(Exception):
    """Windows no la pudo mandar a la papelera."""


class _Pedido(Structure):
    _fields_ = [("ventana", c_void_p), ("que", c_uint), ("de", c_void_p), ("a", c_void_p), ("como", c_ushort), ("cortado", c_int),
                ("nombres", c_void_p), ("titulo", c_wchar_p)]


class _Papelera(Structure):
    _fields_ = [("medida", c_uint), ("bytes", c_longlong), ("cuantos", c_longlong)]


_shell.SHFileOperationW.argtypes = (c_void_p,)
_shell.SHQueryRecycleBinW.argtypes = c_wchar_p, c_void_p
_k32.GetVolumeNameForVolumeMountPointW.argtypes = c_wchar_p, c_wchar_p, c_uint


def _disco(ruta):
    return os.path.splitdrive(os.path.abspath(ruta))[0] + "\\"


def _adentro(disco):
    p = _Papelera(sizeof(_Papelera))
    return (p.bytes, p.cuantos) if _shell.SHQueryRecycleBinW(disco, byref(p)) == 0 else (0, 0)


def _tope(disco):
    """Cuántos bytes acepta la papelera de ese disco. Cero si no tiene."""
    if _k32.GetDriveTypeW(c_wchar_p(disco)) != 3:  # pendrives y discos de red borran para siempre
        return 0
    nombre = ctypes.create_unicode_buffer(64)
    if _k32.GetVolumeNameForVolumeMountPointW(disco, nombre, 64):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{_AJUSTES}\\{nombre.value[nombre.value.index('{'):].strip(chr(92))}") as k:
                if winreg.QueryValueEx(k, "NukeOnDelete")[0]:
                    return 0
                return winreg.QueryValueEx(k, "MaxCapacity")[0] << 20
        except (OSError, ValueError):
            pass
    return shutil.disk_usage(disco).total // 20  # lo que usa Windows si nadie lo cambió: cerca del 5 %


def entra(ruta, bytes):
    """entra, justo (Windows va a sacar lo más viejo que haya en la papelera) o no_entra."""
    disco = _disco(ruta)
    tope = _tope(disco)
    return "no_entra" if bytes >= tope else "justo" if bytes + _adentro(disco)[0] >= tope else "entra"


def tirar(rutas):
    rutas = [os.path.abspath(r) for r in rutas]
    antes = sum(_adentro(d)[1] for d in {_disco(r) for r in rutas})
    lista = ctypes.create_unicode_buffer("\0".join(rutas) + "\0")  # termina en dos ceros: el que agrega ctypes es el segundo
    p = _Pedido(None, 3, ctypes.cast(lista, c_void_p), None, _COMO, 0, None, None)
    error = _shell.SHFileOperationW(byref(p))
    if error or p.cortado or any(os.path.exists(r) for r in rutas):
        raise NoFue(f"{error:x}")
    return sum(_adentro(d)[1] for d in {_disco(r) for r in rutas}) - antes
