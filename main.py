"""Crosshair Overlay — punto de entrada.

App de escritorio para Windows que superpone una mira personalizable
sobre los juegos (modo ventana sin bordes / borderless).
"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QPalette, QAction

SINGLE_INSTANCE_KEY = "CrosshairOverlay_SingleInstance"

from config import Config


def apply_dark_theme(app):
    """Fuerza un tema oscuro consistente con acento magenta."""
    app.setStyle("Fusion")

    bg = QColor("#232326")        # fondo general
    base = QColor("#1a1a1c")      # campos de entrada
    alt = QColor("#2a2a2e")
    text = QColor("#e6e6e6")
    disabled = QColor("#6b6b70")
    accent = QColor("#c026d3")    # magenta (acento/selección)

    pal = QPalette()
    pal.setColor(QPalette.Window, bg)
    pal.setColor(QPalette.WindowText, text)
    pal.setColor(QPalette.Base, base)
    pal.setColor(QPalette.AlternateBase, alt)
    pal.setColor(QPalette.ToolTipBase, bg)
    pal.setColor(QPalette.ToolTipText, text)
    pal.setColor(QPalette.Text, text)
    pal.setColor(QPalette.Button, QColor("#2f2f34"))
    pal.setColor(QPalette.ButtonText, text)
    pal.setColor(QPalette.BrightText, QColor("#ff5555"))
    pal.setColor(QPalette.Link, accent)
    pal.setColor(QPalette.Highlight, accent)
    pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, disabled)
    app.setPalette(pal)

    app.setStyleSheet("""
        QWidget { font-size: 12px; }
        QGroupBox {
            border: 1px solid #3a3a40; border-radius: 6px;
            margin-top: 10px; padding-top: 6px; font-weight: bold;
        }
        QGroupBox::title {
            subcontrol-origin: margin; left: 8px; padding: 0 4px; color: #b0b0b8;
        }
        QPushButton {
            background: #2f2f34; border: 1px solid #45454c;
            border-radius: 4px; padding: 5px 10px;
        }
        QPushButton:hover { background: #3a3a41; border-color: #c026d3; }
        QPushButton:pressed { background: #c026d3; color: #ffffff; }
        QComboBox, QSpinBox {
            background: #1a1a1c; border: 1px solid #45454c;
            border-radius: 4px; padding: 3px 6px;
        }
        QComboBox:hover, QSpinBox:hover { border-color: #c026d3; }
        QComboBox QAbstractItemView {
            background: #1a1a1c; selection-background-color: #c026d3;
            border: 1px solid #45454c;
        }
        QMenu { background: #232326; border: 1px solid #45454c; }
        QMenu::item:selected { background: #c026d3; }
        QSlider::groove:horizontal { height: 4px; background: #45454c; border-radius: 2px; }
        QSlider::sub-page:horizontal { background: #c026d3; border-radius: 2px; }
        QSlider::handle:horizontal {
            background: #e6e6e6; width: 14px; margin: -6px 0; border-radius: 7px;
        }
        QSlider::handle:horizontal:hover { background: #ffffff; }
        QScrollBar:vertical { background: #232326; width: 12px; margin: 0; }
        QScrollBar::handle:vertical { background: #45454c; border-radius: 5px; min-height: 24px; }
        QScrollBar::handle:vertical:hover { background: #c026d3; }
        QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
        QCheckBox::indicator {
            width: 16px; height: 16px; border: 1px solid #45454c;
            border-radius: 3px; background: #1a1a1c;
        }
        QCheckBox::indicator:checked { background: #c026d3; border-color: #c026d3; }
    """)
from control_panel import ControlPanel
from hotkeys import HotkeyManager
from overlay import OverlayWindow


def _draw_crosshair(size):
    """Dibuja una mira (contorno negro + magenta + punto) en un QPixmap."""
    pm = QPixmap(size, size)
    pm.fill(QColor(0, 0, 0, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    u = size / 64.0            # escala relativa al tamaño
    cx = cy = size / 2
    arm_out, arm_in = 26 * u, 10 * u
    # contorno negro grueso y luego magenta encima -> visible en cualquier fondo
    for color, w in ((QColor("#000000"), 12 * u), (QColor("#FF00FF"), 7 * u)):
        pen = QPen(color, w)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawLine(cx, cy - arm_out, cx, cy - arm_in)
        p.drawLine(cx, cy + arm_in, cx, cy + arm_out)
        p.drawLine(cx - arm_out, cy, cx - arm_in, cy)
        p.drawLine(cx + arm_in, cy, cx + arm_out, cy)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#000000"))
    p.drawEllipse(pm.rect().center(), int(8 * u), int(8 * u))
    p.setBrush(QColor("#FF00FF"))
    p.drawEllipse(pm.rect().center(), int(5 * u), int(5 * u))
    p.end()
    return pm


def make_app_icon():
    """Icono multi-tamaño para ventana, barra de tareas y bandeja."""
    icon = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(_draw_crosshair(s))
    return icon


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # seguir vivos aunque se cierre el panel
    apply_dark_theme(app)

    # --- Instancia única: si ya hay una app abierta, le pedimos que muestre
    #     su panel y salimos en lugar de abrir una segunda copia. ---
    probe = QLocalSocket()
    probe.connectToServer(SINGLE_INSTANCE_KEY)
    if probe.waitForConnected(250):
        probe.write(b"show")
        probe.flush()
        probe.waitForBytesWritten(250)
        probe.disconnectFromServer()
        return  # ya existe una instancia -> no abrimos otra

    icon = make_app_icon()
    app.setWindowIcon(icon)

    cfg = Config()
    overlay = OverlayWindow(cfg)
    overlay.start()

    panel = ControlPanel(cfg, overlay)
    panel.setWindowIcon(icon)

    def bring_to_front():
        panel.show()
        panel.raise_()
        panel.activateWindow()

    # --- Servidor de instancia única: escucha a las copias que se lancen
    #     después y trae el panel al frente en vez de dejarlas abrir. ---
    QLocalServer.removeServer(SINGLE_INSTANCE_KEY)  # limpiar restos de un cierre sucio
    server = QLocalServer()
    server.listen(SINGLE_INSTANCE_KEY)

    def on_new_connection():
        conn = server.nextPendingConnection()
        if conn:
            conn.disconnectFromServer()
        bring_to_front()

    server.newConnection.connect(on_new_connection)

    # --- Atajos globales (solo Windows) ---
    hotkeys = None
    if sys.platform == "win32":
        hotkeys = HotkeyManager()
        app.installNativeEventFilter(hotkeys)

        def toggle_overlay():
            overlay.setVisible(not overlay.isVisible())

        def cycle_profile():
            cfg.next_profile()
            panel.load_from_config()

        hotkeys.register("H", toggle_overlay)
        hotkeys.register("P", cycle_profile)
        hotkeys.register("C", bring_to_front)

    # --- Icono en la bandeja del sistema ---
    tray = QSystemTrayIcon(icon)
    tray.setToolTip("Crosshair Overlay")
    menu = QMenu()

    act_panel = QAction("Configuración")
    act_panel.triggered.connect(bring_to_front)
    act_toggle = QAction("Mostrar / ocultar mira")
    act_toggle.triggered.connect(lambda: overlay.setVisible(not overlay.isVisible()))
    act_quit = QAction("Salir")

    def quit_app():
        if hotkeys:
            hotkeys.unregister_all()
        server.close()
        QLocalServer.removeServer(SINGLE_INSTANCE_KEY)
        tray.hide()
        app.quit()

    act_quit.triggered.connect(quit_app)
    menu.addAction(act_panel)
    menu.addAction(act_toggle)
    menu.addSeparator()
    menu.addAction(act_quit)
    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda reason: bring_to_front() if reason == QSystemTrayIcon.Trigger else None
    )
    tray.show()

    panel.show()  # mostrar el panel al arrancar
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
