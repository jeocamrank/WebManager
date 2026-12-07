import json
import tempfile
import unittest
import winreg
from pathlib import Path
from unittest.mock import patch

from webmanager.windows.browser_launch import BrowserLaunch, ChromeProfile, InstalledBrowser, chrome_profiles, installed_browsers
from webmanager.windows.discovery import BrowserWindow


class BrowserLaunchTests(unittest.TestCase):
    def test_chrome_profiles_keep_distinct_labels_and_skip_hidden_or_missing_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            user_data = Path(directory, "Google", "Chrome", "User Data")
            profiles = {
                "Default": {"name": "Cá nhân"},
                "Profile 2": {"name": "Cá nhân"},
                "Profile 7": {"name": "Công việc"},
                "Hidden": {"name": "Hidden", "is_omitted": True},
                "Temporary": {"name": "Temporary", "is_ephemeral": True},
                "Missing": {"name": "Missing"},
                "../Not a profile": {"name": "Not a profile"},
            }
            for folder in ("Default", "Profile 2", "Profile 7", "Hidden", "Temporary", "../Not a profile"):
                (user_data / folder).mkdir(parents=True)
            (user_data / "Local State").write_text(json.dumps({"profile": {"info_cache": profiles}}), encoding="utf-8")
            with patch.dict("os.environ", {"LOCALAPPDATA": directory}):
                self.assertEqual(chrome_profiles(), [
                    ChromeProfile("Default", "Cá nhân (Default)"),
                    ChromeProfile("Profile 2", "Cá nhân (Profile 2)"),
                    ChromeProfile("Profile 7", "Công việc"),
                ])

    def test_launch_passes_selected_chrome_profile_as_one_argument(self):
        browser = InstalledBrowser("chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        profile = ChromeProfile("Profile 7", "Công việc")
        with patch("webmanager.windows.browser_launch.os.startfile") as open_window:
            launch = BrowserLaunch.start(browser, [], profile)
        self.assertEqual(launch.profile, profile)
        open_window.assert_called_once_with(
            browser.executable, arguments='"--profile-directory=Profile 7" --new-window chrome://newtab/',
        )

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
