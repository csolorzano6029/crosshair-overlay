"""Atajos de teclado globales mediante Win32 RegisterHotKey.

No requiere librerías externas ni permisos de administrador.
"""

import ctypes
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter

WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000

# Virtual key codes
VK = {
    "H": 0x48,
    "P": 0x50,
    "C": 0x43,
}


class HotkeyManager(QAbstractNativeEventFilter):
    def __init__(self):
        super().__init__()
        self._callbacks = {}
        self._next_id = 1
        self._user32 = ctypes.windll.user32

    def register(self, key, callback, ctrl=True, alt=True, shift=False):
        """Registra un atajo global. Devuelve True si tuvo éxito."""
        mods = MOD_NOREPEAT
        if ctrl:
            mods |= MOD_CONTROL
        if alt:
            mods |= MOD_ALT
        if shift:
            mods |= MOD_SHIFT
        hk_id = self._next_id
        self._next_id += 1
        if self._user32.RegisterHotKey(None, hk_id, mods, VK[key]):
            self._callbacks[hk_id] = callback
            return True
        return False

    def unregister_all(self):
        for hk_id in list(self._callbacks):
            self._user32.UnregisterHotKey(None, hk_id)
        self._callbacks.clear()

    def nativeEventFilter(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_HOTKEY:
                cb = self._callbacks.get(msg.wParam)
                if cb:
                    cb()
        return False, 0
