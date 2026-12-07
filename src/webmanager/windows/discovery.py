import ctypes as ct
from dataclasses import dataclass, field
from ctypes import wintypes as wt
import os
from pathlib import PureWindowsPath

from . import api


BROWSER_NAMES = {
    "chrome": "Chrome",
    "coccoc": "Cốc Cốc",
    "edge": "Microsoft Edge",
    "firefox": "Firefox",
}
BROWSER_EXECUTABLES = {
    "chrome": ("google", "chrome", "application", "chrome.exe"),
    "coccoc": ("coccoc", "browser", "application", "browser.exe"),
    "edge": ("microsoft", "edge", "application", "msedge.exe"),
    "firefox": ("firefox.exe",),
}
CHROMIUM_WINDOW = "Chrome_WidgetWin_1"
FIREFOX_WINDOW = "MozillaWindowClass"


def browser_for_executable(path):
    parts = PureWindowsPath(path.lower()).parts
    return next((browser for browser, suffix in BROWSER_EXECUTABLES.items() if parts[-len(suffix):] == suffix), None)


@dataclass(frozen=True)
class BrowserWindow:
    hwnd: int
    pid: int
    created: int
    browser: str
    title: str = field(compare=False)
    executable: str = field(default="", compare=False)


def window_title(hwnd):
    title = ct.create_unicode_buffer(1024)
    api.window_text(hwnd, title, len(title))
    return title.value


def browser_process(pid):
    process = api.open_process(0x1000, False, pid)
    if not process:
        return None
    try:
        path = ct.create_unicode_buffer(32768)
        path_size = wt.DWORD(len(path))
        creation, exit_time, kernel, user = (wt.FILETIME() for _ in range(4))
        if not api.query_image(process, 0, path, ct.byref(path_size)):
            return None
        if not api.get_process_times(process, ct.byref(creation), ct.byref(exit_time), ct.byref(kernel), ct.byref(user)):
            return None
        browser = browser_for_executable(path.value)
        if browser is None:
            return None
        created = creation.dwHighDateTime << 32 | creation.dwLowDateTime
        return browser, created, path.value
    finally:
        api.close_handle(process)


def calling_browser():
    parent = os.getppid()
    source = browser_process(parent)
    if source:
        return source[0]
    snapshot = api.process_snapshot(2, 0)
    if snapshot == ct.c_void_p(-1).value:
        return None
    parents = {}
    entry = api.ProcessEntry()
    entry.size = ct.sizeof(entry)
    try:
        found = api.first_process(snapshot, ct.byref(entry))
        while found:
            parents[entry.pid] = entry.parent_pid
            found = api.next_process(snapshot, ct.byref(entry))
    finally:
        api.close_handle(snapshot)
    # Chromium can start a native host through a command interpreter on Windows.
    for _ in range(6):
        parent = parents.get(parent, 0)
        if not parent:
            break
        source = browser_process(parent)
        if source:
            return source[0]
    return None


def inspect_window(hwnd):
    pid = wt.DWORD()
    class_name = ct.create_unicode_buffer(128)
    if not api.window_process(hwnd, ct.byref(pid)) or not api.window_class(hwnd, class_name, len(class_name)):
        return None
    if class_name.value not in (CHROMIUM_WINDOW, FIREFOX_WINDOW):
        return None
    source = browser_process(pid.value)
    if source is None:
        return None
    browser, created, executable = source
    if class_name.value != (FIREFOX_WINDOW if browser == "firefox" else CHROMIUM_WINDOW):
        return None
    return BrowserWindow(hwnd, pid.value, created, browser, window_title(hwnd), executable)


def same_window(window):
    return inspect_window(window.hwnd) == window


def top_level(hwnd):
    return api.get_ancestor(hwnd, 2) == hwnd and not api.get_window(hwnd, 4)


def browser_window_hint(hwnd, attached=()):
    """Resolve an extension window handle without crossing into another process."""
    pid = wt.DWORD()
    if not hwnd or not api.window_process(hwnd, ct.byref(pid)):
        return None
    visited = set()
    while hwnd and hwnd not in visited:
        current_pid = wt.DWORD()
        if not api.window_process(hwnd, ct.byref(current_pid)) or current_pid.value != pid.value:
            return None
        visited.add(hwnd)
        window = inspect_window(hwnd)
        if window and (window in attached or (top_level(hwnd) and window.title and api.is_visible(hwnd))):
            return window
        hwnd = api.get_window(hwnd, 4) or api.get_parent(hwnd)
    return None


def list_windows():
    windows = []

    @api.EnumCallback
    def visit(hwnd, _):
        if api.is_visible(hwnd) and top_level(hwnd):
            window = inspect_window(hwnd)
            if window and window.title:
                windows.append(window)
        return True

    api.checked(api.enum_windows(visit, 0))
    return windows


def bring_forward(window):
    if not same_window(window) or not top_level(window.hwnd):
        return False
    if api.is_minimized(window.hwnd):
        api.show_async(window.hwnd, 9)
    return bool(api.foreground(window.hwnd))
