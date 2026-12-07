import logging
from dataclasses import replace
from functools import partial
from html import escape
from time import monotonic

from PySide6.QtCore import QEvent, QFileInfo, QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QCursor, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDockWidget, QFileIconProvider, QHBoxLayout, QInputDialog, QLabel, QListWidgetItem, QMainWindow,
    QMenu, QPushButton, QSizePolicy, QStackedWidget, QTabBar, QToolButton, QVBoxLayout, QWidget,
)

from ..bridge.protocol import ProtocolError, http_url
from ..bridge.server import BrowserBridge
from ..settings import Settings
from ..windows.api import dwm_flush, get_foreground, window_animations_enabled
from ..windows.browser_launch import BrowserLaunch, chrome_profiles, installed_browsers
from ..windows.discovery import BROWSER_NAMES, bring_forward, browser_window_hint, list_windows, same_window, window_title
from ..windows.docking import DockedWindow
from ..windows.embedding import Attachment, descendant_click_target
from ..windows.frame import MA_NOACTIVATE, enable_native_frame, native_frame_result
from ..workspace import Entry, Workspace
from .idle_scene import IdleScene
from .tab_drag import BrowserPickerList, SharedTabBar, usable_drop
from .theme import apply_workspace_theme
from .window_header import DockResizeGrip, WindowHeader, control_icon


LOG = logging.getLogger(__name__)


def workspace_prompt(title, hint, button_text, action, *, surface=None):
    prompt = QWidget()
    card = QVBoxLayout(prompt)
    card.setContentsMargins(24, 20, 24, 20)
    card.setSpacing(8)
    card.addStretch()
    heading = QLabel(title)
    heading.setObjectName("panelHeading")
    heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
    card.addWidget(heading)
    message = QLabel(hint)
    message.setObjectName("panelHint")
    message.setAlignment(Qt.AlignmentFlag.AlignCenter)
    message.setWordWrap(True)
    card.addWidget(message)
    card.addSpacing(6)
    button = QPushButton(button_text)
    button.setProperty("primary", True)
    button.setMinimumHeight(36)
    button.clicked.connect(action)
    card.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)
    card.addStretch()
    if surface is not None:
        overlay = QHBoxLayout(surface)
        overlay.setContentsMargins(0, 0, 0, 0)
        overlay.addStretch(6)
        overlay.addWidget(prompt, 5)
        return surface
    return prompt


