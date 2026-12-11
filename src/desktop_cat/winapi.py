"""Windows'tan açık pencerelerin konumlarını ctypes ile okur (fiziksel piksel)."""
from __future__ import annotations

import ctypes
from ctypes import wintypes

from .physics import Rect, WindowInfo

user32 = ctypes.WinDLL("user32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")

DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
SPI_GETWORKAREA = 0x0030
IGNORED_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}

EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long


def _rect(hwnd) -> Rect | None:
    r = wintypes.RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS,
                                    ctypes.byref(r), ctypes.sizeof(r)) != 0:
        if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
    return Rect(r.left, r.top, r.right, r.bottom)


def _is_cloaked(hwnd) -> bool:
    v = wintypes.DWORD(0)
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(v), ctypes.sizeof(v)) != 0:
        return False
    return v.value != 0


def _class_name(hwnd) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def list_windows(exclude_hwnds: set[int]) -> list[WindowInfo]:
    """Görünür üst seviye pencereler; Z-sırasında en üstteki önce."""
    out: list[WindowInfo] = []

    def cb(hwnd, _lparam):
        h = int(hwnd or 0)
        if h in exclude_hwnds:
            return True
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        if user32.GetWindowTextLengthW(hwnd) <= 0:
            return True
        if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
            return True
        if _class_name(hwnd) in IGNORED_CLASSES or _is_cloaked(hwnd):
            return True
        r = _rect(hwnd)
        if r is None or r.right <= r.left or r.bottom <= r.top:
            return True
        out.append(WindowInfo(h, r))
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return out


def work_area() -> Rect:
    r = wintypes.RECT()
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(r), 0)
    return Rect(r.left, r.top, r.right, r.bottom)


def to_logical(r: Rect, dpr: float) -> Rect:
    return Rect(round(r.left / dpr), round(r.top / dpr), round(r.right / dpr), round(r.bottom / dpr))


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


kernel32 = ctypes.WinDLL("kernel32")
kernel32.GetTickCount.restype = wintypes.DWORD
user32.GetLastInputInfo.argtypes = [ctypes.POINTER(_LASTINPUTINFO)]


def idle_seconds() -> float:
    """Son klavye/fare girişinden beri geçen süre (sn)."""
    info = _LASTINPUTINFO(ctypes.sizeof(_LASTINPUTINFO), 0)
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    return ((kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000.0


ERROR_ALREADY_EXISTS = 183
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
_k32.CreateMutexW.restype = wintypes.HANDLE
_k32.CloseHandle.argtypes = [wintypes.HANDLE]


def single_instance(name: str):
    """Adlandırılmış bir kilit alır. Başka bir kopya zaten tutuyorsa None döner.
    Dönen tutamak program kapanana kadar saklanmalı (kapanınca kilit kendiliğinden açılır)."""
    ctypes.set_last_error(0)
    handle = _k32.CreateMutexW(None, False, name)
    if not handle:
        return None
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        _k32.CloseHandle(handle)
        return None
    return handle


def release_instance(handle) -> None:
    """single_instance kilidini bırakır (yeniden başlarken yeni kopya alabilsin)."""
    if handle:
        _k32.CloseHandle(handle)


# --- Windows açılınca başlat (HKCU\...\Run) ---------------------------------
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def set_autostart(on: bool, command: str = "", name: str = "Lara") -> None:
    import winreg
    # yeni kurulmuş bir hesapta Run anahtarı olmayabilir: yoksa oluştur
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(k, name)
            except FileNotFoundError:
                pass


def autostart_command(name: str = "Lara") -> str | None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
            return winreg.QueryValueEx(k, name)[0]
    except FileNotFoundError:
        return None
