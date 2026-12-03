from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

import theme


class Avatar(QWidget):
    _cache: dict[str, QPixmap] = {}

    def __init__(self, size: int, radius: int = 14, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.radius = radius
        key = str(theme.CHARACTER)
        if key not in Avatar._cache:
            Avatar._cache[key] = QPixmap(key)
        self._pm = Avatar._cache[key]

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        side = min(self.width(), self.height())
        target = QRectF(1.2, 1.2, side - 2.4, side - 2.4)
        path = QPainterPath()
        path.addRoundedRect(target, self.radius, self.radius)
        p.setClipPath(path)
        p.drawPixmap(target.toRect(), self._pm)
        p.setClipping(False)
        pen = QPen(QColor(theme.GOLD))
        pen.setWidthF(1.6)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(target, self.radius, self.radius)
        p.end()
