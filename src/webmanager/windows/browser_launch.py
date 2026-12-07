import json
import os
import re
import winreg
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from subprocess import list2cmdline
from time import monotonic

from .discovery import BROWSER_EXECUTABLES, BROWSER_NAMES, BrowserWindow, browser_for_executable


APP_PATHS = r"Software\Microsoft\Windows\CurrentVersion\App Paths"
INTERNET_CLIENTS = r"Software\Clients\StartMenuInternet"
NEW_WINDOW_ARGUMENTS = {
    "chrome": "--new-window chrome://newtab/",
    "coccoc": "--new-window chrome://newtab/",
    "edge": "--new-window edge://newtab/",
    "firefox": "-new-window about:newtab",
}


def registered_commands(root, view):
    paths = [f"{APP_PATHS}\\{parts[-1]}" for parts in BROWSER_EXECUTABLES.values()]
    access = winreg.KEY_READ | view
    try:
        with winreg.OpenKey(root, INTERNET_CLIENTS, 0, access) as clients:
            for index in range(winreg.QueryInfoKey(clients)[0]):
                client = winreg.EnumKey(clients, index)
                paths.append(f"{INTERNET_CLIENTS}\\{client}\\shell\\open\\command")
    except OSError:
        pass
    for path in paths:
        try:
            with winreg.OpenKey(root, path, 0, access) as key:
                yield winreg.QueryValueEx(key, "")[0]
        except OSError:
            continue


def executable_from_command(command):
    if not isinstance(command, str):
        return None
    # App Paths may be unquoted, even when the executable path contains spaces.
    match = re.match(r'^"([^"]+)"|^([^"].*?\.exe)(?=\s|$)', os.path.expandvars(command.strip()), re.IGNORECASE)
    if match:
        path = Path(match.group(1) or match.group(2))
        if path.is_absolute() and path.is_file():
            return str(path)
    return None


@dataclass(frozen=True)
class ChromeProfile:
    directory: str
    label: str


def chrome_profiles():
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return []
    user_data = Path(local_app_data, "Google", "Chrome", "User Data")
    try:
        state = json.loads((user_data / "Local State").read_text(encoding="utf-8"))
        cache = state["profile"]["info_cache"]
        if not isinstance(cache, dict):
            return []
    except (OSError, ValueError, KeyError, TypeError):
        return []

    profiles = []
    for directory, attributes in cache.items():
        if (
            not isinstance(attributes, dict)
            or attributes.get("is_omitted") or attributes.get("is_ephemeral")
            or directory == ".." or PureWindowsPath(directory).name != directory or not directory
            or not (user_data / directory).is_dir()
        ):
            continue
        name = attributes.get("name")
        label = name.strip() if isinstance(name, str) else ""
        profiles.append(ChromeProfile(directory, label or directory))
    counts = Counter(profile.label.casefold() for profile in profiles)
    return [
        ChromeProfile(profile.directory, f"{profile.label} ({profile.directory})")
        if counts[profile.label.casefold()] > 1 else profile
        for profile in sorted(profiles, key=lambda profile: (profile.label.casefold(), profile.directory))
    ]


@dataclass(frozen=True)
class InstalledBrowser:
    browser: str
    executable: str

    @property
    def name(self):
        return BROWSER_NAMES[self.browser]

    def open_window(self, profile=None):
        arguments = NEW_WINDOW_ARGUMENTS[self.browser]
        if profile:
            profile_argument = list2cmdline([f"--profile-directory={profile.directory}"])
            arguments = f"{profile_argument} {arguments}"
        os.startfile(self.executable, arguments=arguments)


def installed_browsers():
    installed = {}
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            for command in registered_commands(root, view):
                executable = executable_from_command(command)
                if executable and (browser := browser_for_executable(executable)):
                    installed.setdefault(browser, InstalledBrowser(browser, executable))
    return [installed[browser] for browser in BROWSER_NAMES if browser in installed]


@dataclass(frozen=True)
class BrowserLaunch:
    browser: InstalledBrowser
    existing: frozenset[BrowserWindow]
    deadline: float
    profile: ChromeProfile | None = None

    @classmethod
    def start(cls, browser, windows, profile=None):
        existing = frozenset(windows)
        browser.open_window(profile)
        return cls(browser, existing, monotonic() + 15, profile)

    def find_window(self, windows):
        executable = PureWindowsPath(self.browser.executable)
        return next((
            window for window in windows
            if window not in self.existing and window.browser == self.browser.browser
            and PureWindowsPath(window.executable) == executable
        ), None)
