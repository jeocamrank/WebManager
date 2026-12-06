from PySide6.QtCore import QEvent, QSignalBlocker, QSize, Qt, Signal
from PySide6.QtWidgets import QApplication, QHBoxLayout, QListWidget, QTabBar, QToolButton, QWidget

from .window_header import control_icon


def usable_drop(mime):
    return mime.hasUrls() and len(mime.urls()) == 1


class SharedTabBar(QTabBar):
    activation_requested = Signal(int, bool)
    link_dropped = Signal(str)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.press_position = None
        self.dragged = False
        self.reordering = False
        self.currentChanged.connect(self.selection_changed)

    def minimumSizeHint(self):
        minimum = super().minimumSizeHint()
        minimum.setWidth(min(minimum.width(), self.sizeHint().width()))
        return minimum

    def selection_changed(self, index):
        if self.press_position is None and not self.reordering:
            self.activation_requested.emit(index, True)

    def reorder(self, before, after):
        if 0 <= after < self.count():
            self.reordering = True
            try:
                self.moveTab(before, after)
            finally:
                self.reordering = False

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.tabAt(event.position().toPoint()) < 0:
                event.ignore()
                return
            self.press_position = event.position()
            self.dragged = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            if self.press_position is None:
                event.ignore()
                return
            distance = (event.position() - self.press_position).manhattanLength()
            if not self.dragged and distance >= QApplication.startDragDistance():
                self.dragged = True
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
        else:
            self.update_pointer(event.position().toPoint())
        super().mouseMoveEvent(event)

    def enterEvent(self, event):
        if self.press_position is None:
            self.update_pointer(event.position().toPoint())
        super().enterEvent(event)

    def update_pointer(self, point):
        if self.tabAt(point) >= 0:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self.press_position is None:
            event.ignore()
            return
        super().mouseReleaseEvent(event)
        self.press_position = None
        point = event.position().toPoint()
        self.update_pointer(point)
        index = self.currentIndex()
        clicked = not self.dragged and self.tabAt(point) == index
        self.activation_requested.emit(index, clicked)

    def event(self, event):
        if event.type() in (QEvent.Type.UngrabMouse, QEvent.Type.Hide):
            self.press_position = None
            self.unsetCursor()
        return super().event(event)

    def paintEvent(self, event):
        if self.count():
            super().paintEvent(event)

    def tabInserted(self, index):
        super().tabInserted(index)
        controls = QWidget(self)
        layout = QHBoxLayout(controls)
        layout.setContentsMargins(0, 0, 6, 0)
        close = QToolButton(controls)
        close.setObjectName("tabClose")
        close.setAccessibleName("Bỏ mục khỏi thanh chung")
        close.setToolTip(close.accessibleName())
        close.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setIcon(control_icon("close"))
        close.setIconSize(QSize(13, 13))
        close.setFixedSize(21, 21)
        layout.addWidget(close)
        controls.adjustSize()
        close.clicked.connect(lambda: self.close_entry(controls))
        self.setTabButton(index, QTabBar.ButtonPosition.RightSide, controls)

    def close_entry(self, button):
        for index in range(self.count()):
            if self.tabButton(index, QTabBar.ButtonPosition.RightSide) is button:
                self.tabCloseRequested.emit(index)
                return

    def dragEnterEvent(self, event):
        if usable_drop(event.mimeData()):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if usable_drop(event.mimeData()):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        mime = event.mimeData()
        if usable_drop(mime):
            self.link_dropped.emit(mime.urls()[0].toString())
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

class BrowserPickerList(QListWidget):
    def __init__(self):
        super().__init__()
        self.setProperty("browserPicker", True)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            super().mouseReleaseEvent(event)
        else:
            # Qt's single-click style also emits activated on a right-button release.
            with QSignalBlocker(self):
                super().mouseReleaseEvent(event)
