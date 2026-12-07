import ctypes as ct
from ctypes import wintypes as wt

from . import api


WM_MOUSEACTIVATE = 0x0021
WM_NCCALCSIZE = 0x0083
WM_NCHITTEST = 0x0084
WM_NCLBUTTONDOWN = 0x00A1
WM_SYSCOMMAND = 0x0112
WM_LBUTTONDOWN = 0x0201
WM_ENTERSIZEMOVE = 0x0231
WM_EXITSIZEMOVE = 0x0232
MA_NOACTIVATE = 3
SC_MINIMIZE = 0xF020
GWL_STYLE = -16
MONITOR_DEFAULTTONEAREST = 2
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
SWP_FRAMECHANGED = 0x0020
SWP_NOACTIVATE = 0x0010
SWP_NOZORDER = 0x0004
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
get_window_dpi = api.bind(api.user32, "GetDpiForWindow", wt.UINT, wt.HWND)
release_capture = api.bind(api.user32, "ReleaseCapture", wt.BOOL)
post_message = api.bind(api.user32, "PostMessageW", wt.BOOL, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


def enable_native_frame(hwnd):
    style = api.checked_optional(api.get_style, hwnd, GWL_STYLE)
    # The caption style enables the shell transition. WM_NCCALCSIZE keeps the Qt header visible.
    frame_style = WS_CAPTION | WS_THICKFRAME
    if (style & frame_style) != frame_style:
        api.checked_optional(api.set_style, hwnd, GWL_STYLE, style | frame_style)
        flags = SWP_FRAMECHANGED | SWP_NOACTIVATE | SWP_NOZORDER | SWP_NOMOVE | SWP_NOSIZE
        api.checked(api.set_position(hwnd, None, 0, 0, 0, 0, flags))


def native_frame_result(
    message, resizable, *, on_enter_size_move=None, on_exit_size_move=None, on_mouse_activate=None, on_minimize=None
):
    native = wt.MSG.from_address(int(message))
    if native.message == WM_NCCALCSIZE and native.wParam:
        if native.lParam and api.is_maximized(native.hWnd):
            fit_maximized_client(wt.RECT.from_address(native.lParam))
        # Use the Qt header while Windows keeps the native window frame behavior.
        return 0
    if native.message == WM_NCHITTEST and resizable:
        return resize_hit(native.hWnd, native.lParam)
    if native.message == WM_ENTERSIZEMOVE and on_enter_size_move is not None:
        on_enter_size_move()
    if native.message == WM_EXITSIZEMOVE and on_exit_size_move is not None:
        on_exit_size_move()
    if native.message == WM_MOUSEACTIVATE and (native.lParam >> 16) & 0xFFFF == WM_LBUTTONDOWN:
        if on_mouse_activate is not None and on_mouse_activate() == MA_NOACTIVATE:
            return MA_NOACTIVATE
    if native.message == WM_SYSCOMMAND and native.wParam & 0xFFF0 == SC_MINIMIZE and on_minimize is not None:
        on_minimize()
    return None


def start_native_minimize(hwnd):
    return bool(post_message(hwnd, WM_SYSCOMMAND, SC_MINIMIZE, 0))


def fit_maximized_client(rect):
    # The first NCCALCSIZE rectangle includes the maximized window's invisible resize border.
    monitor = api.monitor_from_rect(ct.byref(rect), MONITOR_DEFAULTTONEAREST)
    info = api.MonitorInfo(size=ct.sizeof(api.MonitorInfo))
    if monitor and api.get_monitor_info(monitor, ct.byref(info)):
        work = info.work
        rect.left = max(rect.left, work.left)
        rect.top = max(rect.top, work.top)
        rect.right = min(rect.right, work.right)
        rect.bottom = min(rect.bottom, work.bottom)


def start_native_resize(hwnd, message):
    native = wt.MSG.from_address(int(message))
    if native.message != WM_LBUTTONDOWN:
        return False
    # Keep the press coordinates even if the cursor has already moved outside the grip.
    point = wt.POINT(ct.c_short(native.lParam & 0xFFFF).value, ct.c_short(native.lParam >> 16).value)
    if not api.client_to_screen(native.hWnd, ct.byref(point)):
        return False
    coordinates = (point.x & 0xFFFF) | ((point.y & 0xFFFF) << 16)
    hit = resize_hit(hwnd, coordinates)
    if hit is None:
        return False
    # The no-activate grip leaves the browser foreground until the resize is requested.
    if api.get_foreground() != hwnd:
        api.foreground(hwnd)
    release_capture()
    return bool(post_message(hwnd, WM_NCLBUTTONDOWN, hit, coordinates))


def resize_hit(hwnd, coordinates):
    rect = wt.RECT()
    if not api.get_window_rect(hwnd, ct.byref(rect)):
        return None

    # WM_NCHITTEST packs signed screen coordinates, including monitors left of the primary.
    x = ct.c_short(coordinates & 0xFFFF).value
    y = ct.c_short((coordinates >> 16) & 0xFFFF).value
    thickness = max(4, round(5 * get_window_dpi(hwnd) / 96))
    if not (rect.left <= x < rect.right and rect.top <= y < rect.bottom):
        return None

    left = x < rect.left + thickness
    right = x >= rect.right - thickness
    if y < rect.top + thickness:
        return 13 if left else 14 if right else 12
    if y >= rect.bottom - thickness:
        return 16 if left else 17 if right else 15
    return 10 if left else 11 if right else None
