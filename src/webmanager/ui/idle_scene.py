from math import cos, sin, tau
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from ..windows.api import client_animations_enabled


class IdleScene(QWidget):
    def __init__(self):
        super().__init__()
        path = Path(__file__).with_name("assets") / "pixel-lake.png"
        self.backdrop = QPixmap(str(path))
        self.frame = 0
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.advance)

    def advance(self):
        self.frame = (self.frame + 1) % 60
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.set_animation_enabled(True)

    def hideEvent(self, event):
        self.set_animation_enabled(False)
        super().hideEvent(event)

    def set_animation_enabled(self, visible):
        if visible and self.isVisible() and not self.backdrop.isNull() and client_animations_enabled():
            self.timer.start()
        else:
            self.timer.stop()

    def paintEvent(self, event):
        if self.backdrop.isNull():
            super().paintEvent(event)
            return
        size = self.backdrop.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        origin = QPoint((self.width() - size.width()) // 2, (self.height() - size.height()) // 2)
        with QPainter(self) as painter:
            painter.drawPixmap(QRect(origin, size), self.backdrop)
            painter.save()
            painter.translate(origin)
            painter.scale(size.width() / 320, size.height() / 180)
            self.paint_reflections(painter)
            painter.restore()
            painter.fillRect(self.rect(), QColor(12, 18, 27, 86))

    def paint_reflections(self, painter):
        phase = self.frame * tau / 60
        for index, (x, y, width) in enumerate(((72, 125, 11), (115, 146, 14), (226, 134, 22), (253, 152, 15))):
            wave = phase + index * 1.5
            painter.fillRect(x + round(sin(wave) * 4), y, width, 1, QColor(139, 160, 195, 22 + round(cos(wave) * 14)))
        for index, (x, y) in enumerate(((21, 145), (79, 152), (268, 160), (296, 145))):
            drift = phase + index * 2
            painter.fillRect(
                x + round(sin(drift) * 4), y + round(cos(drift) * 3),
                2, 1, QColor(246, 193, 132, 89 + round(cos(drift) * 45)),
            )
