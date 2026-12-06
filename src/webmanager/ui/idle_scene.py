from math import pi, sin
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from ..windows.api import client_animations_enabled


SPRITE_COLUMNS = 12
SPRITE_ROWS = 6
LOOP_FRAMES = SPRITE_COLUMNS * SPRITE_ROWS
SCENE_SIZE = QSize(400, 250)
SPRITE_RECT = QRect(41, 20, 176, 192)


class IdleScene(QWidget):
    def __init__(self):
        super().__init__()
        assets = Path(__file__).with_name("assets")
        self.backdrop = QPixmap(str(assets / "sunset-balcony.png"))
        self.listener = QPixmap(str(assets / "headphone-dog-sprites.png"))
        self.cell_width = self.listener.width() // SPRITE_COLUMNS
        self.cell_height = self.listener.height() // SPRITE_ROWS
        self.frame = 0
        self.timer = QTimer(self, interval=40, timerType=Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.advance)

    def advance(self):
        self.frame = (self.frame + 1) % LOOP_FRAMES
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
        size = SCENE_SIZE.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        origin = QPoint((self.width() - size.width()) // 2, (self.height() - size.height()) // 2)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawPixmap(QRect(origin, size), self.backdrop)
            painter.save()
            painter.translate(origin)
            painter.scale(size.width() / SCENE_SIZE.width(), size.height() / SCENE_SIZE.height())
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
        painter.fillRect(83, 166, 88, 4, QColor(31, 29, 44, 65))
        column = self.frame % SPRITE_COLUMNS
        row = self.frame // SPRITE_COLUMNS
        width = self.cell_width
        height = self.cell_height
        source = QRect(column * width, row * height, width, height)
        painter.drawPixmap(SPRITE_RECT, self.listener, source)
        if self.timer.isActive():
            progress = self.frame / LOOP_FRAMES
            x = 184 + round(progress * 13)
            y = 101 - round(progress * 22)
            color = QColor(240, 215, 168, round(156 * sin(progress * pi)))
            painter.fillRect(x, y + 6, 4, 3, color)
            painter.fillRect(x + 3, y, 2, 7, color)
            painter.fillRect(x + 4, y, 4, 2, color)
