import tempfile
import unittest
import winreg
from pathlib import Path
from unittest.mock import patch

from webmanager.windows.browser_launch import BrowserLaunch, InstalledBrowser, installed_browsers
from webmanager.windows.discovery import BrowserWindow


class BrowserLaunchTests(unittest.TestCase):
    def test_installed_browsers_use_valid_registrations_and_prefer_user_install(self):
        with tempfile.TemporaryDirectory() as directory:
            chrome_suffix = Path("Google/Chrome/Application/chrome.exe")
            user_chrome = Path(directory, "User Install", chrome_suffix)
            machine_chrome = Path(directory, "Machine Install", chrome_suffix)
            edge = Path(directory, "Machine Install/Microsoft/Edge/Application/msedge.exe")
            for executable in (user_chrome, machine_chrome, edge):
                executable.parent.mkdir(parents=True)
                executable.touch()
            commands = {
                winreg.HKEY_CURRENT_USER: [str(user_chrome), r'"C:\missing\firefox.exe"'],
                winreg.HKEY_LOCAL_MACHINE: [f'"{machine_chrome}"', f'"{edge}" --unused'],
            }
            with patch("webmanager.windows.browser_launch.registered_commands", side_effect=lambda root, view: commands[root]):
                self.assertEqual(installed_browsers(), [
                    InstalledBrowser("chrome", str(user_chrome)), InstalledBrowser("edge", str(edge)),
                ])

    def test_launch_finds_only_new_window_of_selected_installation(self):
        executable = r"C:\Program Files\CocCoc\Browser\Application\browser.exe"
        browser = InstalledBrowser("coccoc", executable)
        existing = BrowserWindow(10, 101, 1000, "coccoc", "New Tab", executable)
        other_installation = BrowserWindow(11, 102, 2000, "coccoc", "New Tab", rf"D:{executable[2:]}")
        new_window = BrowserWindow(12, 101, 1000, "coccoc", "New Tab", executable.upper())

        with patch("webmanager.windows.browser_launch.os.startfile") as open_window:
            launch = BrowserLaunch.start(browser, [existing])
        open_window.assert_called_once_with(executable, arguments="--new-window chrome://newtab/")
        self.assertIsNone(launch.find_window([existing, other_installation]))
        self.assertEqual(launch.find_window([existing, other_installation, new_window]), new_window)
