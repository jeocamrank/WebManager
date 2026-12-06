from math import cos, sin, tau
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from ..windows.api import client_animations_enabled


class IdleScene(QWidget):
    def __init__(self):
        super().__init__()
        assets = Path(__file__).with_name("assets")
        self.backdrop = QPixmap(str(assets / "sunset-balcony.png"))
        self.listener = QPixmap(str(assets / "headphone-dog.png"))
        if not self.backdrop.isNull():
            self.backdrop = self.backdrop.scaledToWidth(400)
        if not self.listener.isNull():
            self.listener = self.listener.scaledToHeight(180)
        self.frame = 0
        self.timer = QTimer(self, interval=80)
        self.timer.timeout.connect(self.advance)

    def advance(self):
        self.frame = (self.frame + 1) % 32
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.set_animation_enabled(True)

    def hideEvent(self, event):
        self.set_animation_enabled(False)
        super().hideEvent(event)

    def set_animation_enabled(self, visible):
        if visible and self.isVisible() and not self.listener.isNull() and client_animations_enabled():
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()
            self.frame = 0
            self.update()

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
            painter.scale(size.width() / self.backdrop.width(), size.height() / self.backdrop.height())
            self.paint_listener(painter)
            painter.restore()
            shade = QLinearGradient(0, 0, self.width(), 0)
            shade.setColorAt(0.0, QColor(14, 20, 31, 18))
            shade.setColorAt(0.44, QColor(14, 20, 31, 30))
            shade.setColorAt(0.66, QColor(14, 20, 31, 171))
            shade.setColorAt(1.0, QColor(14, 20, 31, 187))
            painter.fillRect(self.rect(), shade)

    def paint_listener(self, painter):
        if self.listener.isNull():
            return
        phase = self.frame * tau / 32
        bob = round(1.5 * (1 - cos(phase * 4)))
        painter.fillRect(83, 166, 88, 4, QColor(31, 29, 44, 65))
        painter.save()
        painter.translate(127, 170 - bob)
        painter.rotate(4 * sin(phase))
        painter.drawPixmap(QPoint(-80, -144), self.listener)
        painter.restore()
        if self.timer.isActive():
            for offset, start_x in ((0, 190), (16, 202)):
                progress = ((self.frame + offset) % 32) / 32
                x = start_x + round(progress * 7)
                y = 100 - round(progress * 20)
                color = QColor(240, 215, 168, round(181 * sin(progress * tau / 2)))
                painter.fillRect(x, y + 6, 4, 3, color)
                painter.fillRect(x + 3, y, 2, 7, color)
                painter.fillRect(x + 4, y, 4, 2, color)
