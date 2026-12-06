import ctypes as ct
from dataclasses import dataclass
from ctypes import wintypes as wt

from . import api
from .discovery import BrowserWindow, same_window, top_level


GWL_STYLE = -16
GWL_EXSTYLE = -20
GWLP_HWNDPARENT = -8
GA_ROOT = 2
WM_PARENTNOTIFY = 0x0210
WM_LBUTTONDOWN = 0x0201
WS_CHILD = 0x40000000
WS_POPUP = 0x80000000
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
WS_SYSMENU = 0x00080000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
WS_MINIMIZE = 0x20000000
WS_MAXIMIZE = 0x01000000
WS_EX_APPWINDOW = 0x00040000
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020


def descendant_click_target(message):
    native = wt.MSG.from_address(int(message))
    if native.message != WM_PARENTNOTIFY or native.wParam & 0xFFFF != WM_LBUTTONDOWN:
        return None
    point = wt.POINT(
        ct.c_short(native.lParam & 0xFFFF).value,
        ct.c_short((native.lParam >> 16) & 0xFFFF).value,
    )
    if api.client_to_screen(native.hWnd, ct.byref(point)):
        return api.window_from_point(point)
    return None


@dataclass
class Attachment:
    window: BrowserWindow
    container: int
    original_style: int
    original_extended_style: int
    original_owner: int | None
    placement: api.WindowPlacement

    @classmethod
    def capture(cls, window, container):
        hwnd = window.hwnd
        if not same_window(window) or not top_level(hwnd):
            raise ValueError("Cửa sổ đã đóng hoặc không còn ở desktop.")
        placement = api.WindowPlacement()
        placement.length = ct.sizeof(placement)
        api.checked(api.get_placement(hwnd, ct.byref(placement)))
        return cls(
            window,
            container,
            api.checked_optional(api.get_style, hwnd, GWL_STYLE),
            api.checked_optional(api.get_style, hwnd, GWL_EXSTYLE),
            api.get_window(hwnd, 4),
            placement,
        )

    def attach(self):
        hwnd = self.window.hwnd
        if not same_window(self.window) or not top_level(hwnd):
            raise ValueError("Cửa sổ đã thay đổi trước khi ghép.")
        if self.original_style & (WS_MAXIMIZE | WS_MINIMIZE):
            api.show(hwnd, 9)
        chrome_frame = WS_POPUP | WS_CAPTION | WS_THICKFRAME | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX
        child_style = (self.original_style & ~(chrome_frame | WS_MAXIMIZE | WS_MINIMIZE)) | WS_CHILD
        api.checked_optional(api.set_style, hwnd, GWL_STYLE, child_style)
        api.checked_optional(api.set_style, hwnd, GWL_EXSTYLE, self.original_extended_style & ~WS_EX_APPWINDOW)
        api.checked_optional(api.set_parent, hwnd, self.container)
        if api.get_parent(hwnd) != self.container:
            raise OSError("Windows không gắn cửa sổ vào đúng vùng hiển thị.")
        self.resize(frame_changed=True)

    def contains(self, hwnd):
        return hwnd == self.window.hwnd or bool(hwnd and api.is_child(self.window.hwnd, hwnd))

    def focus(self):
        hwnd = self.window.hwnd
        if api.get_parent(hwnd) != self.container or not api.is_visible(hwnd):
            return
        root = api.get_ancestor(self.container, GA_ROOT)
        if not root or api.get_foreground() != root:
            return
        if not self.contains(api.get_focus()) and same_window(self.window):
            api.set_focus(hwnd)

    def resize(self, frame_changed=False):
        hwnd = self.window.hwnd
        if api.get_parent(hwnd) != self.container:
            return
        rect = wt.RECT()
        api.checked(api.get_client_rect(self.container, ct.byref(rect)))
        width, height = max(rect.right, 1), max(rect.bottom, 1)
        flags = SWP_NOZORDER | SWP_NOACTIVATE
        if frame_changed:
            flags |= SWP_FRAMECHANGED
        else:
            origin = wt.POINT()
            current = wt.RECT()
            api.checked(api.client_to_screen(self.container, ct.byref(origin)))
            api.checked(api.get_window_rect(hwnd, ct.byref(current)))
            if (current.left, current.top, current.right, current.bottom) == (
                origin.x, origin.y, origin.x + width, origin.y + height,
            ):
                return
        api.checked(api.set_position(hwnd, None, 0, 0, width, height, flags))

    def restore(self):
        hwnd = self.window.hwnd
        if not same_window(self.window):
            return
        parent = api.get_parent(hwnd)
        if parent == self.container:
            api.checked_optional(api.set_parent, hwnd, None)
        elif parent not in (None, self.original_owner):
            raise OSError("Cửa sổ đã được chuyển sang vùng hiển thị khác.")
        api.checked_optional(api.set_style, hwnd, GWL_STYLE, self.original_style)
        api.checked_optional(api.set_style, hwnd, GWL_EXSTYLE, self.original_extended_style)
        if self.original_owner:
            api.checked_optional(api.set_owner, hwnd, GWLP_HWNDPARENT, self.original_owner)
        flags = SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED
        api.checked(api.set_position(hwnd, None, 0, 0, 0, 0, flags))
        api.checked(api.set_placement(hwnd, ct.byref(self.placement)))
