import ctypes as ct
from ctypes import wintypes as wt

from . import api


WM_NCCALCSIZE = 0x0083
WM_NCHITTEST = 0x0084
WM_NCLBUTTONDOWN = 0x00A1
WM_LBUTTONDOWN = 0x0201
WM_ENTERSIZEMOVE = 0x0231
WM_EXITSIZEMOVE = 0x0232
GWL_STYLE = -16
WS_THICKFRAME = 0x00040000
SWP_FRAMECHANGED = 0x0020
SWP_NOACTIVATE = 0x0010
SWP_NOZORDER = 0x0004
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
get_window_dpi = api.bind(api.user32, "GetDpiForWindow", wt.UINT, wt.HWND)
release_capture = api.bind(api.user32, "ReleaseCapture", wt.BOOL)
post_message = api.bind(api.user32, "PostMessageW", wt.BOOL, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


def enable_native_resize(hwnd):
    style = api.checked_optional(api.get_style, hwnd, GWL_STYLE)
    if not style & WS_THICKFRAME:
        api.checked_optional(api.set_style, hwnd, GWL_STYLE, style | WS_THICKFRAME)
        flags = SWP_FRAMECHANGED | SWP_NOACTIVATE | SWP_NOZORDER | SWP_NOMOVE | SWP_NOSIZE
        api.checked(api.set_position(hwnd, None, 0, 0, 0, 0, flags))


def native_frame_result(message, resizable, *, on_enter_size_move=None, on_exit_size_move=None):
    native = wt.MSG.from_address(int(message))
    if native.message == WM_NCCALCSIZE and native.wParam:
        # Keep the entire window as client area while Windows handles edge resizing.
        return 0
    if native.message == WM_NCHITTEST and resizable:
        return resize_hit(native.hWnd, native.lParam)
    if native.message == WM_ENTERSIZEMOVE and on_enter_size_move is not None:
        on_enter_size_move()
    if native.message == WM_EXITSIZEMOVE and on_exit_size_move is not None:
        on_exit_size_move()
    return None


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
