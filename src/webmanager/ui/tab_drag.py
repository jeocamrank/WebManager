import json

from PySide6.QtCore import QEvent, QMimeData, QSignalBlocker, QSize, Qt, Signal
from PySide6.QtGui import QDrag, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QHBoxLayout, QListWidget, QTabBar, QToolButton, QWidget

from .window_header import control_icon


TAB_MIME = "application/x-webmanager-tab"


def usable_drop(mime):
    return mime.hasFormat(TAB_MIME) or (mime.hasUrls() and len(mime.urls()) == 1)


class SharedTabBar(QTabBar):
    activation_requested = Signal(int, bool)
    browser_tab_dropped = Signal(str, int, int)
    link_dropped = Signal(str)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.press_position = None
        self.dragged = False
        self.reordering = False
        self.drop_marker = None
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
        if event.type() == QEvent.Type.Hide:
            self.set_drop_marker(None)
        return super().event(event)

    def paintEvent(self, event):
        if self.count():
            super().paintEvent(event)
        if self.drop_marker is not None:
            painter = QPainter(self)
            painter.fillRect(self.drop_marker - 1, 4, 2, self.height() - 8, self.palette().highlight())
            painter.end()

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

    def drop_position(self, point):
        index = self.tabAt(point)
        if index < 0:
            end = self.tabRect(self.count() - 1).right() + 1 if self.count() else 4
            return self.count(), end
        rect = self.tabRect(index)
        if point.x() > rect.center().x():
            return index + 1, rect.right() + 1
        return index, rect.left()

    def set_drop_marker(self, position):
        if position != self.drop_marker:
            self.drop_marker = position
            self.update()

    def accept_drag(self, event):
        mime = event.mimeData()
        if not usable_drop(mime):
            return False
        if mime.hasFormat(TAB_MIME):
            _, marker = self.drop_position(event.position().toPoint())
            self.set_drop_marker(max(1, min(marker, self.width() - 2)))
        event.acceptProposedAction()
        return True

    def dragEnterEvent(self, event):
        if not self.accept_drag(event):
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if not self.accept_drag(event):
            super().dragMoveEvent(event)

    def dragLeaveEvent(self, event):
        self.set_drop_marker(None)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self.set_drop_marker(None)
        mime = event.mimeData()
        if mime.hasFormat(TAB_MIME):
            index, _ = self.drop_position(event.position().toPoint())
            self.drop_browser_tab(event, index)
        elif usable_drop(mime):
            self.link_dropped.emit(mime.urls()[0].toString())
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    def drop_browser_tab(self, event, index):
        try:
            session, tab = json.loads(bytes(event.mimeData().data(TAB_MIME)))
            if not isinstance(session, str) or type(tab) is not int:
                return
        except (ValueError, TypeError):
            return
        self.browser_tab_dropped.emit(session, tab, index)
        event.acceptProposedAction()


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


class BrowserTabList(BrowserPickerList):
    def __init__(self):
        super().__init__()
        self.setDragEnabled(True)
        self.setMouseTracking(True)

    def mouseMoveEvent(self, event):
        if self.itemAt(event.position().toPoint()) is not None:
            self.viewport().setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.viewport().unsetCursor()
        super().mouseMoveEvent(event)

    def startDrag(self, _actions):
        item = self.currentItem()
        if item is None:
            return
        mime = QMimeData()
        mime.setData(TAB_MIME, json.dumps(item.data(Qt.ItemDataRole.UserRole)).encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mime)
        # Reuse Qt's Windows grab cursor for an accepted drop.
        grab = QPixmap(":/qt-project.org/windows/cursors/images/closedhandcursor_32.png")
        if not grab.isNull():
            drag.setDragCursor(grab, Qt.DropAction.CopyAction)
        drag.exec(Qt.DropAction.CopyAction)
