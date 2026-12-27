"""Qué programas están abiertos y cuál está al frente.

Usa listas que Windows ya tiene hechas: no abre ni toca ningún programa, así que no molesta a los juegos.
"""

import ctypes
import string
from ctypes import POINTER, Structure, byref, c_int, c_longlong, c_uint, c_ulonglong, c_ushort, c_void_p, c_wchar_p, cast, sizeof

_nt = ctypes.WinDLL("ntdll")
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_u32 = ctypes.WinDLL("user32", use_last_error=True)
_nt.NtQuerySystemInformation.argtypes = c_int, c_void_p, c_uint, POINTER(c_uint)
_k32.QueryDosDeviceW.argtypes = c_wchar_p, c_wchar_p, c_uint
_u32.GetForegroundWindow.restype = c_void_p
_u32.GetWindowThreadProcessId.argtypes = c_void_p, POINTER(c_uint)
_AVISAR = ctypes.WINFUNCTYPE(c_int, c_void_p, c_void_p)
_u32.EnumWindows.argtypes = _AVISAR, c_void_p
_u32.PostMessageW.argtypes = c_void_p, c_uint, c_void_p, c_void_p
_u32.IsWindowVisible.argtypes = (c_void_p,)


class _Texto(Structure):
    _fields_ = [("largo", c_ushort), ("lugar", c_ushort), ("letras", c_void_p)]


class _Proceso(Structure):
    _fields_ = [("siguiente", c_uint), ("hilos", c_uint), ("memoria", c_longlong), ("resto", c_uint * 2), ("ciclos", c_ulonglong),
                ("creado", c_longlong), ("suyo", c_longlong), ("de_windows", c_longlong), ("nombre", _Texto), ("prioridad", c_int),
                ("pid", c_void_p), ("padre", c_void_p)]


class _Ruta(Structure):
    _fields_ = [("pid", c_void_p), ("ruta", _Texto)]


def _discos():
    """{"\\Device\\HarddiskVolume3": "C:"}"""
    lugar, discos = ctypes.create_unicode_buffer(512), {}
    for letra in string.ascii_uppercase:
        if _k32.QueryDosDeviceW(f"{letra}:", lugar, 512):
            discos[lugar.value.lower()] = f"{letra}:"
    return discos


class Mirador:
    def __init__(self):
        self._lugar = ctypes.create_string_buffer(1 << 19)
        self._vistos, self._discos = {}, _discos()

    def _ruta(self, pid):
        letras = ctypes.create_unicode_buffer(1024)
        pedido = _Ruta(pid, _Texto(0, 2046, cast(letras, c_void_p)))
        if _nt.NtQuerySystemInformation(88, byref(pedido), sizeof(pedido), None):
            return ""
        partes = letras.value.split("\\", 3)
        disco = self._discos.get("\\".join(partes[:3]).lower())
        return f"{disco}\\{partes[3]}" if disco and len(partes) > 3 else letras.value

    def rutas(self):
        """{pid: ruta completa del programa}"""
        medida = c_uint(0)
        while error := _nt.NtQuerySystemInformation(5, self._lugar, len(self._lugar), byref(medida)) & 0xFFFFFFFF:
            if error != 0xC0000004:  # que falte lugar es normal: se abrieron programas recién
                raise OSError(f"Windows no dio la lista de programas: {error:x}")
            self._lugar = ctypes.create_string_buffer(medida.value + (1 << 16))
        ahora, aca = {}, 0
        while True:
            p = _Proceso.from_buffer(self._lugar, aca)
            quien = (p.pid or 0, p.creado)
            ahora[quien] = self._vistos[quien] if quien in self._vistos else self._ruta(quien[0])
            if not p.siguiente:
                break
            aca += p.siguiente
        self._vistos = ahora
        return {pid: ruta for (pid, _), ruta in ahora.items() if ruta}


def al_frente():
    pid = c_uint(0)
    _u32.GetWindowThreadProcessId(_u32.GetForegroundWindow(), byref(pid))
    return pid.value


def cerrar_ventanas(de):
    """Les pide a las ventanas de un programa que se cierren, como si se tocara la X."""
    @_AVISAR
    def ver(ventana, _):
        pid = c_uint(0)
        _u32.GetWindowThreadProcessId(ventana, byref(pid))
        if pid.value == de and _u32.IsWindowVisible(ventana):
            _u32.PostMessageW(ventana, 0x0010, None, None)
        return 1
    _u32.EnumWindows(ver, None)
