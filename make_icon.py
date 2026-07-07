"""Genera assets/icon.ico (una mira) para el ejecutable."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPixmap, QPainter, QColor, QPen
from PySide6.QtCore import Qt

app = QApplication(sys.argv)
pm = QPixmap(256, 256)
pm.fill(QColor(20, 20, 20, 0))
p = QPainter(pm)
p.setRenderHint(QPainter.Antialiasing, True)
# contorno negro grueso + magenta encima
for color, w in ((QColor("#000000"), 26), (QColor("#FF00FF"), 16)):
    pen = QPen(color, w); pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.drawLine(128, 32, 128, 96)
    p.drawLine(128, 160, 128, 224)
    p.drawLine(32, 128, 96, 128)
    p.drawLine(160, 128, 224, 128)
p.setPen(QColor("#000000")); p.setBrush(QColor("#000000"))
p.drawEllipse(112, 112, 32, 32)
p.setBrush(QColor("#FF00FF")); p.setPen(QColor("#FF00FF"))
p.drawEllipse(116, 116, 24, 24)
p.end()

os.makedirs("assets", exist_ok=True)
pm.save("assets/icon.ico", "ICO")
print("Icono creado:", os.path.abspath("assets/icon.ico"))
