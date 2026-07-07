"""Panel de control para personalizar el crosshair."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox, QFormLayout, QGridLayout, QGroupBox,
    QHBoxLayout, QInputDialog, QLabel, QMessageBox, QPushButton, QScrollArea,
    QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from config import COLOR_PRESETS, SHAPES


class ColorButton(QPushButton):
    """Botón que muestra el color actual y abre un selector al pulsarlo."""

    def __init__(self, on_pick):
        super().__init__()
        self._on_pick = on_pick
        self.setFixedHeight(28)
        self.clicked.connect(self._pick)

    def set_color(self, hex_color):
        self._color = hex_color
        text = QColor(hex_color).lightness() > 128 and "#000" or "#fff"
        self.setText(hex_color)
        self.setStyleSheet(
            f"background:{hex_color}; color:{text}; border:1px solid #888; "
            "border-radius:4px; font-weight:bold;"
        )

    def _pick(self):
        col = QColorDialog.getColor(QColor(self._color), self, "Elegir color")
        if col.isValid():
            self._on_pick(col.name())


class ControlPanel(QWidget):
    def __init__(self, cfg, overlay):
        super().__init__()
        self.cfg = cfg
        self.overlay = overlay
        self._loading = False
        self.setWindowTitle("Crosshair Overlay — Configuración")
        self.setMinimumWidth(380)
        self._build_ui()
        self.load_from_config()
        # Arranca compacta; el scroll permite acceder a todo sin ocupar tanto alto.
        self.resize(400, 560)

    # ---------- construcción de la UI ----------
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        outer.addWidget(scroll)

        container = QWidget()
        scroll.setWidget(container)
        root = QVBoxLayout(container)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # -- Perfiles --
        prof_box = QGroupBox("Perfiles")
        pl = QHBoxLayout(prof_box)
        self.profile_combo = QComboBox()
        self.profile_combo.currentTextChanged.connect(self._on_profile_change)
        btn_save = QPushButton("Guardar como…")
        btn_save.clicked.connect(self._save_as)
        btn_del = QPushButton("Eliminar")
        btn_del.clicked.connect(self._delete_profile)
        pl.addWidget(self.profile_combo, 1)
        pl.addWidget(btn_save)
        pl.addWidget(btn_del)
        root.addWidget(prof_box)

        btn_reset = QPushButton("Restablecer valores por defecto")
        btn_reset.clicked.connect(self._reset_defaults)
        root.addWidget(btn_reset)

        # -- Forma --
        shape_box = QGroupBox("Forma")
        sf = QFormLayout(shape_box)
        self.shape_combo = QComboBox()
        for key, name in SHAPES.items():
            self.shape_combo.addItem(name, key)
        self.shape_combo.currentIndexChanged.connect(self._on_change)
        sf.addRow("Tipo de mira:", self.shape_combo)
        root.addWidget(shape_box)

        # -- Color --
        color_box = QGroupBox("Color y contraste")
        cl = QVBoxLayout(color_box)
        row = QHBoxLayout()
        row.addWidget(QLabel("Color principal:"))
        self.color_btn = ColorButton(self._set_color)
        row.addWidget(self.color_btn, 1)
        cl.addLayout(row)

        cl.addWidget(QLabel("Presets alto contraste / daltonismo:"))
        grid = QGridLayout()
        for i, (name, hexv) in enumerate(COLOR_PRESETS):
            b = QPushButton(name)
            b.setStyleSheet(
                f"background:{hexv}; "
                f"color:{'#000' if QColor(hexv).lightness() > 128 else '#fff'}; "
                "border:1px solid #666; border-radius:4px; padding:4px;"
            )
            b.clicked.connect(lambda _=False, h=hexv: self._set_color(h))
            grid.addWidget(b, i // 4, i % 4)
        cl.addLayout(grid)

        self.outline_chk = QCheckBox("Contorno (recomendado para máxima visibilidad)")
        self.outline_chk.stateChanged.connect(self._on_change)
        cl.addWidget(self.outline_chk)
        orow = QHBoxLayout()
        orow.addWidget(QLabel("Color contorno:"))
        self.outline_btn = ColorButton(self._set_outline_color)
        orow.addWidget(self.outline_btn, 1)
        cl.addLayout(orow)
        root.addWidget(color_box)

        # -- Dimensiones --
        dim_box = QGroupBox("Tamaño y grosor")
        df = QFormLayout(dim_box)
        self.size_s = self._slider(1, 100, self._on_change)
        self.thick_s = self._slider(1, 20, self._on_change)
        self.gap_s = self._slider(0, 40, self._on_change)
        self.dot_s = self._slider(1, 30, self._on_change)
        self.circle_s = self._slider(2, 120, self._on_change)
        self.outthick_s = self._slider(0, 10, self._on_change)
        self.opacity_s = self._slider(10, 100, self._on_change)
        df.addRow("Longitud brazos:", self.size_s[0])
        df.addRow("Grosor línea:", self.thick_s[0])
        df.addRow("Hueco central:", self.gap_s[0])
        df.addRow("Tamaño punto:", self.dot_s[0])
        df.addRow("Radio círculo:", self.circle_s[0])
        df.addRow("Grosor contorno:", self.outthick_s[0])
        df.addRow("Opacidad %:", self.opacity_s[0])
        root.addWidget(dim_box)

        # -- Posición --
        pos_box = QGroupBox("Posición y monitor")
        pf = QFormLayout(pos_box)
        self.monitor_combo = QComboBox()
        self._populate_monitors()
        self.monitor_combo.currentIndexChanged.connect(self._on_change)
        self.offx = QSpinBox(); self.offx.setRange(-500, 500)
        self.offy = QSpinBox(); self.offy.setRange(-500, 500)
        self.offx.valueChanged.connect(self._on_change)
        self.offy.valueChanged.connect(self._on_change)
        recenter = QPushButton("Centrar (offset 0,0)")
        recenter.clicked.connect(self._recenter)
        pf.addRow("Monitor:", self.monitor_combo)
        pf.addRow("Ajuste X:", self.offx)
        pf.addRow("Ajuste Y:", self.offy)
        pf.addRow("", recenter)
        root.addWidget(pos_box)

        # -- Atajos --
        hk = QLabel(
            "Atajos globales:\n"
            "  Ctrl+Alt+H  →  Mostrar / ocultar mira\n"
            "  Ctrl+Alt+P  →  Cambiar de perfil\n"
            "  Ctrl+Alt+C  →  Mostrar este panel"
        )
        hk.setStyleSheet("color:#888; font-size:11px;")
        root.addWidget(hk)

    def _slider(self, lo, hi, cb):
        """Crea un widget slider+spin sincronizados. Devuelve (contenedor, spin)."""
        cont = QWidget()
        h = QHBoxLayout(cont)
        h.setContentsMargins(0, 0, 0, 0)
        s = QSlider(Qt.Horizontal)
        s.setRange(lo, hi)
        sp = QSpinBox()
        sp.setRange(lo, hi)
        s.valueChanged.connect(sp.setValue)
        sp.valueChanged.connect(s.setValue)
        sp.valueChanged.connect(cb)
        h.addWidget(s, 1)
        h.addWidget(sp)
        return cont, sp

    def _populate_monitors(self):
        from PySide6.QtWidgets import QApplication
        self.monitor_combo.clear()
        for i, sc in enumerate(QApplication.screens()):
            g = sc.geometry()
            self.monitor_combo.addItem(f"Monitor {i + 1} ({g.width()}x{g.height()})", i)

    # ---------- sincronización config <-> UI ----------
    def load_from_config(self):
        self._loading = True
        c = self.cfg.current
        # perfiles
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItems(self.cfg.profile_names())
        self.profile_combo.setCurrentText(self.cfg.active)
        self.profile_combo.blockSignals(False)
        # forma
        idx = self.shape_combo.findData(c["shape"])
        self.shape_combo.setCurrentIndex(max(0, idx))
        # colores
        self.color_btn.set_color(c["color"])
        self.outline_btn.set_color(c["outline_color"])
        self.outline_chk.setChecked(c["outline"])
        # dimensiones
        self.size_s[1].setValue(c["size"])
        self.thick_s[1].setValue(c["thickness"])
        self.gap_s[1].setValue(c["gap"])
        self.dot_s[1].setValue(c["dot_size"])
        self.circle_s[1].setValue(c["circle_radius"])
        self.outthick_s[1].setValue(c["outline_thickness"])
        self.opacity_s[1].setValue(c["opacity"])
        # posición
        mi = self.monitor_combo.findData(c["monitor"])
        self.monitor_combo.setCurrentIndex(max(0, mi))
        self.offx.setValue(c["offset_x"])
        self.offy.setValue(c["offset_y"])
        self._loading = False
        self._apply()

    def _on_change(self, *_):
        if self._loading:
            return
        c = self.cfg.current
        c["shape"] = self.shape_combo.currentData()
        c["outline"] = self.outline_chk.isChecked()
        c["size"] = self.size_s[1].value()
        c["thickness"] = self.thick_s[1].value()
        c["gap"] = self.gap_s[1].value()
        c["dot_size"] = self.dot_s[1].value()
        c["circle_radius"] = self.circle_s[1].value()
        c["outline_thickness"] = self.outthick_s[1].value()
        c["opacity"] = self.opacity_s[1].value()
        c["monitor"] = self.monitor_combo.currentData() or 0
        c["offset_x"] = self.offx.value()
        c["offset_y"] = self.offy.value()
        self._apply()

    def _apply(self):
        self.cfg.save()
        self.overlay.refresh()

    def _set_color(self, hexv):
        self.cfg.current["color"] = hexv
        self.color_btn.set_color(hexv)
        self._apply()

    def _set_outline_color(self, hexv):
        self.cfg.current["outline_color"] = hexv
        self.outline_btn.set_color(hexv)
        self._apply()

    def _recenter(self):
        self.offx.setValue(0)
        self.offy.setValue(0)

    # ---------- perfiles ----------
    def _on_profile_change(self, name):
        if self._loading or not name:
            return
        self.cfg.set_active(name)
        self.load_from_config()

    def _reset_defaults(self):
        if QMessageBox.question(
            self, "Restablecer",
            f"¿Restablecer el perfil «{self.cfg.active}» a los valores por defecto?",
        ) == QMessageBox.Yes:
            self.cfg.reset_current()
            self.load_from_config()

    def _save_as(self):
        name, ok = QInputDialog.getText(self, "Guardar perfil", "Nombre del perfil:")
        if ok and name.strip():
            self.cfg.save_as(name.strip())
            self.load_from_config()

    def _delete_profile(self):
        if len(self.cfg.profile_names()) <= 1:
            QMessageBox.information(self, "Perfiles", "Debe existir al menos un perfil.")
            return
        name = self.cfg.active
        if QMessageBox.question(self, "Eliminar", f"¿Eliminar el perfil «{name}»?") \
                == QMessageBox.Yes:
            self.cfg.delete(name)
            self.load_from_config()
