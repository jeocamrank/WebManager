from PySide6.QtCore import QEvent, QPointF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QRegion
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QToolButton, QWidget

from ..windows.frame import start_native_minimize, start_native_resize


def control_icon(shape):
    pixmap = QPixmap(32, 32)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#e7eef5"), 1.25))
    if shape == "minimize":
        painter.drawLine(3, 11, 13, 11)
    elif shape == "maximize":
        painter.drawRect(3, 3, 10, 10)
    elif shape == "restore":
        painter.drawRect(3, 6, 7, 7)
        painter.drawPolyline([QPointF(6, 5), QPointF(6, 3), QPointF(13, 3), QPointF(13, 10), QPointF(11, 10)])
    elif shape == "close":
        painter.drawLine(4, 4, 12, 12)
        painter.drawLine(4, 12, 12, 4)
    elif shape == "plus":
        painter.drawLine(3, 8, 13, 8)
        painter.drawLine(8, 3, 8, 13)
    painter.end()
    return QIcon(pixmap)


def brand_mark():
    pixmap = QPixmap(96, 60)
    pixmap.setDevicePixelRatio(3)
    pixmap.fill(Qt.GlobalColor.transparent)

    mint_fold = QPainterPath(QPointF(10.5, 10))
    mint_fold.lineTo(13.5, 4.9)
    mint_fold.cubicTo(14.2, 3.8, 15.6, 3.8, 16.2, 4.9)
    mint_fold.lineTo(17.2, 6.9)
    mint_fold.lineTo(13.5, 14.2)
    mint_fold.closeSubpath()

    lavender_ribbon = QPainterPath(QPointF(0.7, 12.6))
    lavender_ribbon.lineTo(7.2, 2.1)
    lavender_ribbon.cubicTo(8.8, -0.5, 12.3, -0.5, 13.9, 2.1)
    lavender_ribbon.lineTo(15.2, 4.3)
    lavender_ribbon.cubicTo(14.4, 4, 13.8, 4.4, 13.3, 5.2)
    lavender_ribbon.lineTo(6.9, 15.9)
    lavender_ribbon.cubicTo(4.6, 19.7, -1.4, 16.2, 0.7, 12.6)
    lavender_ribbon.closeSubpath()
    lavender_ribbon.moveTo(13.5, 14.2)
    lavender_ribbon.lineTo(20.8, 2.3)
    lavender_ribbon.cubicTo(22.5, -0.6, 26.3, -0.4, 27.7, 2.8)
    lavender_ribbon.lineTo(31.6, 12.8)
    lavender_ribbon.cubicTo(33.4, 16.8, 27.5, 19.4, 25.8, 15.6)
    lavender_ribbon.lineTo(23.2, 9.7)
    lavender_ribbon.lineTo(19.2, 16.3)
    lavender_ribbon.cubicTo(17.6, 18.8, 15.1, 17.8, 13.5, 14.2)
    lavender_ribbon.closeSubpath()

    with QPainter(pixmap) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(0, 1)
        painter.fillPath(mint_fold, QColor("#8EE3C1"))
        painter.fillPath(lavender_ribbon, QColor("#B5A0FF"))
    return pixmap


class WindowHeader(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.setObjectName("windowHeader")
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.press_position = None
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(12, 6, 8, 6)
        self.row.setSpacing(8)
        self.brand = QLabel()
        self.brand.setPixmap(brand_mark())
        self.brand.setAccessibleName("WebManager")
        self.brand.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.row.addWidget(self.brand)

        self.minimize = self.window_button("Thu nhỏ", "minimize", self.minimize_window)
        self.maximize = self.window_button("Phóng to", "maximize", self.toggle_maximized)
        self.exit = self.window_button("Thoát WebManager", "close", window.close)
        self.exit.setObjectName("exitButton")
        window.installEventFilter(self)

    def window_button(self, name, icon, callback):
        button = QToolButton(self)
        button.setProperty("chromeControl", True)
        button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        button.setAccessibleName(name)
        button.setToolTip(name)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIcon(control_icon(icon))
        button.setIconSize(QSize(16, 16))
        button.setFixedSize(32, 32)
        button.clicked.connect(callback)
        return button

    def add_window_controls(self):
        self.row.addSpacing(4)
        self.row.addWidget(self.minimize)
        self.row.addWidget(self.maximize)
        self.row.addWidget(self.exit)

    def minimize_window(self):
        window = self.window()
        if not start_native_minimize(int(window.winId())):
            window.showMinimized()

    def toggle_maximized(self):
        window = self.window()
        if window.isMaximized():
            window.showNormal()
        else:
            window.showMaximized()

    def eventFilter(self, watched, event):
        if watched is self.window() and event.type() == QEvent.Type.WindowStateChange:
            maximized = watched.isMaximized()
            label = "Khôi phục kích thước" if maximized else "Phóng to"
            self.maximize.setIcon(control_icon("restore" if maximized else "maximize"))
            self.maximize.setAccessibleName(label)
            self.maximize.setToolTip(label)
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.press_position = event.globalPosition()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.press_position is not None and event.buttons() & Qt.MouseButton.LeftButton:
            distance = (event.globalPosition() - self.press_position).manhattanLength()
            if distance >= QApplication.startDragDistance():
                self.press_position = None
                if self.window().windowHandle().startSystemMove():
                    event.accept()
                    return
        super().mouseMoveEvent(event)

    def reset_drag(self):
        self.press_position = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseReleaseEvent(self, event):
        self.reset_drag()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.reset_drag()
            self.toggle_maximized()
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)


class DockResizeGrip(QWidget):
    thickness = 5

    def __init__(self, window):
        flags = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                 | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)
        super().__init__(window, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMouseTracking(True)

    def resizeEvent(self, event):
        width, height = self.width(), self.height()
        edge = self.thickness
        sides = QRegion(0, 0, edge, height) | QRegion(width - edge, 0, edge, height)
        self.setMask(sides | QRegion(0, height - edge, width, edge))
        super().resizeEvent(event)

    def paintEvent(self, event):
        # A nonzero alpha keeps the resize edges hit-testable on Windows.
        with QPainter(self) as painter:
            painter.setClipRegion(self.mask())
            painter.fillRect(self.rect(), QColor(0, 0, 0, 16))

    def edges_at(self, point):
        edges = Qt.Edge(0)
        if point.x() < self.thickness:
            edges |= Qt.Edge.LeftEdge
        elif point.x() >= self.width() - self.thickness:
            edges |= Qt.Edge.RightEdge
        if point.y() < self.thickness:
            edges |= Qt.Edge.TopEdge
        elif point.y() >= self.height() - self.thickness:
            edges |= Qt.Edge.BottomEdge
        return edges

    def mouseMoveEvent(self, event):
        edges = self.edges_at(event.position().toPoint())
        if edges in (Qt.Edge.LeftEdge, Qt.Edge.RightEdge):
            cursor = Qt.CursorShape.SizeHorCursor
        elif edges in (Qt.Edge.TopEdge, Qt.Edge.BottomEdge):
            cursor = Qt.CursorShape.SizeVerCursor
        elif edges in (Qt.Edge.TopEdge | Qt.Edge.LeftEdge, Qt.Edge.BottomEdge | Qt.Edge.RightEdge):
            cursor = Qt.CursorShape.SizeFDiagCursor
        else:
            cursor = Qt.CursorShape.SizeBDiagCursor
        self.setCursor(cursor)

    def nativeEvent(self, event_type, message):
        if event_type == b"windows_generic_MSG" and start_native_resize(int(self.parentWidget().winId()), message):
            return True, 0
        return super().nativeEvent(event_type, message)