class BrowserPane(QWidget):
    def __init__(self, window, dock_window=None):
        super().__init__()
        self.window = window
        self.attachment = None
        self.dock = None
        self.minimize_preview = QLabel(self)
        self.minimize_preview.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.minimize_preview.hide()
        self.minimize_preview_timer = QTimer(self, interval=400, singleShot=True)
        self.minimize_preview_timer.timeout.connect(self.clear_minimize_preview)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.container = QWidget()
        self.container.setAttribute(Qt.WidgetAttribute.WA_NativeWindow)
        self.container.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors)
        layout.addWidget(self.container, 1)
        if dock_window:
            hint = "Bấm để đưa cửa sổ về vùng nội dung."
            button = "Hiển thị trong WebManager"
            action = lambda: dock_window(self, request_focus=True)
        else:
            hint = "Chọn cửa sổ gốc để tiếp tục xem trang."
            button = "Đưa cửa sổ lên trước"
            action = lambda: bring_forward(self.window)
        self.external = workspace_prompt(
            f"Đang mở trong {BROWSER_NAMES[window.browser]}",
            hint,
            button,
            action,
        )
        layout.addWidget(self.external, 1)
        self.external.hide()

    def attach(self):
        if self.attachment:
            return
        self.external.hide()
        self.container.show()
        attachment = Attachment.capture(self.window, int(self.container.winId()))
        self.attachment = attachment
        try:
            attachment.attach()
        except (OSError, ValueError):
            self.detach()
            raise

    def show_minimize_preview(self, pixmap):
        preview = self.minimize_preview
        preview.setGeometry(self.rect())
        preview.setPixmap(pixmap)
        preview.show()
        preview.raise_()
        preview.repaint()
        self.minimize_preview_timer.start()

    def clear_minimize_preview(self):
        self.minimize_preview_timer.stop()
        self.minimize_preview.hide()
        self.minimize_preview.clear()

    def detach(self):
        if self.attachment:
            self.attachment.restore()
            self.attachment = None
        self.container.hide()
        self.external.show()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self.resize_browser)

    def resize_browser(self):
        if self.attachment:
            try:
                self.attachment.resize()
            except OSError:
                LOG.debug("Browser resize failed", exc_info=True)


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings, embed_windows=False, connect_browsers=True, *, dock_windows=False):
        super().__init__()
        self.settings = settings
        self.embed_windows = embed_windows
        self.dock_windows = dock_windows
        self.docked = None
        self.native_size_move = False
        self.workspace = Workspace()
        self.panes: dict[int, BrowserPane] = {}
        self.links = {}
        self.browser_icons = {}
        self.browser_launches: dict[str, BrowserLaunch] = {}
        self.icon_provider = QFileIconProvider()
        self.setWindowTitle("WebManager")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        apply_workspace_theme(self)
        self.resize(1150, 740)
        self.setMinimumSize(560, 360)
        self.dock_resize_grip = DockResizeGrip(self) if dock_windows else None

        self.header = WindowHeader(self)
        self.setMenuWidget(self.header)
        toolbar = self.header.row
        self.tabs = SharedTabBar()
        self.tabs.setAccessibleName("Thanh tab WebManager")
        self.tabs.setMovable(True)
        self.tabs.setExpanding(False)
        self.tabs.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self.tabs.setDrawBase(False)
        self.tabs.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tabs.setMinimumHeight(33)
        self.tabs.setIconSize(QSize(16, 16))
        self.tabs.setElideMode(Qt.TextElideMode.ElideRight)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setSelectionBehaviorOnRemove(QTabBar.SelectionBehavior.SelectPreviousTab)
        self.tabs.activation_requested.connect(self.activate_index)
        self.tabs.tabCloseRequested.connect(self.remove_index)
        self.tabs.tabMoved.connect(self.workspace.move)
        self.tabs.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabs.customContextMenuRequested.connect(self.tab_menu)
        self.tabs.link_dropped.connect(self.open_link)
        toolbar.addWidget(self.tabs)
        window_hint = (
            "Chọn trình duyệt để mở một cửa sổ bên dưới thanh tab."
            if self.dock_windows or self.embed_windows
            else "Chọn trình duyệt để mở một cửa sổ trên desktop."
        )
        add_button = self.add_button = QToolButton()
        add_button.setObjectName("addButton")
        add_button.setIcon(control_icon("plus"))
        add_button.setIconSize(QSize(16, 16))
        add_button.setFixedSize(32, 32)
        add_button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        add_button.setAccessibleName("Thêm trình duyệt")
        add_button.setToolTip(add_button.accessibleName())
        self.add_menu = QMenu(add_button)
        self.chrome_menu = QMenu("Chrome", self.add_menu)
        self.add_menu.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.add_menu.aboutToShow.connect(self.prepare_browser_menu)
        self.add_menu.aboutToHide.connect(lambda: QTimer.singleShot(0, self, self.resume_dock))
        add_button.clicked.connect(self.open_browser_menu)
        toolbar.addWidget(add_button)
        toolbar.addStretch(1)
        toolbar_order = (self.tabs, add_button, self.header.minimize, self.header.maximize, self.header.exit)
        for first, second in zip(toolbar_order, toolbar_order[1:]):
            QWidget.setTabOrder(first, second)
        self.header.add_window_controls()

        self.stack = QStackedWidget()
        self.stack.setObjectName("browserSurface")
        self.empty_view = workspace_prompt(
            "Chưa có cửa sổ",
            window_hint,
            "Thêm trình duyệt vào thanh chung",
            self.open_browser_menu,
            surface=IdleScene(),
        )
        self.stack.addWidget(self.empty_view)
        self.setCentralWidget(self.stack)

        status = self.statusBar()
        status.setSizeGripEnabled(False)
        status.messageChanged.connect(lambda text: status.setVisible(bool(text)))
        status.hide()

        self.window_picker = QDockWidget("Cửa sổ trình duyệt", self)
        self.window_picker.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        picker = QWidget()
        picker_layout = QVBoxLayout(picker)
        picker_layout.setContentsMargins(10, 10, 10, 10)
        picker_layout.setSpacing(8)
        self.windows_list = BrowserPickerList()
        self.windows_list.setAccessibleName("Danh sách cửa sổ trình duyệt")
        self.windows_list.itemActivated.connect(self.pick_window)
        picker_layout.addWidget(self.windows_list)
        refresh = QPushButton("Làm mới")
        refresh.clicked.connect(self.refresh_windows)
        picker_layout.addWidget(refresh)
        self.window_picker.setWidget(picker)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.window_picker)
        self.window_picker.hide()

        self.bridge = BrowserBridge(self)
        self.bridge.changed.connect(self.sync_tabs)
        self.bridge.add_requested.connect(self.add_requested_tab)
        self.bridge.operation_failed.connect(self.notice)
        if connect_browsers and not self.bridge.start():
            self.notice("Không mở được kết nối extension. Hãy kiểm tra WebManager có đang chạy ở cửa sổ khác không.")

        self.setAcceptDrops(True)
        QShortcut(QKeySequence("Ctrl+Tab"), self, activated=lambda: self.step_tab(1))
        QShortcut(QKeySequence("Ctrl+Shift+Tab"), self, activated=lambda: self.step_tab(-1))

        self.watcher = QTimer(self, interval=1200)
        self.watcher.timeout.connect(self.refresh_managed)
        self.watcher.start()
        self.dock_timer = QTimer(self, interval=80)
        self.dock_timer.timeout.connect(self.sync_dock)
        self.dock_geometry_timer = QTimer(self, singleShot=True)
        self.dock_geometry_timer.timeout.connect(self.sync_dock)
        self.dock_prompt_timer = QTimer(self, singleShot=True)
        self.dock_prompt_timer.timeout.connect(self.show_dock_prompt)
        self.launch_timer = QTimer(self, interval=100)
        self.launch_timer.timeout.connect(self.collect_browser_windows)
        self.settings.restore_window(self)
        add_button.setFocus()
        enable_native_frame(int(self.winId()))

    def nativeEvent(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            resizable = not (self.isMaximized() or self.isFullScreen())
            result = native_frame_result(
                message, resizable, on_enter_size_move=self.on_enter_size_move, on_exit_size_move=self.on_exit_size_move,
                on_mouse_activate=self.prepare_header_click, on_minimize=self.begin_minimize,
            )
            if result is not None:
                return True, result
            if self.embed_windows and (target := descendant_click_target(message)):
                pane = self.stack.currentWidget()
                if isinstance(pane, BrowserPane) and pane.attachment and pane.attachment.contains(target):
                    # Let the browser finish handling the click before moving keyboard focus.
                    QTimer.singleShot(0, pane, pane.attachment.focus)
        return super().nativeEvent(event_type, message)

    def prepare_header_click(self):
        cursor = QCursor.pos()
        if self.docked:
            if self.add_button.rect().contains(self.add_button.mapFromGlobal(cursor)):
                # Let the popup take focus without first raising the host over the browser.
                self.docked.focus_pending = False
                return MA_NOACTIVATE

            header_point = self.header.mapFromGlobal(cursor)
            blank_header = self.header.rect().contains(header_point) and self.header.childAt(header_point) is None
            pane = self.stack.currentWidget()
            content_edge = (
                self.stack.rect().contains(self.stack.mapFromGlobal(cursor))
                and isinstance(pane, BrowserPane) and pane.external.isHidden()
            )
            if blank_header or content_edge:
                dock = self.docked
                QTimer.singleShot(0, self, lambda: self.finish_edge_click(dock))
                return MA_NOACTIVATE
        button = self.header.minimize
        if button.rect().contains(button.mapFromGlobal(cursor)):
            # Capture the browser before activating the header puts it behind the host.
            self.prepare_minimize()

    def finish_edge_click(self, dock):
        if self.docked is not dock or self.isMinimized() or self.native_size_move or self.add_menu.isVisible():
            return
        foreground = get_foreground()
        if foreground == dock.host:
            # Windows can already have raised the maximized host before the mouse message arrives.
            self.resume_dock()
        elif not foreground:
            bring_forward(dock.window)

    def begin_minimize(self):
        self.prepare_minimize()
        pane = self.stack.currentWidget()
        if isinstance(pane, BrowserPane) and pane.dock is self.docked and pane.minimize_preview.isVisible():
            try:
                self.docked.park()
            except OSError:
                LOG.debug("Browser could not be moved behind its minimize preview", exc_info=True)
            dwm_flush()

    def prepare_minimize(self):
        pane = self.stack.currentWidget()
        if (
            self.docked is None
            or not isinstance(pane, BrowserPane)
            or pane.dock is not self.docked
            or pane.minimize_preview.isVisible()
            or not window_animations_enabled()
            or not self.docked.fills_visible_pane()
        ):
            return
        screen = pane.screen()
        area = QRect(pane.mapToGlobal(QPoint()), pane.size())
        if not screen or not screen.geometry().contains(area):
            return
        offset = area.topLeft() - screen.geometry().topLeft()
        pixmap = screen.grabWindow(0, offset.x(), offset.y(), area.width(), area.height())
        if pixmap.isNull():
            return
        pane.show_minimize_preview(pixmap)

    def notice(self, message):
        self.statusBar().showMessage(message, 7000)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self.empty_view.set_animation_enabled(not self.isMinimized())
            if self.docked:
                self.dock_resize_grip.hide()
                if self.isMinimized():
                    self.dock_prompt_timer.stop()
                    for pane in self.panes.values():
                        if pane.dock:
                            pane.dock.minimize()
                else:
                    changed = event.oldState() ^ self.windowState()
                    states = (
                        Qt.WindowState.WindowMinimized | Qt.WindowState.WindowMaximized | Qt.WindowState.WindowFullScreen
                    )
                    if changed & states:
                        self.resume_dock()
        elif event.type() == QEvent.Type.ActivationChange:
            if self.docked and self.isActiveWindow():
                self.docked.reveal_pending = True
            self.schedule_dock_sync()

    def moveEvent(self, event):
        super().moveEvent(event)
        self.schedule_dock_sync()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.schedule_dock_sync()

    def on_enter_size_move(self):
        self.native_size_move = True
        self.dock_prompt_timer.stop()

    def on_exit_size_move(self):
        self.native_size_move = False
        self.header.reset_drag()
        self.resume_dock()

    def resume_dock(self):
        if self.docked:
            self.docked.request_reveal()
            self.docked.focus_pending = not self.add_menu.isVisible()
            self.dock_prompt_timer.stop()
            pane = self.stack.currentWidget()
            if isinstance(pane, BrowserPane):
                pane.external.hide()
                pane.clear_minimize_preview()
            self.schedule_dock_sync()

    def schedule_dock_sync(self):
        if self.docked and not self.dock_geometry_timer.isActive():
            self.dock_geometry_timer.start()

    def step_tab(self, direction):
        if self.tabs.count():
            self.tabs.setCurrentIndex((self.tabs.currentIndex() + direction) % self.tabs.count())

    def open_browser_menu(self):
        self.add_menu.popup(self.add_button.mapToGlobal(QPoint(0, self.add_button.height())))

    def prepare_browser_menu(self):
        self.dock_prompt_timer.stop()
        if self.docked:
            self.docked.focus_pending = False
        self.add_menu.clear()
        self.chrome_menu.clear()
        browsers = installed_browsers()
        for browser in browsers:
            icon = self.browser_icon(browser)
            profiles = chrome_profiles() if browser.browser == "chrome" else []
            if len(profiles) > 1:
                for profile in profiles:
                    self.chrome_menu.addAction(profile.label.replace("&", "&&"), partial(self.launch_browser, browser, profile))
                action = self.add_menu.addMenu(self.chrome_menu)
                action.setIcon(icon)
            else:
                profile = profiles[0] if profiles else None
                action = self.add_menu.addAction(icon, browser.name, partial(self.launch_browser, browser, profile))
            action.setEnabled(browser.browser not in self.browser_launches)
        if not browsers:
            self.add_menu.addAction("Chưa tìm thấy trình duyệt đã cài").setEnabled(False)
        self.add_menu.addSeparator()
        self.add_menu.addAction("Thêm cửa sổ đang mở…", self.open_window_picker)

    def launch_browser(self, browser, profile=None):
        if browser.browser in self.browser_launches:
            return
        try:
            self.browser_launches[browser.browser] = BrowserLaunch.start(browser, list_windows(), profile)
        except OSError as error:
            self.notice(f"Không mở được {browser.name}. {error}")
            return
        self.launch_timer.start()

    def collect_browser_windows(self):
        try:
            windows = list_windows()
        except OSError:
            windows = ()
        for browser, launch in list(self.browser_launches.items()):
            if window := launch.find_window(windows):
                del self.browser_launches[browser]
                profile = launch.profile.label if launch.profile else ""
                if self.add_browser_window(window, profile=profile) and self.dock_windows:
                    QTimer.singleShot(180, self, lambda window=window: self.reveal_launched_window(window))
            elif monotonic() >= launch.deadline:
                del self.browser_launches[browser]
                self.notice(f"Chưa tìm thấy cửa sổ mới của {launch.browser.name}. Bạn có thể thử lại từ nút +.")
        if not self.browser_launches:
            self.launch_timer.stop()

    def reveal_launched_window(self, window):
        if (
            self.docked and self.docked.window == window and not self.add_menu.isVisible()
            and get_foreground() == window.hwnd and not self.docked.fills_visible_pane()
        ):
            # A newly opened browser may take foreground before its window reaches the pane.
            self.activateWindow()
            self.resume_dock()

    def open_window_picker(self):
        self.refresh_windows()
        self.window_picker.show()
        self.windows_list.setFocus()

    def refresh_windows(self):
        self.windows_list.clear()
        try:
            available = list_windows()
        except OSError as error:
            self.notice(str(error))
            return
        for window in available:
            item = QListWidgetItem(self.browser_icon(window), f"{window.title} · {BROWSER_NAMES[window.browser]}")
            item.setData(Qt.ItemDataRole.UserRole, window)
            self.windows_list.addItem(item)
        if not available:
            self.notice("Chưa có cửa sổ trình duyệt. Bạn có thể mở một cửa sổ mới từ nút +.")

    def pick_window(self, item):
        window = item.data(Qt.ItemDataRole.UserRole)
        self.window_picker.hide()
        self.add_browser_window(window)

    def add_browser_window(self, window, *, profile=""):
        return self.add_entry(Entry(("window", window.hwnd), window, window.title, profile=profile))

    def ensure_pane(self, window):
        pane = self.panes.get(window.hwnd)
        if pane:
            if pane.window != window:
                raise ValueError("Mã cửa sổ đã được tái sử dụng. Hãy làm mới danh sách.")
            return pane
        if not same_window(window):
            raise ValueError("Cửa sổ nguồn đã đóng. Hãy làm mới danh sách.")
        pane = BrowserPane(window, self.dock_pane if self.dock_windows else None)
        self.panes[window.hwnd] = pane
        self.stack.addWidget(pane)
        self.stack.setCurrentWidget(pane)
        if self.embed_windows:
            try:
                pane.attach()
            except (OSError, ValueError) as error:
                if not pane.attachment:
                    pane.detach()
                LOG.warning("Could not embed browser window: %s", error)
                self.notice(f"Không ghép được cửa sổ. {error}")
        elif self.dock_windows:
            pane.container.hide()
        else:
            pane.detach()
        return pane

    def add_entry(self, entry):
        existing = self.workspace.index(entry.key)
        if existing is not None:
            self.tabs.setCurrentIndex(existing)
            self.activate_index(existing)
            return True
        try:
            self.ensure_pane(entry.window)
        except (OSError, ValueError) as error:
            self.notice(str(error))
            return False
        index = self.workspace.add(entry)
        self.tabs.blockSignals(True)
        self.tabs.insertTab(index, self.browser_icon(entry.window), "")
        self.tabs.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.update_entry(index, entry)
        self.tabs.setCurrentIndex(index)
        self.tabs.blockSignals(False)
        self.activate_index(index)
        return True

    def profile_name(self, peer):
        default = BROWSER_NAMES[peer.browser]
        matching = [session for session in self.bridge.sessions.values() if session.browser == peer.browser]
        if len(matching) > 1 and peer in matching:
            default += f" · Hồ sơ {matching.index(peer) + 1}"
        return self.settings.profile_label(peer.profile, default)

    def sync_tabs(self):
        self.links = {
            key: window for key, window in self.links.items()
            if (peer := self.bridge.sessions.get(key[0])) and any(tab.window_id == key[1] for tab in peer.tabs.values())
        }
        current_removed = False
        for index in reversed(range(len(self.workspace.entries))):
            entry = self.workspace.entries[index]
            if entry.key[0] != "tab":
                continue
            _, session, tab_id = entry.key
            peer = self.bridge.sessions.get(session)
            tab = peer.tabs.get(tab_id) if peer else None
            if not tab or self.links.get((session, tab.window_id)) != entry.window:
                current_removed |= index == self.tabs.currentIndex()
                self.remove_index(index, activate=False)
            else:
                updated = replace(entry, title=tab.title, audible=tab.audible, host=tab.host,
                                  profile=self.profile_name(peer))
                if updated != entry:
                    self.update_entry(index, updated)
        if current_removed:
            self.activate_index(self.tabs.currentIndex(), bring_to_front=False)

    def link_window(self, peer, window_id, hwnd):
        key = (peer.session, window_id)
        known = self.links.get(key)
        assigned = {window.hwnd for other, window in self.links.items() if other != key and same_window(window)}
        attached = [pane.window for pane in self.panes.values() if pane.attachment]
        source = browser_window_hint(hwnd, attached) if hwnd else None
        if source and source.browser == peer.browser:
            if source.hwnd in assigned:
                self.notice("Cửa sổ này đã được liên kết với một nhóm tab khác.")
                return None
            self.links[key] = source
            if known and known != source:
                self.sync_tabs()
            return source
        if known and same_window(known):
            return known
        by_handle = {window.hwnd: window for window in list_windows()}
        by_handle.update({pane.window.hwnd: pane.window for pane in self.panes.values() if same_window(pane.window)})
        available = [window for window in by_handle.values() if window.browser == peer.browser and window.hwnd not in assigned]
        if not available:
            self.notice("Hãy mở cửa sổ tương ứng với hồ sơ này trước.")
            return None
        labels = [f"{window.title} · {BROWSER_NAMES[window.browser]} · {window.hwnd}" for window in available]
        choice, accepted = QInputDialog.getItem(self, "Xác nhận cửa sổ nguồn", self.profile_name(peer), labels, editable=False)
        if not accepted or self.bridge.sessions.get(peer.session) is not peer:
            return None
        source = available[labels.index(choice)]
        if not same_window(source) or any(window == source for other, window in self.links.items() if other != key):
            self.notice("Cửa sổ nguồn đã thay đổi. Hãy chọn lại tab.")
            return None
        self.links[key] = source
        return source

    def add_requested_tab(self, session, tab_id, hwnd, requester):
        added = self.add_browser_tab(session, tab_id, hwnd)
        self.bridge.finish_add(requester, added)

    def add_browser_tab(self, session, tab_id, hwnd=0):
        peer = self.bridge.sessions.get(session)
        tab = peer.tabs.get(tab_id) if peer else None
        if not tab:
            self.notice("Tab này đã đóng hoặc hồ sơ đã ngắt kết nối.")
            return False
        try:
            window = self.link_window(peer, tab.window_id, hwnd)
        except OSError as error:
            self.notice(str(error))
            return False
        current = peer.tabs.get(tab_id)
        if window and self.bridge.sessions.get(session) is peer and current and current.window_id == tab.window_id:
            return self.add_entry(Entry(("tab", session, tab_id), window, current.title,
                                        self.profile_name(peer), current.audible, current.host))
        return False

    def open_link(self, url):
        try:
            http_url(url)
        except ProtocolError:
            self.notice("Hãy nhập liên kết HTTP hoặc HTTPS hợp lệ.")
            return
        self.open_in_profile(url)

    def open_in_profile(self, url=None):
        peers = list(self.bridge.sessions.values())
        if not peers:
            self.notice("Hãy kết nối extension trước khi mở tab theo hồ sơ.")
            return
        labels = [f"{self.profile_name(peer)} · {BROWSER_NAMES[peer.browser]} ({index + 1})" for index, peer in enumerate(peers)]
        label, accepted = QInputDialog.getItem(self, "Chọn hồ sơ mở tab", "Trình duyệt và hồ sơ", labels, editable=False)
        if accepted and not self.bridge.open(peers[labels.index(label)].session, url):
            self.notice("Hồ sơ đích đã ngắt kết nối.")

    def dragEnterEvent(self, event):
        if usable_drop(event.mimeData()):
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if usable_drop(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        mime = event.mimeData()
        if usable_drop(mime):
            self.open_link(mime.urls()[0].toString())
            event.acceptProposedAction()

    def browser_icon(self, window):
        if window.browser not in self.browser_icons and window.executable:
            self.browser_icons[window.browser] = self.icon_provider.icon(QFileInfo(window.executable))
        return self.browser_icons.get(window.browser, QIcon())

    def tab_info(self, entry):
        browser = BROWSER_NAMES[entry.window.browser]
        title = entry.title or "Tab mới"
        if entry.key[0] == "window":
            suffix = "Google Chrome" if entry.window.browser == "chrome" else browser
            title = title.removesuffix(f" - {suffix}")
        profile = entry.profile.removeprefix(f"{browser} · ") if entry.profile != browser else ""
        label = " · ".join(filter(None, (profile, title)))
        details = [title, " · ".join(filter(None, (browser, profile)))]
        if entry.host:
            details.append(entry.host)
        if entry.audible:
            label += " ♪"
            details.append("Đang phát âm thanh")
        return label, details

    def activate_index(self, index, bring_to_front=True):
        if not 0 <= index < len(self.workspace.entries):
            self.stack.setCurrentWidget(self.empty_view)
            return
        entry = self.workspace.entries[index]
        pane = self.panes[entry.window.hwnd]
        if entry.key[0] == "tab":
            _, session, tab_id = entry.key
            peer = self.bridge.sessions.get(session)
            tab = peer.tabs.get(tab_id) if peer else None
            if not tab or self.links.get((session, tab.window_id)) != entry.window or not same_window(entry.window):
                self.notice("Tab hoặc cửa sổ nguồn đã thay đổi. Hãy thử thêm lại từ tiện ích WebManager.")
                return
            focus_browser = bring_to_front and not (pane.attachment or self.dock_windows)
            if not self.bridge.activate(session, tab_id, focus=focus_browser, window_id=tab.window_id):
                self.notice("Hồ sơ đã ngắt kết nối. Hãy tải lại tiện ích WebManager.")
                return
        if self.dock_windows:
            pane.external.hide()
        self.stack.setCurrentWidget(pane)
        pane.resize_browser()
        if self.dock_windows:
            self.dock_pane(pane, request_focus=bring_to_front)
        elif entry.key[0] == "window" and not pane.attachment and bring_to_front:
            bring_forward(pane.window)

    def dock_pane(self, pane, *, request_focus=False):
        self.dock_prompt_timer.stop()
        pane.external.hide()
        outgoing = None
        try:
            if not pane.dock:
                pane.dock = DockedWindow.capture(pane.window, int(self.winId()), int(pane.winId()))
            if self.docked and self.docked is not pane.dock:
                self.docked.park()
                outgoing = self.docked.window
            self.docked = pane.dock
            if outgoing:
                self.docked.outgoing_window = outgoing
        except (OSError, ValueError) as error:
            self.dock_resize_grip.hide()
            pane.external.show()
            self.notice(f"Chưa đặt được cửa sổ vào vùng nội dung. {error}")
            return

        self.docked.focus_pending = request_focus
        self.dock_timer.start()
        if not self.sync_dock(reveal=True):
            if request_focus and not outgoing:
                self.activateWindow()
            self.schedule_dock_sync()

    def sync_dock(self, *, reveal=False):
        pane = self.stack.currentWidget()
        if self.docked and isinstance(pane, BrowserPane) and self.docked.window == pane.window:
            try:
                if self.align_dock(reveal=reveal):
                    self.dock_prompt_timer.stop()
                    pane.external.hide()
                    return True
            except OSError:
                self.dock_resize_grip.hide()
                LOG.debug("Browser dock sync failed", exc_info=True)
            if (
                (reveal or self.isActiveWindow())
                and not pane.external.isVisible()
                and not self.dock_prompt_timer.isActive()
                and not self.native_size_move
                and not self.add_menu.isVisible()
            ):
                self.dock_prompt_timer.start(1000 if self.docked.resume_pending else 450)
        return False

    def show_dock_prompt(self):
        pane = self.stack.currentWidget()
        if (
            self.docked
            and isinstance(pane, BrowserPane)
            and self.docked.window == pane.window
            and not self.isMinimized()
            and self.isActiveWindow()
        ):
            pane.external.show()

    def align_dock(self, *, reveal=False):
        aligned = self.docked.sync(reveal=reveal)
        if aligned and not (self.isMaximized() or self.isFullScreen()):
            self.dock_resize_grip.setGeometry(self.geometry())
            self.dock_resize_grip.show()
            self.docked.place_resize_grip(int(self.dock_resize_grip.winId()))
        else:
            self.dock_resize_grip.hide()
        return aligned

    def release_dock(self, pane):
        if not pane.dock:
            return
        pane.dock.restore()
        if self.docked is pane.dock:
            self.dock_resize_grip.hide()
            self.docked = None
            self.dock_timer.stop()
            self.dock_prompt_timer.stop()
        pane.dock = None

    def update_entry(self, index, entry):
        self.workspace.entries[index] = entry
        label, details = self.tab_info(entry)
        self.tabs.setTabText(index, label.replace("&", "&&"))
        self.tabs.setTabToolTip(index, "<qt>" + "<br>".join(map(escape, details)) + "</qt>")
        self.tabs.setAccessibleTabName(index, " · ".join(details))

    def remove_index(self, index, activate=True):
        entry = self.workspace.entries[index]
        if not any(other.window == entry.window for other in self.workspace.entries if other.key != entry.key):
            pane = self.panes[entry.window.hwnd]
            try:
                self.release_dock(pane)
                pane.detach()
            except OSError as error:
                self.notice(f"Chưa trả được cửa sổ về desktop. {error}")
                return
            self.panes.pop(entry.window.hwnd)
            self.stack.removeWidget(pane)
            pane.deleteLater()
        self.tabs.blockSignals(True)
        self.workspace.remove(index)
        self.tabs.removeTab(index)
        if not self.tabs.count():
            self.tabs.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tabs.blockSignals(False)
        if activate:
            self.activate_index(self.tabs.currentIndex())

    def refresh_managed(self):
        closed = {hwnd for hwnd, pane in self.panes.items() if not same_window(pane.window)}
        removed_current = False
        for index in reversed(range(len(self.workspace.entries))):
            entry = self.workspace.entries[index]
            if entry.window.hwnd in closed:
                removed_current |= index == self.tabs.currentIndex()
                self.remove_index(index, activate=False)
            elif entry.key[0] == "window":
                title = window_title(entry.window.hwnd)
                if title and title != entry.title:
                    self.update_entry(index, replace(entry, title=title))
        if removed_current:
            self.activate_index(self.tabs.currentIndex(), bring_to_front=False)
        if not self.isMinimized() and isinstance(pane := self.stack.currentWidget(), BrowserPane):
            # Chromium can resize or move its own HWND when toggling page fullscreen.
            pane.resize_browser()

    def tab_menu(self, point):
        index = self.tabs.tabAt(point)
        if index == -1:
            return
        entry = self.workspace.entries[index]
        pane = self.panes[entry.window.hwnd]
        menu = QMenu(self)
        if self.embed_windows:
            action = QAction("Đưa cửa sổ ra ngoài" if pane.attachment else "Ghép cửa sổ vào app", menu)
            action.triggered.connect(lambda: self.toggle_pane(pane))
            menu.addAction(action)
        else:
            menu.addAction("Đưa cửa sổ lên trước", lambda: bring_forward(pane.window))
        rename = menu.addAction("Đổi nhãn…")
        move_left = menu.addAction("Dời sang trái")
        move_left.setEnabled(index > 0)
        move_right = menu.addAction("Dời sang phải")
        move_right.setEnabled(index + 1 < self.tabs.count())
        remove = menu.addAction("Bỏ khỏi thanh chung")
        choice = menu.exec(self.tabs.mapToGlobal(point))
        index = self.workspace.index(entry.key)
        if index is not None and choice == rename:
            self.rename_entry(index)
        elif index is not None and choice in (move_left, move_right):
            self.tabs.reorder(index, index - 1 if choice == move_left else index + 1)
        elif index is not None and choice == remove:
            self.remove_index(index)

    def rename_entry(self, index):
        entry = self.workspace.entries[index]
        label, accepted = QInputDialog.getText(self, "Đổi nhãn", "Tên hiển thị", text=entry.profile)
        index = self.workspace.index(entry.key)
        if accepted and index is not None:
            if entry.key[0] == "tab" and (peer := self.bridge.sessions.get(entry.key[1])):
                self.settings.set_profile_label(peer.profile, label.strip())
                self.sync_tabs()
            else:
                self.update_entry(index, replace(self.workspace.entries[index], profile=label.strip()))

    def toggle_pane(self, pane):
        if self.panes.get(pane.window.hwnd) is not pane:
            return
        try:
            if pane.attachment:
                pane.detach()
                bring_forward(pane.window)
            else:
                pane.attach()
        except (OSError, ValueError) as error:
            self.notice(str(error))

    def closeEvent(self, event):
        try:
            for pane in self.panes.values():
                self.release_dock(pane)
                pane.detach()
        except OSError as error:
            self.notice(f"Chưa trả được cửa sổ về desktop. {error}")
            event.ignore()
            return
        self.settings.save_window(self)
        self.bridge.changed.disconnect(self.sync_tabs)
        self.bridge.stop()
        super().closeEvent(event)
