"""Ventana overlay transparente y click-through que dibuja el crosshair."""

import ctypes
import sys

from PySide6.QtCore import Qt, QTimer, QPointF, QLineF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget

# --- Constantes Win32 para click-through / always-on-top ---
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000

HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010


class OverlayWindow(QWidget):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowTitle("Crosshair Overlay")

        # Timer que reafirma "siempre encima" (algunos juegos roban el topmost).
        self._top_timer = QTimer(self)
        self._top_timer.setInterval(1000)
        self._top_timer.timeout.connect(self._keep_on_top)

    # ---------- ciclo de vida ----------
    def start(self):
        self.apply_window()
        self.show()
        if sys.platform == "win32":
            self._make_clickthrough()
            self._top_timer.start()

    def apply_window(self):
        """Reposiciona el overlay al monitor elegido y aplica la opacidad."""
        c = self.cfg.current
        screens = QApplication.screens()
        idx = max(0, min(c.get("monitor", 0), len(screens) - 1))
        self.setGeometry(screens[idx].geometry())
        self.setWindowOpacity(max(5, c.get("opacity", 100)) / 100.0)
        self.update()

    def refresh(self):
        self.apply_window()

    # ---------- Win32 helpers ----------
    def _make_clickthrough(self):
        try:
            hwnd = int(self.winId())
            user32 = ctypes.windll.user32
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        except Exception:
            pass

    def _keep_on_top(self):
        if sys.platform != "win32" or not self.isVisible():
            return
        try:
            hwnd = int(self.winId())
            ctypes.windll.user32.SetWindowPos(
                hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
            )
        except Exception:
            pass

    # ---------- geometría del crosshair ----------
    def _geometry(self, c):
        cx = self.width() / 2 + c["offset_x"]
        cy = self.height() / 2 + c["offset_y"]
        s = c["size"]
        g = c["gap"]
        shape = c["shape"]
        segs, circles, dots = [], [], []

        def cross():
            segs.extend([
                (cx - s, cy, cx - g, cy),
                (cx + g, cy, cx + s, cy),
                (cx, cy - s, cx, cy - g),
                (cx, cy + g, cx, cy + s),
            ])

        def dot():
            dots.append((cx, cy, c["dot_size"]))

        def circle():
            circles.append((cx, cy, c["circle_radius"]))

        if shape == "dot":
            dot()
        elif shape == "cross":
            cross()
        elif shape == "cross_dot":
            cross(); dot()
        elif shape == "circle":
            circle()
        elif shape == "circle_dot":
            circle(); dot()
        elif shape == "cross_circle":
            cross(); circle()
        elif shape == "t":
            segs.extend([
                (cx - s, cy, cx - g, cy),
                (cx + g, cy, cx + s, cy),
                (cx, cy + g, cx, cy + s),
            ])
        elif shape == "x":
            segs.extend([
                (cx - g, cy - g, cx - s, cy - s),
                (cx + g, cy - g, cx + s, cy - s),
                (cx - g, cy + g, cx - s, cy + s),
                (cx + g, cy + g, cx + s, cy + s),
            ])
        return segs, circles, dots

    # ---------- pintado ----------
    def paintEvent(self, event):
        c = self.cfg.current
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        segs, circles, dots = self._geometry(c)
        t = c["thickness"]

        # Paso 1: contorno (se dibuja primero, debajo del color principal).
        if c["outline"] and c["outline_thickness"] > 0:
            oc = QColor(c["outline_color"])
            ot = c["outline_thickness"]
            pen = QPen(oc, t + 2 * ot)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            for x1, y1, x2, y2 in segs:
                p.drawLine(QLineF(x1, y1, x2, y2))
            for cx, cy, r in circles:
                p.drawEllipse(QPointF(cx, cy), r, r)
            p.setPen(Qt.NoPen)
            p.setBrush(oc)
            for cx, cy, r in dots:
                p.drawEllipse(QPointF(cx, cy), r + ot, r + ot)

        # Paso 2: color principal.
        main = QColor(c["color"])
        pen = QPen(main, t)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        for x1, y1, x2, y2 in segs:
            p.drawLine(QLineF(x1, y1, x2, y2))
        for cx, cy, r in circles:
            p.drawEllipse(QPointF(cx, cy), r, r)
        p.setPen(Qt.NoPen)
        p.setBrush(main)
        for cx, cy, r in dots:
            p.drawEllipse(QPointF(cx, cy), r, r)
        p.end()
