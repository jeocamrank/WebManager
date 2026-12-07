"""Pointer-sized Win32 declarations shared by the window modules."""

import ctypes as ct
from ctypes import wintypes as wt

user32 = ct.WinDLL("user32", use_last_error=True)
kernel32 = ct.WinDLL("kernel32", use_last_error=True)
dwmapi = ct.WinDLL("dwmapi")


def bind(dll, name, result, *arguments):
    function = getattr(dll, name)
    function.restype = result
    function.argtypes = arguments
    return function


EnumCallback = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


class WindowPlacement(ct.Structure):
    _fields_ = [
        ("length", wt.UINT),
        ("flags", wt.UINT),
        ("showCmd", wt.UINT),
        ("ptMinPosition", wt.POINT),
        ("ptMaxPosition", wt.POINT),
        ("rcNormalPosition", wt.RECT),
    ]


class MonitorInfo(ct.Structure):
    _fields_ = [
        ("size", wt.DWORD),
        ("monitor", wt.RECT),
        ("work", wt.RECT),
        ("flags", wt.DWORD),
    ]


class AnimationInfo(ct.Structure):
    _fields_ = [("size", wt.UINT), ("minimize", ct.c_int)]


class ProcessEntry(ct.Structure):
    _fields_ = [
        ("size", wt.DWORD), ("usage", wt.DWORD), ("pid", wt.DWORD),
        ("heap", ct.c_size_t), ("module", wt.DWORD), ("threads", wt.DWORD),
        ("parent_pid", wt.DWORD), ("priority", wt.LONG), ("flags", wt.DWORD),
        ("name", wt.WCHAR * 260),
    ]


enum_windows = bind(user32, "EnumWindows", wt.BOOL, EnumCallback, wt.LPARAM)
window_process = bind(user32, "GetWindowThreadProcessId", wt.DWORD, wt.HWND, ct.POINTER(wt.DWORD))
window_class = bind(user32, "GetClassNameW", ct.c_int, wt.HWND, wt.LPWSTR, ct.c_int)
window_text = bind(user32, "GetWindowTextW", ct.c_int, wt.HWND, wt.LPWSTR, ct.c_int)
is_visible = bind(user32, "IsWindowVisible", wt.BOOL, wt.HWND)
is_minimized = bind(user32, "IsIconic", wt.BOOL, wt.HWND)
is_maximized = bind(user32, "IsZoomed", wt.BOOL, wt.HWND)
get_ancestor = bind(user32, "GetAncestor", wt.HWND, wt.HWND, wt.UINT)
get_parent = bind(user32, "GetParent", wt.HWND, wt.HWND)
get_window = bind(user32, "GetWindow", wt.HWND, wt.HWND, wt.UINT)
is_child = bind(user32, "IsChild", wt.BOOL, wt.HWND, wt.HWND)
client_to_screen = bind(user32, "ClientToScreen", wt.BOOL, wt.HWND, ct.POINTER(wt.POINT))
window_from_point = bind(user32, "WindowFromPoint", wt.HWND, wt.POINT)
get_foreground = bind(user32, "GetForegroundWindow", wt.HWND)
get_focus = bind(user32, "GetFocus", wt.HWND)
set_focus = bind(user32, "SetFocus", wt.HWND, wt.HWND)
open_process = bind(kernel32, "OpenProcess", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
close_handle = bind(kernel32, "CloseHandle", wt.BOOL, wt.HANDLE)
query_image = bind(kernel32, "QueryFullProcessImageNameW", wt.BOOL, wt.HANDLE, wt.DWORD, wt.LPWSTR, ct.POINTER(wt.DWORD))
get_process_times = bind(kernel32, "GetProcessTimes", wt.BOOL, wt.HANDLE, *([ct.POINTER(wt.FILETIME)] * 4))
process_snapshot = bind(kernel32, "CreateToolhelp32Snapshot", wt.HANDLE, wt.DWORD, wt.DWORD)
first_process = bind(kernel32, "Process32FirstW", wt.BOOL, wt.HANDLE, ct.POINTER(ProcessEntry))
next_process = bind(kernel32, "Process32NextW", wt.BOOL, wt.HANDLE, ct.POINTER(ProcessEntry))

get_style = bind(user32, "GetWindowLongW", wt.LONG, wt.HWND, ct.c_int)
set_style = bind(user32, "SetWindowLongW", wt.LONG, wt.HWND, ct.c_int, wt.LONG)
set_owner = bind(user32, "SetWindowLongPtrW", ct.c_ssize_t, wt.HWND, ct.c_int, ct.c_ssize_t)
set_parent = bind(user32, "SetParent", wt.HWND, wt.HWND, wt.HWND)
get_placement = bind(user32, "GetWindowPlacement", wt.BOOL, wt.HWND, ct.POINTER(WindowPlacement))
set_placement = bind(user32, "SetWindowPlacement", wt.BOOL, wt.HWND, ct.POINTER(WindowPlacement))
get_client_rect = bind(user32, "GetClientRect", wt.BOOL, wt.HWND, ct.POINTER(wt.RECT))
get_window_rect = bind(user32, "GetWindowRect", wt.BOOL, wt.HWND, ct.POINTER(wt.RECT))
get_dwm_window_attribute = bind(dwmapi, "DwmGetWindowAttribute", wt.LONG, wt.HWND, wt.DWORD, ct.c_void_p, wt.DWORD)
dwm_flush = bind(dwmapi, "DwmFlush", wt.LONG)
monitor_from_window = bind(user32, "MonitorFromWindow", wt.HANDLE, wt.HWND, wt.DWORD)
monitor_from_rect = bind(user32, "MonitorFromRect", wt.HANDLE, ct.POINTER(wt.RECT), wt.DWORD)
get_monitor_info = bind(user32, "GetMonitorInfoW", wt.BOOL, wt.HANDLE, ct.POINTER(MonitorInfo))
set_position = bind(user32, "SetWindowPos", wt.BOOL, wt.HWND, wt.HWND, ct.c_int, ct.c_int, ct.c_int, ct.c_int, wt.UINT)
show_async = bind(user32, "ShowWindowAsync", wt.BOOL, wt.HWND, ct.c_int)
show = bind(user32, "ShowWindow", wt.BOOL, wt.HWND, ct.c_int)
foreground = bind(user32, "SetForegroundWindow", wt.BOOL, wt.HWND)
system_parameters = bind(user32, "SystemParametersInfoW", wt.BOOL, wt.UINT, wt.UINT, ct.c_void_p, wt.UINT)


def client_animations_enabled():
    enabled = wt.BOOL()
    spi_get_client_area_animation = 0x1042
    return bool(system_parameters(spi_get_client_area_animation, 0, ct.byref(enabled), 0) and enabled.value)


def window_animations_enabled():
    animation = AnimationInfo(ct.sizeof(AnimationInfo))
    spi_get_animation = 0x0048
    return bool(system_parameters(spi_get_animation, animation.size, ct.byref(animation), 0) and animation.minimize)


def checked(result):
    if not result:
        raise ct.WinError(ct.get_last_error())
    return result


def checked_optional(function, *args):
    """Several Win32 setters return the previous value, which can be zero."""
    ct.set_last_error(0)
    result = function(*args)
    error = ct.get_last_error()
    if not result and error:
        raise ct.WinError(error)
    return result
