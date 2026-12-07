"""Position an independent browser over the current workspace pane."""

import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
from time import monotonic

from . import api
from .discovery import BrowserWindow, same_window, top_level


GW_HWNDNEXT = 2
GW_HWNDPREV = 3
GW_OWNER = 4
GA_ROOT = 2
GA_ROOTOWNER = 3
GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x0008
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
DWMWA_EXTENDED_FRAME_BOUNDS = 9
MONITOR_DEFAULTTONULL = 0
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_NOOWNERZORDER = 0x0200
HWND_TOPMOST = ct.c_void_p(-1)
SW_SHOWNORMAL = 1
SW_SHOWMINIMIZED = 2
SW_SHOWMAXIMIZED = 3
SW_SHOWNOACTIVATE = 4
SW_SHOWMINNOACTIVE = 7


def is_topmost(hwnd):
    return bool(hwnd and api.get_style(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)


def visible_neighbor(hwnd, direction):
    neighbor = api.get_window(hwnd, direction)
    while neighbor and not api.is_visible(neighbor):
        neighbor = api.get_window(neighbor, direction)
    return neighbor


def is_fullscreen(hwnd, bounds):
    if api.get_style(hwnd, GWL_STYLE) & (WS_CAPTION | WS_THICKFRAME):
        return False
    monitor = api.monitor_from_window(hwnd, MONITOR_DEFAULTTONULL)
    info = api.MonitorInfo()
    info.size = ct.sizeof(info)
    if not monitor or not api.get_monitor_info(monitor, ct.byref(info)):
        return False
    rect = info.monitor
    return bounds == (rect.left, rect.top, rect.right, rect.bottom)


@dataclass
class DockedWindow:
    window: BrowserWindow
    host: int
    pane: int
    placement: api.WindowPlacement
    reveal_pending: bool = False
    focus_pending: bool = False
    frame_insets: tuple[int, int, int, int] = (0, 0, 0, 0)
    outgoing_window: BrowserWindow | None = None
    resume_until: float | None = None

    @classmethod
    def capture(cls, window, host, pane):
        hwnd = window.hwnd
        if not same_window(window) or not top_level(hwnd):
            raise ValueError("Cửa sổ đã đóng hoặc không còn ở desktop.")
        if is_topmost(hwnd):
            raise ValueError("Cửa sổ đang bật chế độ luôn ở trên cùng.")
        placement = api.WindowPlacement()
        placement.length = ct.sizeof(placement)
        api.checked(api.get_placement(hwnd, ct.byref(placement)))
        if placement.showCmd == SW_SHOWNORMAL:
            placement.showCmd = SW_SHOWNOACTIVATE
        elif placement.showCmd == SW_SHOWMINIMIZED:
            placement.showCmd = SW_SHOWMINNOACTIVE
        return cls(window, host, pane, placement)

    def minimize(self):
        hwnd = self.window.hwnd
        if same_window(self.window) and top_level(hwnd) and not api.is_minimized(hwnd):
            api.show(hwnd, SW_SHOWMINNOACTIVE)
            self.reveal_pending = True

    def request_reveal(self):
        self.reveal_pending = True
        self.focus_pending = True
        # The shell can reorder windows again while its restore animation finishes.
        self.resume_until = monotonic() + 0.5

    @property
    def resume_pending(self):
        return self.resume_until is not None

    def sync(self, reveal=False):
        self.reveal_pending |= reveal
        hwnd = self.window.hwnd
        active_hwnd = api.get_foreground()
        foreground = active_hwnd
        if foreground and foreground not in (self.host, hwnd):
            foreground = api.get_ancestor(foreground, GA_ROOTOWNER)
        foreground_window = foreground
        switching = (
            self.reveal_pending and self.outgoing_window is not None
            and foreground == self.outgoing_window.hwnd and same_window(self.outgoing_window)
        )
        if switching:
            # The outgoing browser may retain foreground during the handoff.
            foreground = self.host
        if api.is_minimized(self.host):
            return False
        resuming_in_background = foreground not in (self.host, hwnd)
        if resuming_in_background:
            if not self.resume_pending:
                return False
            # A restored workspace can be visible before Windows transfers foreground.
            # Position its browser with the host while leaving the active window alone.
            foreground = self.host
        if not same_window(self.window) or not top_level(hwnd) or is_topmost(hwnd):
            return False
        if not api.is_visible(hwnd):
            if self.resume_pending:
                api.show_async(hwnd, SW_SHOWNOACTIVATE)
            return False

        current = wt.RECT()
        api.checked(api.get_window_rect(hwnd, ct.byref(current)))
        current_bounds = (current.left, current.top, current.right, current.bottom)
        if is_fullscreen(hwnd, current_bounds):
            return False
        minimized = api.is_minimized(hwnd)
        if minimized and not self.reveal_pending:
            return False
        if minimized or api.is_maximized(hwnd):
            # Chromium can re-maximize after the initial dock, including when restoring on another monitor.
            if self.resume_pending:
                api.show_async(hwnd, SW_SHOWNOACTIVATE)
                return False
            api.show(hwnd, SW_SHOWNOACTIVATE)
            if api.is_minimized(hwnd) or api.is_maximized(hwnd):
                return False
            api.checked(api.get_window_rect(hwnd, ct.byref(current)))
            current_bounds = (current.left, current.top, current.right, current.bottom)
            if is_fullscreen(hwnd, current_bounds):
                return False

        origin = wt.POINT()
        area = wt.RECT()
        api.checked(api.client_to_screen(self.pane, ct.byref(origin)))
        api.checked(api.get_client_rect(self.pane, ct.byref(area)))
        if area.right <= 0 or area.bottom <= 0:
            return False

        flags = SWP_NOACTIVATE | SWP_NOZORDER
        predecessor = None
        if foreground == self.host:
            # A hidden IME window can sit immediately above the host in Win32's Z order.
            predecessor = visible_neighbor(self.host, GW_HWNDPREV)
            if predecessor != hwnd:
                flags &= ~SWP_NOZORDER
                if is_topmost(predecessor):
                    predecessor = None
        left, top = origin.x, origin.y
        right, bottom = left + area.right, top + area.bottom
        host = wt.RECT()
        if api.get_window_rect(self.host, ct.byref(host)):
            # Qt can round the pane and host independently at fractional DPI.
            if abs(left - host.left) <= 1:
                left = host.left
            if abs(right - host.right) <= 1:
                right = host.right
            if abs(bottom - host.bottom) <= 1:
                bottom = host.bottom
        visible = wt.RECT()
        result = api.get_dwm_window_attribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ct.byref(visible), ct.sizeof(visible))
        if result == 0 and visible.left < visible.right and visible.top < visible.bottom:
            insets = (
                visible.left - current.left, visible.top - current.top,
                current.right - visible.right, current.bottom - visible.bottom,
            )
            if min(insets) >= 0:
                self.frame_insets = insets

        # SetWindowPos uses the frame including the invisible resize border.
        left_inset, top_inset, right_inset, bottom_inset = self.frame_insets
        bounds = (left - left_inset, top - top_inset, right + right_inset, bottom + bottom_inset)
        if not flags & SWP_NOZORDER or bounds != current_bounds:
            left, top, right, bottom = bounds
            width, height = right - left, bottom - top
            if (width, height) == (current.right - current.left, current.bottom - current.top):
                flags |= SWP_NOSIZE
            if (left, top) == (current.left, current.top):
                flags |= SWP_NOMOVE
            api.checked(api.set_position(hwnd, predecessor, left, top, width, height, flags))
        if foreground == hwnd and visible_neighbor(hwnd, GW_HWNDNEXT) != self.host:
            api.checked(api.set_position(self.host, hwnd, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE))
        if foreground == self.host:
            point = wt.POINT(origin.x + area.right // 2, origin.y + area.bottom // 2)
            covering = api.get_ancestor(api.window_from_point(point), GA_ROOT)
            if covering == self.host or (switching and covering == foreground_window):
                if self.focus_pending and (switching or active_hwnd == self.host) and api.get_foreground() == active_hwnd:
                    api.foreground(hwnd)
                return False
        if self.resume_until is not None and (resuming_in_background or monotonic() < self.resume_until):
            return True
        self.reveal_pending = False
        self.focus_pending = False
        self.resume_until = None
        self.outgoing_window = None
        return True

    def place_resize_grip(self, grip):
        if api.get_window(grip, GW_OWNER) == self.host and not is_topmost(grip):
            # Only the masked resize strips sit above the independent browser.
            flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER
            api.checked(api.set_position(grip, HWND_TOPMOST, 0, 0, 0, 0, flags))

    def park(self):
        hwnd = self.window.hwnd
        if same_window(self.window) and top_level(hwnd) and not is_topmost(hwnd):
            # Resizing a background Chromium window can scroll viewport-sized pages.
            flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER
            api.checked(api.set_position(hwnd, self.host, 0, 0, 0, 0, flags))

    def fills_visible_pane(self):
        if not same_window(self.window):
            return False
        rect = wt.RECT()
        if not api.get_window_rect(self.pane, ct.byref(rect)):
            return False
        width, height = rect.right - rect.left, rect.bottom - rect.top
        if width <= 0 or height <= 0:
            return False
        for x, y in ((0.25, 0.25), (0.75, 0.25), (0.5, 0.5), (0.25, 0.75), (0.75, 0.75)):
            point = wt.POINT(rect.left + round(width * x), rect.top + round(height * y))
            if api.get_ancestor(api.window_from_point(point), GA_ROOT) != self.window.hwnd:
                return False
        return True

    def restore(self):
        hwnd = self.window.hwnd
        if same_window(self.window) and top_level(hwnd):
            api.checked(api.set_placement(hwnd, ct.byref(self.placement)))
